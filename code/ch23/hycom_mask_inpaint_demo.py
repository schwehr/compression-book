"""Chapter 23 companion demo: coastline land-mask harmonic inpainting for HYCOM-like grids."""

from __future__ import annotations

import imagecodecs
import numpy as np


def make_masked_ocean_field(size: int = 64) -> tuple[np.ndarray, np.ndarray]:
    """Build a synthetic 2D ocean SST field with an irregular land mask (True = land)."""
    y, x = np.meshgrid(np.linspace(-1.0, 1.0, size), np.linspace(-1.0, 1.0, size), indexing="ij")
    land_mask = (x + 0.25 * np.sin(3.0 * y)) < -0.15
    sst = (18.0 + 4.0 * np.cos(1.5 * x) * np.sin(1.2 * y)).astype(np.float32)
    return sst, land_mask


def harmonic_inpaint(field: np.ndarray, mask: np.ndarray, iterations: int = 200) -> np.ndarray:
    """Fill masked cells by solving discrete Laplace equation while keeping valid cells exact."""
    out = field.astype(np.float32, copy=True)
    valid_mean = float(np.mean(field[~mask]))
    out[mask] = valid_mean
    for _ in range(iterations):
        padded = np.pad(out, 1, mode="edge")
        avg = 0.25 * (padded[:-2, 1:-1] + padded[2:, 1:-1] + padded[1:-1, :-2] + padded[1:-1, 2:])
        out[mask] = avg[mask]
    return out


def compare_sentinel_vs_inpaint(tol: float = 1e-3) -> dict[str, dict[str, float]]:
    """Compare SZ3 compression with -9999 sentinel vs. harmonic inpainting on masked land."""
    sst, land = make_masked_ocean_field(64)
    sentinel_arr = np.where(land, np.float32(-9999.0), sst)
    inpainted_arr = harmonic_inpaint(sst, land)

    b_sent = imagecodecs.sz3_encode(sentinel_arr, mode="abs", abs=tol)
    r_sent = imagecodecs.sz3_decode(b_sent, shape=sentinel_arr.shape, dtype=np.float32)

    b_inp = imagecodecs.sz3_encode(inpainted_arr, mode="abs", abs=tol)
    r_inp = imagecodecs.sz3_decode(b_inp, shape=inpainted_arr.shape, dtype=np.float32)

    ocean = ~land
    return {
        "sentinel_neg9999": {
            "bytes": float(len(b_sent)),
            "ratio": sentinel_arr.nbytes / len(b_sent),
            "ocean_max_err": float(np.max(np.abs(sst[ocean] - r_sent[ocean]))),
        },
        "harmonic_inpainted": {
            "bytes": float(len(b_inp)),
            "ratio": inpainted_arr.nbytes / len(b_inp),
            "ocean_max_err": float(np.max(np.abs(sst[ocean] - r_inp[ocean]))),
        },
    }


def mask_and_field_summary(tol: float = 1e-3, zstd_level: int = 19) -> dict[str, float | int]:
    """Describe the demo field and land mask, and the cost of storing the mask next to the SZ3 payload."""
    sst, land = make_masked_ocean_field(64)
    packed = np.packbits(land).tobytes()  # 1 bit per cell, row-major, MSB first
    mask_zstd = imagecodecs.zstd_encode(packed, level=zstd_level)
    assert np.array_equal(
        np.unpackbits(np.frombuffer(imagecodecs.zstd_decode(mask_zstd), dtype=np.uint8))[: land.size].reshape(
            land.shape
        ),
        land,
    )
    inpaint_bytes = len(imagecodecs.sz3_encode(harmonic_inpaint(sst, land), mode="abs", abs=tol))
    return {
        "cells": int(land.size),
        "land_cells": int(np.count_nonzero(land)),
        "land_fraction": float(np.mean(land)),
        "raw_bytes": int(sst.nbytes),
        "sst_min": float(sst.min()),
        "sst_max": float(sst.max()),
        "ocean_sst_min": float(sst[~land].min()),
        "ocean_sst_max": float(sst[~land].max()),
        "mask_packed_bytes": len(packed),
        "mask_zstd_level": int(zstd_level),
        "mask_zstd_bytes": len(mask_zstd),
        "inpainted_plus_mask_bytes": inpaint_bytes + len(mask_zstd),
        "inpainted_plus_mask_ratio": sst.nbytes / (inpaint_bytes + len(mask_zstd)),
    }


if __name__ == "__main__":
    print(compare_sentinel_vs_inpaint(tol=1e-3))
    print(mask_and_field_summary(tol=1e-3, zstd_level=19))
