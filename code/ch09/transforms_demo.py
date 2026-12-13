"""Chapter 9 companion demo: 1D DCT-II, exact integer CDF 5/3 lifting, and KLT vs DCT."""

from __future__ import annotations

import numpy as np
from scipy.fft import dct, idct


def cdf53_forward_1d(x: list[int]) -> tuple[list[int], list[int]]:
    """Exact integer-to-integer CDF 5/3 wavelet lifting (even length)."""
    n = len(x)
    assert n % 2 == 0 and n >= 2
    s = [x[2 * i] for i in range(n // 2)]
    d = [x[2 * i + 1] for i in range(n // 2)]
    m = n // 2
    # Predict step: d[i] -= floor((s[i] + s[i+1]) / 2) with symmetric extension at right edge
    for i in range(m):
        s_right = s[i + 1] if i + 1 < m else s[i]
        d[i] = d[i] - ((s[i] + s_right) // 2)
    # Update step: s[i] += floor((d[i-1] + d[i] + 2) / 4) with symmetric extension at left edge
    for i in range(m):
        d_left = d[i - 1] if i > 0 else d[0]
        s[i] = s[i] + ((d_left + d[i] + 2) // 4)
    return s, d


def cdf53_inverse_1d(s: list[int], d: list[int]) -> list[int]:
    """Exact inverse of integer CDF 5/3 lifting (bit-identical recovery)."""
    m = len(s)
    s_rec = list(s)
    d_rec = list(d)
    for i in range(m):
        d_left = d_rec[i - 1] if i > 0 else d_rec[0]
        s_rec[i] = s_rec[i] - ((d_left + d_rec[i] + 2) // 4)
    for i in range(m):
        s_right = s_rec[i + 1] if i + 1 < m else s_rec[i]
        d_rec[i] = d_rec[i] + ((s_rec[i] + s_right) // 2)
    out: list[int] = []
    for i in range(m):
        out.append(s_rec[i])
        out.append(d_rec[i])
    return out


def compare_spectral_klt_vs_dct() -> dict[str, float]:
    """Compare 2-component energy compaction (KLT/PCA vs DCT-II) on correlated 8-band spectral cube."""
    rng = np.random.default_rng(559677208)
    # 500 pixels x 8 correlated spectral bands (with band 4 inverted absorption dip)
    latent = rng.normal(0.0, 1.0, size=(500, 1))
    weights = np.array([[1.0, 0.95, 0.9, 0.4, -0.8, 0.85, 0.9, 0.92]])
    spectra = latent @ weights + rng.normal(0.0, 0.05, size=(500, 8))
    spectra_centered = spectra - spectra.mean(axis=0, keepdims=True)
    total_energy = float(np.sum(spectra_centered**2))

    # KLT via SVD
    _, svals, _ = np.linalg.svd(spectra_centered, full_matrices=False)
    klt_top2 = float(np.sum(svals[:2] ** 2)) / total_energy

    # DCT-II along spectral axis
    dct_coeffs = dct(spectra_centered, type=2, norm="ortho", axis=1)
    dct_top2 = float(np.sum(dct_coeffs[:, :2] ** 2)) / total_energy
    return {"klt_top2_energy_frac": klt_top2, "dct_top2_energy_frac": dct_top2}


if __name__ == "__main__":
    sig = [10, 12, 14, 16, 100, 102, 104, 106]
    s, d = cdf53_forward_1d(sig)
    rec = cdf53_inverse_1d(s, d)
    print("CDF 5/3 signal:", sig)
    print("CDF 5/3 lowpass s:", s, "highpass d:", d, "exact?", rec == sig)
    dct_vals = dct(np.array(sig, dtype=np.float64), type=2, norm="ortho")
    print("DCT-II coeffs:", np.round(dct_vals, 2), "recon max err:", float(np.max(np.abs(idct(dct_vals, type=2, norm="ortho") - sig))))
    print("Spectral KLT vs DCT:", compare_spectral_klt_vs_dct())
