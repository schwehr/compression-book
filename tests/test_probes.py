"""Unit tests for bench/probes/ (random access, corruption, forensics, lang_compare)."""

from __future__ import annotations

import io
from pathlib import Path

import h5py
import imagecodecs
import numpy as np
import pandas as pd
import pytest
import requests
import zarr
from osgeo import gdal
from PIL import Image

from bench.probes.corruption import (
    decode_in_subprocess,
    inject_bitflip,
    inject_dropped_blocks,
    inject_dropped_directory_chunks,
    inject_prefix_truncation,
    run_fault_suite,
)
from bench.probes.forensics import (
    detect_double_jpeg,
    detect_mantissa_truncation,
    detect_quantization_comb,
    extract_jpeg_qtables,
)
from bench.probes.lang_compare import run_lang_compare
from bench.probes.random_access import (
    probe_geotiff_vsicurl,
    probe_hdf5_subset,
    probe_zarr_subset,
    serve_range_directory,
    standard_3d_queries,
)


def _write_cog_with_overviews(path: Path, size: int = 512) -> None:
    rng = np.random.default_rng(559677208)
    data = rng.integers(0, 255, size=(size, size), dtype=np.uint8)
    drv = gdal.GetDriverByName("COG")
    assert drv is not None
    mem = gdal.GetDriverByName("MEM").Create("", size, size, 1, gdal.GDT_Byte)
    mem.GetRasterBand(1).WriteArray(data)
    opts = ["COMPRESS=DEFLATE", "BLOCKSIZE=128", "OVERVIEW_RESAMPLING=AVERAGE"]
    ds = drv.CreateCopy(str(path), mem, options=opts)
    assert ds is not None
    ds = None
    mem = None


def test_http_range_server_and_vsicurl_cog(tmp_path: Path) -> None:
    cog_path = tmp_path / "test_cog.tif"
    _write_cog_with_overviews(cog_path, size=512)

    # Direct HTTP Range check
    with serve_range_directory(tmp_path) as srv:
        r = requests.get(
            f"{srv.base_url}/test_cog.tif",
            headers={"Range": "bytes=0-15"},
            timeout=5,
        )
        assert r.status_code == 206
        assert len(r.content) == 16
        assert srv.tracker.snapshot()["range_requests"] == 1

    # GDAL /vsicurl/ crop and overview probes
    crop_res = probe_geotiff_vsicurl(
        cog_path,
        dataset_id="cog_512",
        codec="DEFLATE",
        query_type="crop_256",
        crop_origin=(64, 64),
        crop_size=(256, 256),
    )
    assert crop_res.http_range_requests >= 1
    assert crop_res.pixels_requested == 256 * 256
    assert crop_res.read_amp > 0.0
    assert crop_res.decode_amp >= 1.0

    ov_res = probe_geotiff_vsicurl(
        cog_path,
        dataset_id="cog_512",
        codec="DEFLATE",
        overview_factor=4,
    )
    assert ov_res.query_type == "overview_4x"
    assert ov_res.http_range_requests >= 1
    assert ov_res.bytes_read < cog_path.stat().st_size


def test_zarr_and_hdf5_3d_random_access(tmp_path: Path) -> None:
    cube = np.arange(32 * 64 * 64, dtype=np.float32).reshape(32, 64, 64)
    queries = standard_3d_queries(cube.shape)

    zarr_path = tmp_path / "cube.zarr"
    zarr.open_array(str(zarr_path), mode="w", shape=cube.shape, chunks=(8, 32, 32), dtype="float32")[
        :
    ] = cube
    z_drill = probe_zarr_subset(
        zarr_path, dataset_id="cube3d", codec="zarr_default", slices=queries["drill_t"], query_type="drill_t"
    )
    assert z_drill.pixels_requested == 32
    assert z_drill.decode_amp > 1.0

    h5_path = tmp_path / "cube.h5"
    with h5py.File(h5_path, "w") as fh:
        fh.create_dataset("data", data=cube, chunks=(8, 32, 32), compression="gzip")
    h_xz = probe_hdf5_subset(
        h5_path, dataset_id="cube3d", codec="hdf5_gzip", slices=queries["slice_xz"], query_type="slice_xz"
    )
    assert h_xz.pixels_requested == 32 * 64
    assert h_xz.read_amp > 0.0


def test_corruption_fault_suite_and_subprocess(tmp_path: Path) -> None:
    arr = np.tile(np.arange(64, dtype=np.uint8), (64, 1))
    png_path = tmp_path / "sample.png"
    Image.fromarray(arr).save(png_path)

    raw = png_path.read_bytes()
    assert len(inject_prefix_truncation(raw, 50.0)) == len(raw) // 2
    flipped_hdr = inject_bitflip(raw, region="header", offset_frac=0.1)
    assert flipped_hdr != raw
    dropped = inject_dropped_blocks(raw, drop_pct=10.0)
    assert len(dropped) == len(raw)

    def _decode_png(p: Path) -> np.ndarray:
        with Image.open(p) as im:
            im.load()
            return np.asarray(im)

    res = run_fault_suite(
        png_path,
        arr,
        dataset_id="sample_png",
        codec="PNG",
        decode_fn=_decode_png,
        truncation_pcts=(10.0, 99.0),
        drop_pcts=(10.0,),
    )
    faults = {r.fault_type: r for r in res}
    assert "truncate_10" in faults
    assert "bitflip_header" in faults
    assert "bitflip_payload" in faults
    assert "drop_chunk_10pct" in faults
    assert all(not r.crashed for r in res)

    # Directory chunk drop test (Zarr)
    zarr_src = tmp_path / "zsrc.zarr"
    zarr_dst = tmp_path / "zdst.zarr"
    zarr.open_array(str(zarr_src), mode="w", shape=(64, 64), chunks=(16, 16), dtype="uint8")[:] = arr
    n_dropped = inject_dropped_directory_chunks(zarr_src, zarr_dst, drop_pct=25.0)
    assert n_dropped >= 1

    # Subprocess isolated decode check
    rc, crashed, sub_arr = decode_in_subprocess(
        "imageio.v3:imread", png_path, arr.shape, str(arr.dtype), timeout_s=5.0
    )
    assert rc == 0 and not crashed and sub_arr is not None
    assert np.array_equal(sub_arr, arr)


def test_forensics_jpeg_lerc_and_mantissa(tmp_path: Path) -> None:
    rng = np.random.default_rng(12345)
    yy, xx = np.mgrid[0:256, 0:256]
    # Textured synthetic grayscale/RGB image with rich AC DCT content
    base = np.clip(
        128.0
        + 45.0 * np.sin(xx / 4.0) * np.cos(yy / 5.0)
        + 25.0 * np.sin((xx + yy) / 3.0)
        + rng.normal(0.0, 8.0, size=(256, 256)),
        0,
        255,
    ).astype(np.uint8)
    rgb = np.stack([base, np.roll(base, 3, axis=1), np.roll(base, 5, axis=0)], axis=-1)

    single_jpg = tmp_path / "single_q90.jpg"
    Image.fromarray(rgb).save(single_jpg, format="JPEG", quality=90)
    qt_info = extract_jpeg_qtables(single_jpg)
    assert 0 in qt_info["qtables"]
    assert qt_info["qtables"][0].shape == (8, 8)
    assert 85.0 <= float(qt_info["estimated_quality"]) <= 95.0

    # Double JPEG: Q1=65 -> Q2=95
    tmp_q65 = io.BytesIO()
    Image.fromarray(rgb).save(tmp_q65, format="JPEG", quality=65)
    tmp_q65.seek(0)
    double_jpg = tmp_path / "double_65_95.jpg"
    with Image.open(tmp_q65) as im_mid:
        im_mid.save(double_jpg, format="JPEG", quality=95)

    res_single = detect_double_jpeg(single_jpg)
    res_double = detect_double_jpeg(double_jpg)
    assert res_double["is_double_compressed"] is True
    assert res_double["periodicity_score"] > res_single["periodicity_score"]

    # LERC quantization comb detector
    grad = np.linspace(0.0, 50.0, 256 * 256, dtype=np.float32).reshape(256, 256)
    grad += rng.normal(0.0, 0.2, size=grad.shape).astype(np.float32)
    lerc_bytes = imagecodecs.lerc_encode(grad, level=0.25)
    lerc_dec = imagecodecs.lerc_decode(lerc_bytes)
    comb_raw = detect_quantization_comb(grad)
    comb_lerc = detect_quantization_comb(lerc_dec)
    assert comb_raw["comb_detected"] is False
    assert comb_lerc["comb_detected"] is True
    assert comb_lerc["estimated_step"] == pytest.approx(0.5, abs=0.1)

    # Float32 mantissa truncation detector (simulate BitRound / bfloat16 keeping 7 mantissa bits -> 16 trailing zeros)
    raw_f32 = rng.uniform(1.0, 100.0, size=(64, 64)).astype(np.float32)
    trunc_u32 = raw_f32.view(np.uint32) & np.uint32(0xFFFF0000)
    trunc_f32 = trunc_u32.view(np.float32)
    m_raw = detect_mantissa_truncation(raw_f32)
    m_trunc = detect_mantissa_truncation(trunc_f32)
    assert m_raw["truncated"] is False
    assert m_trunc["truncated"] is True
    assert m_trunc["trailing_zero_bits_min"] >= 16
    assert m_trunc["detected_kept_mantissa_bits"] <= 7


def test_lang_compare_all_toolchains_and_parquet(tmp_path: Path) -> None:
    out_pq = tmp_path / "lang_comparison.parquet"
    results = run_lang_compare(
        dataset_id="test_rgb_128k",
        size_bytes=96 * 1024,
        repeats=2,
        output_parquet=out_pq,
    )
    langs = {r.language for r in results}
    assert {"C", "C++", "Rust", "Go", "Python", "WebAssembly"}.issubset(langs)
    assert out_pq.exists()
    df = pd.read_parquet(out_pq)
    expected_cols = {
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
    }
    assert expected_cols.issubset(set(df.columns))
    assert (df["encode_mb_s"] > 0).all()
    assert (df["decode_mb_s"] > 0).all()
