"""Demonstrations of physics-coupled residual coding and task/perception R-D bounds.

Used in Chapter 42 (*The Future: Information Limits, Neural Codecs, and Physics*)
to illustrate:
1. Cross-field physical coupling: encoding 2D geostrophic (u, v, p) fields via
   streamfunction / pressure-gradient prediction vs. independent channel coding,
   and comparing discrete divergence preservation.
2. Rate-Distortion-Perception and Task-Distortion trade-offs on correlated
   Gaussian sources: MMSE vs. distribution-preserving reconstruction (factor-of-2
   MSE penalty at zero distributional divergence) and task-filtered bottlenecks.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class CoupledFieldResult:
    """Compression metrics comparing independent vs. physics-coupled coding."""

    grid_size: int
    indep_bytes: int
    coupled_bytes: int
    indep_rmse_u: float
    coupled_rmse_u: float
    indep_div_rms: float
    coupled_div_rms: float


@dataclass(frozen=True)
class PerceptionTaskResult:
    """Distortion and perceptual mismatch for MMSE vs. distribution-matched coding."""

    mmse_mse: float
    real_mse: float
    mmse_var_ratio: float
    real_var_ratio: float
    task_only_mse_x: float
    task_only_mse_y: float


def _periodic_grad_x(field: np.ndarray, dx: float) -> np.ndarray:
    return (np.roll(field, -1, axis=1) - np.roll(field, 1, axis=1)) / (2.0 * dx)


def _periodic_grad_y(field: np.ndarray, dy: float) -> np.ndarray:
    return (np.roll(field, -1, axis=0) - np.roll(field, 1, axis=0)) / (2.0 * dy)


def generate_geostrophic_fields(
    n: int = 64,
    seed: int = 42,
    ageostrophic_sigma: float = 0.02,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Generate synthetic 2D (u, v, p) fields close to geostrophic balance.

    Returns (u, v, p, dx) on a [0, 2*pi)^2 periodic grid.
    """
    rng = np.random.default_rng(seed)
    dx = 2.0 * np.pi / n
    coords = np.linspace(0.0, 2.0 * np.pi, n, endpoint=False)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")

    psi = np.zeros((n, n), dtype=np.float64)
    for kx in range(1, 5):
        for ky in range(1, 5):
            amp = rng.normal(0.0, 1.0 / (kx**2 + ky**2))
            phase = rng.uniform(0.0, 2.0 * np.pi)
            psi += amp * np.sin(kx * xx + ky * yy + phase)

    # Geostrophic velocity from streamfunction: u = -dpsi/dy, v = dpsi/dx, p = psi
    u_geo = -_periodic_grad_y(psi, dx)
    v_geo = _periodic_grad_x(psi, dx)

    # Smooth ageostrophic perturbation (non-zero divergence noise)
    u = u_geo + rng.normal(0.0, ageostrophic_sigma, size=(n, n))
    v = v_geo + rng.normal(0.0, ageostrophic_sigma, size=(n, n))
    p = psi + rng.normal(0.0, ageostrophic_sigma * 0.5, size=(n, n))
    return u, v, p, dx


def _uniform_quantize_zlib(arr: np.ndarray, step: float) -> tuple[np.ndarray, bytes]:
    q = np.rint(arr / step).astype(np.int16)
    payload = zlib.compress(q.tobytes(), level=6)
    return q.astype(np.float64) * step, payload


def benchmark_coupled_fields(
    n: int = 64,
    step: float = 0.01,
    seed: int = 42,
) -> CoupledFieldResult:
    """Compare independent coding of (u, v, p) against pressure-predicted residual coding."""
    u, v, p, dx = generate_geostrophic_fields(n=n, seed=seed)

    u_ind, bu = _uniform_quantize_zlib(u, step)
    v_ind, bv = _uniform_quantize_zlib(v, step)
    p_ind, bp = _uniform_quantize_zlib(p, step)
    indep_bytes = len(bu) + len(bv) + len(bp)

    # Coupled scheme: encode p first, predict u, v from decoded p_ind, encode residuals
    u_pred = -_periodic_grad_y(p_ind, dx)
    v_pred = _periodic_grad_x(p_ind, dx)
    du_rec, bdu = _uniform_quantize_zlib(u - u_pred, step)
    dv_rec, bdv = _uniform_quantize_zlib(v - v_pred, step)
    u_cpl = u_pred + du_rec
    v_cpl = v_pred + dv_rec
    coupled_bytes = len(bp) + len(bdu) + len(bdv)

    div_ind = _periodic_grad_x(u_ind, dx) + _periodic_grad_y(v_ind, dx)
    div_cpl = _periodic_grad_x(u_cpl, dx) + _periodic_grad_y(v_cpl, dx)

    return CoupledFieldResult(
        grid_size=n,
        indep_bytes=indep_bytes,
        coupled_bytes=coupled_bytes,
        indep_rmse_u=float(np.sqrt(np.mean((u_ind - u) ** 2))),
        coupled_rmse_u=float(np.sqrt(np.mean((u_cpl - u) ** 2))),
        indep_div_rms=float(np.sqrt(np.mean(div_ind**2))),
        coupled_div_rms=float(np.sqrt(np.mean(div_cpl**2))),
    )


def perception_vs_task_tradeoff(
    num_samples: int = 20000,
    noise_std: float = 0.75,
    seed: int = 42,
) -> PerceptionTaskResult:
    """Demonstrate the Blau-Michaeli perception-distortion factor and task bottlenecks.

    1) Single Gaussian source X ~ N(0, 1) observed through noisy channel Z = X + N(0, noise_std^2):
       - MMSE estimator minimizes MSE but shrinks marginal variance below 1.
       - Distribution-matched estimator matches Var(X_hat) = 1 at roughly 2x MMSE MSE
         when adding independent posterior noise or rescaling (exact posterior sampling
         doubles MMSE distortion).
    2) Two-component Gaussian source (X_sig, X_nuis) ~ N(0, I_2) with task Y = X_sig:
       a task-oriented codec that drops X_nuis achieves zero task distortion on Y while
       retaining full MSE 1.0 on the nuisance component of X.
    """
    rng = np.random.default_rng(seed)
    x = rng.normal(0.0, 1.0, size=num_samples)
    z = x + rng.normal(0.0, noise_std, size=num_samples)

    # Optimal MMSE posterior mean: alpha * Z
    alpha = 1.0 / (1.0 + noise_std**2)
    post_var = (noise_std**2) / (1.0 + noise_std**2)
    x_mmse = alpha * z

    # Exact posterior sample: X_real = alpha * Z + N(0, post_var) matches N(0, 1)
    # and attains MSE = 2 * post_var = 2 * D_MMSE (Blau & Michaeli 2018 Gaussian bound).
    x_real = x_mmse + rng.normal(0.0, np.sqrt(post_var), size=num_samples)

    x_sig = rng.normal(0.0, 1.0, size=num_samples)
    x_nuis = rng.normal(0.0, 1.0, size=num_samples)
    y = x_sig
    # Task-oriented bottleneck keeps X_sig and sets X_nuis_hat = 0
    task_only_mse_x = float(0.5 * (np.mean((x_sig - x_sig) ** 2) + np.mean((0.0 - x_nuis) ** 2)))
    task_only_mse_y = float(np.mean((x_sig - y) ** 2))

    return PerceptionTaskResult(
        mmse_mse=float(np.mean((x_mmse - x) ** 2)),
        real_mse=float(np.mean((x_real - x) ** 2)),
        mmse_var_ratio=float(np.var(x_mmse) / np.var(x)),
        real_var_ratio=float(np.var(x_real) / np.var(x)),
        task_only_mse_x=task_only_mse_x,
        task_only_mse_y=task_only_mse_y,
    )


def main() -> None:
    cpl = benchmark_coupled_fields()
    print(
        f"Coupled 2D geostrophic (64x64): indep={cpl.indep_bytes} B, "
        f"coupled={cpl.coupled_bytes} B "
        f"({100.0 * (1.0 - cpl.coupled_bytes / cpl.indep_bytes):.1f}% savings), "
        f"RMSE_u indep={cpl.indep_rmse_u:.5f} vs coupled={cpl.coupled_rmse_u:.5f}"
    )
    pt = perception_vs_task_tradeoff()
    print(
        f"Perception-Distortion: D_MMSE={pt.mmse_mse:.4f} (var ratio={pt.mmse_var_ratio:.3f}), "
        f"D_real={pt.real_mse:.4f} (var ratio={pt.real_var_ratio:.3f}, "
        f"ratio={pt.real_mse / pt.mmse_mse:.3f}x)"
    )
    print(
        f"Task-Bottleneck: MSE(X)={pt.task_only_mse_x:.4f}, MSE(Y)={pt.task_only_mse_y:.4f}"
    )


if __name__ == "__main__":
    main()
