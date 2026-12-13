"""Unit tests for Chapter 11 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hvs_metrics_demo import chroma_subsampling_text_bleed, patch_ssim  # noqa: E402


def test_patch_ssim_properties() -> None:
    ref = np.array([[40, 80, 120], [40, 80, 120], [40, 80, 120]], dtype=np.float64)
    identical = patch_ssim(ref, ref)
    shifted = patch_ssim(ref, ref + 25.0)
    inverted = patch_ssim(ref, 160.0 - ref)

    assert identical["ssim"] == 1.0
    assert shifted["c"] > 0.999 and shifted["s"] > 0.999
    assert shifted["ssim"] > 0.95
    assert inverted["s"] < -0.95


def test_420_text_bleed_worse_than_444() -> None:
    res = chroma_subsampling_text_bleed()
    assert res["jpeg_420_linf"] > res["jpeg_444_linf"]
    assert res["jpeg_420_line_red_mean"] < res["jpeg_444_line_red_mean"]
