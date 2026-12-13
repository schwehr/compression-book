"""Companion code for Chapter 18: Minimal CCSDS 123.0-B-2 closed-loop predictor & SAR BAQ/FDBAQ."""

from __future__ import annotations

import imagecodecs
import numpy as np


def ccsds123_predict_quantize_cube(
    cube: np.ndarray, abs_err_limit: int = 0
) -> tuple[np.ndarray, np.ndarray, int]:
    """Minimal CCSDS 123.0-B-2-inspired 3D causal predictor with in-loop absolute error bound.

    Uses BSQ ordering (Z, Y, X) on uint16/int32 samples, combining spatial local-difference
    prediction (left/north/northwest) with cross-band spectral prediction from reconstructed
    neighbors s_hat so quantization errors never accumulate across bands or lines.
    """
    s = np.asarray(cube, dtype=np.int64)
    z_bands, height, width = s.shape
    s_hat = np.zeros_like(s, dtype=np.int64)
    mapped_res = np.zeros_like(s, dtype=np.int64)
    step = 2 * abs_err_limit + 1

    # Adaptive spectral weight w_z (fixed-point LMS style, scaled by 256)
    w_prev = 256  # Initial unit weight on previous band
    for z in range(z_bands):
        for y in range(height):
            for x in range(width):
                # Causal reconstructed spatial neighbors in current band
                if x > 0 and y > 0:
                    s_w = s_hat[z, y, x - 1]
                    s_n = s_hat[z, y - 1, x]
                    s_nw = s_hat[z, y - 1, x - 1]
                    spatial_pred = s_w + s_n - s_nw
                elif x > 0:
                    spatial_pred = s_hat[z, y, x - 1]
                elif y > 0:
                    spatial_pred = s_hat[z, y - 1, x]
                else:
                    spatial_pred = int(s[0, 0, 0]) if z == 0 else s_hat[z - 1, 0, 0]

                if z > 0:
                    if x > 0 and y > 0:
                        p_spatial_diff = (
                            (s_hat[z - 1, y, x - 1] + s_hat[z - 1, y - 1, x] - s_hat[z - 1, y - 1, x - 1])
                            - s_hat[z - 1, y, x]
                        )
                        pred = s_hat[z - 1, y, x] + ((w_prev * (spatial_pred - s_hat[z - 1, y, x] + p_spatial_diff)) >> 8)
                    else:
                        pred = s_hat[z - 1, y, x]
                else:
                    pred = spatial_pred

                err = int(s[z, y, x] - pred)
                if abs_err_limit == 0:
                    q = err
                else:
                    q = int(np.sign(err) * ((abs(err) + abs_err_limit) // step))

                recon = int(pred + q * step)
                s_hat[z, y, x] = recon

                # Sign-LMS weight update using reconstructed error
                if z > 0 and x > 0 and y > 0:
                    diff_s = spatial_pred - s_hat[z - 1, y, x]
                    if diff_s != 0:
                        w_prev = int(np.clip(w_prev + np.sign(recon - pred) * np.sign(diff_s), 0, 512))

                # Non-negative Rice mapping (even=non-negative, odd=negative)
                mapped_res[z, y, x] = 2 * q if q >= 0 else -2 * q - 1

    # Entropy-code mapped residuals via CCSDS 121.0 (libaec)
    max_val = int(mapped_res.max())
    if max_val <= 255:
        enc_arr = mapped_res.astype(np.uint8)
    elif max_val <= 65535:
        enc_arr = mapped_res.astype(np.uint16)
    else:
        enc_arr = mapped_res.astype(np.uint32)
    aec_bytes = imagecodecs.aec_encode(enc_arr, flags=0, blocksize=16, rsi=128)
    return s_hat, mapped_res, len(aec_bytes)


def _lloyd_max_gaussian_codebook(bits: int) -> tuple[np.ndarray, np.ndarray]:
    """Return precomputed symmetric unit-variance Gaussian Lloyd-Max thresholds & levels."""
    # Exact unit-Gaussian optimal scalar quantizer centroids (Max 1960) for 2, 3, 4 bits
    if bits == 2:
        levels = np.array([-1.510, -0.4528, 0.4528, 1.510], dtype=np.float64)
        bounds = np.array([-0.9816, 0.0, 0.9816], dtype=np.float64)
    elif bits == 3:
        levels = np.array([-2.152, -1.344, -0.756, -0.2451, 0.2451, 0.756, 1.344, 2.152], dtype=np.float64)
        bounds = np.array([-1.748, -1.050, -0.5006, 0.0, 0.5006, 1.050, 1.748], dtype=np.float64)
    elif bits == 4:
        # 16-level unit Gaussian Lloyd-Max approximation (Max 1960)
        levels = np.array(
            [-2.733, -2.069, -1.618, -1.256, -0.9424, -0.6568, -0.3881, -0.1284,
             0.1284, 0.3881, 0.6568, 0.9424, 1.256, 1.618, 2.069, 2.733],
            dtype=np.float64,
        )
        bounds = 0.5 * (levels[:-1] + levels[1:])
    else:
        raise ValueError("Supported bits: 2, 3, 4")
    return bounds, levels


def simulate_sar_baq_vs_fdbaq(n_blocks: int = 16, block_len: int = 128, seed: int = 7) -> dict[str, dict[str, float]]:
    """Simulate Magellan-style fixed 3-bit BAQ vs. dynamic FDBAQ across varying SNR SAR blocks."""
    rng = np.random.default_rng(seed)
    # Alternate low-variance ocean/shadow echoes and high-variance urban/corner-reflector echoes
    sigmas = np.where(np.arange(n_blocks) % 3 == 0, 12.0, 1.5)
    iq = np.zeros((n_blocks, block_len), dtype=np.complex128)
    for b, sig in enumerate(sigmas):
        iq[b] = sig * (rng.standard_normal(block_len) + 1j * rng.standard_normal(block_len))

    def quantize_array(arr: np.ndarray, bit_alloc: np.ndarray) -> np.ndarray:
        out = np.zeros_like(arr)
        for b in range(n_blocks):
            bits = int(bit_alloc[b])
            bounds, levels = _lloyd_max_gaussian_codebook(bits)
            # Estimate block std dev from |I| + |Q| (classic BAQ magnitude estimator)
            est_sigma = float(np.mean(np.abs(arr[b].real) + np.abs(arr[b].imag)) * np.sqrt(np.pi / 2.0) / 2.0)
            est_sigma = max(est_sigma, 1e-9)
            re_idx = np.digitize(arr[b].real / est_sigma, bounds)
            im_idx = np.digitize(arr[b].imag / est_sigma, bounds)
            out[b] = est_sigma * (levels[re_idx] + 1j * levels[im_idx])
        return out

    # Fixed 3-bit BAQ (uniform 3.0 bits/sample)
    baq3 = quantize_array(iq, np.full(n_blocks, 3, dtype=np.int64))
    # Dynamic FDBAQ: 4 bits on high-sigma target blocks, 2 bits on low-sigma background blocks
    fd_bits = np.where(sigmas > 5.0, 4, 2)
    fdbaq = quantize_array(iq, fd_bits)

    def metrics(ref: np.ndarray, rec: np.ndarray, avg_bits: float) -> dict[str, float]:
        sig_pow = float(np.mean(np.abs(ref) ** 2))
        err_pow = float(np.mean(np.abs(ref - rec) ** 2))
        sqnr_db = 10.0 * np.log10(sig_pow / max(err_pow, 1e-18))
        # High-RCS target blocks only
        hi = sigmas > 5.0
        hi_sqnr = 10.0 * np.log10(
            float(np.mean(np.abs(ref[hi]) ** 2)) / max(float(np.mean(np.abs(ref[hi] - rec[hi]) ** 2)), 1e-18)
        )
        phase_err = float(np.mean(np.abs(np.angle(ref * np.conj(rec)))))
        return {
            "avg_bits_per_sample": avg_bits,
            "overall_sqnr_db": sqnr_db,
            "high_rcs_sqnr_db": hi_sqnr,
            "mean_phase_err_rad": phase_err,
        }

    return {
        "BAQ_3bit": metrics(iq, baq3, 3.0),
        "FDBAQ_2_4bit": metrics(iq, fdbaq, float(np.mean(fd_bits))),
    }


if __name__ == "__main__":
    # Synthetic 8-band 32x32 hyperspectral cube with spectral correlation + absorption feature
    zz, yy, xx = np.mgrid[0:8, 0:32, 0:32]
    base = 1000.0 + 300.0 * np.sin(xx / 5.0) * np.cos(yy / 6.0)
    spectral_scale = np.array([1.0, 1.15, 1.32, 1.10, 0.78, 0.92, 1.05, 1.08])[:, None, None]
    cube = np.round(base * spectral_scale + (zz * 7)).astype(np.uint16)

    for tol in (0, 2):
        s_hat, _, nbytes = ccsds123_predict_quantize_cube(cube, abs_err_limit=tol)
        linf = int(np.max(np.abs(cube.astype(np.int64) - s_hat)))
        print(f"CCSDS123-like tol={tol}: raw={cube.nbytes} B, aec={nbytes} B ({cube.nbytes/nbytes:.2f}x), Linf={linf}")

    print("SAR BAQ vs FDBAQ:", simulate_sar_baq_vs_fdbaq())
