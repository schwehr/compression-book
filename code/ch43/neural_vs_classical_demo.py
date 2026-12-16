"""Pure-NumPy educational demonstrations for Chapter 43: Neural & Generative Compression.

1. Scale-Hyperprior Variance Conditioning: compares a single global Gaussian entropy
   model against a block-adaptive scale hyperprior (plus quantized side-info rate)
   on a spatially heterogeneous 2D field.
2. Generative Texture Injection vs. Scientific Invariants: contrasts an MMSE low-pass
   reconstruction against a distribution-matched high-frequency synthesis that looks
   spectrally sharp while violating L_inf bounds and injecting spurious local extrema.
3. Minimal Sinusoidal INR (SIREN-style) Fitting: trains a tiny 1D sinusoidal MLP
   in pure NumPy to represent 1,024 samples and evaluates float32 vs. 8-bit weight
   quantization error.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class HyperpriorResult:
    """Bitrate savings from conditioning Gaussian entropy on a local scale hyperprior."""

    global_bits_per_sample: float
    hyperprior_bits_per_sample: float
    side_info_bits_per_sample: float
    total_hyper_bits_per_sample: float


@dataclass(frozen=True)
class HallucinationResult:
    """Comparison between smooth MMSE decode and spectrally matched synthesis."""

    mmse_rmse: float
    mmse_linf: float
    mmse_extra_extrema: int
    synth_rmse: float
    synth_linf: float
    synth_extra_extrema: int


@dataclass(frozen=True)
class InrResult:
    """Implicit neural representation parameter budget vs. reconstruction quality."""

    num_samples: int
    num_params: int
    fp32_rmse: float
    int8_rmse: float
    int8_bytes_per_sample: float


_ERF_VEC = np.vectorize(math.erf, otypes=[np.float64])


def _discrete_gaussian_nll_bits(values: np.ndarray, scales: np.ndarray, step: float = 0.25) -> float:
    """Evaluate exact discretized zero-mean Gaussian negative log-likelihood via Phi CDF differences."""
    q = np.rint(values / step) * step
    sigma = np.maximum(scales, 0.25 * step)
    inv_sqrt2_sigma = 1.0 / (np.sqrt(2.0) * sigma)
    cdf_hi = 0.5 * (1.0 + _ERF_VEC((q + 0.5 * step) * inv_sqrt2_sigma))
    cdf_lo = 0.5 * (1.0 + _ERF_VEC((q - 0.5 * step) * inv_sqrt2_sigma))
    prob = np.clip(cdf_hi - cdf_lo, 1e-12, 1.0)
    return float(np.mean(-np.log2(prob)))


def simulate_hyperprior_rate(n: int = 128, block: int = 8, seed: int = 43) -> HyperpriorResult:
    """Show how a quantized local scale hyperprior shrinks latent entropy."""
    rng = np.random.default_rng(seed)
    yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, n), np.linspace(-1.0, 1.0, n), indexing="ij")
    # Spatially clustered scale map: calm background (sigma=0.35), active fault zone (sigma=4.5)
    true_sigma = np.where(np.abs(xx + 0.35 * yy) < 0.18, 4.5, 0.35)
    latents = rng.normal(0.0, true_sigma)

    global_scale = np.full_like(latents, float(np.std(latents)))
    global_bps = _discrete_gaussian_nll_bits(latents, global_scale)

    # Estimate per-block log-scale and quantize to 6 bits per block (64 samples -> 6/64 bps)
    blocks_y, blocks_x = n // block, n // block
    reshaped = latents.reshape(blocks_y, block, blocks_x, block)
    block_std = np.std(reshaped, axis=(1, 3))
    log_s = np.log2(np.maximum(block_std, 0.125))
    q_log_s = np.rint(log_s * 4.0) / 4.0  # 0.25 log2-step -> ~5-6 bits per block
    hat_sigma = np.repeat(np.repeat(2.0**q_log_s, block, axis=0), block, axis=1)

    hyper_bps = _discrete_gaussian_nll_bits(latents, hat_sigma)
    side_bps = 6.0 / (block * block)
    return HyperpriorResult(
        global_bits_per_sample=global_bps,
        hyperprior_bits_per_sample=hyper_bps,
        side_info_bits_per_sample=side_bps,
        total_hyper_bits_per_sample=hyper_bps + side_bps,
    )


def _count_local_maxima(arr: np.ndarray) -> int:
    center = arr[1:-1, 1:-1]
    is_max = np.ones_like(center, dtype=bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                continue
            shifted = arr[1 + dy : arr.shape[0] - 1 + dy, 1 + dx : arr.shape[1] - 1 + dx]
            is_max &= center > shifted
    return int(np.sum(is_max))


def demonstrate_hallucination_hazard(n: int = 64, seed: int = 43) -> HallucinationResult:
    """Compare smooth MMSE decode vs. texture-synthesized decode on a smooth ridge DEM."""
    rng = np.random.default_rng(seed)
    coords = np.linspace(-1.0, 1.0, n)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    # Smooth terrain ridge + fine single peak
    dem = 100.0 * np.exp(-((xx - 0.1) ** 2 + (yy + 0.1) ** 2) / 0.25) + 8.0 * np.sin(3.0 * xx)

    # MMSE low-pass lossy representation (keep only low spatial frequencies)
    spec = np.fft.rfft2(dem)
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.rfftfreq(n)[None, :]
    low_mask = (fy**2 + fx**2) <= (0.12**2)
    dem_mmse = np.fft.irfft2(spec * low_mask, s=(n, n))

    # Generative synthesis injects plausible high-frequency texture matching edge energy
    hf_energy = float(np.sqrt(np.mean((dem - dem_mmse) ** 2)))
    raw_noise = rng.normal(0.0, 1.0, size=(n, n))
    noise_spec = np.fft.rfft2(raw_noise) * (~low_mask)
    hf_synth = np.fft.irfft2(noise_spec, s=(n, n))
    hf_synth *= (hf_energy / max(float(np.std(hf_synth)), 1e-9))
    dem_synth = dem_mmse + hf_synth

    true_max = _count_local_maxima(dem)
    mmse_max = _count_local_maxima(dem_mmse)
    synth_max = _count_local_maxima(dem_synth)

    return HallucinationResult(
        mmse_rmse=float(np.sqrt(np.mean((dem_mmse - dem) ** 2))),
        mmse_linf=float(np.max(np.abs(dem_mmse - dem))),
        mmse_extra_extrema=max(0, mmse_max - true_max),
        synth_rmse=float(np.sqrt(np.mean((dem_synth - dem) ** 2))),
        synth_linf=float(np.max(np.abs(dem_synth - dem))),
        synth_extra_extrema=max(0, synth_max - true_max),
    )


def fit_tiny_siren_1d(
    num_samples: int = 1024,
    hidden: int = 16,
    omega0: float = 12.0,
    steps: int = 400,
    lr: float = 0.015,
    seed: int = 43,
) -> InrResult:
    """Fit a minimal 2-hidden-layer sinusoidal MLP (SIREN-style) to a 1D signal."""
    rng = np.random.default_rng(seed)
    x = np.linspace(-1.0, 1.0, num_samples, dtype=np.float64)[:, None]
    y = 0.6 * np.sin(6.0 * x) + 0.3 * np.cos(13.0 * x + 0.4) + 0.1 * x

    # Siren-style uniform initialization bounds
    w1 = rng.uniform(-1.0, 1.0, size=(1, hidden))
    b1 = rng.uniform(-np.pi, np.pi, size=(1, hidden))
    lim2 = np.sqrt(6.0 / hidden) / omega0
    w2 = rng.uniform(-lim2, lim2, size=(hidden, hidden))
    b2 = np.zeros((1, hidden))
    w3 = rng.uniform(-lim2, lim2, size=(hidden, 1))
    b3 = np.zeros((1, 1))

    def forward(
        pw1: np.ndarray,
        pb1: np.ndarray,
        pw2: np.ndarray,
        pb2: np.ndarray,
        pw3: np.ndarray,
        pb3: np.ndarray,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        z1 = omega0 * (x @ pw1) + pb1
        a1 = np.sin(z1)
        z2 = omega0 * (a1 @ pw2) + pb2
        a2 = np.sin(z2)
        out = a2 @ pw3 + pb3
        return out, z1, a1, z2, a2

    for step in range(steps):
        out, z1, a1, z2, a2 = forward(w1, b1, w2, b2, w3, b3)
        err = (2.0 / num_samples) * (out - y)
        dw3 = a2.T @ err
        db3 = np.sum(err, axis=0, keepdims=True)
        da2 = err @ w3.T
        dz2 = da2 * np.cos(z2)
        dw2 = omega0 * (a1.T @ dz2)
        db2 = np.sum(dz2, axis=0, keepdims=True)
        da1 = dz2 @ (omega0 * w2.T)
        dz1 = da1 * np.cos(z1)
        dw1 = omega0 * (x.T @ dz1)
        db1 = np.sum(dz1, axis=0, keepdims=True)

        decay = lr * (0.997**step)
        w1 -= decay * dw1
        b1 -= decay * db1
        w2 -= decay * dw2
        b2 -= decay * db2
        w3 -= decay * dw3
        b3 -= decay * db3

    pred_fp32, *_ = forward(
        w1.astype(np.float32),
        b1.astype(np.float32),
        w2.astype(np.float32),
        b2.astype(np.float32),
        w3.astype(np.float32),
        b3.astype(np.float32),
    )
    fp32_rmse = float(np.sqrt(np.mean((pred_fp32 - y) ** 2)))

    def q8(arr: np.ndarray) -> np.ndarray:
        amax = float(np.max(np.abs(arr)))
        if amax == 0.0:
            return arr
        scale = np.float32(amax / 127.0)
        return np.rint(arr / scale) * scale

    pred_int8, *_ = forward(q8(w1), q8(b1), q8(w2), q8(b2), q8(w3), q8(b3))
    int8_rmse = float(np.sqrt(np.mean((pred_int8 - y) ** 2)))
    num_params = w1.size + b1.size + w2.size + b2.size + w3.size + b3.size
    scale_header_bytes = 6 * 4  # six float32 per-tensor scale factors
    return InrResult(
        num_samples=num_samples,
        num_params=num_params,
        fp32_rmse=fp32_rmse,
        int8_rmse=int8_rmse,
        int8_bytes_per_sample=(num_params + scale_header_bytes) / float(num_samples),
    )


def main() -> None:
    hp = simulate_hyperprior_rate()
    print(
        f"Hyperprior: global={hp.global_bits_per_sample:.3f} bps, "
        f"hyper+side={hp.total_hyper_bits_per_sample:.3f} bps "
        f"(side={hp.side_info_bits_per_sample:.3f})"
    )
    hl = demonstrate_hallucination_hazard()
    print(
        f"Hallucination: MMSE RMSE={hl.mmse_rmse:.3f} Linf={hl.mmse_linf:.3f} "
        f"extra_max={hl.mmse_extra_extrema} | "
        f"Synth RMSE={hl.synth_rmse:.3f} Linf={hl.synth_linf:.3f} "
        f"extra_max={hl.synth_extra_extrema}"
    )
    inr = fit_tiny_siren_1d()
    print(
        f"Tiny SIREN ({inr.num_params} params for {inr.num_samples} samples, "
        f"{inr.int8_bytes_per_sample:.3f} B/sample at int8): "
        f"fp32_rmse={inr.fp32_rmse:.4f}, int8_rmse={inr.int8_rmse:.4f}"
    )


if __name__ == "__main__":
    main()
