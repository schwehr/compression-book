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
    mask_and_field_summary,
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


def test_mask_fraction_value_range_and_mask_size() -> None:
    s = mask_and_field_summary(tol=1e-3, zstd_level=19)
    assert s["cells"] == 4096
    assert s["land_cells"] == 1745
    assert round(100.0 * s["land_fraction"], 1) == 42.6
    assert s["raw_bytes"] == 16384
    # Field range quoted in the chapter as 14.3-21.7 degC; land and ocean share the same extremes.
    assert round(s["sst_min"], 1) == 14.3
    assert round(s["sst_max"], 1) == 21.7
    assert s["ocean_sst_min"] == s["sst_min"]
    assert s["ocean_sst_max"] == s["sst_max"]
    assert s["mask_packed_bytes"] == 512
    # Compressed sizes depend on the zstd and SZ3 builds (measured with zstd 1.5.7, SZ3 3.4.0).
    assert s["mask_zstd_bytes"] == 77
    assert s["inpainted_plus_mask_bytes"] == 1151 + 77
    assert round(s["inpainted_plus_mask_ratio"], 2) == 13.34
    # Lower levels give a larger mask, so the level is part of the quoted figure.
    assert mask_and_field_summary(zstd_level=3)["mask_zstd_bytes"] > s["mask_zstd_bytes"]
