"""Unit tests for Chapter 15 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dct_and_chroma_demo import (  # noqa: E402
    dct_quantize_8x8,
    jxl_lossless_jpeg_transcode_demo,
    openexr_pxr24_vs_piz_float32,
)


def test_dct_quantize_sparsity() -> None:
    y, x = np.mgrid[0:8, 0:8]
    patch = np.clip(60 + 16 * x + 8 * y, 0, 255).astype(np.uint8)
    q_coeffs, _rec, rmse = dct_quantize_8x8(patch)
    assert int(np.count_nonzero(q_coeffs)) < 20
    assert rmse < 5.0


def test_openexr_pxr24_is_lossy_on_float32() -> None:
    res = openexr_pxr24_vs_piz_float32()
    assert res["piz_linf"] == 0.0
    assert res["pxr24_linf"] > 0.0


def test_jxl_jpeg_transcode_shrinks_losslessly() -> None:
    res = jxl_lossless_jpeg_transcode_demo()
    assert res["jxl_recompressed_bytes"] < res["jpeg_bytes"]
