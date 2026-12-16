"""Unit tests for Chapter 24 corpus design demonstrations."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from corpus_audit_demo import (
    chroma_trap_comparison,
    float_predictor_probe,
    layout_summary,
    tile_size_sweep,
    verify_order_independence,
)


def test_layout_and_rng_order_independence() -> None:
    full = layout_summary(1024)
    assert full["aligned_dims"] == [6848, 19232]
    assert full["total_panels"] == 101
    assert full["original_panels"] == 83
    assert full["extended_panels"] == 18

    small = layout_summary(256)
    assert small["aligned_dims"] == [2240, 6176]

    rng_check = verify_order_independence(panel_px=64)
    assert all(rec["order_invariant"] for rec in rng_check.values())


def test_chroma_subsampling_trap_and_predictor_probe() -> None:
    chroma = chroma_trap_comparison(panel_px=64, quality=90)
    # 4:2:0 collapses sharply on isoluminant red/cyan edges compared with natural imagery
    assert chroma["img_cat"]["jpeg_420"]["psnr_db"] > 30.0
    assert chroma["stress_chroma_subpixel"]["jpeg_420"]["psnr_db"] < 20.0
    assert chroma["stress_chroma_subpixel"]["jpeg_444"]["psnr_db"] > chroma["stress_chroma_subpixel"]["jpeg_420"]["psnr_db"] + 15.0

    pred = float_predictor_probe(panel_px=64)
    assert pred["quant_poly_linear_quad"]["ratio_pred3"] > pred["quant_poly_linear_quad"]["ratio_raw"] * 2.0
    assert pred["quant_ieee754_subnormal"]["ratio_pred3"] > pred["quant_ieee754_subnormal"]["ratio_raw"]
    assert pred["noise_gaussian"]["ratio_pred3"] < 1.15

    sweep = tile_size_sweep((64, 256, 1024))
    assert sweep[-1]["bpp"] < sweep[0]["bpp"]
