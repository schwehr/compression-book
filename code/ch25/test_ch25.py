"""Unit tests for Chapter 25 lossless benchmark explorer."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lossless_bench_explorer import run_lossless_suite


def test_lossless_predictor_and_domain_invariants() -> None:
    rows = run_lossless_suite(n=128)
    by_key = {(r.dataset, r.codec): r for r in rows}

    # Predictor=2 helps int16 terrain; Predictor=3 dramatically helps float32 terrain
    assert by_key[("terrain_int16", "tiff_zstd_p2")].ratio > by_key[("terrain_int16", "tiff_zstd_p1")].ratio
    assert by_key[("terrain_float32", "tiff_zstd_p3")].ratio > by_key[("terrain_float32", "tiff_zstd_p1")].ratio * 1.3
    assert by_key[("terrain_float32", "pcodec")].ratio > by_key[("terrain_float32", "tiff_zstd_p1")].ratio
    assert by_key[("terrain_float32", "pcodec")].dec_mb_s > 200.0

    # Categorical Voronoi compresses strongly, whereas uniform noise cannot shrink
    assert by_key[("categorical_uint8", "png_default")].ratio > 10.0
    assert by_key[("noise_uint8", "tiff_zstd_p1")].ratio <= 1.01
    assert by_key[("noise_uint8", "jxl_modular")].ratio <= 1.05

    # QOI encodes RGB faster than JXL effort=5 on 128x128 RGB
    assert by_key[("terrain_rgb_uint8", "qoi")].enc_mb_s > by_key[("terrain_rgb_uint8", "jxl_modular")].enc_mb_s
