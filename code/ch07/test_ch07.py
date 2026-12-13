"""Tests for Chapter 7 dictionary and context-transform demo."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dictionary_bwt_demo import (  # noqa: E402
    bwt_mtf_decode,
    bwt_mtf_encode,
    demo_2d_vertical_lz_trap,
    lz77_tokenize,
    lzw_encode_trace,
)


def test_lz77_and_lzw() -> None:
    toks = lz77_tokenize(b"ABABABABC")
    assert len(toks) < len(b"ABABABABC")
    codes = lzw_encode_trace(list(b"ABABAB"))
    assert codes == [65, 66, 256, 256]


def test_bwt_mtf_roundtrip() -> None:
    msg = b"BANANA_BANDANA"
    mtf, idx = bwt_mtf_encode(msg)
    assert bwt_mtf_decode(mtf, idx) == msg


def test_2d_vertical_lz_trap() -> None:
    res = demo_2d_vertical_lz_trap()
    assert res["zstd_up_predicted_bytes"] < res["zstd_raw_bytes"]
