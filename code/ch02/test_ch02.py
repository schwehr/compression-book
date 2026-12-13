"""Unit tests for Chapter 2 companion code."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np

_SPEC = importlib.util.spec_from_file_location(
    "ch02_demo_info_theory", Path(__file__).with_name("demo_info_theory.py")
)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


def test_entropy_and_kl_exact() -> None:
    p = np.array([0.5, 0.25, 0.125, 0.125])
    q = np.array([0.25, 0.25, 0.25, 0.25])
    assert np.isclose(_MOD.shannon_entropy(p), 1.75)
    assert np.isclose(_MOD.kl_divergence(p, q), 0.25)
    assert np.isclose(_MOD.kl_divergence(p, p), 0.0)


def test_blahut_arimoto_monotonicity() -> None:
    p = np.array([0.5, 0.25, 0.125, 0.125])
    levels = np.arange(4, dtype=np.float64)
    d_mat = (levels[:, None] - levels[None, :]) ** 2

    d_low_rate, r_low = _MOD.blahut_arimoto_rd(p, d_mat, beta=0.2)
    d_high_rate, r_high = _MOD.blahut_arimoto_rd(p, d_mat, beta=5.0)
    assert r_high > r_low
    assert d_high_rate < d_low_rate
    assert r_high <= _MOD.shannon_entropy(p) + 1e-6
