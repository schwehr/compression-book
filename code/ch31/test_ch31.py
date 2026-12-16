"""Tests for Chapter 31 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cloud_range_demo import analytical_cloud_ttfb_ms, measure_cloud_http_range_reads  # noqa: E402


def test_cloud_http_range_comparisons(tmp_path: Path) -> None:
    rows = {(r["store"], r["query"]): r for r in measure_cloud_http_range_reads(tmp_path)}
    striped_ov = rows[("Striped TIFF (no overviews)", "overview_8x")]
    cog_ov = rows[("COG (256x256 + overviews)", "overview_8x")]
    cog_crop = rows[("COG (256x256 + overviews)", "crop_256")]
    zv2_drill = rows[("Zarr v2 unsharded (16^3 chunks)", "time_drill_4chunks")]
    zv3_drill = rows[("Zarr v3 sharded (64^3 shard / 16^3)", "time_drill_4chunks")]

    assert cog_ov["bytes_sent"] < striped_ov["bytes_sent"] * 0.05
    assert cog_crop["http_gets"] <= 6
    assert zv3_drill["bytes_sent"] > 0
    assert zv2_drill["http_gets"] >= 4
    assert analytical_cloud_ttfb_ms(2, 100_000, ttfb_ms=40.0) < analytical_cloud_ttfb_ms(10, 100_000, ttfb_ms=40.0)
