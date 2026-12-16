"""Tests for Chapter 17 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lerc_worked_example import benchmark_lerc_error_sweep, lerc_quantize_block  # noqa: E402


def test_lerc_quantize_block_bounds() -> None:
    patch = np.array(
        [
            [1222.2943, 1228.5000, 1235.1200, 1241.0000],
            [1230.0000, 1245.4000, 1255.8000, -9999.0],
            [1250.2000, 1264.7500, 1273.1000, -9999.0],
            [1268.0000, 1280.8725, -9999.0, -9999.0],
        ],
        dtype=np.float64,
    )
    mask = patch > -9000.0
    rec_001, _, nbits_001, zmin, zmax = lerc_quantize_block(patch, mask, 0.01)
    assert abs(zmin - 1222.2943) < 1e-6
    assert abs(zmax - 1280.8725) < 1e-6
    assert nbits_001 == 12
    assert float(np.max(np.abs(patch[mask] - rec_001[mask]))) <= 0.01
    assert np.all(np.isnan(rec_001[~mask]))

    rec_10, _, nbits_10, _, _ = lerc_quantize_block(patch, mask, 1.0)
    assert nbits_10 == 5
    assert float(np.max(np.abs(patch[mask] - rec_10[mask]))) <= 1.0


def test_imagecodecs_lerc_sweep() -> None:
    yy, xx = np.mgrid[0:128, 0:128]
    dem = (500.0 + 50.0 * np.sin(xx / 16.0) + 0.25 * yy).astype(np.float32)
    mask = (xx + yy) > 40
    dem[~mask] = -9999.0
    rows = benchmark_lerc_error_sweep(dem, mask, errors=(0.0, 0.01, 1.0))
    for r in rows:
        assert r["bound_respected"] is True
        assert r["mask_preserved"] is True
    assert rows[2]["lerc_bytes"] < rows[0]["lerc_bytes"]


def test_num_bits_covers_largest_quantized_index() -> None:
    """NumBits = bit length of floor(n_steps + 0.5), the largest index Lerc2 can emit."""
    mask = np.ones(2, dtype=bool)
    # (z_max - z_min, MaxZError, expected largest index, expected NumBits)
    cases = [
        (7.2, 1.0, 4, 3),  # n_steps = 3.6: floor(3.6) + 1 = 4 would give 2 bits, too few for index 4
        (7.0, 1.0, 4, 3),  # n_steps = 3.5 rounds up to 4
        (6.8, 1.0, 3, 2),  # n_steps = 3.4 rounds down to 3
        (1.2, 1.0, 1, 1),  # n_steps = 0.6 rounds up to 1
        (0.8, 1.0, 0, 0),  # n_steps = 0.4: every index is 0, Lerc2's constant-block case
        (31.0, 0.5, 31, 5),
        (32.0, 0.5, 32, 6),
    ]
    for span, tol, want_max, want_bits in cases:
        _, q, nbits, _, _ = lerc_quantize_block(np.array([10.0, 10.0 + span]), mask, tol)
        assert int(q.max()) == want_max, (span, tol)
        assert nbits == want_bits, (span, tol)
        assert int(q.max()).bit_length() <= nbits
