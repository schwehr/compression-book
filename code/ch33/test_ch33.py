"""Tests for Chapter 33 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gpu_crossover_and_warp import (  # noqa: E402
    bc1_encode_decode_4x4_tile,
    pcie_effective_throughput_gb_s,
    pcie_transfer_crossover_gb_s,
    simulate_warp_serialization,
)


def test_pcie_crossover_and_overlap() -> None:
    thresh = pcie_transfer_crossover_gb_s(25.0, 2.5)
    assert abs(thresh - 41.6666667) < 1e-4
    eff_seq = pcie_effective_throughput_gb_s(25.0, 150.0, 2.5, 15.0, 64.0, False)
    eff_ovl = pcie_effective_throughput_gb_s(25.0, 150.0, 2.5, 15.0, 64.0, True)
    assert eff_seq > 25.0
    assert eff_ovl > eff_seq
    tiny = pcie_effective_throughput_gb_s(25.0, 150.0, 2.5, 15.0, 0.004, False)
    assert tiny < 1.0


def test_warp_serialization_efficiency() -> None:
    fixed = simulate_warp_serialization([128] * 128)
    assert fixed["warp_efficiency"] == 1.0
    rng = np.random.default_rng(7)
    var = simulate_warp_serialization(rng.integers(64, 512, size=128).tolist())
    assert 0.4 < var["warp_efficiency"] < 0.85


def test_bc1_fixed_64bit_block() -> None:
    yy, xx = np.mgrid[0:4, 0:4]
    base = 35 + 16 * xx + 12 * yy
    tile = np.stack([base + 15, base, np.clip(base - 15, 0, 255)], axis=-1).astype(np.uint8)
    blk, dec = bc1_encode_decode_4x4_tile(tile)
    assert len(blk) == 8
    assert dec.shape == (4, 4, 3)
    rmse = float(np.sqrt(np.mean((tile.astype(np.float64) - dec.astype(np.float64)) ** 2)))
    assert rmse < 15.0
