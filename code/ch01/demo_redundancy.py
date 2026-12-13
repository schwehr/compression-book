"""Chapter 1 companion script: four redundancy modes and the incompressibility wall."""

from __future__ import annotations

import zlib

import numpy as np


def build_diagnostic_patches(size: int = 64, seed: int = 559677208) -> dict[str, np.ndarray]:
    """Build 64x64 uint8 patches illustrating spatial, spectral, temporal, and noise extremes."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size]

    # 1. Binary checkerboard (extreme periodic structure)
    checker = (((xx + yy) % 2) * 255).astype(np.uint8)

    # 2. Smooth 2D ramp (strong spatial correlation)
    ramp = np.clip((xx + yy) * (255.0 / (2 * (size - 1))), 0, 255).astype(np.uint8)

    # 3. Correlated 3-band RGB-like patch (strong spectral correlation: G=R+4, B=R-4)
    base = np.clip(128 + 60 * np.sin(xx * 0.15) * np.cos(yy * 0.15), 10, 245).astype(np.uint8)
    spectral = np.stack([base, np.clip(base.astype(np.int16) + 4, 0, 255).astype(np.uint8),
                         np.clip(base.astype(np.int16) - 4, 0, 255).astype(np.uint8)], axis=0)

    # 4. Uniform random noise (maximal zero-order entropy: ~8 bits/byte)
    noise = rng.integers(0, 256, size=(size, size), dtype=np.uint8)

    return {
        "checkerboard": checker,
        "smooth_ramp": ramp,
        "spectral_cube": spectral,
        "uniform_noise": noise,
    }


def measure_zlib_ratios(patches: dict[str, np.ndarray]) -> dict[str, tuple[int, int, float]]:
    """Measure raw bytes, zlib-compressed bytes, and ratio for each patch."""
    results: dict[str, tuple[int, int, float]] = {}
    for name, arr in patches.items():
        raw = arr.tobytes()
        comp = zlib.compress(raw, level=9)
        results[name] = (len(raw), len(comp), len(raw) / len(comp))
    return results


def main() -> None:
    patches = build_diagnostic_patches()
    stats = measure_zlib_ratios(patches)
    for name, (raw_b, comp_b, ratio) in stats.items():
        print(f"{name:15s}: raw={raw_b:6d} B, zlib={comp_b:6d} B, ratio={ratio:6.2f}x")

    # Show delta preconditioning effect on the smooth ramp
    ramp = patches["smooth_ramp"].astype(np.int16)
    diff_h = np.diff(ramp, axis=1, prepend=0).astype(np.int8)
    comp_diff = zlib.compress(diff_h.tobytes(), level=9)
    print(f"ramp+horiz_diff: raw={ramp.nbytes // 2:6d} B, zlib={len(comp_diff):6d} B")


if __name__ == "__main__":
    main()
