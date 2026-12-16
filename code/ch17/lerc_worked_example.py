"""Companion code for Chapter 17: Esri LERC block quantization, masks, and near-lossless checks."""

from __future__ import annotations

import imagecodecs
import numpy as np


def lerc_quantize_block(
    values: np.ndarray, valid_mask: np.ndarray, max_z_error: float
) -> tuple[np.ndarray, np.ndarray, int, float, float]:
    """Quantize a valid-masked block following Esri LERC's MaxZError formula."""
    vals = np.asarray(values, dtype=np.float64)
    mask = np.asarray(valid_mask, dtype=bool)
    valid_vals = vals[mask]
    if valid_vals.size == 0 or max_z_error <= 0.0:
        return vals.copy(), np.zeros_like(vals, dtype=np.int64), 0, 0.0, 0.0

    z_min = float(valid_vals.min())
    z_max = float(valid_vals.max())
    if z_max == z_min:
        recon = np.where(mask, z_min, np.nan)
        return recon, np.zeros_like(vals, dtype=np.int64), 0, z_min, z_max

    step = 2.0 * max_z_error
    n_steps = (z_max - z_min) / step
    # Lerc2 sizes the bit-stuffed block from the largest quantized index,
    # maxElem = (unsigned int)(maxVal + 0.5) with maxVal = (zMax - zMin) / (2 * maxZError)
    # (Lerc2.h ComputeMaxVal / GetValidDataAndStats, Lerc2.cpp WriteTile), and BitStuffer2 uses
    # the bit length of maxElem, i.e. ceil(log2(maxElem + 1)). maxElem == 0 is the constant-block
    # case and needs no bits.
    max_elem = int(np.floor(n_steps + 0.5))
    num_bits = max_elem.bit_length()

    q = np.zeros_like(vals, dtype=np.int64)
    q[mask] = np.floor((vals[mask] - z_min) / step + 0.5).astype(np.int64)

    recon = np.full_like(vals, np.nan, dtype=np.float64)
    recon[mask] = z_min + step * q[mask]
    # Clamp decoded values to [z_min, z_max] just as Lerc2 does
    recon[mask] = np.minimum(recon[mask], z_max)
    return recon, q, num_bits, z_min, z_max


def benchmark_lerc_error_sweep(
    dem: np.ndarray,
    valid_mask: np.ndarray,
    errors: tuple[float, ...] = (0.0, 1e-4, 1e-2, 0.1, 1.0),
    post_compression: str | None = None,
) -> list[dict[str, float | int | bool]]:
    """Run imagecodecs.lerc_encode across MaxZError values with an explicit validity mask."""
    results: list[dict[str, float | int | bool]] = []
    max_ulp = float(np.max(np.spacing(np.abs(dem[valid_mask])))) if np.issubdtype(dem.dtype, np.floating) else 0.0
    for err in errors:
        blob = imagecodecs.lerc_encode(dem, level=err, masks=valid_mask, compression=post_compression)
        dec, dec_mask = imagecodecs.lerc_decode(blob, masks=True)
        mask_preserved = bool(np.array_equal(valid_mask, dec_mask))
        max_abs_err = float(np.max(np.abs(dem[valid_mask] - dec[valid_mask])))
        results.append(
            {
                "max_z_error": float(err),
                "post_compression": post_compression or "none",
                "raw_bytes": int(dem.nbytes),
                "lerc_bytes": int(len(blob)),
                "ratio": float(dem.nbytes / len(blob)),
                "bpp": float(8.0 * len(blob) / dem.size),
                "observed_linf": max_abs_err,
                "max_ulp": max_ulp,
                "bound_respected": bool(max_abs_err <= err + max_ulp),
                "mask_preserved": mask_preserved,
            }
        )
    return results


if __name__ == "__main__":
    # Synthetic DEM patch with coastline mask (12 valid, 4 masked)
    patch = np.array(
        [
            [1222.2943, 1228.5000, 1235.1200, 1241.0000],
            [1230.0000, 1245.4000, 1255.8000, 0.0000],
            [1250.2000, 1264.7500, 1273.1000, 0.0000],
            [1268.0000, 1280.8725, 0.0000, 0.0000],
        ],
        dtype=np.float32,
    )
    mask = np.array(
        [
            [True, True, True, True],
            [True, True, True, False],
            [True, True, True, False],
            [True, True, False, False],
        ]
    )
    for tol in (0.01, 1.0):
        rec, q, nbits, zmin, zmax = lerc_quantize_block(patch, mask, tol)
        linf = float(np.max(np.abs(patch[mask] - rec[mask])))
        print(f"MaxZError={tol}: z_min={zmin:.4f}, z_max={zmax:.4f}, num_bits={nbits}, Linf={linf:.6f}")

    # Larger 256x256 smooth elevation + coastline mask for imagecodecs sweep
    yy, xx = np.mgrid[0:256, 0:256]
    dem = (1000.0 + 250.0 * np.sin(xx / 30.0) * np.cos(yy / 40.0) + 0.5 * xx).astype(np.float32)
    dem_mask = (xx + yy) > 100
    dem[~dem_mask] = -9999.0
    for comp in (None, "zstd"):
        for row in benchmark_lerc_error_sweep(dem, dem_mask, post_compression=comp):
            print(row)
