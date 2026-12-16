"""Companion code for Chapter 33: GPU PCIe crossover, SIMT warp divergence, and BC1 fixed-rate blocks."""

from __future__ import annotations

import numpy as np


def pcie_transfer_crossover_gb_s(pcie_bw_gb_s: float, ratio: float) -> float:
    """Return minimum GPU decode GB/s for compressed H2D + GPU decode to beat raw H2D."""
    if pcie_bw_gb_s <= 0 or ratio <= 1.0:
        raise ValueError("pcie_bw_gb_s must be > 0 and ratio must be > 1.0")
    return pcie_bw_gb_s / (1.0 - 1.0 / ratio)


def pcie_effective_throughput_gb_s(
    pcie_bw_gb_s: float,
    gpu_dec_gb_s: float,
    ratio: float,
    kernel_launch_us: float = 15.0,
    payload_mb: float = 64.0,
    overlapped_streams: bool = False,
) -> float:
    """Compute effective host-to-GPU-VRAM throughput (GB/s) under compressed transfer."""
    raw_gb = payload_mb / 1e3
    t_h2d = raw_gb / (ratio * pcie_bw_gb_s)
    t_dec = (raw_gb / gpu_dec_gb_s) + (kernel_launch_us * 1e-6)
    total_s = max(t_h2d, t_dec) if overlapped_streams else (t_h2d + t_dec)
    return raw_gb / total_s


def simulate_warp_serialization(block_bit_lengths: list[int], warp_size: int = 32) -> dict[str, float]:
    """Measure SIMT warp execution efficiency across 32-thread batches processing variable-length streams."""
    if not block_bit_lengths or warp_size <= 0:
        raise ValueError("Invalid block lengths or warp size")
    useful_work = 0
    total_slots = 0
    for i in range(0, len(block_bit_lengths), warp_size):
        batch = block_bit_lengths[i : i + warp_size]
        max_len = max(batch)
        useful_work += sum(batch)
        total_slots += warp_size * max_len
    efficiency = useful_work / total_slots
    return {
        "blocks": float(len(block_bit_lengths)),
        "avg_bits": useful_work / len(block_bit_lengths),
        "warp_efficiency": efficiency,
        "wasted_fraction": 1.0 - efficiency,
    }


def _pack_rgb565(rgb: np.ndarray) -> int:
    r5 = int(rgb[0]) >> 3
    g6 = int(rgb[1]) >> 2
    b5 = int(rgb[2]) >> 3
    return (r5 << 11) | (g6 << 5) | b5


def _unpack_rgb565(c: int) -> np.ndarray:
    r5 = (c >> 11) & 0x1F
    g6 = (c >> 5) & 0x3F
    b5 = c & 0x1F
    r = (r5 << 3) | (r5 >> 2)
    g = (g6 << 2) | (g6 >> 4)
    b = (b5 << 3) | (b5 >> 2)
    return np.array([r, g, b], dtype=np.uint8)


def bc1_encode_decode_4x4_tile(tile_rgb: np.ndarray) -> tuple[bytes, np.ndarray]:
    """Encode and decode a 4x4x3 uint8 tile into an exact 8-byte (64-bit) BC1/DXT1 hardware block."""
    if tile_rgb.shape != (4, 4, 3) or tile_rgb.dtype != np.uint8:
        raise ValueError("tile_rgb must have shape (4, 4, 3) and dtype uint8")
    flat = tile_rgb.reshape(16, 3).astype(np.float64)
    mean = flat.mean(axis=0)
    centered = flat - mean
    cov = centered.T @ centered
    _, vecs = np.linalg.eigh(cov)
    axis = vecs[:, -1]
    proj = centered @ axis
    c0_raw = np.clip(np.rint(mean + proj.max() * axis), 0, 255).astype(np.uint8)
    c1_raw = np.clip(np.rint(mean + proj.min() * axis), 0, 255).astype(np.uint8)
    c0_16 = _pack_rgb565(c0_raw)
    c1_16 = _pack_rgb565(c1_raw)
    if c0_16 < c1_16:
        c0_16, c1_16 = c1_16, c0_16
    if c0_16 == c1_16:
        c0_16 = min(0xFFFF, c0_16 + 1) if c0_16 < 0xFFFF else c0_16 - 1
        if c0_16 < c1_16:
            c0_16, c1_16 = c1_16, c0_16

    p0 = _unpack_rgb565(c0_16).astype(np.float64)
    p1 = _unpack_rgb565(c1_16).astype(np.float64)
    palette = np.stack(
        [
            p0,
            p1,
            (2.0 * p0 + p1) / 3.0,
            (p0 + 2.0 * p1) / 3.0,
        ]
    )
    dists = np.sum((flat[:, None, :] - palette[None, :, :]) ** 2, axis=2)
    indices = np.argmin(dists, axis=1).astype(np.uint32)
    # Hardware BC1 index mapping: 0->c0, 1->c1, 2->2/3 c0 + 1/3 c1, 3->1/3 c0 + 2/3 c1
    bits = 0
    for i, idx in enumerate(indices):
        bits |= int(idx) << (2 * i)
    block = int.to_bytes(c0_16, 2, "little") + int.to_bytes(c1_16, 2, "little") + int.to_bytes(bits, 4, "little")

    # Decode from the 8-byte block
    dc0 = int.from_bytes(block[0:2], "little")
    dc1 = int.from_bytes(block[2:4], "little")
    dbits = int.from_bytes(block[4:8], "little")
    dp0 = _unpack_rgb565(dc0).astype(np.int32)
    dp1 = _unpack_rgb565(dc1).astype(np.int32)
    dpal = np.stack(
        [
            dp0,
            dp1,
            (2 * dp0 + dp1) // 3,
            (dp0 + 2 * dp1) // 3,
        ]
    ).astype(np.uint8)
    out = np.zeros((16, 3), dtype=np.uint8)
    for i in range(16):
        out[i] = dpal[(dbits >> (2 * i)) & 0x3]
    return block, out.reshape(4, 4, 3)


if __name__ == "__main__":
    pcie4 = 25.0
    print(f"PCIe 4.0 x16 ({pcie4} GB/s), ratio=2.5 crossover B_dec: {pcie_transfer_crossover_gb_s(pcie4, 2.5):.2f} GB/s")
    print(
        f"Sequential 64 MB, B_dec=150 GB/s: {pcie_effective_throughput_gb_s(pcie4, 150.0, 2.5, 15.0, 64.0, False):.2f} GB/s"
    )
    print(
        f"Overlapped 64 MB, B_dec=150 GB/s: {pcie_effective_throughput_gb_s(pcie4, 150.0, 2.5, 15.0, 64.0, True):.2f} GB/s"
    )
    print(
        f"Tiny 4 KiB launch penalty (15 us): {pcie_effective_throughput_gb_s(pcie4, 150.0, 2.5, 15.0, 0.004, False):.3f} GB/s"
    )
    rng = np.random.default_rng(33)
    var_lengths = rng.integers(80, 960, size=1024).tolist()
    fixed_lengths = [256] * 1024
    print("Variable warp efficiency:", simulate_warp_serialization(var_lengths))
    print("Fixed-rate warp efficiency:", simulate_warp_serialization(fixed_lengths))
    yy, xx = np.mgrid[0:4, 0:4]
    base = 35 + 16 * xx + 12 * yy
    tile = np.stack([base + 15, base, np.clip(base - 15, 0, 255)], axis=-1).astype(np.uint8)
    blk, dec = bc1_encode_decode_4x4_tile(tile)
    rmse = float(np.sqrt(np.mean((tile.astype(np.float64) - dec.astype(np.float64)) ** 2)))
    print(f"BC1 4x4 RGB tile: 48 bytes -> {len(blk)} bytes (6.0x fixed), RMSE={rmse:.2f} DN")
