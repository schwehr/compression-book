"""Tests for Chapter 23 companion demo."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hycom_mask_inpaint_demo import (  # noqa: E402
    compare_sentinel_vs_inpaint,
    harmonic_inpaint,
    make_masked_ocean_field,
)


def test_harmonic_inpaint_preserves_ocean_exactly() -> None:
    sst, land = make_masked_ocean_field(64)
    filled = harmonic_inpaint(sst, land, iterations=100)
    assert np.array_equal(filled[~land], sst[~land])
    assert np.all(np.isfinite(filled))


def test_inpainting_improves_sz3_compression_ratio() -> None:
    res = compare_sentinel_vs_inpaint(tol=1e-3)
    assert res["harmonic_inpainted"]["ocean_max_err"] <= 1e-3
    assert res["harmonic_inpainted"]["ratio"] > res["sentinel_neg9999"]["ratio"]
