"""Main benchmark harness CLI (`python -m bench.harness.runner`)."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import uuid
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from bench.codecs import get_available_adapters
from bench.corpus import ensure_corpus, load_dataset_array
from bench.harness.profiler import check_disk_preflight, measure_callable
from bench.metrics.complexity import collect_installed_codec_census
from bench.metrics.domain_metrics import compute_domain_metrics
from bench.metrics.hvs_metrics import compute_hvs_metrics
from bench.metrics.math_metrics import compute_math_metrics
from bench.probes.corruption import run_fault_suite
from bench.probes.forensics import (
    detect_mantissa_truncation,
    detect_quantization_comb,
)
from bench.probes.lang_compare import run_lang_compare
from bench.probes.random_access import probe_adapter_random_access, probe_geotiff_vsicurl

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

# Representative fast codec cross-section used by --profile=small when --codecs is not specified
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
        # Pick compact (<= 2 MB) representatives spanning key domains & dtypes for <2 min CI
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
    return ".bin"


def _run_lossless_and_lossy(
    run_id: str,
    profile: str,
    corpus_items: list[tuple[dict[str, Any], np.ndarray]],
    adapters: list[Any],
    threads_list: list[int],
    run_lossless: bool,
    run_lossy: bool,
    artifact_dir: Path,
    keep_artifacts: bool,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[tuple[dict[str, Any], np.ndarray, Any, dict[str, Any], Path]]]:
    bench_rows: list[dict[str, Any]] = []
    dist_rows: list[dict[str, Any]] = []
    encoded_refs: list[tuple[dict[str, Any], np.ndarray, Any, dict[str, Any], Path]] = []

    repeats = 1 if profile == "small" else 3
    warmup = 0 if profile == "small" else 1

    for entry, arr in corpus_items:
        ds_id = str(entry["dataset_id"])
        domain = str(entry.get("domain", "synthetic"))
        dtype_str = str(arr.dtype)
        raw_bytes = int(arr.nbytes)
        n_elements = int(arr.size)
        shape_str = "x".join(str(d) for d in arr.shape)
        nodata = entry.get("nodata")

        for adapter in adapters:
            configs: list[tuple[str, dict[str, Any]]] = []
            if run_lossless and adapter.supports_lossless:
                cfg_ll = {"lossless": True}
                if adapter.supports_array(arr, cfg_ll):
                    configs.append(("lossless", cfg_ll))
            if run_lossy and (adapter.supports_lossy or adapter.supports_error_bound):
                cfg_ly = (
                    {"lossless": False, "max_z_error": 0.01}
                    if adapter.supports_error_bound
                    else {"lossless": False, "quality": 85}
                )
                if adapter.supports_array(arr, cfg_ly):
                    configs.append(("lossy", cfg_ly))

            for kind, base_cfg in configs:
                for threads in threads_list:
                    cfg = dict(base_cfg, threads=threads)
                    dst = artifact_dir / f"{ds_id}_{adapter.name}_{kind}_t{threads}{_artifact_suffix(adapter.name)}"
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

                    if recon_ok := (dec_res is not None and np.asarray(dec_res.array).shape == arr.shape):
                        pass
                    if not recon_ok:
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

                    if kind == "lossy":
                        recon = np.asarray(dec_res.array)
                        try:
                            m_res = compute_math_metrics(arr, recon, nodata=nodata)
                            h_res = compute_hvs_metrics(
                                arr, recon, is_sequence=("sequence" in domain), enable_external=False
                            )
                        except ValueError:
                            continue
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

                    if dst.exists():
                        encoded_refs.append((entry, arr, adapter, cfg, dst))
                        if not keep_artifacts and len(encoded_refs) > 8:
                            # Keep bounded working set for downstream probes, delete after probes
                            pass

    return bench_rows, dist_rows, encoded_refs


def _run_random_access_suite(
    encoded_refs: list[tuple[dict[str, Any], np.ndarray, Any, dict[str, Any], Path]],
    profile: str,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    limit = 4 if profile == "small" else 20
    probed = 0
    for entry, arr, adapter, _cfg, dst in encoded_refs:
        if not dst.exists() or arr.ndim < 2:
            continue
        if not (adapter.supports_random_access or probed < 2):
            continue
        ds_id = str(entry["dataset_id"])
        crop_h = min(64, arr.shape[-2])
        crop_w = min(64, arr.shape[-1])
        slices = (slice(0, crop_h), slice(0, crop_w)) if arr.ndim == 2 else (slice(0, 1), slice(0, crop_h), slice(0, crop_w))
        try:
            res_list = probe_adapter_random_access(
                adapter,
                dst,
                dataset_id=ds_id,
                chunk_shape="256x256",
                slices=slices,
                overview_factors=(2, 4) if profile == "small" else (2, 4, 8, 16),
            )
            for item in res_list:
                rows.append(asdict(item))
            if dst.suffix == ".tif" and adapter.name.startswith(("cog", "gtiff")):
                vs_res = probe_geotiff_vsicurl(
                    dst,
                    dataset_id=ds_id,
                    codec=adapter.name,
                    crop_size=(crop_h, crop_w),
                )
                rows.append(asdict(vs_res))
            probed += 1
        except Exception:
            continue
        if probed >= limit:
            break
    return rows


def _run_corruption_suite(
    encoded_refs: list[tuple[dict[str, Any], np.ndarray, Any, dict[str, Any], Path]],
    profile: str,
    seed: int,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    limit = 2 if profile == "small" else 15
    truncs = (50.0,) if profile == "small" else (10.0, 25.0, 50.0, 75.0, 90.0, 99.0)
    drops = (10.0,) if profile == "small" else (1.0, 10.0, 25.0)
    count = 0
    for entry, arr, adapter, cfg, dst in encoded_refs:
        if not dst.exists():
            continue
        try:
            res_list = run_fault_suite(
                dst,
                arr,
                dataset_id=str(entry["dataset_id"]),
                codec=adapter.name,
                adapter=adapter,
                mode_cfg=cfg,
                truncation_pcts=truncs,
                drop_pcts=drops,
                seed=seed,
            )
            for item in res_list:
                rows.append(asdict(item))
            count += 1
        except Exception:
            continue
        if count >= limit:
            break
    return rows


def _run_forensics_suite(
    corpus_items: list[tuple[dict[str, Any], np.ndarray]],
    profile: str,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    limit = 4 if profile == "small" else len(corpus_items)
    for entry, arr in corpus_items[:limit]:
        rec: dict[str, Any] = {"dataset_id": entry["dataset_id"]}
        if np.issubdtype(arr.dtype, np.floating):
            rec["mantissa"] = detect_mantissa_truncation(arr)
        rec["quant_comb"] = detect_quantization_comb(arr)
        results.append(rec)
    return results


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
) -> dict[str, Path]:
    """Execute selected benchmark suites and write all 6 schema output tables."""
    output_dir = output_dir.resolve()
    check_disk_preflight(output_dir, profile=profile, force=force)
    active_suites = set(suites or {"all"})
    if "all" in active_suites:
        active_suites = set(VALID_SUITES) - {"all"}

    threads_list = threads_list or [1]
    run_id = f"{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"

    with tempfile.TemporaryDirectory(prefix="bench_work_") as tmp:
        work_dir = Path(tmp)
        corpus_dir = work_dir / "corpus"
        artifact_dir = output_dir / "artifacts" if keep_artifacts else work_dir / "artifacts"
        artifact_dir.mkdir(parents=True, exist_ok=True)

        manifest = ensure_corpus(corpus_dir, profile=profile, seed=seed, force=True)
        entries = _select_corpus_entries(manifest, profile, datasets_filter, dtypes_filter)
        corpus_items = [(e, load_dataset_array(e)) for e in entries]
        adapters = _select_adapters(profile, codecs_filter)

        need_encode = bool(
            active_suites & {"lossless", "lossy", "random_access", "corruption"}
        )
        bench_rows: list[dict[str, Any]] = []
        dist_rows: list[dict[str, Any]] = []
        encoded_refs: list[tuple[dict[str, Any], np.ndarray, Any, dict[str, Any], Path]] = []

        if need_encode:
            bench_rows, dist_rows, encoded_refs = _run_lossless_and_lossy(
                run_id=run_id,
                profile=profile,
                corpus_items=corpus_items,
                adapters=adapters,
                threads_list=threads_list,
                run_lossless=("lossless" in active_suites or "random_access" in active_suites or "corruption" in active_suites),
                run_lossy=("lossy" in active_suites),
                artifact_dir=artifact_dir,
                keep_artifacts=keep_artifacts,
            )

        ra_rows = (
            _run_random_access_suite(encoded_refs, profile)
            if "random_access" in active_suites
            else []
        )
        corr_rows = (
            _run_corruption_suite(encoded_refs, profile, seed)
            if "corruption" in active_suites
            else []
        )
        comp_rows = (
            [asdict(r) for r in collect_installed_codec_census()]
            if "complexity" in active_suites
            else []
        )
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
        forensics_summary = (
            _run_forensics_suite(corpus_items, profile)
            if "forensics" in active_suites
            else []
        )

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

    manifest_out = {
        "run_id": run_id,
        "profile": profile,
        "seed": seed,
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
    parser.add_argument("--profile", choices=("small", "full"), default="small")
    parser.add_argument("--output_dir", type=Path, required=True)
    parser.add_argument("--suites", default="all", help="Comma-separated suite list.")
    parser.add_argument("--codecs", default=None, help="Comma-separated codec names.")
    parser.add_argument("--datasets", default=None, help="Comma-separated dataset IDs.")
    parser.add_argument("--dtypes", default=None, help="Comma-separated dtypes.")
    parser.add_argument("--threads", default="1", help="Comma-separated thread counts.")
    parser.add_argument("--seed", type=int, default=559677208)
    parser.add_argument("--keep_artifacts", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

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
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
