"""Tests for Chapter 20 companion demo."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chunk_amplification_demo import chunk_amplification, zarr_v3_sharding_roundtrip  # noqa: E402


def test_chunk_amplification_math() -> None:
    slab_xy = chunk_amplification((512, 512, 512), (1, 512, 512), (1, 512, 512))
    slab_t = chunk_amplification((512, 512, 512), (1, 512, 512), (512, 1, 1))
    cubic_xy = chunk_amplification((512, 512, 512), (64, 64, 64), (1, 512, 512))
    cubic_t = chunk_amplification((512, 512, 512), (64, 64, 64), (512, 1, 1))

    assert slab_xy["read_amp"] == 1.0
    assert slab_t["read_amp"] == 512.0 * 512.0  # 262,144x amplification
    assert cubic_xy["read_amp"] == 64.0
    assert cubic_t["read_amp"] == 64.0 * 64.0  # 4,096x amplification


def test_zarr_v3_sharding_roundtrip(tmp_path: Path) -> None:
    stats = zarr_v3_sharding_roundtrip(tmp_path)
    assert stats["inner_chunks_per_shard"] == 8
    assert stats["expected_index_bytes"] == 132
    assert stats["first_inner_nbytes"] > 0
