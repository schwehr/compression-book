"""Companion code for Chapter 30: Deep-space links, LTO-9 streaming, and memory-wall models."""

from __future__ import annotations

import math
import time

import blosc2
import numpy as np


def deep_space_compression_gain_db(ratio: float) -> float:
    """Return effective RF link-margin gain (dB) from lossless/source compression ratio R."""
    if ratio <= 0.0:
        raise ValueError("Compression ratio must be positive.")
    return 10.0 * math.log10(ratio)


def lto9_tape_streaming_state(
    host_rate_mb_s: float,
    hardware_comp_ratio: float,
    min_stream_mb_s: float = 180.0,
    max_native_mb_s: float = 400.0,
) -> dict[str, float | str]:
    """Model LTO-9 physical tape write demand (Literature-Synthesized LTO-9 bounds).

    Note: Hardware compression reduces physical bytes reaching the write head to
    `host_rate_mb_s / hardware_comp_ratio`. If that drops below `min_stream_mb_s`,
    the drive must decelerate/backhitch ('shoe-shine') unless buffered by staging.
    """
    physical_tape_mb_s = host_rate_mb_s / max(hardware_comp_ratio, 1.0)
    if physical_tape_mb_s < min_stream_mb_s:
        state = "shoe_shining_risk"
    elif physical_tape_mb_s <= max_native_mb_s:
        state = "steady_streaming"
    else:
        state = "host_throttled_by_drive"
    return {
        "host_rate_mb_s": host_rate_mb_s,
        "hardware_comp_ratio": hardware_comp_ratio,
        "physical_tape_mb_s": physical_tape_mb_s,
        "state": state,
    }


def memory_wall_effective_bandwidth_gb_s(
    ratio: float, dram_bw_gb_s: float, decode_bw_gb_s: float
) -> float:
    """Compute effective uncompressed GB/s delivered to compute from compressed DRAM storage."""
    if ratio <= 0.0 or dram_bw_gb_s <= 0.0 or decode_bw_gb_s <= 0.0:
        raise ValueError("All bandwidths and ratios must be positive.")
    time_per_gb = 1.0 / (ratio * dram_bw_gb_s) + 1.0 / decode_bw_gb_s
    return 1.0 / time_per_gb


def measure_local_blosc2_lz4_throughput(size_mb: int = 8) -> dict[str, float]:
    """Measure local CPU Blosc2 (LZ4 + SHUFFLE) compression ratio and decode GB/s."""
    n = (size_mb * 1024 * 1024) // 4
    x = np.linspace(0.0, 100.0, n, dtype=np.float32)
    arr = (1000.0 + 50.0 * np.sin(x)).astype(np.float32)
    raw = arr.tobytes()

    t0 = time.perf_counter()
    comp = blosc2.compress(raw, typesize=4, clevel=5, filter=blosc2.Filter.SHUFFLE, codec=blosc2.Codec.LZ4)
    t1 = time.perf_counter()
    dec = blosc2.decompress(comp)
    t2 = time.perf_counter()
    assert len(dec) == len(raw)

    gb = len(raw) / 1e9
    return {
        "raw_bytes": float(len(raw)),
        "comp_bytes": float(len(comp)),
        "ratio": float(len(raw) / len(comp)),
        "enc_gb_s": float(gb / max(t1 - t0, 1e-9)),
        "dec_gb_s": float(gb / max(t2 - t1, 1e-9)),
    }


if __name__ == "__main__":
    print("2:1 link gain (dB):", round(deep_space_compression_gain_db(2.0), 3))
    print("LTO-9 raw 2.5:1 from 250 MB/s NAS:", lto9_tape_streaming_state(250.0, 2.5))
    print("LTO-9 pre-compressed 1:1 from 250 MB/s NAS:", lto9_tape_streaming_state(250.0, 1.0))
    b = measure_local_blosc2_lz4_throughput(8)
    print("Local Blosc2 LZ4+Shuffle:", b)
    eff = memory_wall_effective_bandwidth_gb_s(b["ratio"], dram_bw_gb_s=50.0, decode_bw_gb_s=b["dec_gb_s"])
    print(f"Effective BW at 50 GB/s DRAM & measured decode ({b['dec_gb_s']:.2f} GB/s): {eff:.2f} GB/s")
