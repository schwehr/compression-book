"""Tests for Chapter 34 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from line_buffer_dwt import (  # noqa: E402
    full_frame_cdf53_2d,
    line_buffer_memory_ratio,
    streaming_linebuf_cdf53_2d,
)


def test_streaming_linebuf_bit_exact_even_and_odd_shapes() -> None:
    rng = np.random.default_rng(123)
    for shape in [(8, 8), (16, 20), (17, 19), (33, 24), (64, 64)]:
        img = rng.integers(-2048, 2048, size=shape, dtype=np.int64)
        ref = full_frame_cdf53_2d(img)
        streamed, peak_lines = streaming_linebuf_cdf53_2d(img)
        assert peak_lines == 4
        assert np.array_equal(ref, streamed), f"Mismatch on shape {shape}"


def test_line_buffer_memory_reduction() -> None:
    stats = line_buffer_memory_ratio(width=4096, height=4096, lines_buffered=4, bytes_per_coeff=4)
    assert abs(stats["bram_kib"] - 64.0) < 1e-6
    assert abs(stats["dram_mib"] - 64.0) < 1e-6
    assert abs(stats["reduction_factor"] - 1024.0) < 1e-6
