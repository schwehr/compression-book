"""Unit tests for Chapter 4 companion code."""

from __future__ import annotations

import importlib.util
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "ch04_demo_representation", Path(__file__).with_name("demo_representation.py")
)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


def test_float32_dissection_patterns() -> None:
    pos_zero = _MOD.dissect_float32(0.0)
    neg_zero = _MOD.dissect_float32(-0.0)
    assert pos_zero["hex"] == "0x00000000"
    assert neg_zero["hex"] == "0x80000000"
    assert pos_zero["sign"] == 0 and neg_zero["sign"] == 1

    sub = _MOD.dissect_float32(1e-40)
    assert sub["exponent"] == 0 and sub["mantissa"] != 0

    nan_info = _MOD.dissect_float32(float("nan"))
    assert nan_info["exponent"] == 255 and nan_info["mantissa"] != 0


def test_rct_exact_roundtrip() -> None:
    for rgb in [(210, 185, 92), (0, 255, 128), (255, 0, 255), (17, 17, 17)]:
        y, u, v = _MOD.rct_forward(*rgb)
        assert _MOD.rct_inverse(y, u, v) == rgb


def test_morton_and_shuffle() -> None:
    assert [_MOD.morton_encode_2d(x, y) for y in range(2) for x in range(2)] == [0, 1, 2, 3]
    c_raw, c_shuf = _MOD.byte_shuffle_zlib_gain(size=128)
    assert c_shuf < c_raw
