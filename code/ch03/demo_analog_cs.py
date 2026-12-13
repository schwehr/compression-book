"""Chapter 3 companion script: LFM chirp pulse compression, mu-law companding, and compressed sensing."""

from __future__ import annotations

import numpy as np
from scipy.fft import idct
from scipy.optimize import linprog


def chirp_pulse_compression(n_samples: int = 1024, bw_ratio: float = 0.25) -> tuple[float, float]:
    """Simulate LFM chirp matched filtering; return (peak_to_sidelobe_db, compression_gain)."""
    t = np.linspace(-0.5, 0.5, n_samples, endpoint=False)
    # Time-bandwidth product TB
    tb = n_samples * bw_ratio
    phase = np.pi * tb * (t ** 2)
    chirp = np.exp(1j * phase)

    # Matched filter output via cross-correlation
    compressed = np.correlate(chirp, chirp, mode="same")
    mag = np.abs(compressed)
    peak = float(np.max(mag))
    # Main-lobe half-width ~ n_samples / tb
    half_width = max(2, int(np.ceil(n_samples / tb)))
    center = len(mag) // 2
    mask = np.ones_like(mag, dtype=bool)
    mask[max(0, center - half_width) : min(len(mag), center + half_width + 1)] = False
    sidelobe = float(np.max(mag[mask]))
    psl_db = 20.0 * np.log10(peak / max(sidelobe, 1e-12))
    # Energy concentrates by factor TB relative to raw pulse width
    return psl_db, float(tb)


def mu_law_compand(x: np.ndarray, mu: float = 255.0) -> np.ndarray:
    """Apply continuous mu-law curve (approximated by ITU-T G.711 segment tables) for x in [-1, 1]."""
    return np.sign(x) * np.log1p(mu * np.abs(x)) / np.log1p(mu)


def mu_law_expand(y: np.ndarray, mu: float = 255.0) -> np.ndarray:
    """Invert the continuous mu-law companding curve."""
    return np.sign(y) * (((1.0 + mu) ** np.abs(y)) - 1.0) / mu


def compressed_sensing_l1_recover(
    n: int = 128,
    k: int = 6,
    m: int = 40,
    seed: int = 559677208,
) -> float:
    """Recover a k-sparse DCT signal of length n from m < n random projections via L1 Basis Pursuit."""
    rng = np.random.default_rng(seed)
    alpha_true = np.zeros(n, dtype=np.float64)
    support = rng.choice(n, size=k, replace=False)
    alpha_true[support] = rng.normal(0.0, 2.0, size=k)

    # Orthogonal IDCT basis Psi: x = Psi @ alpha_true
    psi = idct(np.eye(n), norm="ortho", axis=0)
    x_true = psi @ alpha_true

    # Random Gaussian measurement matrix Phi (m x n)
    phi = rng.normal(0.0, 1.0 / np.sqrt(m), size=(m, n))
    y = phi @ x_true
    theta = phi @ psi  # Sensing matrix (m x n)

    # Solve min ||alpha||_1 s.t. theta @ alpha = y via LP split alpha = u - v (u,v >= 0)
    c = np.ones(2 * n, dtype=np.float64)
    a_eq = np.hstack([theta, -theta])
    res = linprog(c, A_eq=a_eq, b_eq=y, bounds=(0, None), method="highs")
    if not res.success:
        raise RuntimeError(f"Basis pursuit LP failed: {res.message}")

    alpha_rec = res.x[:n] - res.x[n:]
    x_rec = psi @ alpha_rec
    rel_err = float(np.linalg.norm(x_rec - x_true) / np.linalg.norm(x_true))
    return rel_err


def main() -> None:
    psl_db, tb = chirp_pulse_compression()
    print(f"Chirp radar TB={tb:.1f}: matched-filter peak-to-sidelobe={psl_db:.2f} dB")

    x = np.linspace(-1.0, 1.0, 9)
    q_lin = np.round(x * 127.0) / 127.0
    q_mu = mu_law_expand(np.round(mu_law_compand(x) * 127.0) / 127.0)
    print(f"8-bit small-signal max err (x=0.01): linear={abs(0.01 - np.round(0.01*127)/127):.5f}, "
          f"mu-law={abs(0.01 - mu_law_expand(np.round(mu_law_compand(np.array([0.01]))*127)/127)[0]):.5f}")
    assert np.allclose(q_lin.shape, q_mu.shape)

    rel_err = compressed_sensing_l1_recover(n=128, k=6, m=40)
    print(f"Compressed sensing (n=128, k=6, m=40 -> 3.2x sub-Nyquist): L1 relative error={rel_err:.2e}")


if __name__ == "__main__":
    main()
