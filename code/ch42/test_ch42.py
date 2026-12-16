"""Deterministic unit tests for Chapter 42 companion scripts."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_SCRIPT = Path(__file__).with_name("demo_physics_rd.py")
_SPEC = importlib.util.spec_from_file_location("demo_physics_rd", _SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MOD
_SPEC.loader.exec_module(_MOD)


def test_coupled_geostrophic_reduces_bytes() -> None:
    res = _MOD.benchmark_coupled_fields(n=64, step=0.01, seed=42)
    assert res.coupled_bytes < res.indep_bytes
    assert res.indep_rmse_u <= 0.01
    assert res.coupled_rmse_u <= 0.01


def test_perception_distortion_doubles_gaussian_mse() -> None:
    res = _MOD.perception_vs_task_tradeoff(num_samples=20000, noise_std=0.75, seed=42)
    ratio = res.real_mse / res.mmse_mse
    assert 1.85 <= ratio <= 2.15
    assert res.mmse_var_ratio < 0.70
    assert 0.95 <= res.real_var_ratio <= 1.05
    assert res.task_only_mse_y == 0.0
    assert 0.45 <= res.task_only_mse_x <= 0.55
