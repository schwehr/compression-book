"""Deterministic unit tests for Chapter 43 companion demonstrations."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_SCRIPT = Path(__file__).with_name("neural_vs_classical_demo.py")
_SPEC = importlib.util.spec_from_file_location("neural_vs_classical_demo", _SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MOD
_SPEC.loader.exec_module(_MOD)


def test_hyperprior_reduces_total_bitrate() -> None:
    res = _MOD.simulate_hyperprior_rate(n=128, block=8, seed=43)
    assert res.total_hyper_bits_per_sample < res.global_bits_per_sample


def test_generative_synthesis_worsens_rmse_and_invents_extrema() -> None:
    res = _MOD.demonstrate_hallucination_hazard(n=64, seed=43)
    assert res.synth_rmse > res.mmse_rmse
    assert res.synth_extra_extrema > res.mmse_extra_extrema


def test_tiny_siren_fits_and_survives_int8_quantization() -> None:
    res = _MOD.fit_tiny_siren_1d(num_samples=1024, hidden=16, steps=400, seed=43)
    assert res.fp32_rmse < 0.05
    assert res.int8_rmse < 0.08
    assert res.int8_bytes_per_sample < 0.5
