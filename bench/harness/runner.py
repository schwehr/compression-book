"""Main benchmark harness CLI (`python -m bench.harness.runner`)."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import pickle
import shutil
import subprocess
import sys
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from bench.codecs import get_adapter, get_available_adapters
from bench.corpus import ensure_corpus, load_dataset_array, verify_corpus_manifest
from bench.harness.profiler import check_disk_preflight, measure_callable
from bench.metrics.complexity import collect_full_complexity_census, collect_installed_codec_census
from bench.metrics.domain_metrics import compute_domain_metrics
from bench.metrics.hvs_metrics import compute_hvs_metrics, hvs_vs_science_rank_correlation
from bench.metrics.math_metrics import compute_math_metrics
from bench.probes.corruption import run_fault_suite
from bench.probes.forensics import (
    detect_double_jpeg,
    detect_mantissa_truncation,
    detect_quantization_comb,
    extract_jpeg_qtables,
)
from bench.probes.lang_compare import run_lang_compare
from bench.probes.random_access import (
    probe_adapter_random_access,
    probe_geotiff_vsicurl,
    probe_hdf5_subset,
    probe_zarr_subset,
    standard_3d_queries,
)

VALID_SUITES = (
    "all",
    "lossless",
    "lossy",
    "random_access",
    "corruption",
    "complexity",
    "forensics",
    "lang_compare",
)

SMALL_PROFILE_CODECS = (
    "gtiff_zstd_9",
    "gtiff_lerc_zstd",
    "cog_zstd",
    "png_filter4",
    "jpeg1_444",
    "jxl_vardct",
    "htj2k",
    "blosc2_zstd_bitshuffle",
    "zfp_accuracy",
    "zarr_v3_sharded",
)

HEAVY_PYTHON_CODECS = {
    "ccsds122_ref",
    "ccsds123_ref",
    "sar_baq",
    "sar_fdbaq",
}

MULTI_THREAD_CODECS = {
    "gtiff_deflate",
    "gtiff_zstd_9",
    "gtiff_lerc_zstd",
    "cog_zstd",
    "cog_lerc_zstd",
    "jxl_modular",
    "jxl_vardct",
    "blosc2_lz4_bitshuffle",
    "blosc2_zstd_bitshuffle",
    "zfp_accuracy",
    "sperr",
    "x264",
    "x265",
    "svt_av1",
}

LARGE_GRID_CODECS = {
    "gtiff_none",
    "gtiff_lzw",
    "gtiff_deflate",
    "gtiff_zstd_1",
    "gtiff_zstd_9",
    "gtiff_lerc",
    "gtiff_lerc_zstd",
    "cog_zstd",
    "cog_lerc_zstd",
    "blosc2_lz4_bitshuffle",
    "blosc2_zstd_bitshuffle",
    "pcodec",
    "zfp_accuracy",
    "sz3",
    "bitround_zstd",
}

BENCH_RESULTS_COLS = [
    "run_id",
    "profile",
    "dataset_id",
    "domain",
    "shape",
    "dtype",
    "codec",
    "mode_cfg",
    "threads",
    "raw_bytes",
    "compressed_bytes",
    "ratio",
    "bpp",
    "encode_s_med",
    "encode_s_iqr",
    "decode_s_med",
    "decode_s_iqr",
    "enc_mb_s",
    "dec_mb_s",
    "enc_peak_rss_mb",
    "dec_peak_rss_mb",
    "enc_cpu_ins",
    "dec_cpu_ins",
    "lib_version",
]

DISTORTION_RESULTS_COLS = [
    "run_id",
    "dataset_id",
    "codec",
    "mode_cfg",
    "bpp",
    "linf",
    "mae",
    "rmse",
    "nrmse",
    "psnr",
    "max_ulp",
    "psd_err",
    "ssim",
    "ms_ssim",
    "vif",
    "delta_e2000",
    "butteraugli",
    "ssimulacra2",
    "flip",
    "vmaf",
    "lpips",
    "domain_metric_name",
    "domain_metric_val",
    "domain_task_pass",
]

RANDOM_ACCESS_COLS = [
    "dataset_id",
    "container",
    "codec",
    "chunk_shape",
    "query_type",
    "wall_ms",
    "bytes_read",
    "bytes_requested",
    "read_amp",
    "pixels_decoded",
    "pixels_requested",
    "decode_amp",
    "http_range_requests",
]

CORRUPTION_MATRIX_COLS = [
    "dataset_id",
    "codec",
    "fault_type",
    "exit_status",
    "crashed",
    "pixels_recovered_pct",
    "recovered_rmse",
]

COMPLEXITY_CENSUS_COLS = [
    "codec",
    "library",
    "version",
    "c_cpp_rust_loc",
    "cyclomatic_avg",
    "cyclomatic_max",
    "shared_lib_deps",
    "spec_pages",
    "clean_room_score",
]

LANG_COMPARISON_COLS = [
    "dataset_id",
    "algorithm",
    "language",
    "library",
    "version",
    "simd_or_asm",
    "encode_mb_s",
    "decode_mb_s",
    "peak_rss_mb",
    "binary_kb",
    "memory_safe",
]


def _write_table(rows: list[dict[str, Any]], columns: list[str], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if rows:
        df = pd.DataFrame(rows)
        for col in columns:
            if col not in df.columns:
                df[col] = None
        df = df[columns]
    else:
        df = pd.DataFrame({col: pd.Series(dtype="object") for col in columns})

    if out_path.suffix == ".csv":
        df.to_csv(out_path, index=False)
    else:
        df.to_parquet(out_path, index=False)


def _remove_artifact(path: Path) -> None:
    if not path.exists():
        return
    if path.is_dir():
        shutil.rmtree(path, ignore_errors=True)
    else:
        path.unlink(missing_ok=True)


def _select_corpus_entries(
    manifest: dict[str, Any],
    profile: str,
    datasets_filter: set[str] | None,
    dtypes_filter: set[str] | None,
) -> list[dict[str, Any]]:
    entries = list(manifest.get("datasets", []))
    if datasets_filter:
        entries = [e for e in entries if e.get("dataset_id") in datasets_filter]
    if dtypes_filter:
        entries = [e for e in entries if e.get("dtype") in dtypes_filter]

    if profile == "small" and not datasets_filter and not dtypes_filter:
        seen_domains: set[str] = set()
        selected: list[dict[str, Any]] = []
        for entry in entries:
            if int(entry.get("raw_bytes", 0)) > 2_000_000:
                continue
            dom = str(entry.get("domain", ""))
            if dom not in seen_domains:
                seen_domains.add(dom)
                selected.append(entry)
            if len(selected) >= 8:
                break
        return selected

    if profile == "full" and not datasets_filter and not dtypes_filter:
        per_domain: dict[str, int] = {}
        selected_full: list[dict[str, Any]] = []
        for entry in entries:
            dom = str(entry.get("domain", ""))
            cap = 8 if dom == "00_synthetic_grid" else 3
            cnt = per_domain.get(dom, 0)
            if cnt < cap:
                per_domain[dom] = cnt + 1
                selected_full.append(entry)
        return selected_full

    return entries


def _select_adapters(profile: str, codecs_filter: set[str] | None) -> list[Any]:
    adapters = get_available_adapters()
    if codecs_filter:
        return [a for a in adapters if a.name in codecs_filter]
    if profile == "small":
        small_set = set(SMALL_PROFILE_CODECS)
        subset = [a for a in adapters if a.name in small_set]
        return subset or adapters[:12]
    return adapters


def _artifact_suffix(adapter_name: str) -> str:
    if "zarr" in adapter_name:
        return ".zarr"
    if "gtiff" in adapter_name or "cog" in adapter_name or "tiff" in adapter_name:
        return ".tif"
    if "hdf5" in adapter_name:
        return ".h5"
    if "netcdf" in adapter_name:
        return ".nc"
    if "jpeg1" in adapter_name:
        return ".jpg"
    return ".bin"


def _lossy_configs_for_adapter(adapter: Any, profile: str, raw_bytes: int) -> list[dict[str, Any]]:
    if not (adapter.supports_lossy or adapter.supports_error_bound):
        return []
    compact = profile == "small" or raw_bytes > 8_000_000

    if adapter.name == "zfp_rate":
        rates = (4.0,) if compact else (2.0, 4.0, 8.0)
        return [{"lossless": False, "rate": r} for r in rates]
    if adapter.name == "zfp_precision":
        precs = (12,) if compact else (8, 12, 16)
        return [{"lossless": False, "precision": p} for p in precs]
    if adapter.name == "bitround_zstd":
        bits = (10,) if compact else (6, 10, 14)
        return [{"lossless": False, "keepbits": k} for k in bits]
    if adapter.name == "htj2k":
        levels = (0.02,) if compact else (0.005, 0.02, 0.08)
        return [{"lossless": False, "reversible": False, "level": lv} for lv in levels]
    if adapter.name in ("jxl_vardct", "tiff_jxl"):
        dists = (1.5,) if compact else (0.5, 1.5, 3.0, 6.0)
        return [{"lossless": False, "distance": d} for d in dists]
    if adapter.name.startswith("jp2k_"):
        quals = (15,) if compact else (2, 5, 15, 30)
        return [{"lossless": False, "quality": q} for q in quals]
    if adapter.name == "avif":
        quals = (75,) if (compact or raw_bytes > 2_000_000) else (30, 50, 75, 90)
        return [{"lossless": False, "quality": q} for q in quals]

    if adapter.supports_error_bound:
        if adapter.name == "jpegls":
            nears = (3,) if compact else (1, 3, 5)
            return [{"lossless": False, "near": n} for n in nears]
        errs = (0.01,) if compact else (1e-4, 1e-2, 0.1, 1.0)
        return [{"lossless": False, "max_z_error": e} for e in errs]

    if adapter.name in ("jpeg1_444", "jpeg1_420", "jpeg1_progressive", "webp_lossy"):
        quals = (85,) if compact else (50, 75, 90)
        return [{"lossless": False, "quality": q} for q in quals]
    return [{"lossless": False, "quality": 80}]


def _center_crop_for_hvs(arr: np.ndarray, recon: np.ndarray, max_side: int = 1024) -> tuple[np.ndarray, np.ndarray]:
    if arr.ndim >= 2 and arr.shape[-2] > max_side and arr.shape[-1] > max_side:
        h, w = arr.shape[-2], arr.shape[-1]
        y0 = (h - max_side) // 2
        x0 = (w - max_side) // 2
        if arr.ndim == 2:
            return arr[y0 : y0 + max_side, x0 : x0 + max_side], recon[y0 : y0 + max_side, x0 : x0 + max_side]
        return (
            arr[..., y0 : y0 + max_side, x0 : x0 + max_side],
            recon[..., y0 : y0 + max_side, x0 : x0 + max_side],
        )
    if arr.ndim == 3 and arr.shape[0] > max_side and arr.shape[1] > max_side and arr.shape[2] <= 4:
        y0 = (arr.shape[0] - max_side) // 2
        x0 = (arr.shape[1] - max_side) // 2
        return arr[y0 : y0 + max_side, x0 : x0 + max_side, :], recon[y0 : y0 + max_side, x0 : x0 + max_side, :]
    return arr, recon


def _process_single_dataset(task: dict[str, Any]) -> dict[str, Any]:
    """Worker routine benchmarking one dataset across selected adapters and modes."""
    entry = task["entry"]
    run_id = task["run_id"]
    profile = task["profile"]
    threads_list = task["threads_list"]
    run_lossless = task["run_lossless"]
    run_lossy = task["run_lossy"]
    need_ra = task["need_ra"]
    need_corr = task["need_corr"]
    need_forensics = task["need_forensics"]
    seed = task["seed"]
    artifact_dir = Path(task["artifact_dir"])
    keep_artifacts = task["keep_artifacts"]
    codecs_filter = set(task["codecs_filter"]) if task.get("codecs_filter") else None
    adapters = _select_adapters(profile, codecs_filter)

    arr = load_dataset_array(entry)
    ds_id = str(entry["dataset_id"])
    domain = str(entry.get("domain", "synthetic"))
    dtype_str = str(arr.dtype)
    raw_bytes = int(arr.nbytes)
    n_elements = int(arr.size)
    shape_str = "x".join(str(d) for d in arr.shape)
    nodata = entry.get("nodata")

    is_huge = raw_bytes > 80_000_000
    is_medium_large = raw_bytes > 2_000_000
    repeats = 1 if (profile == "small" or is_medium_large) else 3
    warmup = 0 if (profile == "small" or is_medium_large) else 1

    bench_rows: list[dict[str, Any]] = []
    dist_rows: list[dict[str, Any]] = []
    ra_rows: list[dict[str, Any]] = []
    corr_rows: list[dict[str, Any]] = []
    forensics_records: list[dict[str, Any]] = []

    if need_forensics:
        f_rec: dict[str, Any] = {"dataset_id": ds_id, "domain": domain, "dtype": dtype_str}
        if np.issubdtype(arr.dtype, np.floating):
            f_rec["mantissa"] = detect_mantissa_truncation(arr)
        if arr.size <= 4_194_304:
            probe_arr = arr
            while probe_arr.ndim > 3 or (probe_arr.ndim == 3 and probe_arr.shape[2] > 4):
                probe_arr = probe_arr[0]
            if probe_arr.ndim >= 2:
                with contextlib.suppress(ValueError):
                    f_rec["quant_comb"] = detect_quantization_comb(probe_arr)
        forensics_records.append(f_rec)

    ra_count = 0
    corr_count = 0

    for adapter in adapters:
        if raw_bytes > 524_288 and adapter.name in HEAVY_PYTHON_CODECS:
            continue
        if raw_bytes > 12_000_000 and adapter.name in ("gtiff_lzma", "gtiff_zstd_22", "svt_av1", "x265"):
            continue
        if is_huge and adapter.name not in LARGE_GRID_CODECS:
            continue

        configs: list[tuple[str, dict[str, Any]]] = []
        if run_lossless and adapter.supports_lossless:
            cfg_ll = {"lossless": True}
            if adapter.supports_array(arr, cfg_ll):
                configs.append(("lossless", cfg_ll))
        if run_lossy:
            for cfg_ly in _lossy_configs_for_adapter(adapter, profile, raw_bytes):
                if adapter.supports_array(arr, cfg_ly):
                    configs.append(("lossy", cfg_ly))

        adapter_threads = (
            threads_list
            if (len(threads_list) == 1 or adapter.name in MULTI_THREAD_CODECS)
            else [threads_list[0]]
        )

        for kind, base_cfg in configs:
            for th_idx, threads in enumerate(adapter_threads):
                cfg = dict(base_cfg, threads=threads)
                tag = hashlib.md5(json.dumps(cfg, sort_keys=True).encode()).hexdigest()[:6]
                dst = artifact_dir / f"{ds_id}_{adapter.name}_{kind}_t{threads}_{tag}{_artifact_suffix(adapter.name)}"
                _remove_artifact(dst)

                try:
                    enc_stats = measure_callable(
                        adapter.encode, arr, dst, cfg, warmup=warmup, repeats=repeats
                    )
                    enc_res = enc_stats.result
                    dec_stats = measure_callable(
                        adapter.decode, dst, cfg, warmup=warmup, repeats=repeats
                    )
                    dec_res = dec_stats.result
                except Exception:
                    _remove_artifact(dst)
                    continue

                if dec_res is None or np.asarray(dec_res.array).shape != arr.shape:
                    _remove_artifact(dst)
                    continue

                comp_bytes = int(enc_res.compressed_bytes)
                ratio = raw_bytes / comp_bytes if comp_bytes > 0 else 0.0
                bpp = (comp_bytes * 8.0) / n_elements if n_elements > 0 else 0.0
                raw_mb = raw_bytes / 1e6
                enc_mb_s = raw_mb / enc_stats.wall_s_med if enc_stats.wall_s_med > 0 else 0.0
                dec_mb_s = raw_mb / dec_stats.wall_s_med if dec_stats.wall_s_med > 0 else 0.0

                bench_rows.append(
                    {
                        "run_id": run_id,
                        "profile": profile,
                        "dataset_id": ds_id,
                        "domain": domain,
                        "shape": shape_str,
                        "dtype": dtype_str,
                        "codec": adapter.name,
                        "mode_cfg": json.dumps(cfg, sort_keys=True),
                        "threads": threads,
                        "raw_bytes": raw_bytes,
                        "compressed_bytes": comp_bytes,
                        "ratio": ratio,
                        "bpp": bpp,
                        "encode_s_med": enc_stats.wall_s_med,
                        "encode_s_iqr": enc_stats.wall_s_iqr,
                        "decode_s_med": dec_stats.wall_s_med,
                        "decode_s_iqr": dec_stats.wall_s_iqr,
                        "enc_mb_s": enc_mb_s,
                        "dec_mb_s": dec_mb_s,
                        "enc_peak_rss_mb": enc_stats.peak_rss_mb,
                        "dec_peak_rss_mb": dec_stats.peak_rss_mb,
                        "enc_cpu_ins": enc_stats.cpu_ins,
                        "dec_cpu_ins": dec_stats.cpu_ins,
                        "lib_version": enc_res.lib_version,
                    }
                )

                if kind == "lossy" and th_idx == 0:
                    recon = np.asarray(dec_res.array)
                    try:
                        m_res = compute_math_metrics(arr, recon, nodata=nodata)
                    except ValueError:
                        m_res = {}

                    h_res: dict[str, Any] = {}
                    if m_res:
                        try:
                            h_in_arr = arr[0] if arr.ndim == 4 else arr
                            h_in_rec = recon[0] if recon.ndim == 4 else recon
                            h_arr, h_recon = _center_crop_for_hvs(h_in_arr, h_in_rec, max_side=512)
                            h_res = compute_hvs_metrics(
                                h_arr, h_recon, is_sequence=("sequence" in domain), enable_external=False
                            )
                        except ValueError:
                            h_res = {}

                        try:
                            d_res = compute_domain_metrics(domain, arr, recon)
                        except ValueError:
                            d_res = {
                                "domain_metric_name": "rmse",
                                "domain_metric_val": m_res.get("rmse"),
                                "domain_task_pass": True,
                            }
                        dist_rows.append(
                            {
                                "run_id": run_id,
                                "dataset_id": ds_id,
                                "codec": adapter.name,
                                "mode_cfg": json.dumps(cfg, sort_keys=True),
                                "bpp": bpp,
                                "linf": m_res.get("linf"),
                                "mae": m_res.get("mae"),
                                "rmse": m_res.get("rmse"),
                                "nrmse": m_res.get("nrmse"),
                                "psnr": m_res.get("psnr"),
                                "max_ulp": m_res.get("max_ulp"),
                                "psd_err": m_res.get("psd_err"),
                                "ssim": h_res.get("ssim"),
                                "ms_ssim": h_res.get("ms_ssim"),
                                "vif": h_res.get("vif"),
                                "delta_e2000": h_res.get("delta_e2000"),
                                "butteraugli": h_res.get("butteraugli"),
                                "ssimulacra2": h_res.get("ssimulacra2"),
                                "flip": h_res.get("flip"),
                                "vmaf": h_res.get("vmaf"),
                                "lpips": h_res.get("lpips"),
                                "domain_metric_name": d_res.get("domain_metric_name", "rmse"),
                                "domain_metric_val": d_res.get("domain_metric_val"),
                                "domain_task_pass": d_res.get("domain_task_pass", True),
                            }
                        )

                if need_forensics and th_idx == 0 and adapter.name == "jpeg1_444" and dst.exists():
                    try:
                        qinfo = extract_jpeg_qtables(dst)
                        dinfo = detect_double_jpeg(dst)
                        forensics_records.append(
                            {
                                "dataset_id": ds_id,
                                "codec": adapter.name,
                                "qtables_found": len(qinfo.get("qtables", {})),
                                "est_quality": qinfo.get("estimated_quality"),
                                "double_jpeg": dinfo,
                            }
                        )
                    except Exception:
                        pass

                if need_ra and th_idx == 0 and kind == "lossless" and dst.exists() and arr.ndim >= 2 and not is_huge:
                    ra_limit = 2 if profile == "small" else 6
                    if (adapter.supports_random_access or ra_count < 2) and ra_count < ra_limit:
                        crop_h = min(128, arr.shape[-2])
                        crop_w = min(128, arr.shape[-1])
                        slices = (
                            (slice(0, crop_h), slice(0, crop_w))
                            if arr.ndim == 2
                            else (slice(0, 1), slice(0, crop_h), slice(0, crop_w))
                        )
                        try:
                            res_list = probe_adapter_random_access(
                                adapter,
                                dst,
                                dataset_id=ds_id,
                                chunk_shape="256x256",
                                slices=slices,
                                overview_factors=(2, 4) if profile == "small" else (2, 4, 8, 16),
                            )
                            ra_rows.extend(asdict(r) for r in res_list)
                            if dst.suffix == ".tif" and adapter.name.startswith(("cog", "gtiff")):
                                vs_res = probe_geotiff_vsicurl(
                                    dst,
                                    dataset_id=ds_id,
                                    codec=adapter.name,
                                    crop_size=(crop_h, crop_w),
                                )
                                ra_rows.append(asdict(vs_res))
                            ra_count += 1
                        except Exception:
                            pass

                if need_corr and th_idx == 0 and kind == "lossless" and dst.exists() and raw_bytes <= 2_000_000:
                    corr_limit = 1 if profile == "small" else 4
                    if corr_count < corr_limit and adapter.name in (
                        "gtiff_zstd_9",
                        "cog_zstd",
                        "png_filter4",
                        "htj2k",
                        "jp2k_53_lrcp",
                        "jxl_modular",
                        "zarr_v3_sharded",
                        "blosc2_zstd_bitshuffle",
                    ):
                        truncs = (50.0,) if profile == "small" else (10.0, 25.0, 50.0, 75.0, 90.0, 99.0)
                        drops = (10.0,) if profile == "small" else (1.0, 10.0, 25.0)
                        try:
                            c_list = run_fault_suite(
                                dst,
                                arr,
                                dataset_id=ds_id,
                                codec=adapter.name,
                                adapter=adapter,
                                mode_cfg=cfg,
                                truncation_pcts=truncs,
                                drop_pcts=drops,
                                seed=seed,
                            )
                            corr_rows.extend(asdict(r) for r in c_list)
                            corr_count += 1
                        except Exception:
                            pass

                if not keep_artifacts:
                    _remove_artifact(dst)

    return {
        "bench_rows": bench_rows,
        "dist_rows": dist_rows,
        "ra_rows": ra_rows,
        "corr_rows": corr_rows,
        "forensics_records": forensics_records,
    }


def _run_full_supplemental_random_access(
    entries: list[dict[str, Any]],
    work_dir: Path,
) -> list[dict[str, Any]]:
    """Run targeted 2D HTTP Range (striped vs tiled vs COG vs JP2K) and 3D slice/drill probes."""
    by_id = {str(e["dataset_id"]): e for e in entries}
    ra_dir = work_dir / "supp_ra"
    ra_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []

    # 1. 2D HTTP Range & overview amplification (striped TIFF vs tiled TIFF vs COG vs wavelets)
    for ds_id in ("rs_ortho_rgb_uint8", "dem_bathymetry_coast_float32"):
        entry = by_id.get(ds_id)
        if entry is None:
            continue
        arr = load_dataset_array(entry)
        crop_h = min(256, arr.shape[0])
        crop_w = min(256, arr.shape[1])
        slices_2d = (
            (slice(0, crop_h), slice(0, crop_w))
            if arr.ndim == 2
            else (slice(0, crop_h), slice(0, crop_w), slice(0, arr.shape[2]))
        )

        # Striped GeoTIFF
        gtiff = get_adapter("gtiff_zstd_9")
        if gtiff is not None and gtiff.is_available() and gtiff.supports_array(arr, {"lossless": True}):
            p_striped = ra_dir / f"{ds_id}_striped.tif"
            try:
                gtiff.encode(arr, p_striped, {"lossless": True, "tiled": False})
                for r in probe_adapter_random_access(
                    gtiff, p_striped, dataset_id=ds_id, chunk_shape="striped", slices=slices_2d, overview_factors=(2, 4, 8)
                ):
                    d = asdict(r)
                    d["codec"] = "gtiff_zstd_striped"
                    rows.append(d)
                rows.append(asdict(probe_geotiff_vsicurl(p_striped, dataset_id=ds_id, codec="gtiff_zstd_striped", query_type="crop_256", crop_size=(crop_h, crop_w))))
                rows.append(asdict(probe_geotiff_vsicurl(p_striped, dataset_id=ds_id, codec="gtiff_zstd_striped", overview_factor=4, crop_size=(crop_h, crop_w))))
            except Exception:
                pass
            finally:
                _remove_artifact(p_striped)

            # Tiled GeoTIFF
            p_tiled = ra_dir / f"{ds_id}_tiled.tif"
            try:
                gtiff.encode(arr, p_tiled, {"lossless": True, "tiled": True})
                rows.append(asdict(probe_geotiff_vsicurl(p_tiled, dataset_id=ds_id, codec="gtiff_zstd_9", query_type="crop_256", crop_size=(crop_h, crop_w))))
                rows.append(asdict(probe_geotiff_vsicurl(p_tiled, dataset_id=ds_id, codec="gtiff_zstd_9", overview_factor=4, crop_size=(crop_h, crop_w))))
            except Exception:
                pass
            finally:
                _remove_artifact(p_tiled)

        # COG variants
        for cog_name in ("cog_zstd", "cog_lerc_zstd"):
            cog = get_adapter(cog_name)
            if cog is not None and cog.is_available() and cog.supports_array(arr, {"lossless": True}):
                p_cog = ra_dir / f"{ds_id}_{cog_name}.tif"
                try:
                    cog.encode(arr, p_cog, {"lossless": True})
                    for r in probe_adapter_random_access(
                        cog, p_cog, dataset_id=ds_id, chunk_shape="256x256", slices=slices_2d, overview_factors=(2, 4, 8, 16)
                    ):
                        rows.append(asdict(r))
                    rows.append(asdict(probe_geotiff_vsicurl(p_cog, dataset_id=ds_id, codec=cog_name, query_type="crop_256", crop_size=(crop_h, crop_w))))
                    rows.append(asdict(probe_geotiff_vsicurl(p_cog, dataset_id=ds_id, codec=cog_name, overview_factor=4, crop_size=(crop_h, crop_w))))
                except Exception:
                    pass
                finally:
                    _remove_artifact(p_cog)

        # Wavelet codecs (HTJ2K / JP2K)
        for wav_name in ("htj2k", "jp2k_53_lrcp"):
            wav = get_adapter(wav_name)
            if wav is not None and wav.is_available() and wav.supports_array(arr, {"lossless": True}):
                p_wav = ra_dir / f"{ds_id}_{wav_name}.bin"
                try:
                    wav.encode(arr, p_wav, {"lossless": True})
                    for r in probe_adapter_random_access(
                        wav, p_wav, dataset_id=ds_id, chunk_shape="wavelet", slices=None, overview_factors=(2, 4, 8, 16)
                    ):
                        rows.append(asdict(r))
                except Exception:
                    pass
                finally:
                    _remove_artifact(p_wav)

    # 2. 3D orthogonal slices (XY, XZ, YZ) and 1D drill across Zarr and HDF5
    for ds_id in ("med_ct_hu_3d_int16", "geophys_seismic_3d_float32", "example_grid_cube3d_float32"):
        entry = by_id.get(ds_id)
        if entry is None:
            continue
        arr = load_dataset_array(entry)
        if arr.ndim != 3:
            continue
        chunks = tuple(min(int(d), c) for d, c in zip(arr.shape, (16, 32, 32), strict=True))
        queries = standard_3d_queries(arr.shape)

        for z_name in ("zarr_v2", "zarr_v3", "zarr_v3_sharded"):
            adapter = get_adapter(z_name)
            if adapter is not None and adapter.is_available() and adapter.supports_array(arr, {"lossless": True}):
                p_z = ra_dir / f"{ds_id}_{z_name}.zarr"
                try:
                    adapter.encode(arr, p_z, {"lossless": True, "chunks": chunks})
                    for q_name, sl in queries.items():
                        rows.append(asdict(probe_zarr_subset(p_z, dataset_id=ds_id, codec=z_name, slices=sl, query_type=q_name)))
                except Exception:
                    pass
                finally:
                    _remove_artifact(p_z)

        for h_name in ("hdf5_zstd", "hdf5_bitshuffle"):
            adapter = get_adapter(h_name)
            if adapter is not None and adapter.is_available() and adapter.supports_array(arr, {"lossless": True}):
                p_h5 = ra_dir / f"{ds_id}_{h_name}.h5"
                try:
                    adapter.encode(arr, p_h5, {"lossless": True, "chunks": chunks})
                    for q_name, sl in queries.items():
                        rows.append(asdict(probe_hdf5_subset(p_h5, dataset_id=ds_id, codec=h_name, slices=sl, query_type=q_name)))
                except Exception:
                    pass
                finally:
                    _remove_artifact(p_h5)

    return rows


def _run_full_supplemental_corruption(
    entries: list[dict[str, Any]],
    work_dir: Path,
    seed: int,
) -> list[dict[str, Any]]:
    """Run expanded fault-injection suite across JPEG, JP2K, HTJ2K, PNG, TIFF, JXL, Blosc2, Zarr."""
    by_id = {str(e["dataset_id"]): e for e in entries}
    corr_dir = work_dir / "supp_corr"
    corr_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []

    targets: list[tuple[str, np.ndarray]] = []
    if "cad_schematic_gray_uint8" in by_id:
        targets.append(("cad_schematic_gray_uint8", load_dataset_array(by_id["cad_schematic_gray_uint8"])))
    if "rs_ortho_rgb_uint8" in by_id:
        ortho = load_dataset_array(by_id["rs_ortho_rgb_uint8"])
        h, w = ortho.shape[:2]
        y0 = max(0, (h - 512) // 2)
        x0 = max(0, (w - 512) // 2)
        targets.append(("rs_ortho_rgb_uint8_512", np.ascontiguousarray(ortho[y0 : y0 + 512, x0 : x0 + 512])))

    codec_names = (
        "jpeg1_444",
        "jpeg1_progressive",
        "jp2k_53_lrcp",
        "htj2k",
        "png_filter4",
        "gtiff_zstd_9",
        "cog_zstd",
        "jxl_modular",
        "blosc2_zstd_bitshuffle",
        "zarr_v3_sharded",
    )
    truncs = (10.0, 25.0, 50.0, 75.0, 90.0, 99.0)
    drops = (1.0, 10.0, 25.0)

    for ds_id, arr in targets:
        for cname in codec_names:
            adapter = get_adapter(cname)
            if adapter is None or not adapter.is_available():
                continue
            cfg: dict[str, Any] = (
                {"lossless": True}
                if adapter.supports_lossless
                else {"lossless": False, "quality": 85}
            )
            if not adapter.supports_array(arr, cfg):
                continue
            dst = corr_dir / f"{ds_id}_{cname}{_artifact_suffix(cname)}"
            _remove_artifact(dst)
            try:
                adapter.encode(arr, dst, cfg)
                c_list = run_fault_suite(
                    dst,
                    arr,
                    dataset_id=ds_id,
                    codec=cname,
                    adapter=adapter,
                    mode_cfg=cfg,
                    truncation_pcts=truncs,
                    drop_pcts=drops,
                    seed=seed,
                )
                rows.extend(asdict(r) for r in c_list)
            except Exception:
                pass
            finally:
                _remove_artifact(dst)

    return rows


def _compute_hvs_science_correlations(
    dist_rows: list[dict[str, Any]],
    entries: list[dict[str, Any]],
) -> pd.DataFrame:
    """Compute Spearman rho and Kendall tau between HVS and scientific error metrics."""
    cols = ["domain", "hvs_metric", "science_metric", "n_pairs", "spearman_rho", "kendall_tau"]
    if not dist_rows:
        return pd.DataFrame(columns=cols)
    ds_to_domain = {str(e["dataset_id"]): str(e.get("domain", "unknown")) for e in entries}
    df = pd.DataFrame(dist_rows)
    df = df[pd.to_numeric(df["rmse"], errors="coerce") > 0.0]
    if df.empty:
        return pd.DataFrame(columns=cols)
    df["domain"] = df["dataset_id"].map(lambda d: ds_to_domain.get(str(d), "unknown"))

    hvs_metrics = ("ssim", "ms_ssim", "vif", "delta_e2000", "flip")
    sci_metrics = ("rmse", "nrmse", "linf", "domain_metric_val")
    out_rows: list[dict[str, Any]] = []

    scopes: list[tuple[str, pd.DataFrame]] = [("overall", df)]
    for dom, grp in sorted(df.groupby("domain"), key=lambda x: str(x[0])):
        scopes.append((str(dom), grp))

    for scope_name, sub in scopes:
        for h_col in hvs_metrics:
            if h_col not in sub.columns:
                continue
            for s_col in sci_metrics:
                if s_col not in sub.columns:
                    continue
                h_vals = pd.to_numeric(sub[h_col], errors="coerce").to_numpy(dtype=np.float64)
                s_vals = pd.to_numeric(sub[s_col], errors="coerce").to_numpy(dtype=np.float64)
                mask = np.isfinite(h_vals) & np.isfinite(s_vals)
                n_pairs = int(np.sum(mask))
                if n_pairs < 3:
                    continue
                if np.ptp(h_vals[mask]) == 0.0 or np.ptp(s_vals[mask]) == 0.0:
                    continue
                corr = hvs_vs_science_rank_correlation(h_vals[mask], s_vals[mask])
                if not (np.isfinite(corr["spearman_rho"]) and np.isfinite(corr["kendall_tau"])):
                    continue
                out_rows.append(
                    {
                        "domain": scope_name,
                        "hvs_metric": h_col,
                        "science_metric": s_col,
                        "n_pairs": n_pairs,
                        "spearman_rho": round(float(corr["spearman_rho"]), 6),
                        "kendall_tau": round(float(corr["kendall_tau"]), 6),
                    }
                )
    return pd.DataFrame(out_rows, columns=cols)


def _run_dataset_in_subprocess(
    task: dict[str, Any],
    work_dir: Path,
    shard_path: Path | None,
    use_cache: bool,
) -> tuple[str, dict[str, Any] | None, str | None]:
    """Execute one dataset inside a fresh `exec` Python subprocess with optional shard caching."""
    ds_id = str(task["entry"]["dataset_id"])
    if use_cache and shard_path is not None and shard_path.exists():
        try:
            with shard_path.open("rb") as fh:
                return ds_id, pickle.load(fh), None
        except Exception:
            shard_path.unlink(missing_ok=True)

    task_json = work_dir / f"task_{ds_id}.json"
    out_pkl = work_dir / f"out_{ds_id}.pkl"
    task_serializable = dict(task)
    if task_serializable.get("codecs_filter") is not None:
        task_serializable["codecs_filter"] = sorted(task_serializable["codecs_filter"])
    task_json.write_text(json.dumps(task_serializable), encoding="utf-8")

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "bench.harness.runner",
            "--worker-task-json",
            str(task_json),
            "--worker-out-pkl",
            str(out_pkl),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not out_pkl.exists():
        tail = "\n".join((proc.stderr or proc.stdout).splitlines()[-15:])
        return ds_id, None, f"returncode={proc.returncode}: {tail}"

    with out_pkl.open("rb") as fh:
        res = pickle.load(fh)

    if shard_path is not None:
        shard_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_shard = shard_path.with_suffix(".tmp")
        with tmp_shard.open("wb") as fh:
            pickle.dump(res, fh)
        tmp_shard.replace(shard_path)

    return ds_id, res, None


def run_benchmark(
    profile: str = "small",
    output_dir: Path = Path("bench/results"),
    suites: set[str] | None = None,
    codecs_filter: set[str] | None = None,
    datasets_filter: set[str] | None = None,
    dtypes_filter: set[str] | None = None,
    threads_list: list[int] | None = None,
    seed: int = 559677208,
    keep_artifacts: bool = False,
    force: bool = False,
    cache_dir: Path | None = None,
    workers: int | None = None,
) -> dict[str, Path]:
    """Execute selected benchmark suites and write all 6 schema output tables."""
    output_dir = output_dir.resolve()
    check_disk_preflight(output_dir, profile=profile, force=force)
    active_suites = set(suites or {"all"})
    if "all" in active_suites:
        active_suites = set(VALID_SUITES) - {"all"}

    threads_list = threads_list or [1]
    run_id = f"{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"
    n_workers = workers if workers is not None else (1 if profile == "small" else min(6, os.cpu_count() or 4))

    shard_dir: Path | None = None
    use_shard_cache = False
    if profile == "full" and not datasets_filter and not codecs_filter and not dtypes_filter:
        shard_dir = Path("bench/cache/full_shards").resolve()
        use_shard_cache = not force

    with tempfile.TemporaryDirectory(prefix="bench_work_") as tmp:
        work_dir = Path(tmp)
        if cache_dir is not None:
            corpus_dir = cache_dir.resolve()
        elif profile == "full":
            corpus_dir = Path("bench/cache/full_corpus").resolve()
        else:
            corpus_dir = work_dir / "corpus"

        manifest_path = corpus_dir / "corpus_manifest.json"
        if manifest_path.exists() and not verify_corpus_manifest(manifest_path):
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("profile") != profile or manifest.get("seed") != seed:
                manifest = ensure_corpus(corpus_dir, profile=profile, seed=seed, force=True)
        else:
            manifest = ensure_corpus(corpus_dir, profile=profile, seed=seed, force=True)

        entries = _select_corpus_entries(manifest, profile, datasets_filter, dtypes_filter)
        artifact_dir = output_dir / "artifacts" if keep_artifacts else work_dir / "artifacts"
        artifact_dir.mkdir(parents=True, exist_ok=True)

        need_encode = bool(active_suites & {"lossless", "lossy", "random_access", "corruption", "forensics"})
        bench_rows: list[dict[str, Any]] = []
        dist_rows: list[dict[str, Any]] = []
        ra_rows: list[dict[str, Any]] = []
        corr_rows: list[dict[str, Any]] = []
        forensics_summary: list[dict[str, Any]] = []
        failed_datasets: list[tuple[str, str]] = []

        if need_encode and entries:
            tasks = [
                {
                    "entry": e,
                    "run_id": run_id,
                    "profile": profile,
                    "threads_list": threads_list,
                    "run_lossless": bool(active_suites & {"lossless", "random_access", "corruption"}),
                    "run_lossy": ("lossy" in active_suites),
                    "need_ra": ("random_access" in active_suites),
                    "need_corr": ("corruption" in active_suites),
                    "need_forensics": ("forensics" in active_suites),
                    "seed": seed,
                    "artifact_dir": str(artifact_dir),
                    "keep_artifacts": keep_artifacts,
                    "codecs_filter": sorted(codecs_filter) if codecs_filter else None,
                }
                for e in entries
            ]

            normal_tasks = [t for t in tasks if int(t["entry"].get("raw_bytes", 0)) <= 80_000_000]
            huge_tasks = [t for t in tasks if int(t["entry"].get("raw_bytes", 0)) > 80_000_000]

            if profile == "small" and n_workers == 1:
                for t in normal_tasks + huge_tasks:
                    res = _process_single_dataset(t)
                    bench_rows.extend(res["bench_rows"])
                    dist_rows.extend(res["dist_rows"])
                    ra_rows.extend(res["ra_rows"])
                    corr_rows.extend(res["corr_rows"])
                    forensics_summary.extend(res["forensics_records"])
            else:
                with ThreadPoolExecutor(max_workers=max(1, n_workers)) as pool:
                    futures = [
                        pool.submit(
                            _run_dataset_in_subprocess,
                            t,
                            work_dir,
                            (shard_dir / f"{t['entry']['dataset_id']}.pkl") if shard_dir else None,
                            use_shard_cache,
                        )
                        for t in normal_tasks
                    ]
                    for fut in as_completed(futures):
                        ds_id, res, err = fut.result()
                        if err is not None or res is None:
                            failed_datasets.append((ds_id, err or "unknown error"))
                        else:
                            bench_rows.extend(res["bench_rows"])
                            dist_rows.extend(res["dist_rows"])
                            ra_rows.extend(res["ra_rows"])
                            corr_rows.extend(res["corr_rows"])
                            forensics_summary.extend(res["forensics_records"])

                for t in huge_tasks:
                    ds_id, res, err = _run_dataset_in_subprocess(
                        t,
                        work_dir,
                        (shard_dir / f"{t['entry']['dataset_id']}.pkl") if shard_dir else None,
                        use_shard_cache,
                    )
                    if err is not None or res is None:
                        failed_datasets.append((ds_id, err or "unknown error"))
                    else:
                        bench_rows.extend(res["bench_rows"])
                        dist_rows.extend(res["dist_rows"])
                        ra_rows.extend(res["ra_rows"])
                        corr_rows.extend(res["corr_rows"])
                        forensics_summary.extend(res["forensics_records"])

        if failed_datasets:
            msg = "; ".join(f"{ds}: {err}" for ds, err in failed_datasets)
            raise RuntimeError(f"{len(failed_datasets)} dataset worker(s) failed: {msg}")

        if profile == "full" and not datasets_filter and not codecs_filter and not dtypes_filter:
            if "random_access" in active_suites:
                ra_rows.extend(_run_full_supplemental_random_access(entries, work_dir))
            if "corruption" in active_suites:
                corr_rows.extend(_run_full_supplemental_corruption(entries, work_dir, seed))

        if "complexity" in active_suites:
            comp_recs = (
                collect_full_complexity_census()
                if profile == "full"
                else collect_installed_codec_census()
            )
            comp_rows = [asdict(r) for r in comp_recs]
        else:
            comp_rows = []
        lang_rows = (
            [
                asdict(r)
                for r in run_lang_compare(
                    size_bytes=65536 if profile == "small" else 524288,
                    repeats=2 if profile == "small" else 5,
                    seed=seed,
                )
            ]
            if "lang_compare" in active_suites
            else []
        )

    shard_run_ids = sorted({str(r.get("run_id")) for r in bench_rows if r.get("run_id")})
    for r in bench_rows:
        r["run_id"] = run_id
    for r in dist_rows:
        r["run_id"] = run_id

    outputs = {
        "bench_results": output_dir / "bench_results.parquet",
        "distortion_results": output_dir / "distortion_results.parquet",
        "random_access": output_dir / "random_access.parquet",
        "corruption_matrix": output_dir / "corruption_matrix.parquet",
        "complexity_census": output_dir / "complexity_census.csv",
        "lang_comparison": output_dir / "lang_comparison.parquet",
    }
    _write_table(bench_rows, BENCH_RESULTS_COLS, outputs["bench_results"])
    _write_table(dist_rows, DISTORTION_RESULTS_COLS, outputs["distortion_results"])
    _write_table(ra_rows, RANDOM_ACCESS_COLS, outputs["random_access"])
    _write_table(corr_rows, CORRUPTION_MATRIX_COLS, outputs["corruption_matrix"])
    _write_table(comp_rows, COMPLEXITY_CENSUS_COLS, outputs["complexity_census"])
    _write_table(lang_rows, LANG_COMPARISON_COLS, outputs["lang_comparison"])

    if dist_rows:
        corr_df = _compute_hvs_science_correlations(dist_rows, entries)
        corr_csv = output_dir / "hvs_science_correlations.csv"
        corr_df.to_csv(corr_csv, index=False)
        outputs["hvs_science_correlations"] = corr_csv

    if "forensics" in active_suites:
        (output_dir / "forensics_summary.json").write_text(
            json.dumps(forensics_summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    manifest_out = {
        "run_id": run_id,
        "shard_run_ids": shard_run_ids,
        "profile": profile,
        "seed": seed,
        "threads": threads_list,
        "datasets_run": len(entries),
        "suites": sorted(active_suites),
        "forensics_checked": len(forensics_summary),
        "outputs": {
            k: hashlib.sha256(p.read_bytes()).hexdigest()
            for k, p in outputs.items()
            if p.exists()
        },
    }
    (output_dir / "run_manifest.json").write_text(
        json.dumps(manifest_out, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return outputs


def _parse_csv_set(raw: str | None) -> set[str] | None:
    if not raw:
        return None
    parts = {p.strip() for p in raw.split(",") if p.strip()}
    return parts or None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run deterministic compression benchmarks.")
    parser.add_argument("--worker-task-json", type=Path, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--worker-out-pkl", type=Path, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--profile", choices=("small", "full"), default="small")
    parser.add_argument("--output_dir", type=Path, default=None)
    parser.add_argument("--suites", default="all", help="Comma-separated suite list.")
    parser.add_argument("--codecs", default=None, help="Comma-separated codec names.")
    parser.add_argument("--datasets", default=None, help="Comma-separated dataset IDs.")
    parser.add_argument("--dtypes", default=None, help="Comma-separated dtypes.")
    parser.add_argument("--threads", default="1", help="Comma-separated thread counts.")
    parser.add_argument("--seed", type=int, default=559677208)
    parser.add_argument("--cache_dir", type=Path, default=None)
    parser.add_argument("--workers", type=int, default=None)
    parser.add_argument("--keep_artifacts", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    if args.worker_task_json is not None and args.worker_out_pkl is not None:
        task = json.loads(args.worker_task_json.read_text(encoding="utf-8"))
        res = _process_single_dataset(task)
        args.worker_out_pkl.parent.mkdir(parents=True, exist_ok=True)
        with args.worker_out_pkl.open("wb") as fh:
            pickle.dump(res, fh)
        return 0

    if args.output_dir is None:
        parser.error("--output_dir is required unless --worker-task-json is used")

    suites = _parse_csv_set(args.suites) or {"all"}
    invalid = suites - set(VALID_SUITES)
    if invalid:
        print(f"ERROR: invalid suite(s): {sorted(invalid)}", file=sys.stderr)
        return 2

    threads_list = [int(x.strip()) for x in args.threads.split(",") if x.strip()]
    run_benchmark(
        profile=args.profile,
        output_dir=args.output_dir,
        suites=suites,
        codecs_filter=_parse_csv_set(args.codecs),
        datasets_filter=_parse_csv_set(args.datasets),
        dtypes_filter=_parse_csv_set(args.dtypes),
        threads_list=threads_list,
        seed=args.seed,
        keep_artifacts=args.keep_artifacts,
        force=args.force,
        cache_dir=args.cache_dir,
        workers=args.workers,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
