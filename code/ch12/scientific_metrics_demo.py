"""Chapter 12 companion script: DEM D8 flow collapse and hyperspectral SAM/NDVI drift."""

from __future__ import annotations

import math

import numpy as np


def d8_flow_direction(dem: np.ndarray, cellsize: float = 10.0) -> np.ndarray:
    """Compute steepest-descent D8 outflow code (-1 = flat/sink, 0..7 = neighbor idx)."""
    rows, cols = dem.shape
    dirs = np.full((rows, cols), -1, dtype=np.int32)
    offsets = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    dists = [math.sqrt(2) if (dr != 0 and dc != 0) else 1.0 for dr, dc in offsets]

    for r in range(1, rows - 1):
        for c in range(1, cols - 1):
            best_slope = 0.0
            best_idx = -1
            for k, ((dr, dc), d) in enumerate(zip(offsets, dists, strict=True)):
                drop = (dem[r, c] - dem[r + dr, c + dc]) / (d * cellsize)
                if drop > best_slope:
                    best_slope = drop
                    best_idx = k
            dirs[r, c] = best_idx
    return dirs


def floodplain_quantization_failure() -> dict[str, float]:
    """Compare D8 sinks on a gentle 0.5% slope DEM before vs. after 1 m quantization."""
    y, x = np.mgrid[0:16, 0:16]
    # Gentle 0.5% floodplain sloping south-east (0.05 m drop per 10 m pixel)
    dem = 100.0 - 0.05 * x - 0.05 * y
    dem_q1m = np.round(dem)

    d_orig = d8_flow_direction(dem, cellsize=10.0)[1:-1, 1:-1]
    d_quant = d8_flow_direction(dem_q1m, cellsize=10.0)[1:-1, 1:-1]

    sinks_orig = float(np.mean(d_orig == -1))
    sinks_quant = float(np.mean(d_quant == -1))
    rmse = float(np.sqrt(np.mean((dem_q1m - dem) ** 2)))
    return {"rmse_m": rmse, "sinks_orig_frac": sinks_orig, "sinks_quant_frac": sinks_quant}


def spectral_sam_and_ndvi(red: float, nir: float, d_red: float, d_nir: float) -> dict[str, float]:
    """Compute SAM (radians & degrees) and NDVI drift for a 2-band vegetation vector."""
    s = np.array([red, nir], dtype=np.float64)
    s_hat = np.array([red + d_red, nir + d_nir], dtype=np.float64)
    cos_t = np.clip(np.dot(s, s_hat) / (np.linalg.norm(s) * np.linalg.norm(s_hat)), -1.0, 1.0)
    sam_rad = float(np.arccos(cos_t))
    ndvi = (nir - red) / (nir + red)
    ndvi_hat = (s_hat[1] - s_hat[0]) / (s_hat[1] + s_hat[0])
    return {
        "sam_deg": math.degrees(sam_rad),
        "ndvi": ndvi,
        "ndvi_hat": ndvi_hat,
        "delta_ndvi": ndvi_hat - ndvi,
    }


def main() -> None:
    print("=== Floodplain 1 m Quantization D8 Failure ===")
    print(floodplain_quantization_failure())
    print("\n=== Sunlit vs. Shadow Vegetation (+/-2 count quantization) ===")
    print("Sunlit (40, 240):", spectral_sam_and_ndvi(40, 240, +2, -2))
    print("Shadow ( 4,  24):", spectral_sam_and_ndvi(4, 24, +2, -2))


if __name__ == "__main__":
    main()
