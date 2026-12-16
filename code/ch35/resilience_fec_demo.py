"""Chapter 35 companion script: corruption, truncation, resync markers, and FEC recovery."""

from __future__ import annotations

import io
import math
import struct
import sys
import zlib
from pathlib import Path
from typing import Any

import imagecodecs
import numpy as np
from osgeo import gdal
from PIL import Image, ImageFile

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from bench.probes.corruption import (  # noqa: E402
    compute_recovery_metrics,
    inject_bitflip,
    inject_prefix_truncation,
)

gdal.UseExceptions()

# ---------------------------------------------------------------------------
# GF(2^8) Arithmetic & Systematic Cauchy Reed-Solomon Erasure Coding (n, k)
# Primitive polynomial: x^8 + x^4 + x^3 + x^2 + 1 (0x11D)
# ---------------------------------------------------------------------------

_GF_POLY = 0x11D
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256


def _init_gf_tables() -> None:
    val = 1
    for idx in range(255):
        _GF_EXP[idx] = val
        _GF_LOG[val] = idx
        val <<= 1
        if val & 0x100:
            val ^= _GF_POLY
    for idx in range(255, 512):
        _GF_EXP[idx] = _GF_EXP[idx - 255]


_init_gf_tables()


def gf_mul(a: int, b: int) -> int:
    """Multiply two bytes in GF(2^8)."""
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def gf_div(a: int, b: int) -> int:
    """Divide `a` by non-zero `b` in GF(2^8)."""
    if b == 0:
        raise ZeroDivisionError("Division by zero in GF(2^8)")
    if a == 0:
        return 0
    return _GF_EXP[(_GF_LOG[a] - _GF_LOG[b]) % 255]


def _cauchy_parity_matrix(k: int, m: int) -> list[list[int]]:
    """Build invertible m x k Cauchy matrix: P[i][j] = 1 / (x_i ^ y_j)."""
    if k + m > 255:
        raise ValueError("Total RS shards k + m must be <= 255")
    xs = list(range(k))
    ys = list(range(k, k + m))
    return [[gf_div(1, ys[i] ^ xs[j]) for j in range(k)] for i in range(m)]


def _invert_gf_matrix(mat: list[list[int]]) -> list[list[int]]:
    """Invert a square n x n matrix over GF(2^8) via Gauss-Jordan elimination."""
    n = len(mat)
    aug = [row[:] + [1 if i == j else 0 for j in range(n)] for i, row in enumerate(mat)]
    for col in range(n):
        pivot = next((r for r in range(col, n) if aug[r][col] != 0), None)
        if pivot is None:
            raise ValueError("Singular matrix over GF(2^8)")
        if pivot != col:
            aug[col], aug[pivot] = aug[pivot], aug[col]
        inv_p = gf_div(1, aug[col][col])
        aug[col] = [gf_mul(v, inv_p) for v in aug[col]]
        for r in range(n):
            if r != col and aug[r][col] != 0:
                factor = aug[r][col]
                aug[r] = [aug[r][c] ^ gf_mul(factor, aug[col][c]) for c in range(2 * n)]
    return [row[n:] for row in aug]


def rs_encode_shards(payload: bytes, k: int = 4, m: int = 2) -> tuple[list[bytes], list[int], int]:
    """Split payload into k equal data shards, emit k+m shards and per-shard CRC32."""
    shard_size = math.ceil(len(payload) / k)
    padded = payload.ljust(shard_size * k, b"\x00")
    data_shards = [padded[i * shard_size : (i + 1) * shard_size] for i in range(k)]

    parity_mat = _cauchy_parity_matrix(k, m)
    parity_shards: list[bytes] = []
    for i in range(m):
        out = bytearray(shard_size)
        coeffs = parity_mat[i]
        for j in range(k):
            coeff = coeffs[j]
            src = data_shards[j]
            if coeff == 0:
                continue
            for idx in range(shard_size):
                out[idx] ^= gf_mul(coeff, src[idx])
        parity_shards.append(bytes(out))

    all_shards = data_shards + parity_shards
    crcs = [zlib.crc32(s) & 0xFFFFFFFF for s in all_shards]
    return all_shards, crcs, len(payload)


def rs_decode_shards(
    shards: list[bytes | None],
    expected_crcs: list[int],
    orig_len: int,
    k: int = 4,
    m: int = 2,
) -> tuple[bytes, list[int]]:
    """Verify per-shard CRC32, mark bad/missing shards as erasures, and recover via GF(2^8)."""
    if len(shards) != k + m or len(expected_crcs) != k + m:
        raise ValueError("Shard/CRC count does not match k + m")

    bad_indices: list[int] = []
    good_indices: list[int] = []
    shard_size = 0
    for idx, (shard, exp_crc) in enumerate(zip(shards, expected_crcs, strict=True)):
        if shard is None or (zlib.crc32(shard) & 0xFFFFFFFF) != exp_crc:
            bad_indices.append(idx)
        else:
            good_indices.append(idx)
            shard_size = len(shard)

    if len(good_indices) < k:
        raise ValueError(f"Unrecoverable: only {len(good_indices)} valid shards, need {k}")

    # Fast path if all k data shards verified
    if all(idx < k for idx in range(k) if idx in good_indices) and all(idx not in bad_indices for idx in range(k)):
        recovered = b"".join(shards[i] for i in range(k))  # type: ignore[arg-type]
        return recovered[:orig_len], bad_indices

    chosen = good_indices[:k]
    parity_mat = _cauchy_parity_matrix(k, m)
    full_rows = [[1 if j == i else 0 for j in range(k)] for i in range(k)] + parity_mat
    sub_inv = _invert_gf_matrix([full_rows[i] for i in chosen])

    recovered_data: list[bytes] = []
    for row_idx in range(k):
        out = bytearray(shard_size)
        coeffs = sub_inv[row_idx]
        for col_idx, shard_idx in enumerate(chosen):
            coeff = coeffs[col_idx]
            src = shards[shard_idx]
            assert src is not None
            for b_idx in range(shard_size):
                out[b_idx] ^= gf_mul(coeff, src[b_idx])
        recovered_data.append(bytes(out))

    return b"".join(recovered_data)[:orig_len], bad_indices


# ---------------------------------------------------------------------------
# Synthetic Reference Imagery & Minimal Adam7 Progressive PNG Helpers
# ---------------------------------------------------------------------------


def make_test_images(size: int = 128, seed: int = 559677208) -> tuple[np.ndarray, np.ndarray]:
    """Generate deterministic textured grayscale and RGB uint8 arrays."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size]
    gray = np.clip(
        128.0 + 60.0 * np.sin(xx / 7.0) * np.cos(yy / 9.0) + rng.normal(0.0, 8.0, (size, size)),
        0,
        255,
    ).astype(np.uint8)
    rgb = np.stack([gray, np.roll(gray, 4, axis=1), np.roll(gray, 7, axis=0)], axis=-1)
    return gray, rgb


_ADAM7_PASSES = [
    (0, 8, 0, 8),
    (4, 8, 0, 8),
    (0, 4, 4, 8),
    (2, 4, 0, 4),
    (0, 2, 2, 4),
    (1, 2, 0, 2),
    (0, 1, 1, 2),
]


def _png_chunk(tag: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)


def encode_adam7_png(img: np.ndarray) -> bytes:
    """Encode a uint8 grayscale (H, W) or RGB (H, W, 3) image as Adam7-interlaced PNG."""
    if img.dtype != np.uint8:
        raise TypeError("Expected uint8 image")
    if img.ndim == 2:
        h, w = img.shape
        color_type, channels = 0, 1
    elif img.ndim == 3 and img.shape[2] == 3:
        h, w, channels = img.shape
        color_type = 2
    else:
        raise ValueError(f"Unsupported image shape for Adam7 PNG: {img.shape}")

    raw_scanlines = bytearray()
    for x0, dx, y0, dy in _ADAM7_PASSES:
        sub = img[y0:h:dy, x0:w:dx]
        if sub.size == 0:
            continue
        for row in sub:
            raw_scanlines.append(0)  # Filter type 0 (None)
            raw_scanlines.extend(row.tobytes())

    ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 1)  # bit_depth=8, interlace=1
    idat = zlib.compress(bytes(raw_scanlines), level=6)
    return b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")


def decode_truncated_adam7_png(png_bytes: bytes) -> tuple[np.ndarray, float]:
    """Progressive partial decoder for truncated Adam7 PNG IDAT streams."""
    pos = 8
    w = h = color_type = 0
    idat_buf = bytearray()
    while pos + 8 <= len(png_bytes):
        length = struct.unpack(">I", png_bytes[pos : pos + 4])[0]
        tag = png_bytes[pos + 4 : pos + 8]
        data_start = pos + 8
        data_end = min(len(png_bytes), data_start + length)
        if tag == b"IHDR" and data_end - data_start >= 13:
            w, h, _, color_type = struct.unpack(">IIBB", png_bytes[data_start : data_start + 10])
        elif tag == b"IDAT":
            idat_buf.extend(png_bytes[data_start:data_end])
        pos = data_end + 4
        if data_end < data_start + length:
            break

    channels = 3 if color_type == 2 else 1
    decomp = zlib.decompressobj()
    try:
        stream = decomp.decompress(bytes(idat_buf))
    except zlib.error:
        stream = decomp.unconsumed_tail[:0]

    out = np.zeros((h, w, channels), dtype=np.uint8) if channels == 3 else np.zeros((h, w), dtype=np.uint8)
    mask = np.zeros((h, w), dtype=bool)
    offset = 0
    for x0, dx, y0, dy in _ADAM7_PASSES:
        sub_h = len(range(y0, h, dy))
        sub_w = len(range(x0, w, dx))
        if sub_h == 0 or sub_w == 0:
            continue
        row_stride = 1 + sub_w * channels
        for r_idx in range(sub_h):
            if offset + row_stride > len(stream):
                break
            raw_row = np.frombuffer(stream[offset + 1 : offset + row_stride], dtype=np.uint8)
            row_vals = raw_row.reshape(sub_w, channels) if channels == 3 else raw_row
            yy = y0 + r_idx * dy
            out[yy, x0:w:dx] = row_vals
            y_end = min(h, yy + dy)
            for c_idx, xx in enumerate(range(x0, w, dx)):
                x_end = min(w, xx + dx)
                if not np.all(mask[yy:y_end, xx:x_end]):
                    out[yy:y_end, xx:x_end] = row_vals[c_idx]
            mask[yy, x0:w:dx] = True
            offset += row_stride

    sampled_pct = 100.0 * float(np.mean(mask))
    return out, sampled_pct


# ---------------------------------------------------------------------------
# Demonstrations: Desync, Tile Isolation, Prefix Truncation, and FEC
# ---------------------------------------------------------------------------


def demo_jpeg_rst_isolation(img: np.ndarray) -> dict[str, dict[str, float]]:
    """Compare JPEG payload bit-flip propagation without vs. with DRI/RST markers."""
    old_flag = ImageFile.LOAD_TRUNCATED_IMAGES
    ImageFile.LOAD_TRUNCATED_IMAGES = True
    try:
        results: dict[str, dict[str, float]] = {}
        for label, rst in [("no_rst", None), ("rst_1row", 1)]:
            buf = io.BytesIO()
            kw = {"restart_marker_rows": rst} if rst else {}
            Image.fromarray(img).save(buf, format="JPEG", quality=85, subsampling=0, **kw)
            raw = bytearray(buf.getvalue())
            ref = np.asarray(Image.open(io.BytesIO(bytes(raw))))
            sos = raw.find(b"\xff\xda")

            # Deterministic offset inside upper MCU scan (sos + 20; avoid marker prefix)
            pos = sos + 20
            while raw[pos] in (0xFF, 0x00) or raw[pos - 1] == 0xFF:
                pos += 1
            raw[pos] ^= 0x20

            dec = np.asarray(Image.open(io.BytesIO(bytes(raw))))
            bot_exact_pct = 100.0 * float(np.mean(ref[ref.shape[0] // 2 :] == dec[dec.shape[0] // 2 :]))
            _, rmse = compute_recovery_metrics(ref, dec)
            results[label] = {
                "size_bytes": float(len(raw)),
                "bottom_half_exact_pct": bot_exact_pct,
                "rmse": float(rmse or 0.0),
            }
        return results
    finally:
        ImageFile.LOAD_TRUNCATED_IMAGES = old_flag


def demo_tiff_strip_vs_tiled(img: np.ndarray) -> dict[str, dict[str, float]]:
    """Measure exact block survival under a single payload bit-flip in GeoTIFF DEFLATE."""
    results: dict[str, dict[str, float]] = {}
    h, w = img.shape
    for label, tiled in [("single_strip", False), ("tiled_64x64", True)]:
        src_path = f"/vsimem/ch35_{label}.tif"
        cor_path = f"/vsimem/ch35_{label}_cor.tif"
        opts = ["COMPRESS=DEFLATE", "ZLEVEL=6"]
        if tiled:
            opts.extend(["TILED=YES", "BLOCKXSIZE=64", "BLOCKYSIZE=64"])
        else:
            opts.append(f"BLOCKYSIZE={h}")
        ds = gdal.GetDriverByName("GTiff").Create(src_path, w, h, 1, gdal.GDT_Byte, options=opts)
        ds.GetRasterBand(1).WriteArray(img)
        ds = None

        f = gdal.VSIFOpenL(src_path, "rb")
        gdal.VSIFSeekL(f, 0, 2)
        sz = gdal.VSIFTellL(f)
        gdal.VSIFSeekL(f, 0, 0)
        raw = gdal.VSIFReadL(1, sz, f)
        gdal.VSIFCloseL(f)

        cor = inject_bitflip(raw, region="payload", offset_frac=0.01, bit_idx=4, header_bytes=384)
        gdal.FileFromMemBuffer(cor_path, cor)

        cds = gdal.Open(cor_path)
        bw, bh = (64, 64) if tiled else (w, h)
        exact_blocks = 0
        total_blocks = 0
        for y0 in range(0, h, bh):
            for x0 in range(0, w, bw):
                total_blocks += 1
                try:
                    blk = cds.GetRasterBand(1).ReadAsArray(x0, y0, bw, bh)
                    if blk is not None and np.array_equal(blk, img[y0 : y0 + bh, x0 : x0 + bw]):
                        exact_blocks += 1
                except Exception:
                    pass
        cds = None
        gdal.Unlink(src_path)
        gdal.Unlink(cor_path)
        results[label] = {
            "exact_blocks": float(exact_blocks),
            "total_blocks": float(total_blocks),
            "survived_pct": 100.0 * exact_blocks / total_blocks,
        }
    return results


def demo_prefix_truncation(img: np.ndarray) -> list[dict[str, Any]]:
    """Measure progressive prefix-truncation behavior across JPEG, PNG Adam7, J2K, and HTJ2K."""
    b_base = io.BytesIO()
    Image.fromarray(img).save(b_base, format="JPEG", quality=85, progressive=False)
    jpg_base = b_base.getvalue()

    b_prog = io.BytesIO()
    Image.fromarray(img).save(b_prog, format="JPEG", quality=85, progressive=True)
    jpg_prog = b_prog.getvalue()

    adam7 = encode_adam7_png(img)
    htj2k = imagecodecs.htj2k_encode(img, level=0, prog_order="RLCP", resolutions=5, reversible=True)
    j2k = imagecodecs.jpeg2k_encode(img, level=0, resolutions=5, reversible=True)

    rows: list[dict[str, Any]] = []
    old_flag = ImageFile.LOAD_TRUNCATED_IMAGES
    ImageFile.LOAD_TRUNCATED_IMAGES = True
    try:
        for pct in (25.0, 50.0, 75.0, 90.0):
            # Baseline vs Progressive JPEG
            for name, stream in [("JPEG_baseline", jpg_base), ("JPEG_progressive", jpg_prog)]:
                trunc = inject_prefix_truncation(stream, pct)
                dec = np.asarray(Image.open(io.BytesIO(trunc)))
                _, rmse = compute_recovery_metrics(img, dec)
                rows.append({"codec": name, "keep_pct": pct, "ok": True, "rmse": float(rmse or 0.0)})

            # Adam7 progressive PNG
            a_trunc = inject_prefix_truncation(adam7, pct)
            a_dec, sampled_pct = decode_truncated_adam7_png(a_trunc)
            _, a_rmse = compute_recovery_metrics(img, a_dec)
            rows.append(
                {
                    "codec": "PNG_Adam7",
                    "keep_pct": pct,
                    "ok": True,
                    "rmse": float(a_rmse or 0.0),
                    "sampled_pct": sampled_pct,
                }
            )

            # OpenJPEG vs HTJ2K RLCP
            for name, stream, fn in [
                ("JPEG2000_OpenJPEG", j2k, imagecodecs.jpeg2k_decode),
                ("HTJ2K_RLCP", htj2k, imagecodecs.htj2k_decode),
            ]:
                trunc = inject_prefix_truncation(stream, pct)
                try:
                    dec = fn(trunc)
                    _, rmse = compute_recovery_metrics(img, dec)
                    rows.append({"codec": name, "keep_pct": pct, "ok": True, "rmse": float(rmse or 0.0)})
                except Exception:
                    rows.append({"codec": name, "keep_pct": pct, "ok": False, "rmse": None})
        return rows
    finally:
        ImageFile.LOAD_TRUNCATED_IMAGES = old_flag


def demo_crc_xor_and_rs_recovery(payload: bytes) -> dict[str, Any]:
    """Compare single-parity XOR vs systematic RS(6, 4) erasure recovery under 2 shard faults."""
    shards, crcs, orig_len = rs_encode_shards(payload, k=4, m=2)
    # Fault 1: single bit-flip in shard 1 (detected by CRC32 mismatch); Fault 2: shard 3 dropped
    corrupted: list[bytes | None] = list(shards)
    corrupted[1] = inject_bitflip(shards[1], region="payload", offset_frac=0.25, bit_idx=2, header_bytes=0)
    corrupted[3] = None

    # Naive 1-parity XOR over the 4 data shards only tolerates 1 erasure
    xor_parity = bytearray(len(shards[0]))
    for s in shards[:4]:
        for idx, b in enumerate(s):
            xor_parity[idx] ^= b
    # With 2 data shards bad, XOR cannot separate them; RS(6, 4) recovers exact bytes
    recovered, bad_idxs = rs_decode_shards(corrupted, crcs, orig_len, k=4, m=2)

    # Also check 1-erasure XOR recovery for contrast
    one_erased = list(shards[:4])
    one_erased[1] = None  # type: ignore[call-overload]
    xor_rec_shard1 = bytes(
        xor_parity[i] ^ one_erased[0][i] ^ one_erased[2][i] ^ one_erased[3][i] for i in range(len(shards[0]))
    )

    return {
        "orig_bytes": len(payload),
        "shard_bytes": len(shards[0]),
        "detected_bad_shards": bad_idxs,
        "xor_1erasure_exact": xor_rec_shard1 == shards[1],
        "rs_2erasure_exact": recovered == payload,
    }


def main() -> None:
    gray, rgb = make_test_images(256)
    small_gray, small_rgb = make_test_images(128)

    rst_res = demo_jpeg_rst_isolation(small_gray)
    print("JPEG RST isolation:", rst_res)

    tiff_res = demo_tiff_strip_vs_tiled(gray)
    print("TIFF DEFLATE bit-flip:", tiff_res)

    trunc_rows = demo_prefix_truncation(gray)
    for row in trunc_rows:
        print("Truncation:", row)

    fec_res = demo_crc_xor_and_rs_recovery(small_gray[:16].tobytes())
    print("FEC RS(6,4) recovery:", fec_res)


if __name__ == "__main__":
    main()
