"""Mathematical, numerical, spectral, and information-theoretic error metrics."""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def infer_data_range(ref: np.ndarray) -> float:
    """Infer dynamic range for PSNR/NRMSE from dtype or finite sample values."""
    if np.issubdtype(ref.dtype, np.bool_):
        return 1.0
    if np.issubdtype(ref.dtype, np.integer):
        info = np.iinfo(ref.dtype)
        return float(info.max - info.min)
    finite = np.abs(ref[np.isfinite(ref)]) if np.iscomplexobj(ref) else ref[np.isfinite(ref)]
    if finite.size == 0:
        return 1.0
    span = float(np.max(finite) - np.min(finite))
    if span > 0.0:
        return span
    peak = float(np.max(np.abs(finite)))
    return peak if peak > 0.0 else 1.0


def _float_ordered_int(arr: np.ndarray) -> np.ndarray:
    """Map IEEE-754 floats monotonically to signed int64 so difference = ULP distance."""
    if arr.dtype == np.float16:
        u = arr.view(np.uint16).astype(np.int64)
        sign_mask = 0x8000
    elif arr.dtype == np.float32:
        u = arr.view(np.uint32).astype(np.int64)
        sign_mask = 0x80000000
    elif arr.dtype == np.float64:
        # Use uint64 unsigned check; shift/mask safely in object/int64 where finite
        u_raw = arr.view(np.uint64)
        sign_bit = np.uint64(1) << np.uint64(63)
        neg = (u_raw & sign_bit) != 0
        mag = (u_raw & ~sign_bit).astype(np.int64)
        return np.where(neg, -mag, mag)
    else:
        raise TypeError(f"Unsupported float dtype for ULP computation: {arr.dtype}")

    neg = (u & sign_mask) != 0
    mag = u & ~sign_mask
    return np.where(neg, -mag, mag)


def compute_ulp_errors(ref: np.ndarray, test: np.ndarray) -> tuple[float, float]:
    """Compute (max_ulp, mean_ulp) between two arrays.

    For complex arrays, computes the maximum/mean over real and imaginary parts.
    For integer or boolean arrays, returns (0.0, 0.0) when identical or the
    integer step distance when cast to float64/int64.
    """
    ref_arr = np.asarray(ref)
    test_arr = np.asarray(test)
    if ref_arr.shape != test_arr.shape:
        raise ValueError(f"Shape mismatch: {ref_arr.shape} vs {test_arr.shape}")

    if np.iscomplexobj(ref_arr) or np.iscomplexobj(test_arr):
        max_r, mean_r = compute_ulp_errors(np.real(ref_arr), np.real(test_arr))
        max_i, mean_i = compute_ulp_errors(np.imag(ref_arr), np.imag(test_arr))
        return float(max(max_r, max_i)), float(0.5 * (mean_r + mean_i))

    if np.issubdtype(ref_arr.dtype, np.floating) or np.issubdtype(test_arr.dtype, np.floating):
        common_dtype = np.result_type(ref_arr.dtype, test_arr.dtype)
        if common_dtype not in (np.float16, np.float32, np.float64):
            common_dtype = np.float64
        r = ref_arr.astype(common_dtype, copy=False)
        t = test_arr.astype(common_dtype, copy=False)

        both_nan = np.isnan(r) & np.isnan(t)
        any_nan = np.isnan(r) | np.isnan(t)
        if np.any(any_nan & ~both_nan):
            return float("inf"), float("inf")

        finite_mask = np.isfinite(r) & np.isfinite(t)
        if not np.all(finite_mask):
            # Inf mismatch check
            inf_mismatch = (~finite_mask & ~both_nan) & (r != t)
            if np.any(inf_mismatch):
                return float("inf"), float("inf")

        if not np.any(finite_mask):
            return 0.0, 0.0

        r_fin = r[finite_mask]
        t_fin = t[finite_mask]
        if common_dtype == np.float64:
            # Handle ultra-large float64 pairs safely with uint64 arithmetic
            ru = r_fin.view(np.uint64)
            tu = t_fin.view(np.uint64)
            sign_bit = np.uint64(1) << np.uint64(63)
            r_neg = (ru & sign_bit) != 0
            t_neg = (tu & sign_bit) != 0
            r_mag = ru & ~sign_bit
            t_mag = tu & ~sign_bit
            same_sign = r_neg == t_neg
            diff_same = np.where(r_mag >= t_mag, r_mag - t_mag, t_mag - r_mag)
            diff_opp = r_mag + t_mag
            ulps = np.where(same_sign, diff_same, diff_opp).astype(np.float64)
        else:
            ro = _float_ordered_int(r_fin)
            to = _float_ordered_int(t_fin)
            ulps = np.abs(ro - to).astype(np.float64)

        return float(np.max(ulps)), float(np.mean(ulps))

    diff = np.abs(ref_arr.astype(np.int64) - test_arr.astype(np.int64))
    return (float(np.max(diff)), float(np.mean(diff))) if diff.size else (0.0, 0.0)


def shannon_entropy_bpp(array: np.ndarray, *, finite_only: bool = True) -> float:
    """Compute exact 0-order Shannon entropy H(X) in bits per symbol/element."""
    arr = np.asarray(array).ravel()
    if finite_only and (np.issubdtype(arr.dtype, np.floating) or np.iscomplexobj(arr)):
        arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return 0.0

    if arr.dtype == np.uint8:
        counts = np.bincount(arr)
        counts = counts[counts > 0]
    elif arr.dtype == np.bool_:
        counts = np.bincount(arr.astype(np.uint8))
        counts = counts[counts > 0]
    else:
        _, counts = np.unique(arr, return_counts=True)

    probs = counts.astype(np.float64) / float(arr.size)
    return float(-np.sum(probs * np.log2(probs)))


def compute_psd_error(ref: np.ndarray, test: np.ndarray, eps: float = 1e-12) -> float:
    """Compute log-Power Spectral Density RMSE between ref and test arrays."""
    r = np.asarray(ref, dtype=np.float64 if not np.iscomplexobj(ref) else np.complex128)
    t = np.asarray(test, dtype=np.float64 if not np.iscomplexobj(test) else np.complex128)
    if r.size == 0:
        return 0.0

    # Replace non-finite entries with mean of finite values so FFT remains well-defined
    if not np.all(np.isfinite(r)):
        fill_r = np.mean(r[np.isfinite(r)]) if np.any(np.isfinite(r)) else 0.0
        r = np.where(np.isfinite(r), r, fill_r)
    if not np.all(np.isfinite(t)):
        fill_t = np.mean(t[np.isfinite(t)]) if np.any(np.isfinite(t)) else 0.0
        t = np.where(np.isfinite(t), t, fill_t)

    r_centered = r - np.mean(r)
    t_centered = t - np.mean(t)
    psd_r = np.abs(np.fft.fftn(r_centered)) ** 2 / float(r.size)
    psd_t = np.abs(np.fft.fftn(t_centered)) ** 2 / float(t.size)
    log_r = np.log10(psd_r + eps)
    log_t = np.log10(psd_t + eps)
    return float(np.sqrt(np.mean((log_r - log_t) ** 2)))


def compute_math_metrics(
    ref: np.ndarray,
    test: np.ndarray,
    *,
    data_range: float | None = None,
    mask: np.ndarray | None = None,
    nodata: float | None = None,
) -> dict[str, Any]:
    """Compute mathematical, numerical ULP, spectral PSD, and entropy metrics."""
    ref_arr = np.asarray(ref)
    test_arr = np.asarray(test)
    if ref_arr.shape != test_arr.shape:
        raise ValueError(f"Shape mismatch: {ref_arr.shape} vs {test_arr.shape}")

    valid = np.ones(ref_arr.shape, dtype=bool)
    if mask is not None:
        valid &= np.asarray(mask, dtype=bool)
    if nodata is not None:
        valid &= ref_arr != nodata
    if np.issubdtype(ref_arr.dtype, np.floating) or np.iscomplexobj(ref_arr):
        valid &= np.isfinite(ref_arr)

    nan_mismatch = int(
        np.sum(
            (np.isnan(ref_arr) != np.isnan(test_arr))
            if (np.issubdtype(ref_arr.dtype, np.floating) or np.iscomplexobj(ref_arr))
            else False
        )
    )

    valid_both = valid & (
        np.isfinite(test_arr)
        if (np.issubdtype(test_arr.dtype, np.floating) or np.iscomplexobj(test_arr))
        else True
    )
    if not np.any(valid_both):
        return {
            "linf": float("nan"),
            "mae": float("nan"),
            "mse": float("nan"),
            "rmse": float("nan"),
            "nrmse": float("nan"),
            "psnr": float("nan"),
            "bias": float("nan"),
            "max_ulp": float("nan"),
            "mean_ulp": float("nan"),
            "psd_err": float("nan"),
            "shannon_entropy_bpp": 0.0,
            "nan_mismatch_count": nan_mismatch,
        }

    is_complex = np.iscomplexobj(ref_arr) or np.iscomplexobj(test_arr)
    r_v = ref_arr[valid_both]
    t_v = test_arr[valid_both]

    if is_complex:
        diff = t_v.astype(np.complex128) - r_v.astype(np.complex128)
        abs_err = np.abs(diff)
        sq_err = abs_err**2
        bias = float(np.mean(np.real(diff)))
    else:
        diff = t_v.astype(np.float64) - r_v.astype(np.float64)
        abs_err = np.abs(diff)
        sq_err = diff**2
        bias = float(np.mean(diff))

    linf = float(np.max(abs_err))
    mae = float(np.mean(abs_err))
    mse = float(np.mean(sq_err))
    rmse = math.sqrt(mse)

    dr = float(data_range) if data_range is not None else infer_data_range(ref_arr[valid])
    nrmse = rmse / dr if dr > 0.0 else 0.0
    psnr = float("inf") if mse == 0.0 else 10.0 * math.log10((dr * dr) / mse)

    max_ulp, mean_ulp = compute_ulp_errors(r_v, t_v)
    psd_err = compute_psd_error(ref_arr, test_arr)
    entropy_bpp = shannon_entropy_bpp(ref_arr[valid])

    return {
        "linf": linf,
        "mae": mae,
        "mse": mse,
        "rmse": rmse,
        "nrmse": nrmse,
        "psnr": psnr,
        "bias": bias,
        "max_ulp": max_ulp,
        "mean_ulp": mean_ulp,
        "psd_err": psd_err,
        "shannon_entropy_bpp": entropy_bpp,
        "nan_mismatch_count": nan_mismatch,
    }
