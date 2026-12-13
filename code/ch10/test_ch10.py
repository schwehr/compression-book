"""Unit tests for Chapter 10 companion code."""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from math_metrics_demo import float32_ulp_distance, identical_mse_illusions  # noqa: E402


def test_identical_mse_separation() -> None:
    res = identical_mse_illusions(size=64)
    for m in res.values():
        assert math.isclose(m["mse"], 100.0, rel_tol=1e-9)
        assert math.isclose(m["psnr_db"], 20.0 * math.log10(255.0 / 10.0), rel_tol=1e-9)

    assert math.isclose(res["uniform_bias_10"]["bias"], 10.0, rel_tol=1e-9)
    assert math.isclose(res["checker_pm10"]["bias"], 0.0, abs_tol=1e-9)
    assert math.isclose(res["single_spike"]["linf"], 640.0, rel_tol=1e-9)
    assert res["single_spike"]["mae"] < res["uniform_bias_10"]["mae"]


def test_float32_ulp_distance() -> None:
    assert float32_ulp_distance(-0.0, 0.0) == 0
    assert float32_ulp_distance(1.0, 1.0 + 2**-23) == 1
    assert float32_ulp_distance(1.0, 1.0001) == 839
