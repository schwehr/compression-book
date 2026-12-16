"""Tests for Chapter 30 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media_models import (  # noqa: E402
    deep_space_compression_gain_db,
    lto9_tape_streaming_state,
    measure_local_blosc2_lz4_throughput,
    memory_wall_effective_bandwidth_gb_s,
)


def test_deep_space_gain() -> None:
    assert abs(deep_space_compression_gain_db(2.0) - 3.0103) < 1e-3
    assert abs(deep_space_compression_gain_db(4.0) - 6.0206) < 1e-3


def test_lto9_streaming_physics() -> None:
    raw_slow = lto9_tape_streaming_state(250.0, 2.5)
    assert raw_slow["physical_tape_mb_s"] == 100.0
    assert raw_slow["state"] == "shoe_shining_risk"

    precomp = lto9_tape_streaming_state(250.0, 1.0)
    assert precomp["physical_tape_mb_s"] == 250.0
    assert precomp["state"] == "steady_streaming"


def test_memory_wall_and_blosc2() -> None:
    b = measure_local_blosc2_lz4_throughput(2)
    assert b["ratio"] > 1.2
    assert b["dec_gb_s"] > 0.5
    # With 3:1 compression and 120 GB/s parallel decode over 50 GB/s DRAM, effective BW beats 50 GB/s!
    eff = memory_wall_effective_bandwidth_gb_s(ratio=3.0, dram_bw_gb_s=50.0, decode_bw_gb_s=120.0)
    assert eff > 50.0
