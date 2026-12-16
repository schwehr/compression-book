"""Pure-NumPy compressed-domain analytics demonstration for Chapter 44.

Implements a minimal deterministic tiled float32 block-compressed format storing
per-tile summary headers (min, max, quantized mean, quantization step, payload length)
alongside 8-bit/16-bit uniform quantized block payloads:
1. Threshold exceedance counting (`>= threshold`) without full decompression: prunes
   tiles wholly above or below threshold purely from headers, decoding only straddling tiles.
2. Transform-domain DC average equivalence: verifies that extracting block means directly
   from the orthonormal 2D DCT DC coefficient matches spatial averaging up to machine precision.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

import numpy as np
from scipy.fft import dctn

TILE_HEADER_FMT = "<ffffI"  # min_val, max_val, mean_val, step, payload_bytes
TILE_HEADER_SIZE = struct.calcsize(TILE_HEADER_FMT)


@dataclass(frozen=True)
class ThresholdQueryStats:
    """Performance and exactness counters for header-pruned threshold counting."""

    total_tiles: int
    pruned_below_tiles: int
    pruned_above_tiles: int
    decoded_boundary_tiles: int
    count_exceeding_compressed_domain: int
    count_exceeding_full_decode: int
    bytes_read_pruned: int
    bytes_read_full: int


def encode_tiled_blocks(arr: np.ndarray, tile_size: int = 16, n_levels: int = 65535) -> bytes:
    """Encode a 2D float32 array into self-describing summary-headed tiles."""
    h, w = arr.shape
    if h % tile_size != 0 or w % tile_size != 0:
        raise ValueError("Array dimensions must be multiples of tile_size")

    chunks: list[bytes] = [struct.pack("<III", h, w, tile_size)]
    for r0 in range(0, h, tile_size):
        for c0 in range(0, w, tile_size):
            tile = arr[r0 : r0 + tile_size, c0 : c0 + tile_size].astype(np.float32)
            t_min = float(np.min(tile))
            t_max = float(np.max(tile))
            span = t_max - t_min
            step = span / n_levels if span > 0.0 else 0.0
            if step > 0.0:
                t_min_f = np.float32(t_min)
                step_f = np.float32(step)
                q = np.rint((tile - t_min_f) / step_f).astype(np.uint16)
                recon = t_min_f + q.astype(np.float32) * step_f
                payload = q.tobytes()
            else:
                recon = np.full_like(tile, t_min)
                payload = b""
            hdr = struct.pack(
                TILE_HEADER_FMT,
                float(np.min(recon)),
                float(np.max(recon)),
                float(np.mean(recon)),
                float(step),
                len(payload),
            )
            chunks.append(hdr + payload)
    return b"".join(chunks)


def decode_full(stream: bytes) -> np.ndarray:
    """Decode every tile in the stream into a full float32 2D grid."""
    h, w, tile_size = struct.unpack_from("<III", stream, 0)
    out = np.empty((h, w), dtype=np.float32)
    pos = 12
    for r0 in range(0, h, tile_size):
        for c0 in range(0, w, tile_size):
            t_min, _, _, step, nbytes = struct.unpack_from(TILE_HEADER_FMT, stream, pos)
            pos += TILE_HEADER_SIZE
            if nbytes == 0:
                out[r0 : r0 + tile_size, c0 : c0 + tile_size] = t_min
            else:
                q = np.frombuffer(stream, dtype=np.uint16, count=tile_size * tile_size, offset=pos)
                out[r0 : r0 + tile_size, c0 : c0 + tile_size] = (
                    t_min + q.reshape(tile_size, tile_size).astype(np.float32) * step
                )
            pos += nbytes
    return out


def count_exceeding_compressed_domain(stream: bytes, threshold: float) -> ThresholdQueryStats:
    """Count pixels >= threshold by skipping payload bytes for non-straddling tiles."""
    h, w, tile_size = struct.unpack_from("<III", stream, 0)
    tile_pixels = tile_size * tile_size
    pos = 12
    total_tiles = 0
    pruned_below = 0
    pruned_above = 0
    decoded_boundary = 0
    count_exceed = 0
    bytes_pruned = 12

    for _ in range(0, h, tile_size):
        for _ in range(0, w, tile_size):
            total_tiles += 1
            t_min, t_max, _, step, nbytes = struct.unpack_from(TILE_HEADER_FMT, stream, pos)
            pos += TILE_HEADER_SIZE
            bytes_pruned += TILE_HEADER_SIZE
            if t_max < threshold:
                pruned_below += 1
            elif t_min >= threshold:
                pruned_above += 1
                count_exceed += tile_pixels
            else:
                decoded_boundary += 1
                bytes_pruned += nbytes
                if nbytes == 0:
                    vals = np.full(tile_pixels, t_min, dtype=np.float32)
                else:
                    q = np.frombuffer(stream, dtype=np.uint16, count=tile_pixels, offset=pos)
                    vals = t_min + q.astype(np.float32) * step
                count_exceed += int(np.sum(vals >= threshold))
            pos += nbytes

    full_grid = decode_full(stream)
    return ThresholdQueryStats(
        total_tiles=total_tiles,
        pruned_below_tiles=pruned_below,
        pruned_above_tiles=pruned_above,
        decoded_boundary_tiles=decoded_boundary,
        count_exceeding_compressed_domain=count_exceed,
        count_exceeding_full_decode=int(np.sum(full_grid >= threshold)),
        bytes_read_pruned=bytes_pruned,
        bytes_read_full=len(stream),
    )


def dct_dc_mean_equivalence(arr: np.ndarray, tile_size: int = 16) -> float:
    """Verify 2D orthonormal DCT DC coefficient equals tile_size * spatial_mean."""
    max_diff = 0.0
    for r0 in range(0, arr.shape[0], tile_size):
        for c0 in range(0, arr.shape[1], tile_size):
            block = arr[r0 : r0 + tile_size, c0 : c0 + tile_size]
            coeffs = dctn(block, type=2, norm="ortho")
            dc_mean = float(coeffs[0, 0]) / float(tile_size)
            spatial_mean = float(np.mean(block))
            max_diff = max(max_diff, abs(dc_mean - spatial_mean))
    return max_diff


def make_synthetic_dem(n: int = 128) -> np.ndarray:
    coords = np.linspace(-2.0, 2.0, n, dtype=np.float32)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    return (1200.0 * np.exp(-((xx - 0.5) ** 2 + (yy + 0.3) ** 2) / 0.35) + 50.0 * xx).astype(
        np.float32
    )


def main() -> None:
    dem = make_synthetic_dem(128)
    stream = encode_tiled_blocks(dem, tile_size=16)
    stats = count_exceeding_compressed_domain(stream, threshold=800.0)
    dc_err = dct_dc_mean_equivalence(dem, tile_size=16)
    print(
        f"Tiled header query (>=800m): {stats.total_tiles} tiles | "
        f"pruned_below={stats.pruned_below_tiles}, pruned_above={stats.pruned_above_tiles}, "
        f"decoded_boundary={stats.decoded_boundary_tiles} | "
        f"count={stats.count_exceeding_compressed_domain} (exact={stats.count_exceeding_full_decode}) | "
        f"bytes touched={stats.bytes_read_pruned}/{stats.bytes_read_full} "
        f"({100.0 * stats.bytes_read_pruned / stats.bytes_read_full:.1f}%)"
    )
    print(f"DCT DC vs spatial mean max abs diff: {dc_err:.2e}")


if __name__ == "__main__":
    main()
