"""Companion code for Chapter 16: CDF 5/3 integer lifting and JP2K vs HTJ2K probe."""

from __future__ import annotations

import time

import imagecodecs
import numpy as np


def cdf53_forward_1d(signal: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Perform one 1D reversible CDF 5/3 integer lifting step on an even-length array."""
    x = np.asarray(signal, dtype=np.int64)
    if x.ndim != 1 or len(x) % 2 != 0 or len(x) < 4:
        raise ValueError("Input must be a 1D even-length array of length >= 4.")
    even = x[0::2].copy()
    odd = x[1::2].copy()

    # Predict step: d[k] = odd[k] - floor((even[k] + even[k+1]) / 2)
    even_right = np.empty_like(even)
    even_right[:-1] = even[1:]
    even_right[-1] = even[-1]  # Symmetric boundary extension at right edge
    detail = odd - ((even + even_right) >> 1)

    # Update step: s[k] = even[k] + floor((d[k-1] + d[k] + 2) / 4)
    detail_left = np.empty_like(detail)
    detail_left[0] = detail[0]  # Symmetric boundary extension at left edge
    detail_left[1:] = detail[:-1]
    approx = even + ((detail_left + detail + 2) >> 2)
    return approx, detail


def cdf53_inverse_1d(approx: np.ndarray, detail: np.ndarray) -> np.ndarray:
    """Exact bit-reversible inverse 1D CDF 5/3 integer lifting step."""
    s = np.asarray(approx, dtype=np.int64)
    d = np.asarray(detail, dtype=np.int64)
    n = len(s)

    detail_left = np.empty_like(d)
    detail_left[0] = d[0]
    detail_left[1:] = d[:-1]
    even = s - ((detail_left + d + 2) >> 2)

    even_right = np.empty_like(even)
    even_right[:-1] = even[1:]
    even_right[-1] = even[-1]
    odd = d + ((even + even_right) >> 1)

    out = np.empty(2 * n, dtype=np.int64)
    out[0::2] = even
    out[1::2] = odd
    return out


def rct_forward(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """ISO/IEC 15444-1 Reversible Color Transform (RCT) on integer RGB."""
    arr = np.asarray(rgb, dtype=np.int64)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    y = (r + 2 * g + b) >> 2
    cb = b - g
    cr = r - g
    return y, cb, cr


def rct_inverse(y: np.ndarray, cb: np.ndarray, cr: np.ndarray) -> np.ndarray:
    """Exact inverse Reversible Color Transform (RCT)."""
    g = y - ((cb + cr) >> 2)
    r = cr + g
    b = cb + g
    return np.stack([r, g, b], axis=-1)


def compare_jp2k_vs_htj2k(patch: np.ndarray, level: int = 0) -> dict[str, float | int | bool]:
    """Encode and decode a 2D/3D raster with OpenJPEG (Part 1) and OpenJPH (Part 15 HTJ2K)."""
    t0 = time.perf_counter()
    j2k_bytes = imagecodecs.jpeg2k_encode(patch, level=level, codecformat="J2K")
    t1 = time.perf_counter()
    j2k_dec = imagecodecs.jpeg2k_decode(j2k_bytes)
    t2 = time.perf_counter()

    # OpenJPH HTJ2K lossless when level==0 (reversible=True)
    reversible = level == 0
    t3 = time.perf_counter()
    ht_bytes = imagecodecs.htj2k_encode(patch, level=0.0 if reversible else float(level), reversible=reversible)
    t4 = time.perf_counter()
    ht_dec = imagecodecs.htj2k_decode(ht_bytes)
    t5 = time.perf_counter()

    return {
        "raw_bytes": int(patch.nbytes),
        "j2k_bytes": int(len(j2k_bytes)),
        "htj2k_bytes": int(len(ht_bytes)),
        "j2k_enc_ms": (t1 - t0) * 1000.0,
        "j2k_dec_ms": (t2 - t1) * 1000.0,
        "htj2k_enc_ms": (t4 - t3) * 1000.0,
        "htj2k_dec_ms": (t5 - t4) * 1000.0,
        "j2k_exact": bool(np.array_equal(patch, j2k_dec)),
        "htj2k_exact": bool(np.array_equal(patch, ht_dec)),
    }


if __name__ == "__main__":
    row = np.array([10, 12, 15, 19, 20, 18, 13, 11], dtype=np.int64)
    approx, detail = cdf53_forward_1d(row)
    rec = cdf53_inverse_1d(approx, detail)
    print("Input :", row.tolist())
    print("Approx:", approx.tolist(), "Detail:", detail.tolist())
    print("Recons:", rec.tolist(), "Exact:", np.array_equal(row, rec))

    yy, xx = np.mgrid[0:256, 0:256]
    grad = ((xx + 2 * yy) % 256).astype(np.uint8)
    stats = compare_jp2k_vs_htj2k(grad, level=0)
    print("256x256 gradient stats:", stats)
