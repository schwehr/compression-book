"""Unit tests for Chapter 14 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tiff_predictor_demo import (  # noqa: E402
    compare_tiff_predictors,
    fp32_predictor3_decode_row,
    fp32_predictor3_encode_row,
)


def test_predictor3_exact_roundtrip() -> None:
    row = np.array([1222.29, 1222.31, 1222.35, 1222.38, -0.0, 1e-5], dtype=np.float32)
    enc = fp32_predictor3_encode_row(row)
    dec = fp32_predictor3_decode_row(enc)
    assert np.array_equal(row, dec)


def test_predictor3_beats_predictor1_on_smooth_float32() -> None:
    sizes = compare_tiff_predictors(size=128)
    assert sizes["deflate_pred3"] < sizes["deflate_pred1"]
    assert sizes["zstd_pred3"] < sizes["raw_bytes"] * 0.5
