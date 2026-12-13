"""Chapter 2 companion script: Shannon entropy, KL divergence, and Blahut-Arimoto R(D)."""

from __future__ import annotations

import numpy as np


def shannon_entropy(probs: np.ndarray) -> float:
    """Compute discrete Shannon entropy H(X) in bits/symbol."""
    p = np.asarray(probs, dtype=np.float64)
    p = p[p > 0.0]
    return float(-np.sum(p * np.log2(p)))


def kl_divergence(p: np.ndarray, q: np.ndarray) -> float:
    """Compute D_KL(p || q) in bits/symbol."""
    p_arr = np.asarray(p, dtype=np.float64)
    q_arr = np.asarray(q, dtype=np.float64)
    mask = p_arr > 0.0
    return float(np.sum(p_arr[mask] * np.log2(p_arr[mask] / q_arr[mask])))


def blahut_arimoto_rd(
    p_x: np.ndarray,
    distortion_matrix: np.ndarray,
    beta: float,
    n_iter: int = 200,
) -> tuple[float, float]:
    """Compute a single (D, R) point on the rate-distortion curve via Blahut-Arimoto.

    Args:
        p_x: Source probability distribution of shape (M,).
        distortion_matrix: Distortion d(x, x_hat) of shape (M, N).
        beta: Negative slope Lagrange multiplier (> 0).
        n_iter: Number of alternating minimization iterations.

    Returns:
        (expected_distortion, rate_bits)
    """
    p = np.asarray(p_x, dtype=np.float64)
    d_mat = np.asarray(distortion_matrix, dtype=np.float64)
    m, n = d_mat.shape
    assert p.shape == (m,)

    q_y = np.full(n, 1.0 / n, dtype=np.float64)
    exp_neg_bd = np.exp(-beta * d_mat)

    q_y_given_x = np.zeros((m, n), dtype=np.float64)
    for _ in range(n_iter):
        unnorm = q_y[None, :] * exp_neg_bd
        q_y_given_x = unnorm / np.sum(unnorm, axis=1, keepdims=True)
        q_y = np.maximum(p @ q_y_given_x, 1e-15)
        q_y /= np.sum(q_y)

    dist = float(np.sum(p[:, None] * q_y_given_x * d_mat))
    ratio = np.where(q_y_given_x > 1e-15, q_y_given_x / q_y[None, :], 1.0)
    rate = float(np.sum(p[:, None] * q_y_given_x * np.log2(np.maximum(ratio, 1e-15))))
    return dist, max(0.0, rate)


def main() -> None:
    p = np.array([0.5, 0.25, 0.125, 0.125])
    q_unif = np.array([0.25, 0.25, 0.25, 0.25])
    print(f"H(p)        = {shannon_entropy(p):.4f} bits/symbol")
    print(f"D_KL(p||q)  = {kl_divergence(p, q_unif):.4f} bits/symbol")
    print(f"H(p, q)     = {shannon_entropy(p) + kl_divergence(p, q_unif):.4f} bits/symbol")

    # 4-level source with squared-error distortion d(i, j) = (i - j)^2
    levels = np.arange(4, dtype=np.float64)
    d_mat = (levels[:, None] - levels[None, :]) ** 2
    print("\nBlahut-Arimoto R(D) sweep:")
    for beta in [0.1, 0.5, 1.0, 2.0, 5.0]:
        dist, rate = blahut_arimoto_rd(p, d_mat, beta=beta)
        print(f"  beta={beta:4.1f} -> D={dist:6.4f}, R(D)={rate:6.4f} bits/symbol")


if __name__ == "__main__":
    main()
