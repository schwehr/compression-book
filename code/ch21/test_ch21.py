"""Tests for Chapter 21 companion demo."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lossless_float_demo import benchmark_lossless_float32, bitplane_shannon_entropy  # noqa: E402


def test_bitplane_entropy_exponent_vs_mantissa() -> None:
    arr = np.round(14.5 + 0.4 * np.sin(np.linspace(0, 8 * np.pi, 4096)), 2).astype(np.float32)
    ent = bitplane_shannon_entropy(arr)
    assert len(ent) == 32
    # Sign bit (index 0) and leading exponent bits are constant -> 0 entropy
    assert ent[0] == 0.0
    assert sum(ent[1:9]) < 2.0


def test_lossless_float_codecs_roundtrip_and_ranking() -> None:
    smooth = (14.5 + 0.4 * np.sin(np.linspace(0, 8 * np.pi, 16384))).astype(np.float32)
    res = benchmark_lossless_float32(smooth)
    assert res["blosc2_shuffle_zstd"]["ratio"] > res["zstd_raw"]["ratio"]
    assert res["pcodec"]["ratio"] > res["blosc2_shuffle_zstd"]["ratio"]

    decimal = np.round(smooth, 2).astype(np.float32)
    dec_res = benchmark_lossless_float32(decimal)
    assert dec_res["pcodec"]["ratio"] > dec_res["zstd_raw"]["ratio"]
