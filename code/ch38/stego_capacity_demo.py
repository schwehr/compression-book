"""Steganography payload capacity, JPEG/LERC collapse, PoV statistics, and DCT embedding."""

from __future__ import annotations

import math

import imagecodecs
import numpy as np


def make_cover_raster(shape: tuple[int, int] = (128, 128), seed: int = 559677208) -> np.ndarray:
    """Create a deterministic smooth + textured uint8 cover image."""
    rng = np.random.default_rng(seed)
    h, w = shape
    y, x = np.mgrid[0:h, 0:w]
    smooth = 128.0 + 48.0 * np.sin(2.0 * math.pi * x / 53.0) + 32.0 * np.cos(2.0 * math.pi * y / 41.0)
    tex = rng.normal(0.0, 2.0, size=shape)
    return np.clip(np.rint(smooth + tex), 8, 247).astype(np.uint8)


def bytes_to_bits(data: bytes) -> np.ndarray:
    """Unpack bytes into a 1D uint8 array of bits (MSB first per byte)."""
    return np.unpackbits(np.frombuffer(data, dtype=np.uint8))


def bits_to_bytes(bits: np.ndarray) -> bytes:
    """Pack a 1D bit array back into bytes."""
    return np.packbits(bits.astype(np.uint8)).tobytes()


def embed_lsb_sequential(cover: np.ndarray, payload: bytes) -> np.ndarray:
    """Replace the LSB of the first N pixels sequentially with payload bits."""
    bits = bytes_to_bits(payload)
    flat = cover.ravel().copy()
    if len(bits) > len(flat):
        raise ValueError("Payload exceeds 1-bit spatial capacity")
    flat[: len(bits)] = (flat[: len(bits)] & 0xFE) | bits
    return flat.reshape(cover.shape)


def extract_lsb_sequential(stego: np.ndarray, nbytes: int) -> bytes:
    """Extract sequential 1-bit LSB payload of length nbytes."""
    bits = (stego.ravel()[: nbytes * 8] & 1).astype(np.uint8)
    return bits_to_bytes(bits)


def embed_lsb_matching(cover: np.ndarray, payload: bytes, seed: int = 42) -> np.ndarray:
    """Embed payload bits using +/-1 LSB matching to avoid deterministic 2k/2k+1 pairing."""
    rng = np.random.default_rng(seed)
    bits = bytes_to_bits(payload)
    flat = cover.ravel().astype(np.int16).copy()
    for idx, bit in enumerate(bits):
        if (flat[idx] & 1) != int(bit):
            if flat[idx] <= 0:
                flat[idx] += 1
            elif flat[idx] >= 255:
                flat[idx] -= 1
            else:
                flat[idx] += 1 if rng.random() < 0.5 else -1
    return flat.astype(np.uint8).reshape(cover.shape)


def rs_analysis(img: np.ndarray) -> tuple[float, float, float, float]:
    """Compute Fridrich-Goljan-Du RS ratios (R_M, S_M, R_{-M}, S_{-M}) over 4-pixel groups."""
    flat = img.ravel().astype(np.int16)
    n_groups = len(flat) // 4
    g = flat[: n_groups * 4].reshape(n_groups, 4)

    def disc(arr: np.ndarray) -> np.ndarray:
        return np.sum(np.abs(np.diff(arr, axis=1)), axis=1)

    def flip_pos(x: np.ndarray) -> np.ndarray:
        return x ^ 1

    def flip_neg(x: np.ndarray) -> np.ndarray:
        return ((x + 1) ^ 1) - 1

    f0 = disc(g)
    gp = g.copy()
    gp[:, 1:3] = flip_pos(gp[:, 1:3])
    fp = disc(gp)

    gn = g.copy()
    gn[:, 1:3] = flip_neg(gn[:, 1:3])
    fn = disc(gn)

    rm = float(np.mean(fp > f0))
    sm = float(np.mean(fp < f0))
    r_neg = float(np.mean(fn > f0))
    s_neg = float(np.mean(fn < f0))
    return rm, sm, r_neg, s_neg


def bit_error_rate(a: bytes, b: bytes) -> float:
    """Compute bit error rate between two equal-length byte strings."""
    ba = bytes_to_bits(a)
    bb = bytes_to_bits(b)
    return float(np.mean(ba != bb))


def _dct8_matrix() -> np.ndarray:
    n = 8
    k = np.arange(n)[:, None]
    i = np.arange(n)[None, :]
    c = np.cos(math.pi * (2 * i + 1) * k / (2 * n))
    c[0, :] *= math.sqrt(1.0 / n)
    c[1:, :] *= math.sqrt(2.0 / n)
    return c


def embed_midband_dct_watermark(cover: np.ndarray, payload_bits: np.ndarray, strength: float = 16.0) -> np.ndarray:
    """Embed 1 bit per 8x8 block in (2,1) vs (1,2) mid-frequency DCT coefficient difference."""
    c = _dct8_matrix()
    h, w = cover.shape
    out = cover.astype(np.float64).copy()
    idx = 0
    for r in range(0, h, 8):
        for col in range(0, w, 8):
            if idx >= len(payload_bits):
                break
            blk = out[r : r + 8, col : col + 8]
            coeff = c @ blk @ c.T
            target = 1.0 if payload_bits[idx] else -1.0
            diff = coeff[2, 1] - coeff[1, 2]
            if target * diff < strength:
                adj = 0.5 * (target * strength - diff)
                coeff[2, 1] += adj
                coeff[1, 2] -= adj
            out[r : r + 8, col : col + 8] = c.T @ coeff @ c
            idx += 1
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def extract_midband_dct_watermark(img: np.ndarray, nbits: int) -> np.ndarray:
    """Recover mid-frequency 8x8 DCT differential watermark bits."""
    c = _dct8_matrix()
    h, w = img.shape
    bits: list[int] = []
    for r in range(0, h, 8):
        for col in range(0, w, 8):
            if len(bits) >= nbits:
                break
            blk = img[r : r + 8, col : col + 8].astype(np.float64)
            coeff = c @ blk @ c.T
            bits.append(1 if coeff[2, 1] >= coeff[1, 2] else 0)
    return np.array(bits, dtype=np.uint8)


def psnr(ref: np.ndarray, test: np.ndarray) -> float:
    """Compute 8-bit PSNR in dB."""
    mse = float(np.mean((ref.astype(np.float64) - test.astype(np.float64)) ** 2))
    return float("inf") if mse == 0.0 else 10.0 * math.log10((255.0**2) / mse)


def main() -> None:
    cover = make_cover_raster()
    payload = b"COMPRESSION-STEGO-TEST-PAYLOAD!!" * 64  # 2,048 B = 16,384 bits (1.0 bpp)
    stego_lsb = embed_lsb_sequential(cover, payload)
    stego_lsbm = embed_lsb_matching(cover, payload)

    png_rt = imagecodecs.png_decode(imagecodecs.png_encode(stego_lsb))
    jpeg_rt = imagecodecs.jpeg_decode(imagecodecs.jpeg_encode(stego_lsb, level=90))
    lerc05_rt = np.clip(
        np.rint(imagecodecs.lerc_decode(imagecodecs.lerc_encode(stego_lsb.astype(np.float32), level=0.5))),
        0,
        255,
    ).astype(np.uint8)
    lerc10_rt = np.clip(
        np.rint(imagecodecs.lerc_decode(imagecodecs.lerc_encode(stego_lsb.astype(np.float32), level=1.0))),
        0,
        255,
    ).astype(np.uint8)

    ber_png = bit_error_rate(payload, extract_lsb_sequential(png_rt, len(payload)))
    ber_jpg = bit_error_rate(payload, extract_lsb_sequential(jpeg_rt, len(payload)))
    ber_lerc05 = bit_error_rate(payload, extract_lsb_sequential(lerc05_rt, len(payload)))
    ber_lerc10 = bit_error_rate(payload, extract_lsb_sequential(lerc10_rt, len(payload)))
    print(f"Spatial 1.0 bpp LSB PSNR={psnr(cover, stego_lsb):.2f} dB")
    print(
        f"BER -> PNG={ber_png:.4f}, JPEG_Q90={ber_jpg:.4f}, "
        f"LERC_0.5={ber_lerc05:.4f}, LERC_1.0={ber_lerc10:.4f}"
    )
    rm0, sm0, rnm0, snm0 = rs_analysis(cover)
    rm1, sm1, rnm1, snm1 = rs_analysis(stego_lsb)
    rm2, sm2, rnm2, snm2 = rs_analysis(stego_lsbm)
    print(f"RS cover -> R_M={rm0:.4f}, S_M={sm0:.4f}, R_-M={rnm0:.4f}, S_-M={snm0:.4f}")
    print(f"RS 100% LSB -> R_M={rm1:.4f}, S_M={sm1:.4f}, R_-M={rnm1:.4f}, S_-M={snm1:.4f}")
    print(f"RS 100% LSBM -> R_M={rm2:.4f}, S_M={sm2:.4f}, R_-M={rnm2:.4f}, S_-M={snm2:.4f}")

    wm_bits = np.random.default_rng(7).integers(0, 2, size=256, dtype=np.uint8)
    wm_img = embed_midband_dct_watermark(cover, wm_bits, strength=20.0)
    wm_jpg = imagecodecs.jpeg_decode(imagecodecs.jpeg_encode(wm_img, level=85))
    wm_ber = float(np.mean(extract_midband_dct_watermark(wm_jpg, 256) != wm_bits))
    print(f"Midband 256-bit DCT watermark -> PSNR={psnr(cover, wm_img):.2f} dB, JPEG_Q85 BER={wm_ber:.4f}")


if __name__ == "__main__":
    main()
