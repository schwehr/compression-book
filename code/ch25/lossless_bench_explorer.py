"""Chapter 25 companion: lossless compression benchmark explorer.

Measures exact lossless round-trip compression ratio, bits per pixel/sample,
and encode/decode throughput (MB/s) across TIFF (NONE, PACKBITS, LZW, DEFLATE,
ZSTD with PREDICTOR=1/2/3), PNG, QOI, JPEG XL Modular, Blosc2, and Pcodec on
synthetic terrain, categorical Voronoi, and noise rasters.
"""

from __future__ import annotations

import io
import json
import resource
import sys
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import blosc2
import imagecodecs
import numpy as np
import pcodec
import tifffile

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


@dataclass(frozen=True)
class LosslessBenchRow:
    """Single lossless benchmark measurement."""

    dataset: str
    dtype: str
    codec: str
    raw_bytes: int
    compressed_bytes: int
    ratio: float
    bpp: float
    enc_mb_s: float
    dec_mb_s: float
    peak_rss_mb: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def make_test_datasets(n: int = 256, seed: int = 2501) -> dict[str, np.ndarray]:
    """Generates smooth terrain (int16/float32), categorical uint8, noise, and RGB."""
    rng = np.random.Generator(np.random.PCG64(seed))
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    terrain_f32 = (
        650.0 * np.sin(xx / 28.0) * np.cos(yy / 34.0)
        + 240.0 * np.cos((xx - yy) / 42.0)
        + rng.normal(0.0, 0.35, (n, n))
    ).astype(np.float32)
    terrain_i16 = np.round(terrain_f32 * 4.0).astype(np.int16)

    # Categorical grid via nearest Voronoi seeds
    pts = rng.uniform(0, n, size=(24, 2))
    d2 = (xx[None, :, :] - pts[:, 1:2, None]) ** 2 + (yy[None, :, :] - pts[:, 0:1, None]) ** 2
    cat_u8 = (np.argmin(d2, axis=0) * 10).astype(np.uint8)

    noise_u8 = rng.integers(0, 256, size=(n, n), dtype=np.uint8)

    r = np.clip(np.round((terrain_f32 + 1000.0) * 0.125), 0, 255).astype(np.uint8)
    g = np.clip(np.round((0.6 * terrain_f32 + 1000.0) * 0.125), 0, 255).astype(np.uint8)
    b = cat_u8
    rgb_u8 = np.stack([r, g, b], axis=-1)

    return {
        "terrain_int16": terrain_i16,
        "terrain_float32": terrain_f32,
        "categorical_uint8": cat_u8,
        "noise_uint8": noise_u8,
        "terrain_rgb_uint8": rgb_u8,
    }


def _bench_pair(
    dataset: str,
    arr: np.ndarray,
    codec: str,
    encode_fn: Callable[[], bytes],
    decode_fn: Callable[[bytes], np.ndarray],
    iters: int = 3,
) -> LosslessBenchRow:
    """Times encode/decode pairs and verifies exact lossless array equality."""
    enc_times: list[float] = []
    dec_times: list[float] = []
    payload = b""
    for _ in range(iters):
        t0 = time.perf_counter()
        payload = encode_fn()
        enc_times.append(time.perf_counter() - t0)

        t1 = time.perf_counter()
        restored = decode_fn(payload)
        dec_times.append(time.perf_counter() - t1)
        if not np.array_equal(arr, restored):
            raise AssertionError(f"Lossless mismatch for {dataset} with {codec}")

    raw_bytes = int(arr.nbytes)
    comp_bytes = len(payload)
    n_px = int(arr.shape[0] * arr.shape[1])
    enc_med = float(np.median(enc_times))
    dec_med = float(np.median(dec_times))
    rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    return LosslessBenchRow(
        dataset=dataset,
        dtype=str(arr.dtype),
        codec=codec,
        raw_bytes=raw_bytes,
        compressed_bytes=comp_bytes,
        ratio=round(raw_bytes / comp_bytes, 3),
        bpp=round((comp_bytes * 8.0) / n_px, 3),
        enc_mb_s=round((raw_bytes / 1e6) / max(enc_med, 1e-9), 2),
        dec_mb_s=round((raw_bytes / 1e6) / max(dec_med, 1e-9), 2),
        peak_rss_mb=round(rss_mb, 2),
    )


def _tiff_encode(arr: np.ndarray, compression: str | None, predictor: int | None) -> bytes:
    buf = io.BytesIO()
    photometric = "rgb" if arr.ndim == 3 else "minisblack"
    tifffile.imwrite(
        buf,
        arr,
        compression=compression,
        predictor=predictor,
        photometric=photometric,
        tile=(128, 128),
    )
    return buf.getvalue()


def _tiff_decode(blob: bytes) -> np.ndarray:
    return tifffile.imread(io.BytesIO(blob))


def run_lossless_suite(n: int = 256) -> list[LosslessBenchRow]:
    """Runs lossless codec matrix across smooth, categorical, noise, and RGB rasters."""
    ds = make_test_datasets(n=n)
    rows: list[LosslessBenchRow] = []

    # 1. int16 smooth terrain: TIFF family + Blosc2 + Pcodec
    arr_i16 = ds["terrain_int16"]
    for label, comp, pred in [
        ("tiff_none", None, None),
        ("tiff_packbits", "packbits", None),
        ("tiff_lzw_p1", "lzw", 1),
        ("tiff_lzw_p2", "lzw", 2),
        ("tiff_deflate_p1", "deflate", 1),
        ("tiff_deflate_p2", "deflate", 2),
        ("tiff_zstd_p1", "zstd", 1),
        ("tiff_zstd_p2", "zstd", 2),
    ]:
        rows.append(
            _bench_pair(
                "terrain_int16",
                arr_i16,
                label,
                lambda c=comp, p=pred: _tiff_encode(arr_i16, c, p),
                _tiff_decode,
            )
        )
    rows.append(
        _bench_pair(
            "terrain_int16",
            arr_i16,
            "blosc2_zstd_bitshuffle",
            lambda: blosc2.pack_array2(arr_i16, cparams={"codec": blosc2.Codec.ZSTD, "clevel": 5, "filters": [blosc2.Filter.BITSHUFFLE]}),
            blosc2.unpack_array2,
        )
    )
    rows.append(
        _bench_pair(
            "terrain_int16",
            arr_i16,
            "pcodec",
            lambda: pcodec.standalone.simple_compress(arr_i16.ravel(), pcodec.ChunkConfig()),
            lambda b: pcodec.standalone.simple_decompress(b).reshape(arr_i16.shape),
        )
    )

    # 2. float32 smooth terrain: TIFF PREDICTOR=1 vs 3 + Blosc2 + Pcodec
    arr_f32 = ds["terrain_float32"]
    for label, comp, pred in [
        ("tiff_deflate_p1", "deflate", 1),
        ("tiff_deflate_p3", "deflate", 3),
        ("tiff_zstd_p1", "zstd", 1),
        ("tiff_zstd_p3", "zstd", 3),
    ]:
        rows.append(
            _bench_pair(
                "terrain_float32",
                arr_f32,
                label,
                lambda c=comp, p=pred: _tiff_encode(arr_f32, c, p),
                _tiff_decode,
            )
        )
    rows.append(
        _bench_pair(
            "terrain_float32",
            arr_f32,
            "blosc2_zstd_bitshuffle",
            lambda: blosc2.pack_array2(arr_f32, cparams={"codec": blosc2.Codec.ZSTD, "clevel": 5, "filters": [blosc2.Filter.BITSHUFFLE]}),
            blosc2.unpack_array2,
        )
    )
    rows.append(
        _bench_pair(
            "terrain_float32",
            arr_f32,
            "pcodec",
            lambda: pcodec.standalone.simple_compress(arr_f32.ravel(), pcodec.ChunkConfig()),
            lambda b: pcodec.standalone.simple_decompress(b).reshape(arr_f32.shape),
        )
    )

    # 3. Categorical uint8 + Noise uint8 + RGB uint8 (PNG, QOI, JXL modular, TIFF ZSTD)
    for name in ("categorical_uint8", "noise_uint8"):
        arr_u8 = ds[name]
        rows.append(
            _bench_pair(name, arr_u8, "tiff_zstd_p1", lambda a=arr_u8: _tiff_encode(a, "zstd", 1), _tiff_decode)
        )
        rows.append(
            _bench_pair(
                name,
                arr_u8,
                "png_default",
                lambda a=arr_u8: imagecodecs.png_encode(a),
                imagecodecs.png_decode,
            )
        )
        rows.append(
            _bench_pair(
                name,
                arr_u8,
                "jxl_modular",
                lambda a=arr_u8: imagecodecs.jpegxl_encode(a, lossless=True, effort=5),
                imagecodecs.jpegxl_decode,
            )
        )

    arr_rgb = ds["terrain_rgb_uint8"]
    for label, enc, dec in [
        ("png_default", lambda: imagecodecs.png_encode(arr_rgb), imagecodecs.png_decode),
        ("qoi", lambda: imagecodecs.qoi_encode(arr_rgb), imagecodecs.qoi_decode),
        ("jxl_modular", lambda: imagecodecs.jpegxl_encode(arr_rgb, lossless=True, effort=5), imagecodecs.jpegxl_decode),
        ("tiff_zstd_p2", lambda: _tiff_encode(arr_rgb, "zstd", 2), _tiff_decode),
    ]:
        rows.append(_bench_pair("terrain_rgb_uint8", arr_rgb, label, enc, dec))

    return rows


def main() -> None:
    rows = [r.to_dict() for r in run_lossless_suite(n=256)]
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
