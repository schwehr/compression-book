"""Unit tests for Chapter 12 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scientific_metrics_demo import (  # noqa: E402
    floodplain_quantization_failure,
    spectral_sam_and_ndvi,
)


def test_floodplain_quantization_creates_sinks() -> None:
    res = floodplain_quantization_failure()
    assert res["sinks_orig_frac"] == 0.0
    assert res["sinks_quant_frac"] > 0.5
    assert res["rmse_m"] < 0.35


def test_shadow_pixel_amplifies_sam_and_ndvi_drift() -> None:
    sunlit = spectral_sam_and_ndvi(40.0, 240.0, +2.0, -2.0)
    shadow = spectral_sam_and_ndvi(4.0, 24.0, +2.0, -2.0)
    assert shadow["sam_deg"] > 5.0 * sunlit["sam_deg"]
    assert abs(shadow["delta_ndvi"]) > 5.0 * abs(sunlit["delta_ndvi"])
