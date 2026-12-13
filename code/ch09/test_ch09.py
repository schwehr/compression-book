"""Tests for Chapter 9 transforms and lifting demo."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from transforms_demo import (  # noqa: E402
    cdf53_forward_1d,
    cdf53_inverse_1d,
    compare_spectral_klt_vs_dct,
)


def test_cdf53_exact_integer_reversibility() -> None:
    sig = [10, 12, 14, 16, 100, 102, 104, 106]
    s, d = cdf53_forward_1d(sig)
    assert cdf53_inverse_1d(s, d) == sig
    # Linear segments produce exact zero high-pass details inside segments
    assert d[0] == 0 and d[2] == 0


def test_klt_beats_dct_on_nonstationary_spectral_bands() -> None:
    res = compare_spectral_klt_vs_dct()
    assert res["klt_top2_energy_frac"] > 0.99
    assert res["klt_top2_energy_frac"] > res["dct_top2_energy_frac"]
