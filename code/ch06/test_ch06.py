"""Tests for Chapter 6 entropy coding demo."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from entropy_coders_demo import (  # noqa: E402
    arith_interval_abac,
    canonical_huffman_codes,
    golomb_rice_decode_signed,
    golomb_rice_encode_signed,
    rans_decode,
    rans_encode,
)


def test_huffman_abac() -> None:
    codes = canonical_huffman_codes(Counter("ABAC"))
    assert codes["A"] == "0"
    assert len(codes["B"]) == 2 and len(codes["C"]) == 2
    assert sum(len(codes[ch]) for ch in "ABAC") == 6
    assert arith_interval_abac() == (304, 320)


def test_golomb_rice_roundtrip() -> None:
    vals = [0, -1, 1, -2, 3, -7, 12]
    bits = golomb_rice_encode_signed(vals, k=2)
    assert golomb_rice_decode_signed(bits, k=2, count=len(vals)) == vals


def test_rans_roundtrip() -> None:
    freq = {"A": 4, "B": 2, "C": 2}
    msg = list("ABACABAAABCA")
    st, bs = rans_encode(msg, freq, m_pow=3)
    assert rans_decode(st, bs, len(msg), freq, m_pow=3) == msg
