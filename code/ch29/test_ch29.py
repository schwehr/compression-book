"""Tests for Chapter 29 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from subset_amplification_demo import (  # noqa: E402
    measure_2d_roi_amplification,
    measure_3d_zarr_amplification,
)


def test_2d_roi_amplification_ordering(tmp_path: Path) -> None:
    rows = {f"{r['format']}:{r['query']}": r for r in measure_2d_roi_amplification(tmp_path)}
    full_strip = rows["TIFF full-strip (2048x2048):aligned_256x256"]
    tiled_aligned = rows["TIFF tiled (256x256):aligned_256x256"]
    tiled_straddled = rows["TIFF tiled (256x256):straddled_256x256"]
    cog_ov = rows["COG (256x256 + overviews):overview_8x (256x256)"]

    assert full_strip["decode_amp"] == 64.0
    assert tiled_aligned["decode_amp"] == 1.0
    assert tiled_straddled["decode_amp"] == 4.0
    assert tiled_aligned["bytes_read"] < tiled_straddled["bytes_read"] < full_strip["bytes_read"]
    assert cog_ov["decode_amp"] == 1.0


def test_3d_zarr_amplification_and_sharding(tmp_path: Path) -> None:
    rows = measure_3d_zarr_amplification(tmp_path)
    by_key = {(r["layout"], r["query"]): r for r in rows}

    xy_slab_drill = by_key[("Zarr v2 XY-slab (1,64,64)", "1d_time_drill")]
    iso_drill = by_key[("Zarr v2 isotropic (16,16,16)", "1d_time_drill")]
    sharded_drill = by_key[("Zarr v3 sharded (64^3 shard / 16^3 chunk)", "1d_time_drill")]

    assert xy_slab_drill["decode_amp"] == 4096.0
    assert iso_drill["decode_amp"] < xy_slab_drill["decode_amp"]
    assert sharded_drill["decode_amp"] == iso_drill["decode_amp"]
    assert sharded_drill["chunk_files"] == 2
    assert iso_drill["chunk_files"] == 128
