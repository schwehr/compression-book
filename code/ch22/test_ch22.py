"""Tests for Chapter 22 companion demo."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from error_bounded_demo import (  # noqa: E402
    bitround_ieee754,
    evaluate_error_bounded_codecs,
    make_advected_vortex_cube,
)


def test_strict_linf_bounds() -> None:
    cube = make_advected_vortex_cube((16, 16, 16))
    tol = 1e-3
    res = evaluate_error_bounded_codecs(cube, tol=tol)
    assert res["zfp_acc"]["max_err"] <= tol
    assert res["sz3_abs"]["max_err"] <= tol
    assert res["sperr_pwe"]["max_err"] <= tol
    assert res["zfp_rate4"]["ratio"] > 6.0  # ~8x minus small ZFP header


def test_bitround_trailing_zeros() -> None:
    x = np.linspace(1.0, 100.0, 256, dtype=np.float32)
    r = bitround_ieee754(x, keepbits=10)
    mask = np.uint32((1 << (23 - 10)) - 1)
    assert np.all((r.view(np.uint32) & mask) == 0)
