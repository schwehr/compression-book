"""Tests for Chapter 35 corruption isolation, truncation, and GF(2^8) Reed-Solomon FEC."""

from __future__ import annotations

import io
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import resilience_fec_demo as demo  # noqa: E402


def test_jpeg_rst_and_tiled_tiff_fault_isolation() -> None:
    small_gray, _ = demo.make_test_images(128)
    rst_res = demo.demo_jpeg_rst_isolation(small_gray)
    assert rst_res["no_rst"]["bottom_half_exact_pct"] < 10.0
    assert rst_res["rst_1row"]["bottom_half_exact_pct"] == 100.0
    assert rst_res["rst_1row"]["rmse"] < rst_res["no_rst"]["rmse"]

    gray, _ = demo.make_test_images(256)
    tiff_res = demo.demo_tiff_strip_vs_tiled(gray)
    assert tiff_res["single_strip"]["exact_blocks"] == 0.0
    assert tiff_res["tiled_64x64"]["exact_blocks"] == 15.0
    assert tiff_res["tiled_64x64"]["survived_pct"] == 93.75


def test_prefix_truncation_progressive_vs_sequential() -> None:
    gray, _ = demo.make_test_images(256)
    rows = demo.demo_prefix_truncation(gray)
    by_key = {(r["codec"], r["keep_pct"]): r for r in rows}

    # Progressive JPEG yields substantially lower RMSE at 50% than baseline
    assert by_key[("JPEG_progressive", 50.0)]["rmse"] < by_key[("JPEG_baseline", 50.0)]["rmse"]

    # Adam7 PNG decodes coarse grid incrementally and improves strictly as keep_pct rises
    assert by_key[("PNG_Adam7", 25.0)]["sampled_pct"] > 0.0
    assert by_key[("PNG_Adam7", 90.0)]["rmse"] < by_key[("PNG_Adam7", 25.0)]["rmse"]

    # HTJ2K RLCP gracefully decodes progressively across 25% -> 90% whereas OpenJPEG rejects truncated stream
    assert by_key[("JPEG2000_OpenJPEG", 50.0)]["ok"] is False
    assert by_key[("HTJ2K_RLCP", 25.0)]["ok"] is True
    assert by_key[("HTJ2K_RLCP", 90.0)]["rmse"] < by_key[("HTJ2K_RLCP", 25.0)]["rmse"]


def test_png_crc32_and_rs_erasure_recovery() -> None:
    # Verify PNG IDAT zlib Adler-32 / CRC32 detects single-bit payload corruption
    _, rgb = demo.make_test_images(64)
    buf = io.BytesIO()
    Image.fromarray(rgb).save(buf, format="PNG")
    raw = bytearray(buf.getvalue())
    idat_pos = raw.find(b"IDAT")
    raw[idat_pos + 12] ^= 0x01
    try:
        np.asarray(Image.open(io.BytesIO(bytes(raw))))
        raised = False
    except (OSError, zlib.error):
        raised = True
    assert raised is True

    # Test RS(6, 4) with CRC32-detected bit-flip + dropped chunk + parity loss combinations
    payload = b"NOAA-satellite-frame-header-and-compressed-payload-bytes-0123456789"
    fec_res = demo.demo_crc_xor_and_rs_recovery(payload)
    assert fec_res["detected_bad_shards"] == [1, 3]
    assert fec_res["xor_1erasure_exact"] is True
    assert fec_res["rs_2erasure_exact"] is True

    # Also verify losing 1 data shard + 1 parity shard recovers cleanly
    shards, crcs, orig_len = demo.rs_encode_shards(payload, k=4, m=2)
    faulty = list(shards)
    faulty[0] = None  # type: ignore[call-overload]
    faulty[4] = None  # type: ignore[call-overload]
    rec, bad = demo.rs_decode_shards(faulty, crcs, orig_len, k=4, m=2)  # type: ignore[arg-type]
    assert bad == [0, 4]
    assert rec == payload
