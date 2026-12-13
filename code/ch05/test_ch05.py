"""Unit tests for Chapter 5 companion code."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np

_SPEC = importlib.util.spec_from_file_location(
    "ch05_demo_pipeline_pareto", Path(__file__).with_name("demo_pipeline_pareto.py")
)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MOD
_SPEC.loader.exec_module(_MOD)


def test_four_stage_predictor_and_quant_tradeoff() -> None:
    rng = np.random.default_rng(559677208)
    yy, xx = np.mgrid[0:64, 0:64]
    dem = (
        100.0
        + 20.0 * np.sin(xx * 0.1 + 0.03 * yy)
        + 15.0 * np.cos(yy * 0.1)
        + rng.normal(0.0, 0.4, size=(64, 64))
    )

    bpp_raw, rmse_raw = _MOD.run_toy_four_stage(dem, use_predictor=False, quant_step=1.0)
    bpp_pred, rmse_pred = _MOD.run_toy_four_stage(dem, use_predictor=True, quant_step=1.0)
    assert np.isclose(rmse_raw, rmse_pred)
    assert bpp_pred < bpp_raw

    bpp_coarse, rmse_coarse = _MOD.run_toy_four_stage(dem, use_predictor=True, quant_step=4.0)
    assert bpp_coarse < bpp_pred
    assert rmse_coarse > rmse_pred


def test_pareto_frontier_dominance() -> None:
    pts = [
        _MOD.OperatingPoint("A", bpp=1.0, rmse=5.0, encode_ms=1.0),
        _MOD.OperatingPoint("B_dominated", bpp=1.5, rmse=6.0, encode_ms=1.0),
        _MOD.OperatingPoint("C", bpp=2.0, rmse=1.5, encode_ms=1.0),
        _MOD.OperatingPoint("D", bpp=4.0, rmse=0.0, encode_ms=1.0),
    ]
    front = _MOD.pareto_frontier(pts)
    assert [p.name for p in front] == ["A", "C", "D"]
