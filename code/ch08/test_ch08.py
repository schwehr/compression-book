"""Tests for Chapter 8 spatial predictors and preconditioners demo."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from predictors_demo import run_predictor_comparison  # noqa: E402


def test_predictors_reduce_entropy_and_size() -> None:
    res = run_predictor_comparison()
    assert res["paeth_u8_entropy"] < res["raw_u8_entropy"]
    assert res["med_abs_mean"] < 15.0
    assert res["gap_abs_mean"] < 15.0
    assert res["f32_pred3_zstd_bytes"] < res["f32_raw_zstd_bytes"]
