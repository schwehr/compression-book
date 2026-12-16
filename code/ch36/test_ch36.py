"""Tests for Chapter 36 safe header preflight and decompression-bomb guards."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import safe_parser_demo as demo  # noqa: E402


def test_uint32_overflow_wraparound() -> None:
    exact, wrapped = demo.uint32_overflow_bytes(65536, 65537, 4)
    assert exact == 17_180_131_328
    assert wrapped == 262_144


def test_png_header_bomb_preflight_blocks_allocation() -> None:
    hdr = demo.build_minimal_png_header(100_000, 100_000)
    info = demo.inspect_png_header(hdr)
    assert info.uncompressed_bytes == 40_000_000_000

    png_bytes = demo.make_constant_png(512, 512)
    assert demo.safe_open_png_budgeted(png_bytes, max_pixels=300_000) == (512, 512)
    with pytest.raises(MemoryError):
        demo.safe_open_png_budgeted(png_bytes, max_pixels=100_000)


def test_bounded_inflate_stops_bomb() -> None:
    compressed = demo.zlib.compress(b"\x00" * 131_072, level=9)
    assert len(demo.safe_inflate_bounded(compressed, 200_000)) == 131_072
    with pytest.raises(MemoryError):
        demo.safe_inflate_bounded(compressed, 4_096)
