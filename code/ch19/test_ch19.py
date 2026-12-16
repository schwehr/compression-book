"""Tests for Chapter 19 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialized_domains_demo import (  # noqa: E402
    bc1_encode_decode_4x4,
    fits_dither_photometry_demo,
    sequence_correlation_zstd_sweep,
)


def test_fits_dither_and_tiled_sizes() -> None:
    res = fits_dither_photometry_demo()
    assert res["fits_gzip2_bytes"] < res["fits_gzip1_bytes"] < res["raw_int16_bytes"]
    assert res["fits_rice1_bytes"] < res["raw_int16_bytes"]
    assert res["raw_flux"] > 200.0


def test_fits_whole_file_and_pcount_heap_sizes() -> None:
    res = fits_dither_photometry_demo()
    assert res["raw_int16_bytes"] == 32768
    # Whole-file sizes are multiples of the 2,880-byte FITS block.
    assert (res["fits_rice1_bytes"], res["fits_gzip2_bytes"], res["fits_gzip1_bytes"]) == (17280, 23040, 25920)
    # PCOUNT (compressed heap) sizes. RICE_1 is astropy's bundled coder; the two GZIP sizes also
    # depend on the zlib build behind Python's zlib module (measured with astropy 8.0.3).
    assert res["fits_rice1_heap_bytes"] == 10109
    assert res["fits_gzip2_heap_bytes"] == 14351
    assert res["fits_gzip1_heap_bytes"] == 18783
    for kind in ("rice1", "gzip1", "gzip2"):
        assert res[f"fits_{kind}_heap_bytes"] < res[f"fits_{kind}_bytes"]


def test_bc1_smooth_vs_multicolor_edge() -> None:
    smooth = np.zeros((4, 4, 3), dtype=np.uint8)
    for y in range(4):
        for x in range(4):
            t = (x + y) / 6.0
            smooth[y, x] = [int(120 + 24 * t), int(140 + 18 * t), int(160 + 12 * t)]
    edge = np.zeros((4, 4, 3), dtype=np.uint8)
    edge[:, :2] = [255, 255, 255]
    edge[:, 2:] = [20, 40, 220]
    edge[0, 3] = [240, 30, 30]

    _, rmse_smooth = bc1_encode_decode_4x4(smooth)
    _, rmse_edge = bc1_encode_decode_4x4(edge)
    assert rmse_smooth < 5.0
    assert rmse_edge > rmse_smooth


def test_sequence_correlation_crossover() -> None:
    rows = sequence_correlation_zstd_sweep()
    # At rho=0.99 temporal delta beats raw 3D ZSTD; at rho=0.00 temporal diff increases variance and loses!
    assert rows[0]["inter_delta_zstd_bytes"] < rows[0]["raw_3d_zstd_bytes"]
    assert rows[-1]["inter_delta_zstd_bytes"] > rows[-1]["raw_3d_zstd_bytes"]
