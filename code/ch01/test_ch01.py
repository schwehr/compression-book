"""Unit tests for Chapter 1 companion code."""

from __future__ import annotations

import importlib.util
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "ch01_demo_redundancy", Path(__file__).with_name("demo_redundancy.py")
)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


def test_redundancy_ordering() -> None:
    patches = _MOD.build_diagnostic_patches(size=64)
    stats = _MOD.measure_zlib_ratios(patches)

    # Structured checkerboard and ramp must compress substantially
    assert stats["checkerboard"][2] > 10.0
    assert stats["smooth_ramp"][2] > 5.0

    # Uniform random noise cannot shrink under lossless zlib
    raw_b, comp_b, ratio = stats["uniform_noise"]
    assert comp_b >= raw_b
    assert ratio <= 1.0
