"""Run deterministic empirical benchmarks for the LERC academic paper.

Generates five result tables under `papers/lerc/results/`:
  1. benchmark_results.csv        - Full 8-dataset x codec x MAX_Z_ERROR matrix
  2. level_sweep.csv              - ZSTD (1..22) and DEFLATE (1..9/12) level sweeps
  3. lerc_versions_comparison.csv - Lerc2 v2.4 vs v2.5 vs v2.6 (libLerc 4.3.0)
  4. predictor_interaction.csv    - GDAL/libtiff PREDICTOR=1/2/3 interaction test
  5. thread_scaling.csv           - Multi-tile GDAL_NUM_THREADS=1,2,4,8 vs single-tile
  6. summary_tables.json          - Precomputed aggregates & environment provenance
"""

from __future__ import annotations

import functools
import io
import json
import os
import platform
import statistics
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

# Enforce single-threaded defaults unless overridden inside thread_scaling
os.environ["GDAL_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["ZSTD_NBTHREADS"] = "1"

import blosc2
import h5py
import imagecodecs
import numpy as np
import pandas as pd
import scipy
from osgeo import gdal
from scipy.ndimage import distance_transform_edt

gdal.UseExceptions()
blosc2.set_nthreads(1)

ROOT = Path(__file__).resolve().parents[3]
MANIFEST_PATH = ROOT / "papers" / "lerc" / "results" / "dataset_manifest.json"
RESULTS_DIR = ROOT / "papers" / "lerc" / "results"

WARMUP_TRIALS = 1
TIMED_TRIALS = 5
TILE_BLOCK = 512

# Representative 4-dataset subset (one per modality) for deep sweeps
REP_DATASETS = [
    "gem15_sonora_dtm",
    "lidar_topo_rockies",
    "lidar_bathy_coral_reef",
    "sonar_deep_monterey_gmrt",
]

MAX_Z_ERRORS = [0.0, 1e-4, 1e-3, 1e-2, 0.05, 0.1, 0.5, 1.0]
SCI_TOLERANCES = [1e-3, 1e-2, 0.1, 1.0]


def _cpu_model() -> str:
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or platform.machine()


def _load_dataset(
    rec: dict[str, Any],
) -> tuple[np.ndarray, np.ndarray, np.ndarray | None, gdal.Dataset]:
    path = ROOT / rec["local_path"]
    ds = gdal.Open(str(path))
    arr = ds.GetRasterBand(1).ReadAsArray().astype(np.float32)
    valid = np.isfinite(arr)
    unc = None
    if ds.RasterCount >= 2:
        u = ds.GetRasterBand(2).ReadAsArray().astype(np.float32)
        unc = np.where(np.isfinite(u) & (u >= 0.0), u, np.nan)
    return arr, valid, unc, ds


def _nearest_inpaint(arr: np.ndarray, valid: np.ndarray) -> np.ndarray:
    if np.all(valid):
        return arr.copy()
    _, idx = distance_transform_edt(~valid, return_indices=True)
    return arr[tuple(idx)].astype(np.float32, copy=False)


def _slope_grid(arr: np.ndarray, dx_m: float, dy_m: float) -> np.ndarray:
    gx = (arr[:-1, 1:] - arr[:-1, :-1]) / dx_m
    gy = (arr[1:, :-1] - arr[:-1, :-1]) / dy_m
    return np.rad2deg(np.arctan(np.hypot(gx, gy)))


def _compute_metrics(
    orig: np.ndarray,
    orig_valid: np.ndarray,
    dec: np.ndarray,
    dx_m: float,
    dy_m: float,
    environment: str,
    unc: np.ndarray | None = None,
) -> dict[str, Any]:
    dec_valid = np.isfinite(dec) & (dec > -12000.0) & (dec < 10000.0)
    mask_match = bool(np.array_equal(orig_valid, dec_valid))
    leaked = int(np.sum((~orig_valid) & dec_valid))
    dropped = int(np.sum(orig_valid & (~dec_valid)))

    both_valid = orig_valid & dec_valid
    ov = orig[both_valid].astype(np.float64)
    dv = dec[both_valid].astype(np.float64)

    if ov.size == 0 or dropped > 0:
        max_abs = float("nan")
        rmse = float("nan")
        mae = float("nan")
        bit_exact = False
        slope_rmse = float("nan")
    else:
        diff = dv - ov
        abs_diff = np.abs(diff)
        max_abs = float(np.max(abs_diff))
        rmse = float(np.sqrt(np.mean(diff * diff)))
        mae = float(np.mean(abs_diff))
        orig_bits = orig[orig_valid].view(np.uint32)
        dec_bits = dec[orig_valid].view(np.uint32)
        bit_exact = bool(mask_match and np.array_equal(orig_bits, dec_bits))

        # Interior valid slope comparison guarded against NoData in either array
        v_slope = (
            both_valid[:-1, :-1] & both_valid[:-1, 1:] & both_valid[1:, :-1]
        )
        if np.any(v_slope):
            s_orig = _slope_grid(orig, dx_m, dy_m)[v_slope]
            s_dec = _slope_grid(dec, dx_m, dy_m)[v_slope]
            slope_rmse = float(np.sqrt(np.mean((s_dec - s_orig) ** 2)))
        else:
            slope_rmse = 0.0

    pct_unc = float("nan")
    pct_s44 = float("nan")
    if ov.size > 0 and dropped == 0:
        if unc is not None:
            ub = both_valid & np.isfinite(unc)
            if np.any(ub):
                err_u = np.abs(
                    dec[ub].astype(np.float64) - orig[ub].astype(np.float64)
                )
                pct_unc = round(float(np.mean(err_u <= unc[ub]) * 100.0), 4)
        if environment == "underwater":
            # IHO S-44 Ed. 6.1.0 Order 1a TVU on submerged bathymetry (ov <= 0 m)
            sub_mask = ov <= 0.0
            if np.any(sub_mask):
                ov_sub = ov[sub_mask]
                dv_sub = dv[sub_mask]
                tvu_1a = np.hypot(0.5, 0.013 * np.abs(ov_sub))
                pct_s44 = round(
                    float(np.mean(np.abs(dv_sub - ov_sub) <= tvu_1a) * 100.0), 4
                )

    return {
        "bit_exact": bit_exact,
        "mask_exact": mask_match,
        "nodata_leaked_pixels": leaked,
        "valid_dropped_pixels": dropped,
        "max_abs_err": max_abs,
        "rmse": rmse,
        "mae": mae,
        "slope_rmse_deg": slope_rmse,
        "pct_within_survey_unc": pct_unc,
        "pct_within_s44_order1a": pct_s44,
    }


def _time_encode_decode(
    encode_fn: Callable[[], tuple[Any, int]],
    decode_fn: Callable[[Any], np.ndarray],
    cleanup_fn: Callable[[Any], None] | None = None,
) -> tuple[int, np.ndarray, float, float]:
    enc_times: list[float] = []
    dec_times: list[float] = []
    payload_bytes = 0
    dec_out: np.ndarray | None = None

    for trial in range(WARMUP_TRIALS + TIMED_TRIALS):
        t0 = time.perf_counter()
        handle, nbytes = encode_fn()
        t1 = time.perf_counter()

        t2 = time.perf_counter()
        arr_out = decode_fn(handle)
        t3 = time.perf_counter()

        if cleanup_fn is not None:
            cleanup_fn(handle)

        payload_bytes = nbytes
        dec_out = arr_out
        if trial >= WARMUP_TRIALS:
            enc_times.append(t1 - t0)
            dec_times.append(t3 - t2)

    assert dec_out is not None
    return (
        payload_bytes,
        dec_out,
        statistics.median(enc_times),
        statistics.median(dec_times),
    )


def _gtiff_enc(mem_ds: gdal.Dataset, vsi_path: str, options: list[str]) -> tuple[str, int]:
    drv = gdal.GetDriverByName("GTiff")
    out_ds = drv.CreateCopy(vsi_path, mem_ds, options=options)
    out_ds.FlushCache()
    out_ds = None
    st = gdal.VSIStatL(vsi_path)
    return vsi_path, int(st.size)


def _gtiff_dec(path: str, meta_out: dict[str, str]) -> np.ndarray:
    rds = gdal.Open(path)
    meta_out.clear()
    meta_out.update(rds.GetMetadata("IMAGE_STRUCTURE") or {})
    arr = rds.GetRasterBand(1).ReadAsArray().astype(np.float32)
    rds = None
    return arr


def _gtiff_clean(path: str) -> None:
    gdal.Unlink(path)


def _gdal_gtiff_bench(
    mem_ds: gdal.Dataset,
    options: list[str],
) -> tuple[int, np.ndarray, float, float, dict[str, str]]:
    vsi_path = "/vsimem/lerc_paper_bench.tif"
    meta_out: dict[str, str] = {}
    cbytes, dec, t_enc, t_dec = _time_encode_decode(
        functools.partial(_gtiff_enc, mem_ds, vsi_path, options),
        functools.partial(_gtiff_dec, vsi_path, meta_out),
        _gtiff_clean,
    )
    return cbytes, dec, t_enc, t_dec, meta_out


def _lerc_enc(
    arr: np.ndarray,
    valid: np.ndarray,
    has_nodata: bool,
    version: int,
    tol: float,
    use_zstd: bool,
) -> tuple[bytes, int]:
    if has_nodata:
        blob = imagecodecs.lerc_encode(arr, level=tol, masks=valid, version=version)
    else:
        blob = imagecodecs.lerc_encode(arr, level=tol, version=version)
    if use_zstd:
        blob = imagecodecs.zstd_encode(blob, level=9)
    return blob, len(blob)


def _lerc_dec(
    blob: bytes,
    out: np.ndarray,
    out_mask: np.ndarray,
    has_nodata: bool,
    use_zstd: bool,
) -> np.ndarray:
    raw_blob = imagecodecs.zstd_decode(blob) if use_zstd else blob
    if has_nodata:
        dec_a, dec_m = imagecodecs.lerc_decode(raw_blob, out=out, masks=out_mask)
        return np.where(dec_m, dec_a, np.float32(np.nan))
    return np.asarray(imagecodecs.lerc_decode(raw_blob, out=out), dtype=np.float32)


def _aec_f32_enc(arr_u32: np.ndarray, flags: int) -> tuple[bytes, int]:
    b = imagecodecs.aec_encode(
        arr_u32, bitspersample=32, flags=flags, blocksize=16, rsi=128
    )
    return b, len(b)


def _aec_f32_dec(b: bytes, flags: int, shape: tuple[int, ...]) -> np.ndarray:
    raw = imagecodecs.aec_decode(
        b, bitspersample=32, flags=flags, blocksize=16, rsi=128
    )
    return np.frombuffer(raw, dtype=np.uint32).reshape(shape).view(np.float32)


def _aec_cm_enc(cm_i32: np.ndarray, flags: int) -> tuple[bytes, int]:
    b = imagecodecs.aec_encode(
        cm_i32, bitspersample=32, flags=flags, blocksize=16, rsi=128
    )
    return b, len(b)


def _aec_cm_dec(
    b: bytes,
    flags: int,
    shape: tuple[int, ...],
    has_nodata: bool,
    sentinel: int,
    z_mid: float,
) -> np.ndarray:
    raw = imagecodecs.aec_decode(
        b, bitspersample=32, flags=flags, blocksize=16, rsi=128
    )
    i32 = np.frombuffer(raw, dtype=np.int32).reshape(shape)
    out = (i32.astype(np.float64) / 100.0 + z_mid).astype(np.float32)
    if has_nodata:
        return np.where(i32 == sentinel, np.float32(np.nan), out)
    return out


def _h5_szip_enc(arr: np.ndarray) -> tuple[bytes, int]:
    with h5py.File("szip_mem.h5", "w", driver="core", backing_store=False) as f:
        f.create_dataset(
            "data",
            data=arr,
            chunks=(TILE_BLOCK, TILE_BLOCK),
            compression="szip",
            compression_opts=("nn", 16),
        )
        f.flush()
        img = f.id.get_file_image()
    return img, len(img)


def _h5_szip_dec(img: bytes) -> np.ndarray:
    with h5py.File(io.BytesIO(img), "r") as f:
        return f["data"][...].astype(np.float32)


def _pcodec_enc(arr: np.ndarray) -> tuple[bytes, int]:
    b = imagecodecs.pcodec_encode(arr)
    return b, len(b)


def _pcodec_dec(b: bytes, shape: tuple[int, ...], dtype: np.dtype[Any]) -> np.ndarray:
    return imagecodecs.pcodec_decode(b, shape=shape, dtype=dtype)


def _blosc2_enc(arr: np.ndarray, flt: Any, cdc: Any, lvl: int) -> tuple[bytes, int]:
    b = blosc2.compress(memoryview(arr), typesize=4, clevel=lvl, filter=flt, codec=cdc)
    return b, len(b)


def _blosc2_dec(b: bytes, shape: tuple[int, ...]) -> np.ndarray:
    return np.frombuffer(blosc2.decompress(b), dtype=np.float32).reshape(shape)


def _masked_enc(
    data: np.ndarray,
    enc_fn: Callable[[np.ndarray], bytes],
    packed_mask: np.ndarray,
    has_nodata: bool,
) -> tuple[tuple[bytes, bytes], int]:
    payload = enc_fn(data)
    mb = imagecodecs.zstd_encode(packed_mask, level=9) if has_nodata else b""
    return (payload, mb), len(payload) + len(mb)


def _masked_dec(
    tup: tuple[bytes, bytes],
    dec_fn: Callable[[bytes], np.ndarray],
    shape: tuple[int, ...],
    size: int,
    has_nodata: bool,
) -> np.ndarray:
    payload, mb = tup
    out = dec_fn(payload)
    if has_nodata:
        m_bits = (
            np.unpackbits(np.frombuffer(imagecodecs.zstd_decode(mb), dtype=np.uint8))[
                :size
            ]
            .reshape(shape)
            .astype(bool)
        )
        return np.where(m_bits, out, np.float32(np.nan))
    return out


def _zfp_rev_enc(x: np.ndarray) -> bytes:
    return imagecodecs.zfp_encode(x, mode="reversible")


def _zfp_dec(b: bytes) -> np.ndarray:
    return imagecodecs.zfp_decode(b).astype(np.float32)


def _zfp_acc_enc(x: np.ndarray, tol: float) -> bytes:
    return imagecodecs.zfp_encode(x, mode="accuracy", level=tol)


def _sz3_enc(x: np.ndarray, tol: float) -> bytes:
    return imagecodecs.sz3_encode(x, mode="abs", abs=tol)


def _sz3_dec(b: bytes, shape: tuple[int, ...], dtype: np.dtype[Any]) -> np.ndarray:
    return imagecodecs.sz3_decode(b, shape=shape, dtype=dtype).astype(np.float32)


def _sperr_enc(x: np.ndarray, tol: float) -> bytes:
    return imagecodecs.sperr_encode(x, mode="pwe", level=tol)


def _sperr_dec(b: bytes) -> np.ndarray:
    return imagecodecs.sperr_decode(b).astype(np.float32)


def _htj2k_enc(x_i16: np.ndarray) -> bytes:
    return imagecodecs.htj2k_encode(x_i16)


def _htj2k_dec(b: bytes, z_mid: float) -> np.ndarray:
    d = imagecodecs.htj2k_decode(b).astype(np.int16)
    return (d.astype(np.float64) / 10.0 + z_mid).astype(np.float32)


def _benchmark_dataset(
    rec: dict[str, Any],
    mem_drv: gdal.Driver,
    main_rows: list[dict[str, Any]],
    level_rows: list[dict[str, Any]],
    version_rows: list[dict[str, Any]],
    pred_rows: list[dict[str, Any]],
    thread_rows: list[dict[str, Any]],
) -> None:
    did = rec["dataset_id"]
    modality = rec["modality"]
    env = rec["environment"]
    dx_m, dy_m = rec["approx_pixel_size_m"]
    arr, valid, unc, src_ds = _load_dataset(rec)
    raw_bytes = int(arr.nbytes)  # Single-band 2048x2048 float32 = 16,777,216 B

    # Single-band MEM source dataset for apples-to-apples compression comparison
    mem_ds = mem_drv.Create("", arr.shape[1], arr.shape[0], 1, gdal.GDT_Float32)
    mem_ds.SetGeoTransform(src_ds.GetGeoTransform())
    mem_ds.SetProjection(src_ds.GetProjection())
    mb = mem_ds.GetRasterBand(1)
    mb.SetNoDataValue(float("nan"))
    mb.WriteArray(arr)

    has_nodata = not bool(np.all(valid))
    packed_mask = np.packbits(valid.ravel()) if has_nodata else np.empty(0, dtype=np.uint8)

    # Time nearest-neighbor inpainting once per masked dataset for full timing transparency
    if has_nodata:
        t_inp0 = time.perf_counter()
        inpainted = _nearest_inpaint(arr, valid)
        inpaint_ms = round((time.perf_counter() - t_inp0) * 1000.0, 3)
    else:
        inpainted = arr
        inpaint_ms = 0.0

    # Range-centered integer quantization (zero clipping across all 8 datasets)
    valid_vals = arr[valid].astype(np.float64)
    z_mid = 0.5 * (float(np.min(valid_vals)) + float(np.max(valid_vals)))

    t_qcm0 = time.perf_counter()
    cm_valid = np.rint((valid_vals - z_mid) * 100.0).astype(np.int64)
    s_near_cm = int(np.min(cm_valid)) - 1
    cm_i32 = np.full(arr.shape, s_near_cm, dtype=np.int32)
    cm_i32[valid] = cm_valid.astype(np.int32)
    quant_cm_ms = round((time.perf_counter() - t_qcm0) * 1000.0, 3)

    t_qdm0 = time.perf_counter()
    dm_f = np.rint((inpainted.astype(np.float64) - z_mid) * 10.0)
    assert float(np.max(np.abs(dm_f))) <= 32767.0, f"{did} overflows int16 decimeter range"
    dm_inp_i16 = dm_f.astype(np.int16)
    quant_dm_ms = round((time.perf_counter() - t_qdm0) * 1000.0, 3)

    # Preallocated output buffers for direct liblerc decode
    lerc_out_buf = np.empty_like(arr)
    lerc_mask_buf = np.empty(arr.shape, dtype=bool)

    print(
        f"Benchmarking {did} (valid={rec['valid_fraction']:.1%}, inpaint={inpaint_ms:.1f} ms)..."
    )

    def record_main(
        codec: str,
        family: str,
        params: str,
        max_z_req: float,
        cbytes: int,
        dec: np.ndarray,
        t_enc: float,
        t_dec: float,
        preproc_ms: float = 0.0,
    ) -> None:
        m = _compute_metrics(arr, valid, dec, dx_m, dy_m, env, unc)
        main_rows.append(
            {
                "dataset_id": did,
                "modality": modality,
                "environment": env,
                "valid_fraction": rec["valid_fraction"],
                "codec": codec,
                "family": family,
                "params": params,
                "max_z_error_req": max_z_req,
                "raw_bytes": raw_bytes,
                "compressed_bytes": cbytes,
                "ratio": raw_bytes / cbytes,
                "bpp": (cbytes * 8.0) / arr.size,
                "enc_mb_s": (raw_bytes / 1e6) / max(t_enc, 1e-9),
                "dec_mb_s": (raw_bytes / 1e6) / max(t_dec, 1e-9),
                "preproc_ms": preproc_ms,
                **m,
            }
        )

    # ------------------------------------------------------------------
    # 1. GDAL/libtiff LERC variants across MAX_Z_ERROR sweep (v2.4, 512x512)
    # ------------------------------------------------------------------
    base_tile = ["TILED=YES", f"BLOCKXSIZE={TILE_BLOCK}", f"BLOCKYSIZE={TILE_BLOCK}"]
    for comp in ["LERC", "LERC_DEFLATE", "LERC_ZSTD"]:
        for mze in MAX_Z_ERRORS:
            opts = base_tile + [f"COMPRESS={comp}", f"MAX_Z_ERROR={mze}"]
            pstr = f"MAX_Z_ERROR={mze}"
            if comp == "LERC_DEFLATE":
                opts.append("ZLEVEL=6")
                pstr += ";ZLEVEL=6"
            elif comp == "LERC_ZSTD":
                opts.append("ZSTD_LEVEL=9")
                pstr += ";ZSTD_LEVEL=9"
            cb, dec, te, td, _ = _gdal_gtiff_bench(mem_ds, opts)
            record_main(
                f"gtiff_{comp.lower()}",
                "LERC_GDAL_GTiff512",
                pstr,
                mze,
                cb,
                dec,
                te,
                td,
            )

    # ------------------------------------------------------------------
    # 2. GDAL/libtiff Lossless Baselines (512x512 tiles)
    # ------------------------------------------------------------------
    gtiff_baselines = [
        ("gtiff_none", "none", [], "none"),
        ("gtiff_packbits", "none", [], "packbits"),
        ("gtiff_lzw_p1", "1", [], "lzw"),
        ("gtiff_lzw_p2", "2", [], "lzw"),
        ("gtiff_lzw_p3", "3", [], "lzw"),
        ("gtiff_deflate_p1", "1", ["ZLEVEL=6"], "deflate"),
        ("gtiff_deflate_p2", "2", ["ZLEVEL=6"], "deflate"),
        ("gtiff_deflate_p3", "3", ["ZLEVEL=6"], "deflate"),
        ("gtiff_zstd_p1", "1", ["ZSTD_LEVEL=9"], "zstd"),
        ("gtiff_zstd_p2", "2", ["ZSTD_LEVEL=9"], "zstd"),
        ("gtiff_zstd_p3", "3", ["ZSTD_LEVEL=9"], "zstd"),
        ("gtiff_lzma_p3", "3", ["LZMA_PRESET=6"], "lzma"),
    ]
    for cname, pred, extra_opts, comp_name in gtiff_baselines:
        opts = base_tile + [f"COMPRESS={comp_name.upper()}"] + extra_opts
        if pred != "none":
            opts.append(f"PREDICTOR={pred}")
        cb, dec, te, td, _ = _gdal_gtiff_bench(mem_ds, opts)
        record_main(
            cname,
            "GDAL_GTiff512_Lossless",
            f"PREDICTOR={pred}",
            0.0,
            cb,
            dec,
            te,
            td,
        )

    # ------------------------------------------------------------------
    # 3. Direct imagecodecs LERC v2.4 / v2.5 / v2.6 (libLerc 4.3.0)
    # ------------------------------------------------------------------
    for ver in [4, 5, 6]:
        for mze in [0.0, 1e-3, 1e-2, 0.1]:
            cb, dec, te, td = _time_encode_decode(
                functools.partial(_lerc_enc, arr, valid, has_nodata, ver, mze, False),
                functools.partial(
                    _lerc_dec, out=lerc_out_buf, out_mask=lerc_mask_buf, has_nodata=has_nodata, use_zstd=False
                ),
            )
            m = _compute_metrics(arr, valid, dec, dx_m, dy_m, env, unc)
            version_rows.append(
                {
                    "dataset_id": did,
                    "modality": modality,
                    "environment": env,
                    "codec_version": f"v2.{ver}",
                    "second_stage": "none",
                    "max_z_error_req": mze,
                    "raw_bytes": raw_bytes,
                    "compressed_bytes": cb,
                    "ratio": raw_bytes / cb,
                    "bpp": (cb * 8.0) / arr.size,
                    "enc_mb_s": (raw_bytes / 1e6) / max(te, 1e-9),
                    "dec_mb_s": (raw_bytes / 1e6) / max(td, 1e-9),
                    **m,
                }
            )
            if ver == 6 and mze in (0.0, 0.01):
                record_main(
                    "liblerc_v26_raw",
                    "LERC_Direct_LibLerc",
                    f"version=6;MAX_Z_ERROR={mze}",
                    mze,
                    cb,
                    dec,
                    te,
                    td,
                )

            cbz, decz, tez, tdz = _time_encode_decode(
                functools.partial(_lerc_enc, arr, valid, has_nodata, ver, mze, True),
                functools.partial(
                    _lerc_dec, out=lerc_out_buf, out_mask=lerc_mask_buf, has_nodata=has_nodata, use_zstd=True
                ),
            )
            mz = _compute_metrics(arr, valid, decz, dx_m, dy_m, env, unc)
            version_rows.append(
                {
                    "dataset_id": did,
                    "modality": modality,
                    "environment": env,
                    "codec_version": f"v2.{ver}",
                    "second_stage": "zstd_9",
                    "max_z_error_req": mze,
                    "raw_bytes": raw_bytes,
                    "compressed_bytes": cbz,
                    "ratio": raw_bytes / cbz,
                    "bpp": (cbz * 8.0) / arr.size,
                    "enc_mb_s": (raw_bytes / 1e6) / max(tez, 1e-9),
                    "dec_mb_s": (raw_bytes / 1e6) / max(tdz, 1e-9),
                    **mz,
                }
            )
            if ver == 6 and mze in (0.0, 0.01):
                record_main(
                    "liblerc_v26_zstd9",
                    "LERC_Direct_LibLerc",
                    f"version=6;zstd=9;MAX_Z_ERROR={mze}",
                    mze,
                    cbz,
                    decz,
                    tez,
                    tdz,
                )

    # ------------------------------------------------------------------
    # 4. libaec / SZIP (CCSDS 121.0-B-3) via imagecodecs + h5py
    # ------------------------------------------------------------------
    aec_flags_u32 = imagecodecs.AEC.FLAG.DATA_PREPROCESS
    arr_u32 = arr.view(np.uint32)
    cb, dec, te, td = _time_encode_decode(
        functools.partial(_aec_f32_enc, arr_u32, aec_flags_u32),
        functools.partial(_aec_f32_dec, flags=aec_flags_u32, shape=arr.shape),
    )
    record_main(
        "libaec_f32_prep",
        "Raw_CCSDS_Libaec",
        "bitspersample=32;DATA_PREPROCESS;J=16;RSI=128",
        0.0,
        cb,
        dec,
        te,
        td,
    )

    aec_flags_i32 = (
        imagecodecs.AEC.FLAG.DATA_SIGNED | imagecodecs.AEC.FLAG.DATA_PREPROCESS
    )
    cb, dec, te, td = _time_encode_decode(
        functools.partial(_aec_cm_enc, cm_i32, aec_flags_i32),
        functools.partial(
            _aec_cm_dec,
            flags=aec_flags_i32,
            shape=arr.shape,
            has_nodata=has_nodata,
            sentinel=s_near_cm,
            z_mid=z_mid,
        ),
    )
    record_main(
        "libaec_cm_i32",
        "Raw_CCSDS_Libaec",
        f"int32_cm(tol=0.005m,s_near={s_near_cm});DATA_SIGNED|PREPROCESS;J=16",
        0.005,
        cb,
        dec,
        te,
        td,
        preproc_ms=quant_cm_ms,
    )

    cb, dec, te, td = _time_encode_decode(
        functools.partial(_h5_szip_enc, arr),
        _h5_szip_dec,
    )
    record_main(
        "hdf5_szip_nn16",
        "HDF5_Chunk512_SZIP",
        "HDF5_core;szip=(nn,16);chunks=512x512",
        0.0,
        cb,
        dec,
        te,
        td,
    )

    # ------------------------------------------------------------------
    # 5. Modern Scientific Array Codecs (Pcodec, Blosc2, ZFP, SZ3, SPERR, HTJ2K)
    # ------------------------------------------------------------------
    cb, dec, te, td = _time_encode_decode(
        functools.partial(_pcodec_enc, arr),
        functools.partial(_pcodec_dec, shape=arr.shape, dtype=arr.dtype),
    )
    record_main(
        "pcodec_lossless",
        "Raw_Scientific_Lossless",
        "float32_default",
        0.0,
        cb,
        dec,
        te,
        td,
    )

    for bname, flt, cdc, lvl in [
        ("blosc2_lz4_shuffle", blosc2.Filter.SHUFFLE, blosc2.Codec.LZ4, 5),
        ("blosc2_zstd_bitshuffle", blosc2.Filter.BITSHUFFLE, blosc2.Codec.ZSTD, 5),
    ]:
        cb, dec, te, td = _time_encode_decode(
            functools.partial(_blosc2_enc, arr, flt, cdc, lvl),
            functools.partial(_blosc2_dec, shape=arr.shape),
        )
        record_main(
            bname,
            "Raw_Scientific_Lossless",
            f"{flt.name}+{cdc.name};clevel={lvl}",
            0.0,
            cb,
            dec,
            te,
            td,
        )

    mask_suffix = ";inpaint+zstd9_mask" if has_nodata else ""

    cb, dec, te, td = _time_encode_decode(
        functools.partial(_masked_enc, inpainted, _zfp_rev_enc, packed_mask, has_nodata),
        functools.partial(
            _masked_dec,
            dec_fn=_zfp_dec,
            shape=arr.shape,
            size=arr.size,
            has_nodata=has_nodata,
        ),
    )
    record_main(
        "zfp_reversible",
        "Raw_Scientific_Lossless",
        "mode=reversible" + mask_suffix,
        0.0,
        cb,
        dec,
        te,
        td,
        preproc_ms=inpaint_ms,
    )

    for tol in SCI_TOLERANCES:
        cb, dec, te, td = _time_encode_decode(
            functools.partial(
                _masked_enc,
                inpainted,
                functools.partial(_zfp_acc_enc, tol=tol),
                packed_mask,
                has_nodata,
            ),
            functools.partial(
                _masked_dec,
                dec_fn=_zfp_dec,
                shape=arr.shape,
                size=arr.size,
                has_nodata=has_nodata,
            ),
        )
        record_main(
            "zfp_accuracy",
            "Raw_Scientific_ErrorBounded",
            f"mode=accuracy;level={tol}" + mask_suffix,
            tol,
            cb,
            dec,
            te,
            td,
            preproc_ms=inpaint_ms,
        )

        cb, dec, te, td = _time_encode_decode(
            functools.partial(
                _masked_enc,
                inpainted,
                functools.partial(_sz3_enc, tol=tol),
                packed_mask,
                has_nodata,
            ),
            functools.partial(
                _masked_dec,
                dec_fn=functools.partial(_sz3_dec, shape=arr.shape, dtype=arr.dtype),
                shape=arr.shape,
                size=arr.size,
                has_nodata=has_nodata,
            ),
        )
        record_main(
            "sz3_abs",
            "Raw_Scientific_ErrorBounded",
            f"mode=abs;abs={tol}" + mask_suffix,
            tol,
            cb,
            dec,
            te,
            td,
            preproc_ms=inpaint_ms,
        )

        cb, dec, te, td = _time_encode_decode(
            functools.partial(
                _masked_enc,
                inpainted,
                functools.partial(_sperr_enc, tol=tol),
                packed_mask,
                has_nodata,
            ),
            functools.partial(
                _masked_dec,
                dec_fn=_sperr_dec,
                shape=arr.shape,
                size=arr.size,
                has_nodata=has_nodata,
            ),
        )
        record_main(
            "sperr_pwe",
            "Raw_Scientific_ErrorBounded",
            f"mode=pwe;level={tol}" + mask_suffix,
            tol,
            cb,
            dec,
            te,
            td,
            preproc_ms=inpaint_ms,
        )

    cb, dec, te, td = _time_encode_decode(
        functools.partial(_masked_enc, dm_inp_i16, _htj2k_enc, packed_mask, has_nodata),
        functools.partial(
            _masked_dec,
            dec_fn=functools.partial(_htj2k_dec, z_mid=z_mid),
            shape=arr.shape,
            size=arr.size,
            has_nodata=has_nodata,
        ),
    )
    record_main(
        "htj2k_dm_i16",
        "Raw_Wavelet_Int16",
        "int16_dm(tol~0.05m)" + mask_suffix,
        0.05,
        cb,
        dec,
        te,
        td,
        preproc_ms=round(inpaint_ms + quant_dm_ms, 3),
    )

    # ------------------------------------------------------------------
    # 6. Representative-4 sweeps (levels, predictor matrix, thread scaling)
    # ------------------------------------------------------------------
    if did in REP_DATASETS:
        for lvl in [1, 3, 6, 9, 12, 15, 19, 22]:
            for cname, mze, pred in [
                ("ZSTD", 0.0, "2"),
                ("ZSTD", 0.0, "3"),
                ("LERC_ZSTD", 0.0, None),
                ("LERC_ZSTD", 0.01, None),
                ("LERC_ZSTD", 0.1, None),
            ]:
                opts = base_tile + [f"COMPRESS={cname}", f"ZSTD_LEVEL={lvl}"]
                if pred:
                    opts.append(f"PREDICTOR={pred}")
                if "LERC" in cname:
                    opts.append(f"MAX_Z_ERROR={mze}")
                cb, dec, te, td, _ = _gdal_gtiff_bench(mem_ds, opts)
                m = _compute_metrics(arr, valid, dec, dx_m, dy_m, env, unc)
                level_rows.append(
                    {
                        "dataset_id": did,
                        "modality": modality,
                        "codec": cname,
                        "predictor": pred or "none",
                        "level_param": "ZSTD_LEVEL",
                        "level": lvl,
                        "max_z_error_req": mze,
                        "raw_bytes": raw_bytes,
                        "compressed_bytes": cb,
                        "ratio": raw_bytes / cb,
                        "enc_mb_s": (raw_bytes / 1e6) / max(te, 1e-9),
                        "dec_mb_s": (raw_bytes / 1e6) / max(td, 1e-9),
                        **m,
                    }
                )

        for lvl in [1, 3, 6, 9, 12]:
            for cname, mze, pred in [
                ("DEFLATE", 0.0, "2"),
                ("DEFLATE", 0.0, "3"),
                ("LERC_DEFLATE", 0.0, None),
                ("LERC_DEFLATE", 0.01, None),
                ("LERC_DEFLATE", 0.1, None),
            ]:
                opts = base_tile + [f"COMPRESS={cname}", f"ZLEVEL={lvl}"]
                if pred:
                    opts.append(f"PREDICTOR={pred}")
                if "LERC" in cname:
                    opts.append(f"MAX_Z_ERROR={mze}")
                cb, dec, te, td, _ = _gdal_gtiff_bench(mem_ds, opts)
                m = _compute_metrics(arr, valid, dec, dx_m, dy_m, env, unc)
                level_rows.append(
                    {
                        "dataset_id": did,
                        "modality": modality,
                        "codec": cname,
                        "predictor": pred or "none",
                        "level_param": "ZLEVEL",
                        "level": lvl,
                        "max_z_error_req": mze,
                        "raw_bytes": raw_bytes,
                        "compressed_bytes": cb,
                        "ratio": raw_bytes / cb,
                        "enc_mb_s": (raw_bytes / 1e6) / max(te, 1e-9),
                        "dec_mb_s": (raw_bytes / 1e6) / max(td, 1e-9),
                        **m,
                    }
                )

        for cname, extra in [
            ("LERC", ["MAX_Z_ERROR=0"]),
            ("LERC", ["MAX_Z_ERROR=0.01"]),
            ("LERC_ZSTD", ["MAX_Z_ERROR=0", "ZSTD_LEVEL=9"]),
            ("LERC_ZSTD", ["MAX_Z_ERROR=0.01", "ZSTD_LEVEL=9"]),
            ("LERC_DEFLATE", ["MAX_Z_ERROR=0", "ZLEVEL=6"]),
            ("ZSTD", ["ZSTD_LEVEL=9"]),
            ("DEFLATE", ["ZLEVEL=6"]),
            ("LZW", []),
            ("LZMA", ["LZMA_PRESET=6"]),
        ]:
            for pred in [None, "1", "2", "3"]:
                opts = base_tile + [f"COMPRESS={cname}"] + extra
                if pred is not None:
                    opts.append(f"PREDICTOR={pred}")
                cb, _dec, te, td, md = _gdal_gtiff_bench(mem_ds, opts)
                pred_rows.append(
                    {
                        "dataset_id": did,
                        "modality": modality,
                        "codec": cname,
                        "extra": ";".join(extra),
                        "predictor_requested": pred if pred is not None else "default",
                        "predictor_written_tag": md.get("PREDICTOR", "none"),
                        "raw_bytes": raw_bytes,
                        "compressed_bytes": cb,
                        "ratio": raw_bytes / cb,
                        "enc_mb_s": (raw_bytes / 1e6) / max(te, 1e-9),
                        "dec_mb_s": (raw_bytes / 1e6) / max(td, 1e-9),
                    }
                )

        for layout_lbl, block_dim in [("16_tiles_512", 512), ("single_tile_2048", 2048)]:
            for threads in [1, 2, 4, 8]:
                for cname in ["LERC", "LERC_ZSTD"]:
                    t_opts = [
                        "TILED=YES",
                        f"BLOCKXSIZE={block_dim}",
                        f"BLOCKYSIZE={block_dim}",
                        f"COMPRESS={cname}",
                        "MAX_Z_ERROR=0.01",
                        f"NUM_THREADS={threads}",
                    ]
                    if cname == "LERC_ZSTD":
                        t_opts.append("ZSTD_LEVEL=9")
                    try:
                        gdal.SetConfigOption("GDAL_NUM_THREADS", str(threads))
                        cb, _dec, te, td, _ = _gdal_gtiff_bench(mem_ds, t_opts)
                    finally:
                        gdal.SetConfigOption("GDAL_NUM_THREADS", "1")
                    thread_rows.append(
                        {
                            "dataset_id": did,
                            "modality": modality,
                            "layout": layout_lbl,
                            "threads": threads,
                            "codec": cname,
                            "compressed_bytes": cb,
                            "enc_mb_s": (raw_bytes / 1e6) / max(te, 1e-9),
                            "dec_mb_s": (raw_bytes / 1e6) / max(td, 1e-9),
                        }
                    )

    mem_ds = None
    src_ds = None


def run_all() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    datasets = manifest["datasets"]

    main_rows: list[dict[str, Any]] = []
    level_rows: list[dict[str, Any]] = []
    version_rows: list[dict[str, Any]] = []
    pred_rows: list[dict[str, Any]] = []
    thread_rows: list[dict[str, Any]] = []

    mem_drv = gdal.GetDriverByName("MEM")

    for rec in datasets:
        _benchmark_dataset(
            rec, mem_drv, main_rows, level_rows, version_rows, pred_rows, thread_rows
        )

    df_main = pd.DataFrame(main_rows)
    df_lvl = pd.DataFrame(level_rows)
    df_ver = pd.DataFrame(version_rows)
    df_pred = pd.DataFrame(pred_rows)
    df_thr = pd.DataFrame(thread_rows)

    df_main.to_csv(RESULTS_DIR / "benchmark_results.csv", index=False)
    df_lvl.to_csv(RESULTS_DIR / "level_sweep.csv", index=False)
    df_ver.to_csv(RESULTS_DIR / "lerc_versions_comparison.csv", index=False)
    df_pred.to_csv(RESULTS_DIR / "predictor_interaction.csv", index=False)
    df_thr.to_csv(RESULTS_DIR / "thread_scaling.csv", index=False)

    lossless_sub = df_main[df_main["max_z_error_req"] == 0.0]
    summary = {
        "environment_provenance": {
            "cpu_model": _cpu_model(),
            "platform": platform.platform(),
            "python": platform.python_version(),
            "gdal": gdal.__version__,
            "imagecodecs": imagecodecs.__version__,
            "imagecodecs_components": imagecodecs.version(dict),
            "blosc2": blosc2.__version__,
            "h5py": h5py.__version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
        },
        "total_benchmark_rows": int(len(df_main)),
        "level_sweep_rows": int(len(df_lvl)),
        "version_comparison_rows": int(len(df_ver)),
        "predictor_rows": int(len(df_pred)),
        "thread_scaling_rows": int(len(df_thr)),
        "all_lossless_bit_exact": bool(lossless_sub["bit_exact"].all()),
        "max_nodata_leaked_pixels": int(df_main["nodata_leaked_pixels"].max()),
        "max_valid_dropped_pixels": int(df_main["valid_dropped_pixels"].max()),
        "median_lossless_by_codec": (
            lossless_sub.groupby("codec")[["ratio", "bpp", "enc_mb_s", "dec_mb_s"]]
            .median()
            .round(3)
            .to_dict(orient="index")
        ),
        "median_lerc_by_tolerance": (
            df_main[
                df_main["codec"].isin(
                    ["gtiff_lerc", "gtiff_lerc_deflate", "gtiff_lerc_zstd"]
                )
            ]
            .groupby(["codec", "max_z_error_req"])[
                ["ratio", "bpp", "enc_mb_s", "dec_mb_s", "slope_rmse_deg"]
            ]
            .median()
            .round(4)
            .reset_index()
            .to_dict(orient="records")
        ),
    }
    (RESULTS_DIR / "summary_tables.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "DONE! Rows:",
        len(df_main),
        len(df_lvl),
        len(df_ver),
        len(df_pred),
        len(df_thr),
        "| all_lossless_bit_exact=",
        summary["all_lossless_bit_exact"],
    )


if __name__ == "__main__":
    run_all()
