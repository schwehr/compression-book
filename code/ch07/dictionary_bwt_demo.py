"""Chapter 7 companion demo: LZ77 tokens, LZW trie, BWT+MTF, and 2D raster LZ traps."""

from __future__ import annotations

import imagecodecs
import numpy as np


def lz77_tokenize(data: bytes, window: int = 32) -> list[tuple[int, int, int | None]]:
    """Simple educational LZ77 tokenizer emitting (offset, length, next_byte)."""
    tokens: list[tuple[int, int, int | None]] = []
    i = 0
    n = len(data)
    while i < n:
        best_len = 0
        best_off = 0
        start = max(0, i - window)
        for j in range(start, i):
            length = 0
            while i + length < n and data[j + length] == data[i + length]:
                length += 1
                if j + length >= n:
                    break
            if length > best_len:
                best_len = length
                best_off = i - j
        if best_len >= 2:
            next_b = data[i + best_len] if i + best_len < n else None
            tokens.append((best_off, best_len, next_b))
            i += best_len + (1 if next_b is not None else 0)
        else:
            tokens.append((0, 0, data[i]))
            i += 1
    return tokens


def lzw_encode_trace(symbols: list[int]) -> list[int]:
    """Encode 8-bit integer symbols with LZW (initial dictionary 0..255)."""
    table: dict[tuple[int, ...], int] = {(i,): i for i in range(256)}
    next_code = 256
    w: tuple[int, ...] = ()
    out: list[int] = []
    for k in symbols:
        wk = w + (k,)
        if wk in table:
            w = wk
        else:
            out.append(table[w])
            table[wk] = next_code
            next_code += 1
            w = (k,)
    if w:
        out.append(table[w])
    return out


def bwt_mtf_encode(data: bytes) -> tuple[bytes, int]:
    """Burrows-Wheeler Transform + Move-to-Front encoding."""
    n = len(data)
    rotations = sorted(range(n), key=lambda i: data[i:] + data[:i])
    primary_idx = rotations.index(0)
    bwt = bytes(data[(i - 1) % n] for i in rotations)
    alphabet = list(range(256))
    mtf: list[int] = []
    for byte in bwt:
        idx = alphabet.index(byte)
        mtf.append(idx)
        if idx > 0:
            alphabet.pop(idx)
            alphabet.insert(0, byte)
    return bytes(mtf), primary_idx


def bwt_mtf_decode(mtf: bytes, primary_idx: int) -> bytes:
    """Invert Move-to-Front + Burrows-Wheeler Transform via LF-mapping."""
    alphabet = list(range(256))
    bwt_list: list[int] = []
    for idx in mtf:
        val = alphabet[idx]
        bwt_list.append(val)
        if idx > 0:
            alphabet.pop(idx)
            alphabet.insert(0, val)
    bwt = bytes(bwt_list)
    n = len(bwt)
    # Standard O(n log n) LF-mapping reconstruction
    pairs = sorted((b, i) for i, b in enumerate(bwt))
    next_idx = [p[1] for p in pairs]
    out = bytearray()
    cur = primary_idx
    for _ in range(n):
        cur = next_idx[cur]
        out.append(bwt[cur])
    return bytes(out)


def demo_2d_vertical_lz_trap() -> dict[str, int]:
    """Show how a smooth vertical gradient defeats 1D Zstd unless row-predicted."""
    y = np.arange(128, dtype=np.uint8)[:, None]
    grad_2d = np.broadcast_to(y, (128, 128)).copy()  # constant along rows, linear vertically
    # Compare raw row-major Zstd vs. 1-line Up row-difference predictor
    up_res = np.empty_like(grad_2d)
    up_res[0] = grad_2d[0]
    up_res[1:] = (grad_2d[1:].astype(np.int16) - grad_2d[:-1].astype(np.int16)).astype(np.uint8)
    return {
        "raw_bytes": grad_2d.nbytes,
        "zstd_raw_bytes": len(imagecodecs.zstd_encode(grad_2d.tobytes(), level=3)),
        "zstd_up_predicted_bytes": len(imagecodecs.zstd_encode(up_res.tobytes(), level=3)),
    }


if __name__ == "__main__":
    sample = b"ABABABABCABABABC"
    print("LZ77 tokens:", lz77_tokenize(sample))
    print("LZW codes:", lzw_encode_trace(list(sample)))
    mtf, pidx = bwt_mtf_encode(sample)
    print("BWT+MTF:", list(mtf), "primary:", pidx, "decoded:", bwt_mtf_decode(mtf, pidx))
    print("2D gradient trap:", demo_2d_vertical_lz_trap())
