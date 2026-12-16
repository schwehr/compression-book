"""Unit tests for Chapter 26 lossy rate-distortion & Pareto inversion demo."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lossy_pareto_demo import run_lossy_pareto_sweep


def test_pareto_metrics_and_lerc_strict_bound() -> None:
    pts = run_lossy_pareto_sweep(n=128)
    by_key = {(p.dataset, p.codec, p.setting): p for p in pts}

    # LERC enforces strict pointwise |x - x_hat| <= maxzerror across all sweeps
    for eps_str, eps in [("0.25", 0.25), ("1.0", 1.0), ("5.0", 5.0)]:
        pt = by_key[("terrain_dem_f32", "lerc_zstd", f"maxzerror={eps_str}")]
        assert pt.linf <= eps + 1e-5

    # Metric divergence: JPEG q=75 looks very high in SSIM (>0.95) yet causes larger L_inf error than LERC eps=1.0
    jpg = by_key[("terrain_dem_f32", "jpeg1", "q=75")]
    lerc1 = by_key[("terrain_dem_f32", "lerc_zstd", "maxzerror=1.0")]
    assert jpg.ssim > 0.95
    assert jpg.linf > lerc1.linf

    # Tighter tolerance raises LERC bitrate and PSNR monotonically
    lerc5 = by_key[("terrain_dem_f32", "lerc_zstd", "maxzerror=5.0")]
    lerc025 = by_key[("terrain_dem_f32", "lerc_zstd", "maxzerror=0.25")]
    assert lerc025.bpp >= lerc1.bpp >= lerc5.bpp
    assert lerc025.psnr_db > lerc5.psnr_db
