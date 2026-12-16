"""Roundtrip, error-bound, random-access, and partial-decode tests for ``bench.codecs``."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from bench.codecs import (
    CodecAdapter,
    DecodeResult,
    EncodeResult,
    OverviewResult,
    PartialResult,
    SubsetResult,
    get_adapter,
    get_all_adapters,
    get_available_adapters,
)


def _make_test_arrays() -> dict[str, np.ndarray]:
    rng = np.random.default_rng(559677208)
    y, x = np.mgrid[0:64, 0:64]
    smooth_u8 = ((y * 3 + x * 2) % 256).astype(np.uint8)
    rgb_u8 = np.stack(
        [
            smooth_u8,
            ((y * 2 + x * 4) % 256).astype(np.uint8),
            ((y + x * 3 + 30) % 256).astype(np.uint8),
        ],
        axis=-1,
    )
    bin_2d = ((y // 8 + x // 8) % 2 == 0).astype(bool)
    u8_bin = bin_2d.astype(np.uint8)
    i16_2d = (np.sin(x / 6.0) * 1000.0 + np.cos(y / 8.0) * 500.0).astype(np.int16)
    u16_2d = (i16_2d.astype(np.int32) + 2000).astype(np.uint16)
    u16_cube = np.stack([(u16_2d + b * 25).astype(np.uint16) for b in range(6)], axis=0)
    f32_2d = (np.sin(x / 7.0) * 20.0 + np.cos(y / 5.0) * 10.0 + 50.0).astype(np.float32)
    f16_rgb = np.stack([f32_2d / 100.0, f32_2d / 120.0, f32_2d / 80.0], axis=-1).astype(np.float16)
    f32_rgb = f16_rgb.astype(np.float32)
    f64_2d = f32_2d.astype(np.float64) * 1.25
    c64_2d = (f32_2d + 1j * (rng.normal(0.0, 2.0, size=(64, 64)))).astype(np.complex64)
    zz, yy, xx = np.mgrid[0:32, 0:32, 0:32]
    f32_3d = (np.sin(xx / 4.0) + np.cos(yy / 5.0) + 0.5 * zz).astype(np.float32)
    t_seq = np.stack(
        [((smooth_u8.astype(np.int32) + t * 7) % 256).astype(np.uint8) for t in range(6)],
        axis=0,
    )
    return {
        "bool_2d": bin_2d,
        "u8_bin": u8_bin,
        "u8_2d": smooth_u8,
        "u8_rgb": rgb_u8,
        "i16_2d": i16_2d,
        "u16_2d": u16_2d,
        "u16_cube": u16_cube,
        "f16_rgb": f16_rgb,
        "f32_2d": f32_2d,
        "f32_rgb": f32_rgb,
        "f64_2d": f64_2d,
        "c64_2d": c64_2d,
        "f32_3d": f32_3d,
        "t_seq": t_seq,
    }


ARRAYS = _make_test_arrays()


def test_registry_uniqueness_and_metadata() -> None:
    all_adapters = get_all_adapters()
    assert len(all_adapters) >= 50
    names = [a.name for a in all_adapters]
    assert all(names)
    assert len(names) == len(set(names)), f"Duplicate adapter names: {names}"
    for adapter in all_adapters:
        assert isinstance(adapter, CodecAdapter)
        assert adapter.family
        assert len(adapter.supported_dtypes) >= 1
        assert isinstance(adapter.is_available(), bool)

    avail = get_available_adapters()
    assert len(avail) >= 40


def _pick_lossless_array(adapter: CodecAdapter) -> np.ndarray | None:
    # Special constraints first
    if adapter.name in ("gtiff_ccittrle", "gtiff_ccittfax3", "gtiff_ccittfax4"):
        return ARRAYS["bool_2d"]
    if adapter.name in ("qoi", "webp_lossless", "gtiff_webp"):
        return ARRAYS["u8_rgb"]
    if adapter.name == "gif":
        return ARRAYS["u8_2d"]
    if adapter.name in ("ffv1", "motion_jp2k"):
        return ARRAYS["t_seq"]
    if adapter.name == "ccsds123_ref":
        return ARRAYS["u16_cube"]
    if adapter.name == "fits_plio_1":
        return ARRAYS["u8_2d"]
    if adapter.name == "zfp_reversible":
        return ARRAYS["f32_3d"]
    if adapter.name.startswith("exr_"):
        return ARRAYS["f32_rgb"]
    if adapter.name == "pcodec":
        return ARRAYS["f32_2d"]
    for key in ("u8_2d", "u8_rgb", "u16_2d", "i16_2d", "f32_2d", "f32_3d", "f64_2d", "c64_2d"):
        arr = ARRAYS[key]
        if adapter.supports_array(arr, {}):
            return arr
    return None


@pytest.mark.parametrize("adapter", [a for a in get_all_adapters() if a.supports_lossless], ids=lambda a: a.name)
def test_lossless_roundtrip_bit_exact(adapter: CodecAdapter, tmp_path: Path) -> None:
    if not adapter.is_available():
        pytest.skip(f"{adapter.name} is unavailable locally")
    arr = _pick_lossless_array(adapter)
    assert arr is not None, f"No compatible test array found for {adapter.name}"

    mode_cfg: dict[str, object] = {}
    if adapter.name == "gtiff_webp":
        mode_cfg = {"webp_lossless": True}
    elif adapter.name in ("gtiff_lerc", "gtiff_lerc_deflate", "gtiff_lerc_zstd"):
        mode_cfg = {"max_z_error": 0.0}
    elif adapter.name == "jxl_modular":
        mode_cfg = {"lossless": True}
    elif adapter.name == "jpegls":
        mode_cfg = {"near": 0}
    elif adapter.name == "jpegxr":
        mode_cfg = {"level": 1.0}
    elif adapter.name == "avif":
        mode_cfg = {"level": 100}
    elif adapter.name == "motion_jp2k":
        mode_cfg = {}

    out_path = tmp_path / f"{adapter.name}.bin"
    enc = adapter.encode(arr, out_path, mode_cfg)
    assert isinstance(enc, EncodeResult)
    assert enc.compressed_bytes > 0
    assert enc.encode_s >= 0.0

    dec = adapter.decode(out_path, mode_cfg)
    assert isinstance(dec, DecodeResult)
    assert dec.array.shape == arr.shape
    assert dec.array.dtype == arr.dtype
    assert np.array_equal(arr, dec.array), f"Bit-exact mismatch for {adapter.name}"


def test_gtiff_predictors_and_discard_lsb(tmp_path: Path) -> None:
    for pred in (1, 2, 3):
        adapter = get_adapter("gtiff_zstd_9")
        assert adapter is not None
        arr = ARRAYS["f32_2d"] if pred == 3 else ARRAYS["i16_2d"]
        p = tmp_path / f"pred_{pred}.tif"
        adapter.encode(arr, p, {"predictor": pred})
        dec = adapter.decode(p, {})
        assert np.array_equal(arr, dec.array)

    # DISCARD_LSB introduces bounded quantization error on float32
    adapter = get_adapter("gtiff_zstd_9")
    assert adapter is not None
    p_lsb = tmp_path / "discard_lsb.tif"
    adapter.encode(ARRAYS["f32_2d"], p_lsb, {"predictor": 3, "discard_lsb": "12"})
    dec_lsb = adapter.decode(p_lsb, {})
    assert dec_lsb.array.shape == ARRAYS["f32_2d"].shape
    assert np.max(np.abs(ARRAYS["f32_2d"] - dec_lsb.array)) < 0.05


@pytest.mark.parametrize(
    ("adapter_name", "arr_key", "cfg", "tol"),
    [
        ("gtiff_lerc", "f32_2d", {"max_z_error": 0.05}, 0.05),
        ("gtiff_lerc_deflate", "f32_2d", {"max_z_error": 0.02}, 0.02),
        ("gtiff_lerc_zstd", "f32_2d", {"max_z_error": 0.1}, 0.1),
        ("cog_lerc_zstd", "f32_2d", {"max_z_error": 0.05}, 0.05),
        ("zfp_accuracy", "f32_3d", {"tolerance": 0.05}, 0.05),
        ("sz3", "f32_3d", {"mode": "ABS", "abs": 0.05}, 0.05),
        ("sperr", "f32_3d", {"mode": "PWE", "tolerance": 0.05}, 0.05),
        ("jpegls", "u8_2d", {"near": 3}, 3.0),
        ("ccsds123_ref", "u16_cube", {"max_err": 4}, 4.0),
    ],
)
def test_error_bounded_codecs(
    adapter_name: str,
    arr_key: str,
    cfg: dict[str, object],
    tol: float,
    tmp_path: Path,
) -> None:
    adapter = get_adapter(adapter_name)
    assert adapter is not None
    if not adapter.is_available():
        pytest.skip(f"{adapter_name} unavailable")
    arr = ARRAYS[arr_key]
    out_path = tmp_path / f"{adapter_name}_eb.bin"
    adapter.encode(arr, out_path, cfg)
    dec = adapter.decode(out_path, cfg)
    assert dec.array.shape == arr.shape
    max_err = float(np.max(np.abs(arr.astype(np.float64) - dec.array.astype(np.float64))))
    assert max_err <= tol + 1e-6, f"{adapter_name} exceeded tol={tol}: max_err={max_err}"


@pytest.mark.parametrize(
    ("adapter_name", "arr_key", "cfg"),
    [
        ("gtiff_webp", "u8_rgb", {"webp_lossless": False, "webp_level": 80}),
        ("tiff_pixarlog", "u8_rgb", {"level": 6}),
        ("webp_lossy", "u8_rgb", {"lossless": False, "level": 75}),
        ("jpeg1_444", "u8_rgb", {"quality": 85, "subsampling": "444"}),
        ("jpeg1_420", "u8_rgb", {"quality": 85, "subsampling": "420"}),
        ("jpeg1_progressive", "u8_rgb", {"quality": 85, "subsampling": "420", "progressive": True}),
        ("jxl_vardct", "u8_rgb", {"distance": 1.5}),
        ("exr_pxr24", "f32_rgb", {}),
        ("exr_b44", "f16_rgb", {}),
        ("exr_dwaa", "f16_rgb", {}),
        ("exr_dwab", "f16_rgb", {}),
        ("jp2k_97_rlcp", "u8_rgb", {"reversible": False, "quality": 30.0}),
        ("sar_baq", "c64_2d", {"bits": 3}),
        ("sar_fdbaq", "c64_2d", {"bits": 3}),
        ("zfp_rate", "f32_3d", {"rate": 8.0}),
        ("zfp_precision", "f32_3d", {"precision": 12}),
        ("bitround_zstd", "f32_2d", {"keepbits": 10}),
        ("grib2", "f32_2d", {}),
        ("x264", "t_seq", {"crf": 23}),
        ("x265", "t_seq", {"crf": 28}),
        ("svt_av1", "t_seq", {"crf": 35}),
    ],
)
def test_lossy_codecs_decode_valid_arrays(
    adapter_name: str,
    arr_key: str,
    cfg: dict[str, object],
    tmp_path: Path,
) -> None:
    adapter = get_adapter(adapter_name)
    assert adapter is not None
    if not adapter.is_available():
        pytest.skip(f"{adapter_name} unavailable")
    arr = ARRAYS[arr_key]
    out_path = tmp_path / f"{adapter_name}_lossy.bin"
    enc = adapter.encode(arr, out_path, cfg)
    assert enc.compressed_bytes > 0
    dec = adapter.decode(out_path, cfg)
    assert dec.array.shape == arr.shape
    assert np.all(np.isfinite(dec.array))


def test_random_access_subsets_and_overviews(tmp_path: Path) -> None:
    # 2D tiled GTiff & COG
    big2d = np.arange(256 * 256, dtype=np.float32).reshape(256, 256)
    for name in ("gtiff_zstd_9", "cog_zstd"):
        adapter = get_adapter(name)
        assert adapter is not None and adapter.is_available()
        p = tmp_path / f"{name}.tif"
        adapter.encode(big2d, p, {"blockxsize": 64, "blockysize": 64, "blocksize": 128})
        sub = adapter.read_subset(p, (slice(32, 96), slice(48, 112)))
        assert isinstance(sub, SubsetResult)
        assert np.array_equal(sub.array, big2d[32:96, 48:112])
        assert sub.pixels_requested == 64 * 64
        ov = adapter.read_overview(p, factor=2)
        assert isinstance(ov, OverviewResult)
        assert ov.array.shape == (128, 128)

    # 3D HDF5 & Zarr v3 sharded subsets
    cube = ARRAYS["f32_3d"]
    for name in ("hdf5_zstd", "zarr_v2", "zarr_v3_sharded"):
        adapter = get_adapter(name)
        assert adapter is not None and adapter.is_available()
        p = tmp_path / f"{name}.store"
        adapter.encode(cube, p, {"chunks": (16, 16, 16)})
        sub = adapter.read_subset(p, (slice(4, 20), slice(8, 24), slice(0, 16)))
        assert np.array_equal(sub.array, cube[4:20, 8:24, 0:16])
        assert sub.bytes_read > 0


def test_3d_float32_shape_preservation(tmp_path: Path) -> None:
    cube = np.linspace(0.0, 10.0, 32 * 64 * 64, dtype=np.float32).reshape(32, 64, 64)
    for adapter in get_available_adapters():
        if not adapter.supports_array(cube, {}):
            continue
        p = tmp_path / f"{adapter.name}_3d"
        adapter.encode(cube, p, {})
        dec = adapter.decode(p, {})
        assert dec.array.shape == cube.shape, f"{adapter.name} returned {dec.array.shape} != {cube.shape}"


def test_partial_decode_truncation_safety(tmp_path: Path) -> None:
    for name, arr_key in (("gtiff_zstd_9", "u8_2d"), ("png_filter4", "u8_rgb"), ("zarr_v3_sharded", "f32_3d")):
        adapter = get_adapter(name)
        assert adapter is not None and adapter.is_available()
        p = tmp_path / f"{name}_full"
        adapter.encode(ARRAYS[arr_key], p, {})
        if p.is_file():
            raw = p.read_bytes()
            trunc = tmp_path / f"{name}_trunc"
            trunc.write_bytes(raw[: len(raw) // 2])
            res = adapter.partial_decode(trunc, {})
            assert isinstance(res, PartialResult)
            assert res.crashed is False


def test_sperr_rejects_nonfinite_without_crash() -> None:
    adapter = get_adapter("sperr")
    assert adapter is not None
    if not adapter.is_available():
        pytest.skip("sperr unavailable")
    arr_nan = np.zeros((8, 32, 32), dtype=np.float32)
    arr_nan[0, 0, 0] = np.nan
    assert adapter.supports_array(arr_nan, {"lossless": False}) is False
    arr_inf = np.zeros((8, 32, 32), dtype=np.float32)
    arr_inf[0, 0, 0] = np.inf
    assert adapter.supports_array(arr_inf, {"lossless": False}) is False


def test_gtiff_chw_spectral_tile_size() -> None:
    adapter = get_adapter("gtiff_zstd_9")
    assert adapter is not None and adapter.is_available()
    chw = np.zeros((8, 512, 512), dtype=np.uint16)
    opts = adapter._build_options(chw, {"lossless": True})
    assert "BLOCKXSIZE=256" in opts
    assert "BLOCKYSIZE=256" in opts


def test_avif_lossless_and_ccitt_binary_guard(tmp_path: Path) -> None:
    avif = get_adapter("avif")
    if avif is not None and avif.is_available():
        rgb = np.random.default_rng(11).integers(0, 256, size=(64, 64, 3), dtype=np.uint8)
        p = tmp_path / "exact.avif"
        avif.encode(rgb, p, {"lossless": True})
        dec = avif.decode(p, {"lossless": True}).array
        assert np.array_equal(rgb, dec)

    ccitt = get_adapter("gtiff_ccittfax4")
    if ccitt is not None and ccitt.is_available():
        gray = np.arange(64 * 64, dtype=np.uint8).reshape(64, 64)
        binary = (gray % 2).astype(np.uint8)
        assert ccitt.supports_array(gray, {"lossless": True}) is False
        assert ccitt.supports_array(binary, {"lossless": True}) is True


def test_lossy_parameter_mappings_vary_output(tmp_path: Path) -> None:
    yy, xx = np.mgrid[0:64, 0:64]
    f32 = (10.0 * np.sin(xx / 4.0) * np.cos(yy / 5.0)).astype(np.float32)
    for cname in ("zfp_accuracy", "sz3", "sperr"):
        adapter = get_adapter(cname)
        if adapter is None or not adapter.is_available():
            continue
        p_fine = tmp_path / f"{cname}_fine.bin"
        p_coarse = tmp_path / f"{cname}_coarse.bin"
        enc_fine = adapter.encode(f32, p_fine, {"lossless": False, "max_z_error": 1e-4})
        enc_coarse = adapter.encode(f32, p_coarse, {"lossless": False, "max_z_error": 1.0})
        dec_fine = adapter.decode(p_fine, {}).array
        dec_coarse = adapter.decode(p_coarse, {}).array
        err_fine = float(np.max(np.abs(f32 - dec_fine)))
        err_coarse = float(np.max(np.abs(f32 - dec_coarse)))
        assert enc_fine.compressed_bytes > enc_coarse.compressed_bytes
        assert err_fine < err_coarse

    rgb = np.clip(
        128.0 + 45.0 * np.sin(xx / 3.0) * np.cos(yy / 4.0) + np.random.default_rng(7).normal(0, 10, (64, 64)),
        0,
        255,
    ).astype(np.uint8)
    rgb3 = np.stack([rgb, np.roll(rgb, 3, 1), np.roll(rgb, 5, 0)], axis=-1)

    htj2k = get_adapter("htj2k")
    if htj2k is not None and htj2k.is_available():
        p_ll = tmp_path / "ht_ll.j2c"
        p_ly = tmp_path / "ht_ly.j2c"
        e_ll = htj2k.encode(rgb3, p_ll, {"lossless": True})
        e_ly = htj2k.encode(rgb3, p_ly, {"lossless": False, "reversible": False, "level": 0.02})
        d_ly = htj2k.decode(p_ly, {}).array
        assert not np.array_equal(rgb3, d_ly)
        assert e_ly.compressed_bytes < e_ll.compressed_bytes

    jxl = get_adapter("jxl_vardct")
    if jxl is not None and jxl.is_available():
        p_hi = tmp_path / "jxl_d05.jxl"
        p_lo = tmp_path / "jxl_d60.jxl"
        e_hi = jxl.encode(rgb3, p_hi, {"lossless": False, "distance": 0.5})
        e_lo = jxl.encode(rgb3, p_lo, {"lossless": False, "distance": 6.0})
        d_hi = jxl.decode(p_hi, {}).array
        d_lo = jxl.decode(p_lo, {}).array
        rmse_hi = float(np.sqrt(np.mean((rgb3.astype(float) - d_hi.astype(float)) ** 2)))
        rmse_lo = float(np.sqrt(np.mean((rgb3.astype(float) - d_lo.astype(float)) ** 2)))
        assert e_hi.compressed_bytes > e_lo.compressed_bytes
        assert rmse_hi < rmse_lo


def test_p0_dtype_nan_and_lossless_flags() -> None:
    htj2k = get_adapter("htj2k")
    if htj2k is not None and htj2k.is_available():
        f32 = np.zeros((32, 32), dtype=np.float32)
        assert htj2k.supports_array(f32, {"lossless": False}) is False
        assert htj2k.supports_array(f32, {"lossless": True}) is True

    zfp = get_adapter("zfp_accuracy")
    if zfp is not None and zfp.is_available():
        f32_nan = np.zeros((32, 32), dtype=np.float32)
        f32_nan[0, 0] = np.nan
        assert zfp.supports_array(f32_nan, {"lossless": False}) is False

    h5 = get_adapter("hdf5_zstd")
    assert h5 is not None and h5.supports_lossy is False
    jxl_m = get_adapter("jxl_modular")
    assert jxl_m is not None and jxl_m.supports_lossy is False
    jp53 = get_adapter("jp2k_53_lrcp")
    assert jp53 is not None and jp53.supports_lossy is False
