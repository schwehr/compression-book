"""Tests for Chapter 18 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ccsds123_and_baq import ccsds123_predict_quantize_cube, simulate_sar_baq_vs_fdbaq  # noqa: E402


def test_ccsds123_lossless_and_bounded() -> None:
    zz, yy, xx = np.mgrid[0:6, 0:16, 0:16]
    cube = np.round((500.0 + 80.0 * np.sin(xx / 4.0) + 40.0 * np.cos(yy / 5.0)) * (1.0 + 0.1 * zz)).astype(np.uint16)

    hat_0, _, bytes_0 = ccsds123_predict_quantize_cube(cube, abs_err_limit=0)
    assert np.array_equal(cube, hat_0)

    hat_2, _, bytes_2 = ccsds123_predict_quantize_cube(cube, abs_err_limit=2)
    assert int(np.max(np.abs(cube.astype(np.int64) - hat_2))) <= 2
    assert bytes_2 < bytes_0 < cube.nbytes


def test_sar_baq_vs_fdbaq() -> None:
    res = simulate_sar_baq_vs_fdbaq()
    assert res["FDBAQ_2_4bit"]["avg_bits_per_sample"] < res["BAQ_3bit"]["avg_bits_per_sample"]
    # Dynamic allocation achieves higher SQNR on high-RCS targets at lower average bitrate!
    assert res["FDBAQ_2_4bit"]["high_rcs_sqnr_db"] > res["BAQ_3bit"]["high_rcs_sqnr_db"]
