"""Chapter 10 companion script: Identical-MSE illusions and IEEE-754 ULP distance."""

from __future__ import annotations

import numpy as np


def identical_mse_illusions(size: int = 64) -> dict[str, dict[str, float]]:
    """Construct three perturbations of a smooth 2D ramp with exact MSE = 100.0."""
    y, x = np.mgrid[0:size, 0:size]
    ref = ((x + y) * (200.0 / (2 * (size - 1))) + 20.0).astype(np.float64)

    # Case 1: Constant bias +10 -> MSE = 100, Linf = 10, Bias = +10
    bias_img = ref + 10.0

    # Case 2: Zero-mean +/-10 checkerboard -> MSE = 100, Linf = 10, Bias = 0
    checker = np.where((x + y) % 2 == 0, 10.0, -10.0)
    checker_img = ref + checker

    # Case 3: Single localized spike of +10*size -> (10*size)^2 / size^2 = 100
    spike_img = ref.copy()
    spike_img[size // 2, size // 2] += 10.0 * size

    results: dict[str, dict[str, float]] = {}
    for name, dist in [
        ("uniform_bias_10", bias_img),
        ("checker_pm10", checker_img),
        ("single_spike", spike_img),
    ]:
        err = dist - ref
        mse = float(np.mean(err**2))
        rmse = float(np.sqrt(mse))
        mae = float(np.mean(np.abs(err)))
        linf = float(np.max(np.abs(err)))
        bias = float(np.mean(err))
        psnr = float(20.0 * np.log10(255.0 / rmse))
        results[name] = {
            "mse": mse,
            "rmse": rmse,
            "mae": mae,
            "linf": linf,
            "bias": bias,
            "psnr_db": psnr,
        }
    return results


def float32_ulp_distance(a: float, b: float) -> int:
    """Compute exact IEEE-754 float32 ULP distance for finite non-NaN numbers."""
    ua = int(np.asarray(a, dtype=np.float32).view(np.uint32))
    ub = int(np.asarray(b, dtype=np.float32).view(np.uint32))

    # Map sign-magnitude float bits monotonically onto signed integer ordering
    def to_signed_mag(u: int) -> int:
        return -(u & 0x7FFFFFFF) if (u & 0x80000000) else (u & 0x7FFFFFFF)

    return abs(to_signed_mag(ua) - to_signed_mag(ub))


def main() -> None:
    print("=== Identical-MSE (MSE = 100.0) Perturbations ===")
    for name, m in identical_mse_illusions(64).items():
        print(
            f"{name:18s} | MSE={m['mse']:6.2f} PSNR={m['psnr_db']:5.2f} dB "
            f"| MAE={m['mae']:5.2f} Linf={m['linf']:6.1f} Bias={m['bias']:+5.2f}"
        )

    print("\n=== IEEE-754 float32 ULP Examples ===")
    for a, b in [(1.0, 1.0001), (1000.0, 1000.1), (-0.0, 0.0)]:
        print(f"ULP({a}, {b}) = {float32_ulp_distance(a, b)}")


if __name__ == "__main__":
    main()
