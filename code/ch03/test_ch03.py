"""Unit tests for Chapter 3 companion code."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np

_SPEC = importlib.util.spec_from_file_location(
    "ch03_demo_analog_cs", Path(__file__).with_name("demo_analog_cs.py")
)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


def test_chirp_and_companding() -> None:
    psl_db, tb = _MOD.chirp_pulse_compression(n_samples=1024, bw_ratio=0.25)
    assert tb == 256.0
    assert psl_db > 12.0

    xs = np.linspace(-1.0, 1.0, 51)
    assert np.allclose(_MOD.mu_law_expand(_MOD.mu_law_compand(xs)), xs, atol=1e-12)


def test_compressed_sensing_exact_recovery() -> None:
    rel_err = _MOD.compressed_sensing_l1_recover(n=128, k=6, m=40, seed=559677208)
    assert rel_err < 1e-6
