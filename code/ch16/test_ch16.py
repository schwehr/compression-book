"""Tests for Chapter 16 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wavelet_lifting_and_htj2k import (  # noqa: E402
    cdf53_forward_1d,
    cdf53_inverse_1d,
    compare_jp2k_vs_htj2k,
    rct_forward,
    rct_inverse,
)


def test_cdf53_worked_example_exact() -> None:
    row = np.array([10, 12, 15, 19, 20, 18, 13, 11], dtype=np.int64)
    approx, detail = cdf53_forward_1d(row)
    assert approx.tolist() == [10, 16, 21, 13]
    assert detail.tolist() == [0, 2, 2, -2]
    rec = cdf53_inverse_1d(approx, detail)
    assert np.array_equal(row, rec)


def test_rct_exact_roundtrip() -> None:
    rng = np.random.default_rng(42)
    rgb = rng.integers(0, 256, size=(16, 16, 3), dtype=np.uint8)
    y, cb, cr = rct_forward(rgb)
    rec = rct_inverse(y, cb, cr).astype(np.uint8)
    assert np.array_equal(rgb, rec)


def test_jp2k_and_htj2k_lossless_roundtrip() -> None:
    yy, xx = np.mgrid[0:128, 0:128]
    img = ((xx * 3 + yy * 5) % 256).astype(np.uint8)
    stats = compare_jp2k_vs_htj2k(img, level=0)
    assert stats["j2k_exact"] is True
    assert stats["htj2k_exact"] is True
    assert stats["j2k_bytes"] > 0
    assert stats["htj2k_bytes"] > 0
