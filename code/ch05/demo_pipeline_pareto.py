"""Chapter 5 companion script: unified 4-stage pipeline toy codec & Pareto frontier finder."""

from __future__ import annotations

import zlib
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class OperatingPoint:
    name: str
    bpp: float
    rmse: float
    encode_ms: float


def run_toy_four_stage(
    grid: np.ndarray,
    use_predictor: bool = True,
    quant_step: float = 0.0,
) -> tuple[float, float]:
    """Run a 4-stage (Quantizer -> Integer Predictor -> zlib) closed-loop pipeline."""
    x = np.asarray(grid, dtype=np.float64)
    if quant_step > 0.0:
        q = np.round(x / quant_step).astype(np.int16)
        recon = q.astype(np.float64) * quant_step
    else:
        q = np.round(x).astype(np.int16)
        recon = q.astype(np.float64)

    # 2D horizontal difference predictor on quantized int16 symbols
    payload_arr = np.diff(q, axis=1, prepend=0).astype(np.int16) if use_predictor else q

    comp = zlib.compress(payload_arr.tobytes(), level=6)
    bpp = (len(comp) * 8.0) / x.size
    rmse = float(np.sqrt(np.mean((x - recon) ** 2)))
    return bpp, rmse


def pareto_frontier(points: list[OperatingPoint]) -> list[OperatingPoint]:
    """Return non-dominated points minimizing both (bpp, rmse)."""
    ordered = sorted(points, key=lambda p: (p.bpp, p.rmse))
    frontier: list[OperatingPoint] = []
    best_rmse = float("inf")
    for pt in ordered:
        if pt.rmse < best_rmse:
            frontier.append(pt)
            best_rmse = pt.rmse
    return frontier


def main() -> None:
    rng = np.random.default_rng(559677208)
    yy, xx = np.mgrid[0:128, 0:128]
    dem = (
        200.0
        + 40.0 * np.sin(xx * 0.08 + 0.03 * yy)
        + 25.0 * np.cos(yy * 0.06)
        + rng.normal(0.0, 0.4, size=(128, 128))
    )

    pts: list[OperatingPoint] = []
    for pred in (False, True):
        for step in (0.125, 0.25, 0.5, 1.0, 2.0, 4.0):
            bpp, rmse = run_toy_four_stage(dem, use_predictor=pred, quant_step=step)
            pts.append(OperatingPoint(name=f"pred={pred},q={step}", bpp=bpp, rmse=rmse, encode_ms=0.0))

    front = pareto_frontier(pts)
    print(f"Evaluated {len(pts)} pipeline configs; {len(front)} sit on the Pareto frontier:")
    for p in front:
        print(f"  {p.name:18s} -> {p.bpp:6.3f} bpp, RMSE={p.rmse:6.3f}")
    print("All configs:")
    for p in pts:
        print(f"  {p.name:18s} -> {p.bpp:6.3f} bpp, RMSE={p.rmse:6.3f}")


if __name__ == "__main__":
    main()
