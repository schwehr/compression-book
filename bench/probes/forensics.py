"""Blind lossy compression forensics: JPEG Q-tables, double-JPEG, LERC combs, float truncation."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image
from scipy import fft as sp_fft

# ITU-T T.81 Annex A.3.6 standard zig-zag scan order (64 entries -> row-major 8x8 index)
_ZIGZAG_ORDER = np.array(
    [
        0, 1, 8, 16, 9, 2, 3, 10,
        17, 24, 32, 25, 18, 11, 4, 5,
        12, 19, 26, 33, 40, 48, 41, 34,
        27, 20, 13, 6, 7, 14, 21, 28,
        35, 42, 49, 56, 57, 50, 43, 36,
        29, 22, 15, 23, 30, 37, 44, 51,
        58, 59, 52, 45, 38, 31, 39, 46,
        53, 60, 61, 54, 47, 55, 62, 63,
    ],
    dtype=np.int32,
)

# ITU-T T.81 Annex K Table K.1 standard luminance quantization table (50% reference)
_STD_LUMA_Q50 = np.array(
    [
        [16, 11, 10, 16, 24, 40, 51, 61],
        [12, 12, 14, 19, 26, 58, 60, 55],
        [14, 13, 16, 24, 40, 57, 69, 56],
        [14, 17, 22, 29, 51, 87, 80, 62],
        [18, 22, 37, 56, 68, 109, 103, 77],
        [24, 35, 55, 64, 81, 104, 113, 92],
        [49, 64, 78, 87, 103, 121, 120, 101],
        [72, 92, 95, 98, 112, 100, 103, 99],
    ],
    dtype=np.float64,
)


def _load_jpeg_bytes(source: bytes | Path | str) -> bytes:
    if isinstance(source, (bytes, bytearray)):
        return bytes(source)
    return Path(source).read_bytes()


def estimate_jpeg_quality(luma_qtable: np.ndarray) -> float:
    """Estimate IJG quality factor (1..100) from an 8x8 luminance quantization table."""
    qt = np.asarray(luma_qtable, dtype=np.float64)
    if qt.shape != (8, 8):
        raise ValueError(f"Expected 8x8 Q-table, got {qt.shape}")
    if np.all(qt == 1):
        return 100.0
    # Solve S = round((Q * 100 - 50) / std) -> scale = 100 * qt / std
    ratios = (qt / _STD_LUMA_Q50) * 100.0
    # Exclude clamped entries at 1 or 255 if possible
    interior = ratios[(qt > 1) & (qt < 255)]
    scale = float(np.median(interior)) if interior.size else float(np.median(ratios))
    q = (200.0 - scale) / 2.0 if scale <= 100.0 else 5000.0 / max(scale, 1e-6)
    return float(np.clip(round(q, 1), 1.0, 100.0))


def extract_jpeg_qtables(source: bytes | Path | str) -> dict[str, Any]:
    """Parse JPEG DQT (0xFFDB) markers directly from bitstream and un-zigzag 8x8 Q-tables."""
    data = _load_jpeg_bytes(source)
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        raise ValueError("Input is not a valid JPEG bitstream (missing SOI 0xFFD8)")

    tables: dict[int, np.ndarray] = {}
    i = 2
    n = len(data)
    while i + 1 < n:
        if data[i] != 0xFF:
            i += 1
            continue
        while i < n and data[i] == 0xFF:
            i += 1
        if i >= n:
            break
        marker = data[i]
        i += 1
        if marker in (0xD8, 0xD9, 0x00) or (0xD0 <= marker <= 0xD7):
            continue
        if marker == 0xDA:  # SOS: entropy-coded scan begins
            break
        if i + 2 > n:
            break
        seg_len = int.from_bytes(data[i : i + 2], "big")
        seg_end = min(n, i + seg_len)
        pos = i + 2
        if marker == 0xDB:  # DQT
            while pos < seg_end:
                pq_tq = data[pos]
                pos += 1
                pq = (pq_tq >> 4) & 0x0F
                tq = pq_tq & 0x0F
                elem_bytes = 2 if pq == 1 else 1
                need = 64 * elem_bytes
                if pos + need > seg_end:
                    break
                vals = np.frombuffer(
                    data[pos : pos + need], dtype=">u2" if pq == 1 else np.uint8
                ).astype(np.int32)
                pos += need
                mat = np.zeros(64, dtype=np.int32)
                mat[_ZIGZAG_ORDER] = vals
                tables[tq] = mat.reshape((8, 8))
        i = seg_end

    est_q = estimate_jpeg_quality(tables[0]) if 0 in tables else None
    return {
        "qtables": tables,
        "table_ids": sorted(tables.keys()),
        "estimated_quality": est_q,
    }


def _extract_luma_2d(image_or_path: np.ndarray | Path | str) -> np.ndarray:
    """Load or convert image to float64 2D luminance channel in [0, 255]."""
    if isinstance(image_or_path, (Path, str)):
        with Image.open(image_or_path) as im:
            arr = np.asarray(im.convert("YCbCr"))[..., 0].astype(np.float64)
            return arr
    arr = np.asarray(image_or_path, dtype=np.float64)
    if arr.ndim == 2:
        return arr
    if arr.ndim == 3 and arr.shape[-1] >= 3:
        return 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    return arr[..., 0]


def _block_dct_coefficients(luma: np.ndarray) -> np.ndarray:
    """Compute 8x8 ortho 2D DCT-II across non-overlapping 8x8 blocks -> (N, 8, 8)."""
    h, w = luma.shape
    h8 = (h // 8) * 8
    w8 = (w // 8) * 8
    if h8 < 8 or w8 < 8:
        raise ValueError("Image must be at least 8x8 for block DCT analysis")
    cropped = luma[:h8, :w8] - 128.0
    blocks = cropped.reshape(h8 // 8, 8, w8 // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 8, 8)
    return sp_fft.dctn(blocks, axes=(1, 2), type=2, norm="ortho")


def detect_double_jpeg(
    image_or_path: np.ndarray | Path | str,
    *,
    header_luma_qtable: np.ndarray | None = None,
) -> dict[str, Any]:
    """Detect double-JPEG compression via quantized DCT histogram periodicity.

    Inspects both quantized AC coefficient histograms (if a header Q-table is
    available or parsed from a JPEG file) for Popescu-Farid periodic missing
    bins / secondary comb peaks, and raw integer DCT histograms for dual
    quantization periods.
    """
    qtable = header_luma_qtable
    if qtable is None and isinstance(image_or_path, (Path, str)):
        p = Path(image_or_path)
        if p.suffix.lower() in (".jpg", ".jpeg"):
            try:
                parsed = extract_jpeg_qtables(p)
                qtable = parsed["qtables"].get(0)
            except ValueError:
                qtable = None

    luma = _extract_luma_2d(image_or_path)
    coeffs = _block_dct_coefficients(luma)

    # Low-frequency AC modes where energy is high
    ac_modes = [(0, 1), (1, 0), (1, 1), (0, 2), (2, 0), (1, 2), (2, 1)]
    mode_scores: list[float] = []
    comb_ratios: list[float] = []
    detected_steps: list[int] = []

    for u, v in ac_modes:
        vals = coeffs[:, u, v]
        # 1) Raw integer DCT histogram DFT periodicity
        rounded = np.rint(vals).astype(np.int32)
        in_range = rounded[(rounded >= -128) & (rounded <= 128)]
        if in_range.size < 32:
            continue
        hist = np.bincount(in_range + 128, minlength=257).astype(np.float64)
        hist_centered = hist - np.mean(hist)
        spec = np.abs(np.fft.rfft(hist_centered))
        # Ignore DC (0) and ultra-low envelope freqs (1..3)
        hi_spec = spec[4:]
        if hi_spec.size > 4 and np.median(hi_spec) > 0:
            peak_idx = int(np.argmax(hi_spec)) + 4
            peak_ratio = float(spec[peak_idx] / (np.median(hi_spec) + 1e-9))
        else:
            peak_ratio = 1.0

        # 2) If we know header step q2, check quantized grid k = round(vals / q2)
        q2 = int(qtable[u, v]) if qtable is not None else None
        if q2 is not None and q2 >= 1:
            q_vals = np.rint(vals / float(q2)).astype(np.int32)
            q_sub = q_vals[(q_vals >= -32) & (q_vals <= 32)]
            if q_sub.size >= 32:
                q_hist = np.bincount(q_sub + 32, minlength=65).astype(np.float64)
                # Single JPEG yields smooth monotonic decay away from 0 -> low high-freq energy
                q_spec = np.abs(np.fft.rfft(q_hist - np.mean(q_hist)))
                q_hi = q_spec[4:]
                q_ratio = (
                    float(np.max(q_hi) / (np.median(q_hi) + 1e-9))
                    if q_hi.size > 2 and np.median(q_hi) > 0
                    else 1.0
                )
                # Also check periodic zero/near-zero valleys in positive half [1..16]
                pos = q_hist[33:49]
                if np.sum(pos > 0) >= 3:
                    zero_frac = float(np.mean(pos == 0))
                    # Check if non-zero entries alternate (e.g. step >= 2)
                    non_zero_idx = np.where(pos > 0)[0]
                    if non_zero_idx.size >= 3:
                        diffs = np.diff(non_zero_idx)
                        if np.any(diffs > 1) and zero_frac > 0.25:
                            q_ratio *= 1.5
                mode_scores.append(q_ratio)

        # Estimate dominant raw quantization step from autocorrelation of raw histogram
        if q2 is not None and q2 >= 2:
            # Look for a secondary period in raw histogram differing from q2
            best_p, best_r = None, 0.0
            for p in range(2, 41):
                if p == q2 or (q2 > 1 and p % q2 == 0):
                    continue
                energy = float(np.mean(hist[128 % p :: p]))
                base = float(np.mean(hist))
                ratio = energy / max(base, 1e-9)
                if ratio > best_r:
                    best_r = ratio
                    best_p = p
            comb_ratios.append(best_r)
            if best_p is not None and best_r > 1.8:
                detected_steps.append(best_p)
        else:
            mode_scores.append(peak_ratio)
            comb_ratios.append(peak_ratio)

    score = float(np.median(mode_scores)) if mode_scores else 0.0
    secondary_comb = float(np.max(comb_ratios)) if comb_ratios else 0.0
    is_double = bool(score >= 3.2 or (qtable is not None and secondary_comb >= 2.2 and score >= 2.3))

    return {
        "is_double_compressed": is_double,
        "periodicity_score": score,
        "secondary_comb_ratio": secondary_comb,
        "estimated_primary_q_step": int(np.median(detected_steps)) if detected_steps else None,
    }


def _eval_lattice_comb(samples: np.ndarray, *, anchor: float | None = None) -> dict[str, Any]:
    """Evaluate uniform lattice quantization comb on a 1D finite sample array."""
    s_min, s_max = float(np.min(samples)), float(np.max(samples))
    span = s_max - s_min
    if span <= 0.0:
        return {"comb_detected": False, "comb_score": 0.0, "aligned_fraction": 0.0, "estimated_step": None, "unique_ratio": 0.0}

    # Cluster away float32-ULP jitter around discrete comb teeth before taking spacing
    min_step_tol = max(1e-4 * span, 1e-6)
    x0 = float(anchor) if anchor is not None else float(np.median(samples))
    q_idx = np.rint((samples - x0) / min_step_tol)
    uniq_idx, counts = np.unique(q_idx, return_counts=True)
    clustered_uniq = uniq_idx * min_step_tol + x0
    if clustered_uniq.size <= 1:
        return {"comb_detected": False, "comb_score": 0.0, "aligned_fraction": 0.0, "estimated_step": None, "unique_ratio": 0.0}

    # Build candidate steps from the most populated comb teeth (immune to rare edge-clamped outliers)
    order = np.argsort(-counts)
    sig_mask = counts >= max(2, int(0.005 * samples.size))
    if np.sum(sig_mask) >= 2:
        top_k = np.sort(clustered_uniq[sig_mask][:16])
    else:
        top_k = np.sort(clustered_uniq[order[: min(6, clustered_uniq.size)]])
    top_diffs = np.diff(top_k)
    top_pos = top_diffs[top_diffs > min_step_tol]

    diffs = np.diff(clustered_uniq)
    pos_diffs = diffs[diffs > min_step_tol]
    if pos_diffs.size == 0:
        return {"comb_detected": False, "comb_score": 0.0, "aligned_fraction": 0.0, "estimated_step": None, "unique_ratio": 1.0}

    candidates: list[float] = []
    if top_pos.size > 0:
        candidates.extend(float(d) for d in top_pos[:8])
        candidates.append(float(np.median(top_pos)))
    candidates.extend([float(np.median(pos_diffs)), float(np.percentile(pos_diffs, 25))])

    best_step = candidates[0]
    best_aligned = -1.0
    for cand in candidates:
        if cand <= min_step_tol:
            continue
        res = np.abs(((samples - x0) / cand) - np.rint((samples - x0) / cand))
        frac = float(np.mean(res < 0.03))
        if frac > best_aligned + 0.01:
            best_aligned = frac
            best_step = cand
    candidate_step = best_step
    aligned_frac = max(0.0, best_aligned)

    uniqueness_ratio = float(clustered_uniq.size) / float(samples.size)

    n_steps = span / candidate_step
    comb_score = aligned_frac * min(10.0, math.sqrt(max(1.0, float(samples.size) / max(1, clustered_uniq.size))))
    if 8.0 <= n_steps <= 2048.0:
        nbins = min(4096, max(128, int(round(n_steps * 8))))
        hist, _ = np.histogram(samples, bins=nbins)
        spec = np.abs(np.fft.rfft(hist.astype(np.float64) - np.mean(hist)))
        hi = spec[4:]
        if hi.size > 4 and np.median(hi) > 0:
            fft_ratio = float(np.max(hi) / (np.median(hi) + 1e-9))
            comb_score = max(comb_score, fft_ratio * aligned_frac)

    detected = bool(
        (aligned_frac > 0.90 and uniqueness_ratio < 0.35 and candidate_step > min_step_tol)
        or (comb_score >= 4.0 and aligned_frac > 0.85 and uniqueness_ratio < 0.5)
    )
    return {
        "comb_detected": detected,
        "comb_score": float(comb_score),
        "aligned_fraction": aligned_frac,
        "estimated_step": candidate_step if detected else None,
        "unique_ratio": uniqueness_ratio,
    }


def detect_quantization_comb(
    array: np.ndarray,
    *,
    max_samples: int = 200_000,
) -> dict[str, Any]:
    """Detect uniform or per-block (LERC) quantization combs in numeric arrays."""
    raw_arr = np.asarray(array, dtype=np.float64)
    arr = raw_arr.ravel()
    arr = arr[np.isfinite(arr)]
    if arr.size < 16:
        return {"comb_detected": False, "comb_score": 0.0, "aligned_fraction": 0.0, "estimated_step": None}

    if arr.size > max_samples:
        step = max(1, arr.size // max_samples)
        arr = arr[::step]

    global_res = _eval_lattice_comb(arr)
    if global_res["comb_detected"]:
        return {**global_res, "mode": "global"}

    # Check per-8x8-block relative quantization comb (signature of Esri LERC block min-offset coding)
    if raw_arr.ndim >= 2:
        plane = raw_arr if raw_arr.ndim == 2 else raw_arr[..., 0]
        h, w = plane.shape
        h8, w8 = (h // 8) * 8, (w // 8) * 8
        if h8 >= 8 and w8 >= 8 and np.all(np.isfinite(plane[:h8, :w8])):
            blocks = plane[:h8, :w8].reshape(h8 // 8, 8, w8 // 8, 8)
            rel = (blocks - blocks.min(axis=(1, 3), keepdims=True)).ravel()
            rel_nz = rel[rel > 1e-12]
            if rel_nz.size >= 32:
                if rel_nz.size > max_samples:
                    rel_nz = rel_nz[:: max(1, rel_nz.size // max_samples)]
                # Anchor at 0.0 because block-relative values are exact multiples k * step
                blk_res = _eval_lattice_comb(rel_nz, anchor=0.0)
                if blk_res["comb_detected"]:
                    return {**blk_res, "mode": "block_lerc"}

    return {**global_res, "mode": "none"}


def detect_mantissa_truncation(array: np.ndarray) -> dict[str, Any]:
    """Detect IEEE-754 float mantissa bit truncation (e.g. BitRound / DISCARD_LSB / bf16)."""
    arr = np.asarray(array)
    if arr.dtype == np.float32:
        mant_bits = 23
        uint_dt = np.uint32
        exp_mask = np.uint32(0x7F800000)
        mant_mask = np.uint32(0x007FFFFF)
    elif arr.dtype == np.float64:
        mant_bits = 52
        uint_dt = np.uint64
        exp_mask = np.uint64(0x7FF0000000000000)
        mant_mask = np.uint64(0x000FFFFFFFFFFFFF)
    elif arr.dtype == np.float16:
        mant_bits = 10
        uint_dt = np.uint16
        exp_mask = np.uint16(0x7C00)
        mant_mask = np.uint16(0x03FF)
    else:
        raise TypeError(f"Expected float16/float32/float64 array, got {arr.dtype}")

    flat = arr.ravel()
    finite_nz = flat[np.isfinite(flat) & (flat != 0)]
    if finite_nz.size == 0:
        return {
            "truncated": False,
            "mantissa_bits_total": mant_bits,
            "detected_kept_mantissa_bits": mant_bits,
            "trailing_zero_bits_min": 0,
            "trailing_zero_bits_mean": 0.0,
            "subnormal_count": 0,
        }

    bits = finite_nz.view(uint_dt)
    subnormal_count = int(np.sum((bits & exp_mask) == 0))
    mant = bits & mant_mask
    # Or with implicit bit position so mant==0 yields trailing zeros == mant_bits
    sentinel = uint_dt(1) << uint_dt(mant_bits)
    m_with_guard = mant | sentinel
    # Isolate lowest set bit: x & (-x), then bit_length - 1
    lowest_bit = m_with_guard & (~m_with_guard + uint_dt(1))
    # Compute trailing zero count vectorized via log2 on lowest_bit (power of 2)
    ctz = np.rint(np.log2(lowest_bit.astype(np.float64))).astype(np.int32)

    min_tz = int(np.min(ctz))
    mean_tz = float(np.mean(ctz))
    # Un-truncated random continuous floats have min_tz == 0 (p ~ 1 - 2^-N) and mean_tz ~ 1.0
    truncated = bool(min_tz >= 2 or (mean_tz >= 2.5 and finite_nz.size >= 32))
    kept_bits = max(0, mant_bits - min_tz)

    return {
        "truncated": truncated,
        "mantissa_bits_total": mant_bits,
        "detected_kept_mantissa_bits": kept_bits,
        "trailing_zero_bits_min": min_tz,
        "trailing_zero_bits_mean": mean_tz,
        "subnormal_count": subnormal_count,
    }
