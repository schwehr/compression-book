"""Tests for Chapter 38 spatial LSB fragility, PoV symmetry, and DCT watermarking."""

from __future__ import annotations

import sys
from pathlib import Path

import imagecodecs
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stego_capacity_demo as demo  # noqa: E402


def test_lsb_lossless_vs_lossy_collapse() -> None:
    cover = demo.make_cover_raster()
    payload = b"ABCD" * 512  # 2,048 B = 16,384 bits
    stego = demo.embed_lsb_sequential(cover, payload)

    assert demo.psnr(cover, stego) > 48.0
    png_rt = imagecodecs.png_decode(imagecodecs.png_encode(stego))
    assert demo.bit_error_rate(payload, demo.extract_lsb_sequential(png_rt, len(payload))) == 0.0

    jpeg_rt = imagecodecs.jpeg_decode(imagecodecs.jpeg_encode(stego, level=90))
    ber_jpg = demo.bit_error_rate(payload, demo.extract_lsb_sequential(jpeg_rt, len(payload)))
    assert ber_jpg > 0.35


def test_rs_analysis_separates_cover_from_lsb_stego() -> None:
    cover = demo.make_cover_raster()
    rng = np.random.default_rng(123)
    payload = rng.integers(0, 256, size=2048, dtype=np.uint8).tobytes()  # 1.0 bpp
    stego_lsb = demo.embed_lsb_sequential(cover, payload)
    rm0, sm0, _, _ = demo.rs_analysis(cover)
    rm1, sm1, rnm1, snm1 = demo.rs_analysis(stego_lsb)
    assert (rm0 - sm0) > 0.05
    assert abs(rm1 - sm1) < 0.05
    assert (rnm1 - snm1) > 0.18


def test_midband_dct_watermark_survives_jpeg_q85() -> None:
    cover = demo.make_cover_raster()
    bits = np.random.default_rng(7).integers(0, 2, size=256, dtype=np.uint8)
    wm = demo.embed_midband_dct_watermark(cover, bits, strength=20.0)
    wm_jpg = imagecodecs.jpeg_decode(imagecodecs.jpeg_encode(wm, level=85))
    recovered = demo.extract_midband_dct_watermark(wm_jpg, 256)
    assert float(np.mean(recovered != bits)) < 0.05
