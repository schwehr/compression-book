"""Tests for Chapter 32 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simd_rans_and_kernels import (  # noqa: E402
    benchmark_local_simd_deflate,
    build_symbol_table,
    rans_decode_interleaved,
    rans_encode_interleaved,
)


def test_interleaved_rans_8way_roundtrip() -> None:
    freqs, cum, slot = build_symbol_table([60, 20, 12, 8])
    msg = ([0, 1, 0, 2, 3, 0, 1, 0] * 17)[:131]
    states, stream = rans_encode_interleaved(msg, freqs, cum, lanes=8)
    dec = rans_decode_interleaved(states, stream, len(msg), freqs, cum, slot)
    assert dec == msg


def test_local_simd_deflate_variants_roundtrip() -> None:
    rows = benchmark_local_simd_deflate(size_mb=1, repeats=2)
    assert len(rows) == 5
    for r in rows:
        assert r["ratio"] > 1.2
        assert r["dec_mb_s"] > 50.0
