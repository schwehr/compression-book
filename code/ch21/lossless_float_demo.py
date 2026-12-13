"""Chapter 21 companion demo: IEEE-754 bit-plane entropy and lossless float codecs."""

from __future__ import annotations

import zlib

import blosc2
import imagecodecs
import numpy as np
import pcodec


def bitplane_shannon_entropy(arr: np.ndarray) -> list[float]:
    """Compute per-bit Shannon entropy (0..1 bits) from MSB (bit 31) to LSB (bit 0) for float32."""
    u = arr.astype(np.float32, copy=False).view(np.uint32).ravel()
    n = u.size
    entropies: list[float] = []
    for bit in range(31, -1, -1):
        ones = int(np.count_nonzero((u >> bit) & 1))
        p = ones / n
        if p == 0.0 or p == 1.0:
            entropies.append(0.0)
        else:
            entropies.append(-(p * np.log2(p) + (1.0 - p) * np.log2(1.0 - p)))
    return entropies


def benchmark_lossless_float32(arr: np.ndarray) -> dict[str, dict[str, float]]:
    """Compare lossless compression ratios and bits/value on a float32 array."""
    raw = arr.tobytes()
    n_vals = arr.size
    results: dict[str, bytes] = {
        "zlib_raw": zlib.compress(raw, level=6),
        "zstd_raw": imagecodecs.zstd_encode(raw, level=3),
        "blosc2_shuffle_zstd": blosc2.compress2(
            arr, typesize=4, clevel=5, filters=[blosc2.Filter.SHUFFLE], codec=blosc2.Codec.ZSTD
        ),
        "blosc2_bitshuffle_zstd": blosc2.compress2(
            arr, typesize=4, clevel=5, filters=[blosc2.Filter.BITSHUFFLE], codec=blosc2.Codec.ZSTD
        ),
        "bitshuffle_lz4": imagecodecs.lz4_encode(imagecodecs.bitshuffle_encode(arr).tobytes()),
        "pcodec": pcodec.standalone.simple_compress(arr.ravel(), pcodec.ChunkConfig()),
    }

    assert np.frombuffer(zlib.decompress(results["zlib_raw"]), dtype=np.float32).reshape(arr.shape).tobytes() == raw
    assert imagecodecs.zstd_decode(results["zstd_raw"]) == raw
    assert blosc2.decompress2(results["blosc2_bitshuffle_zstd"]) == raw
    bs_raw = imagecodecs.lz4_decode(results["bitshuffle_lz4"], out=len(raw))
    bs_arr = np.frombuffer(bs_raw, dtype=arr.dtype).reshape(arr.shape)
    bs_out = np.empty_like(arr)
    imagecodecs.bitshuffle_decode(bs_arr, itemsize=4, out=bs_out)
    assert np.array_equal(bs_out, arr)
    assert np.array_equal(pcodec.standalone.simple_decompress(results["pcodec"]), arr.ravel())

    summary: dict[str, dict[str, float]] = {}
    for name, payload in results.items():
        summary[name] = {
            "bytes": float(len(payload)),
            "ratio": len(raw) / len(payload),
            "bpv": (len(payload) * 8.0) / n_vals,
        }
    return summary


if __name__ == "__main__":
    rng = np.random.default_rng(559677208)
    smooth_field = (14.5 + 0.4 * np.sin(np.linspace(0, 8 * np.pi, 32768))).astype(np.float32)
    decimal_field = np.round(smooth_field, 2).astype(np.float32)
    noise_field = rng.normal(0.0, 1.0, size=32768).astype(np.float32)
    print("Smooth field bit-plane entropies [MSB..LSB] first 12:", [round(x, 3) for x in bitplane_shannon_entropy(smooth_field)[:12]])
    print("Smooth field lossless:", benchmark_lossless_float32(smooth_field))
    print("Decimal field lossless:", benchmark_lossless_float32(decimal_field))
    print("Noise field lossless:", benchmark_lossless_float32(noise_field))
