"""Companion code for Chapter 19: FITS subtractive dithering, BC1 block coding, and sequence correlation."""

from __future__ import annotations

import io
import math

import imagecodecs
import numpy as np
from astropy.io import fits


def fits_dither_photometry_demo(seed: int = 19, q_per_sigma: float = 4.0) -> dict[str, float | int]:
    """Compare raw vs. naive quantized vs. FITS SUBTRACTIVE_DITHER_1 aperture flux & tiled sizes."""
    rng = np.random.default_rng(seed)
    h, w = 128, 128
    yy, xx = np.mgrid[0:h, 0:w]
    sky_bg = 100.0
    sigma = 5.0
    star = 15.0 * np.exp(-((xx - 64.0) ** 2 + (yy - 64.0) ** 2) / (2.0 * 2.0**2))
    img = (sky_bg + star + rng.normal(0.0, sigma, size=(h, w))).astype(np.float32)

    # Circular star aperture (radius 5 px) and background annulus (radius 12..24 px)
    r2 = (xx - 64.0) ** 2 + (yy - 64.0) ** 2
    ap = r2 <= 25.0
    ann = (r2 >= 144.0) & (r2 <= 576.0)

    def net_flux(arr: np.ndarray) -> float:
        bg_est = float(np.mean(arr[ann]))
        return float(np.sum(arr[ap] - bg_est))

    raw_flux = net_flux(img)
    scale = sigma / q_per_sigma

    # Naive uniform quantization without dither
    q_naive = np.round(img / scale) * scale
    naive_flux = net_flux(q_naive)

    # Subtractive dither (uniform U(-0.5, 0.5) added pre-quantization and subtracted post-decode)
    u = rng.uniform(-0.5, 0.5, size=img.shape)
    q_dither = np.round(img / scale + u) * scale - u * scale
    dither_flux = net_flux(q_dither)

    # Measure astropy FITS tiled compression sizes on uint16-quantized sky
    q_int = np.clip(np.round((img - 50.0) / scale), 0, 65535).astype(np.int16)
    sizes: dict[str, int] = {}
    heaps: dict[str, int] = {}
    for ctype in ("RICE_1", "GZIP_1", "GZIP_2"):
        buf = io.BytesIO()
        hdu = fits.CompImageHDU(data=q_int, compression_type=ctype)
        hdu.writeto(buf)
        sizes[ctype] = len(buf.getvalue())
        # PCOUNT of the BINTABLE extension is the size of its heap, which holds the compressed tiles.
        buf.seek(0)
        with fits.open(buf, disable_image_compression=True) as hdul:
            heaps[ctype] = int(hdul[1].header["PCOUNT"])

    return {
        "raw_flux": raw_flux,
        "naive_flux_err": abs(naive_flux - raw_flux),
        "dither_flux_err": abs(dither_flux - raw_flux),
        "raw_int16_bytes": int(q_int.nbytes),
        "fits_rice1_bytes": sizes["RICE_1"],
        "fits_gzip1_bytes": sizes["GZIP_1"],
        "fits_gzip2_bytes": sizes["GZIP_2"],
        "fits_rice1_heap_bytes": heaps["RICE_1"],
        "fits_gzip1_heap_bytes": heaps["GZIP_1"],
        "fits_gzip2_heap_bytes": heaps["GZIP_2"],
    }


def _rgb888_to_rgb565(rgb: np.ndarray) -> int:
    r = (int(rgb[0]) >> 3) & 0x1F
    g = (int(rgb[1]) >> 2) & 0x3F
    b = (int(rgb[2]) >> 3) & 0x1F
    return (r << 11) | (g << 5) | b


def _rgb565_to_rgb888(c: int) -> np.ndarray:
    r5 = (c >> 11) & 0x1F
    g6 = (c >> 5) & 0x3F
    b5 = c & 0x1F
    return np.array(
        [(r5 << 3) | (r5 >> 2), (g6 << 2) | (g6 >> 4), (b5 << 3) | (b5 >> 2)],
        dtype=np.float64,
    )


def bc1_encode_decode_4x4(block: np.ndarray) -> tuple[np.ndarray, float]:
    """Encode and decode a 4x4 uint8 RGB block using BC1 (4 bpp, 64 bits total) min/max endpoints."""
    pts = block.reshape(16, 3).astype(np.float64)
    # Use luminance projection to pick min/max endpoint colors
    lum = 0.2126 * pts[:, 0] + 0.7152 * pts[:, 1] + 0.0722 * pts[:, 2]
    c0_raw = pts[int(np.argmax(lum))]
    c1_raw = pts[int(np.argmin(lum))]
    c0_565 = _rgb888_to_rgb565(c0_raw)
    c1_565 = _rgb888_to_rgb565(c1_raw)
    if c0_565 < c1_565:
        c0_565, c1_565 = c1_565, c0_565
    e0 = _rgb565_to_rgb888(c0_565)
    e1 = _rgb565_to_rgb888(c1_565)
    if c0_565 == c1_565:
        palette = np.stack([e0, e0, e0, e0])
    else:
        palette = np.stack([e0, e1, (2.0 * e0 + e1) / 3.0, (e0 + 2.0 * e1) / 3.0])

    # Assign nearest palette index (2 bits per texel = 32 bits + 32 bits endpoints = 64 bits)
    dists = np.sum((pts[:, None, :] - palette[None, :, :]) ** 2, axis=2)
    idx = np.argmin(dists, axis=1)
    recon = np.round(palette[idx]).astype(np.uint8).reshape(4, 4, 3)
    rmse = float(np.sqrt(np.mean((block.astype(np.float64) - recon.astype(np.float64)) ** 2)))
    return recon, rmse


def etc2_select_mode(diffbit: int, r: int, dr: int, g: int, dg: int, b: int, db: int) -> str:
    """Return the normative Khronos ETC2 RGB8 block mode from differential bit and 5-bit/3-bit fields."""
    if diffbit == 0:
        return "individual"
    if not (0 <= r <= 31 and 0 <= g <= 31 and 0 <= b <= 31):
        raise ValueError("Base 5-bit color components r, g, b must lie in [0, 31]")
    if not (-4 <= dr <= 3 and -4 <= dg <= 3 and -4 <= db <= 3):
        raise ValueError("Signed 3-bit deltas dr, dg, db must lie in [-4, 3]")
    if not (0 <= r + dr <= 31):
        return "T"
    if not (0 <= g + dg <= 31):
        return "H"
    if not (0 <= b + db <= 31):
        return "planar"
    return "differential"


def bise_bit_budget(count: int, range_max: int) -> dict[str, float | int]:
    """Compute exact ASTC Bounded Integer Sequence Encoding (BISE) bits for count symbols in [0, range_max]."""
    if count <= 0 or range_max < 1:
        raise ValueError("count must be >= 1 and range_max must be >= 1")
    alphabet = range_max + 1
    naive_b = math.ceil(math.log2(alphabet))
    b = 0
    rem = alphabet
    while rem % 2 == 0:
        rem //= 2
        b += 1
    if rem == 1:
        bise_bits = b * count
    elif rem == 3:
        bise_bits = math.ceil((8 * count) / 5) + b * count
    elif rem == 5:
        bise_bits = math.ceil((7 * count) / 3) + b * count
    else:
        raise ValueError(
            f"range_max={range_max} (alphabet={alphabet}) is not a valid ASTC BISE radix (2^b, 3*2^b, or 5*2^b)"
        )
    return {
        "count": count,
        "range_max": range_max,
        "bise_bits": int(bise_bits),
        "naive_pow2_bits": int(naive_b * count),
        "entropy_floor_bits": float(count * math.log2(alphabet)),
        "bits_per_symbol": float(bise_bits / count),
    }


def sequence_correlation_zstd_sweep(seed: int = 19) -> list[dict[str, float | int]]:
    """Compare per-frame ZSTD vs. inter-frame temporal delta + ZSTD across AR(1) correlation rho."""
    rng = np.random.default_rng(seed)
    t_frames, h, w = 24, 64, 64
    results: list[dict[str, float | int]] = []

    for rho in (0.99, 0.80, 0.30, 0.00):
        seq = np.zeros((t_frames, h, w), dtype=np.float64)
        # Spatially smooth field evolving by AR(1) temporal correlation rho (zero static background)
        field = rng.normal(0.0, 28.0, size=(h, w))
        seq[0] = 128.0 + field
        innov_std = 28.0 * np.sqrt(max(1.0 - rho * rho, 0.0))
        for t in range(1, t_frames):
            field = rho * field + rng.normal(0.0, innov_std, size=(h, w))
            seq[t] = 128.0 + field
        frames_u8 = np.clip(np.round(seq), 0, 255).astype(np.uint8)

        # Intra-frame: encode each frame independently with ZSTD (and 3D stacked ZSTD without temporal diff)
        intra_bytes = sum(len(imagecodecs.zstd_encode(frames_u8[t])) for t in range(t_frames))
        raw_3d_zstd_bytes = len(imagecodecs.zstd_encode(frames_u8))
        # Temporal delta: frame 0 raw + modular uint8 frame diffs (frames[t] - frames[t-1])
        deltas = np.empty_like(frames_u8)
        deltas[0] = frames_u8[0]
        deltas[1:] = (frames_u8[1:].astype(np.int16) - frames_u8[:-1].astype(np.int16)).astype(np.uint8)
        inter_bytes = len(imagecodecs.zstd_encode(deltas))

        results.append(
            {
                "rho": rho,
                "raw_bytes": int(frames_u8.nbytes),
                "intra_zstd_bytes": int(intra_bytes),
                "raw_3d_zstd_bytes": int(raw_3d_zstd_bytes),
                "inter_delta_zstd_bytes": int(inter_bytes),
                "intra_bpp": float(8.0 * intra_bytes / frames_u8.size),
                "raw_3d_bpp": float(8.0 * raw_3d_zstd_bytes / frames_u8.size),
                "inter_bpp": float(8.0 * inter_bytes / frames_u8.size),
            }
        )
    return results


if __name__ == "__main__":
    print("FITS photometry:", fits_dither_photometry_demo())
    smooth = np.zeros((4, 4, 3), dtype=np.uint8)
    for y in range(4):
        for x in range(4):
            t = (x + y) / 6.0
            smooth[y, x] = [int(120 + 24 * t), int(140 + 18 * t), int(160 + 12 * t)]
    edge = np.zeros((4, 4, 3), dtype=np.uint8)
    edge[:, :2] = [255, 255, 255]
    edge[:, 2:] = [20, 40, 220]
    edge[0, 3] = [240, 30, 30]  # 3rd distinct sharp UI color inside 4x4 block!
    _, rmse_smooth = bc1_encode_decode_4x4(smooth)
    _, rmse_edge = bc1_encode_decode_4x4(edge)
    print(f"BC1 4x4 RMSE: smooth_ramp={rmse_smooth:.2f}, sharp_3color_ui={rmse_edge:.2f}")
    for r in sequence_correlation_zstd_sweep():
        print(r)
    print("ETC2 mode dispatch (R=30, dR=+3):", etc2_select_mode(1, 30, 3, 15, 0, 15, 0))
    print("BISE 5 trits (range 0..2):", bise_bit_budget(5, 2))
    print("BISE 16 weights (range 0..5):", bise_bit_budget(16, 5))
