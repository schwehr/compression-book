"""Chapter 22 companion demo: error-bounded lossy scientific array compression."""

from __future__ import annotations

import imagecodecs
import numpy as np
import zfpy


def make_advected_vortex_cube(shape: tuple[int, int, int] = (32, 32, 32)) -> np.ndarray:
    """Generate a smooth 3D float32 scalar field resembling an advected vortex."""
    t, y, x = np.meshgrid(
        np.linspace(0.0, 1.0, shape[0]),
        np.linspace(-1.0, 1.0, shape[1]),
        np.linspace(-1.0, 1.0, shape[2]),
        indexing="ij",
    )
    cx = 0.35 * np.cos(2.0 * np.pi * t)
    cy = 0.35 * np.sin(2.0 * np.pi * t)
    r2 = (x - cx) ** 2 + (y - cy) ** 2
    return (10.0 * np.exp(-6.0 * r2) + 0.5 * np.sin(3.0 * x) * np.cos(3.0 * y)).astype(np.float32)


def bitround_ieee754(arr: np.ndarray, keepbits: int) -> np.ndarray:
    """Round-to-nearest-even keeping `keepbits` mantissa bits of float32 values."""
    if not 0 <= keepbits <= 23:
        raise ValueError("keepbits must be in [0, 23] for float32")
    drop = 23 - keepbits
    if drop == 0:
        return arr.copy()
    u = arr.astype(np.float32, copy=True).view(np.uint32)
    half_bit = np.uint32(1 << (drop - 1))
    lsb_mask = np.uint32(1 << drop)
    # Round-to-nearest ties-to-even (skip NaN/Inf)
    finite = np.isfinite(arr)
    tie_bias = np.where((u & lsb_mask) != 0, half_bit, half_bit - np.uint32(1))
    rounded = (u + tie_bias) & ~np.uint32((1 << drop) - 1)
    out = np.where(finite, rounded, u)
    return out.view(np.float32)


def evaluate_error_bounded_codecs(cube: np.ndarray, tol: float = 1e-3) -> dict[str, dict[str, float]]:
    """Run ZFP, SZ3, SPERR, and BitRound+Zstd on a 3D float32 cube."""
    raw_bytes = cube.nbytes
    results: dict[str, tuple[bytes, np.ndarray]] = {}

    z_bytes = zfpy.compress_numpy(cube, tolerance=tol)
    results["zfp_acc"] = (z_bytes, zfpy.decompress_numpy(z_bytes))

    z_rate_bytes = zfpy.compress_numpy(cube, rate=4.0)
    results["zfp_rate4"] = (z_rate_bytes, zfpy.decompress_numpy(z_rate_bytes))

    sz_bytes = imagecodecs.sz3_encode(cube, mode="abs", abs=tol)
    results["sz3_abs"] = (sz_bytes, imagecodecs.sz3_decode(sz_bytes, shape=cube.shape, dtype=cube.dtype))

    sp_bytes = imagecodecs.sperr_encode(cube, mode="pwe", level=tol)
    results["sperr_pwe"] = (sp_bytes, imagecodecs.sperr_decode(sp_bytes, shape=cube.shape, dtype=cube.dtype))

    br = bitround_ieee754(cube, keepbits=12)
    br_bytes = imagecodecs.zstd_encode(br.tobytes(), level=3)
    results["bitround12_zstd"] = (br_bytes, br)

    metrics: dict[str, dict[str, float]] = {}
    for name, (payload, recon) in results.items():
        diff = np.abs(cube - recon)
        max_err = float(np.max(diff))
        rmse = float(np.sqrt(np.mean((cube - recon) ** 2)))
        metrics[name] = {
            "bytes": float(len(payload)),
            "ratio": raw_bytes / len(payload),
            "max_err": max_err,
            "rmse": rmse,
        }
    return metrics


if __name__ == "__main__":
    cube = make_advected_vortex_cube()
    print(evaluate_error_bounded_codecs(cube, tol=1e-3))
