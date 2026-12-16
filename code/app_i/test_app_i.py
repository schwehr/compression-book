"""Tests for Appendix I executable cookbook recipes."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cookbook_recipes import (  # noqa: E402
    recipe_cog_lerc_zstd,
    recipe_fits_compressed_cube,
    recipe_geotiff_float32_zstd_predictor3,
    recipe_hdf5_blosc2_bitshuffle,
    recipe_jpeg_to_jxl_lossless_transcode,
    recipe_safe_bounded_header_check,
    recipe_zarr_v3_sharded_cube,
)


def test_all_appendix_i_recipes(tmp_path: Path) -> None:
    r1 = recipe_geotiff_float32_zstd_predictor3(tmp_path)
    assert r1["lossless"] is True and r1["ratio"] > 1.5

    r2 = recipe_cog_lerc_zstd(tmp_path, max_z_error=0.05)
    assert r2["max_abs_err"] <= 0.05 + 1e-4 and r2["overviews"] >= 1

    r3 = recipe_zarr_v3_sharded_cube(tmp_path)
    assert r3["exact"] is True and r3["shard_files"] == 1

    r4 = recipe_hdf5_blosc2_bitshuffle(tmp_path)
    assert r4["blosc2_ratio"] > 1.3 and r4["bitshuffle_ratio"] > 1.3

    r5 = recipe_jpeg_to_jxl_lossless_transcode()
    assert r5["bit_exact_jpg"] is True and r5["jxl_bytes"] < r5["jpg_bytes"]

    r6 = recipe_safe_bounded_header_check(tmp_path)
    assert r6["bomb_rejected"] is True and r6["safe_meta"]["width"] == 256

    r7 = recipe_fits_compressed_cube(tmp_path)
    assert r7["exact"] is True and r7["ratio"] > 2.0
