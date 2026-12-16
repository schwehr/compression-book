"""Companion code for Chapter 32: N-way interleaved rANS & CPU SIMD DEFLATE/HTJ2K throughput."""

from __future__ import annotations

import statistics
import time

import imagecodecs
import numpy as np

RANS_M_BITS = 12
RANS_M = 1 << RANS_M_BITS
RANS_L = 1 << 16


def build_symbol_table(counts: list[int]) -> tuple[list[int], list[int], list[int]]:
    """Normalize symbol counts to sum to RANS_M = 4096 and build CDF + lookup table."""
    total = sum(counts)
    freqs = [max(1, (c * RANS_M) // total) for c in counts]
    diff = RANS_M - sum(freqs)
    freqs[0] += diff
    cum = [0]
    for f in freqs:
        cum.append(cum[-1] + f)
    slot_to_sym = [0] * RANS_M
    for sym, f in enumerate(freqs):
        for k in range(cum[sym], cum[sym] + f):
            slot_to_sym[k] = sym
    return freqs, cum, slot_to_sym


def rans_encode_interleaved(
    symbols: list[int], freqs: list[int], cum: list[int], lanes: int = 8
) -> tuple[list[int], list[int]]:
    """Encode a symbol stream into `lanes` independent interleaved rANS states + shared byte stream."""
    states = [RANS_L] * lanes
    stream: list[int] = []
    # Encode in reverse order so decoder reads forward cleanly
    for idx in range(len(symbols) - 1, -1, -1):
        lane = idx % lanes
        s = symbols[idx]
        f = freqs[s]
        c = cum[s]
        x = states[lane]
        x_max = ((RANS_L >> RANS_M_BITS) << 8) * f
        while x >= x_max:
            stream.append(x & 0xFF)
            x >>= 8
        states[lane] = ((x // f) << RANS_M_BITS) + (x % f) + c
    return states, stream[::-1]


def rans_decode_interleaved(
    states: list[int], stream: list[int], length: int, freqs: list[int], cum: list[int], slot_to_sym: list[int]
) -> list[int]:
    """Decode `lanes` interleaved rANS states in parallel-friendly SIMD batches."""
    lanes = len(states)
    st = list(states)
    pos = 0
    out = [0] * length
    mask = RANS_M - 1
    for base in range(0, length, lanes):
        batch = min(lanes, length - base)
        for lane in range(batch):
            x = st[lane]
            slot = x & mask
            s = slot_to_sym[slot]
            out[base + lane] = s
            x = freqs[s] * (x >> RANS_M_BITS) + slot - cum[s]
            while x < RANS_L:
                x = (x << 8) | stream[pos]
                pos += 1
            st[lane] = x
    return out


def benchmark_local_simd_deflate(size_mb: int = 4, repeats: int = 5) -> list[dict[str, float | str]]:
    """Measure local CPU single-call encode/decode MB/s across zlib, zlib-ng, libdeflate, ISA-L, Zstd."""
    rng = np.random.default_rng(32)
    h = 2048
    w = (size_mb * 1024 * 1024) // h
    yy, xx = np.mgrid[0:h, 0:w]
    raw = np.clip(((xx // 4 + yy // 4) % 64) * 4 + rng.integers(-1, 2, size=(h, w)), 0, 255).astype(np.uint8).tobytes()
    mb = len(raw) / 1e6

    codecs = [
        ("zlib (level=6)", lambda b: imagecodecs.zlib_encode(b, level=6), imagecodecs.zlib_decode),
        ("zlib-ng (level=6)", lambda b: imagecodecs.zlibng_encode(b, level=6), imagecodecs.zlibng_decode),
        # libdeflate has no streaming API: without the output size the wrapper has to guess a buffer
        # and retry, which is timed as decode. Real callers (TIFF/COG tiles) know the size, so pass it.
        (
            "libdeflate (level=6)",
            lambda b: imagecodecs.deflate_encode(b, level=6),
            lambda c: imagecodecs.deflate_decode(c, out=len(raw)),
        ),
        ("intel isa-l (level=1)", lambda b: imagecodecs.isal_encode(b, level=1), imagecodecs.isal_decode),
        ("zstd (level=3)", lambda b: imagecodecs.zstd_encode(b, level=3), imagecodecs.zstd_decode),
    ]

    rows: list[dict[str, float | str]] = []
    for name, enc_fn, dec_fn in codecs:
        enc_times: list[float] = []
        dec_times: list[float] = []
        comp = b""
        for _ in range(repeats):
            t0 = time.perf_counter()
            comp = enc_fn(raw)
            t1 = time.perf_counter()
            out = dec_fn(comp)
            t2 = time.perf_counter()
            assert out == raw
            enc_times.append(t1 - t0)
            dec_times.append(t2 - t1)
        rows.append(
            {
                "codec": name,
                "ratio": len(raw) / len(comp),
                "enc_mb_s": mb / statistics.median(enc_times),
                "dec_mb_s": mb / statistics.median(dec_times),
            }
        )
    return rows


if __name__ == "__main__":
    freqs, cum, slot = build_symbol_table([50, 25, 15, 10])
    msg = [0, 1, 0, 2, 0, 3, 1, 0, 2, 0, 0, 1, 3, 0, 2, 1] * 4
    states, stream = rans_encode_interleaved(msg, freqs, cum, lanes=8)
    dec = rans_decode_interleaved(states, stream, len(msg), freqs, cum, slot)
    assert dec == msg
    print(f"8-way interleaved rANS: {len(msg)} syms -> {len(stream)} bytes + 8 states, exact={dec == msg}")
    for r in benchmark_local_simd_deflate(4, repeats=3):
        print(r)
