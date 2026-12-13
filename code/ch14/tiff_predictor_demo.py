"""Chapter 14 companion script: TIFF PREDICTOR=3 byte-plane dissection & GDAL/tifffile benchmark."""

from __future__ import annotations

import io
import zlib

import numpy as np
import tifffile


def fp32_predictor3_encode_row(arr: np.ndarray) -> np.ndarray:
    """Apply TIFF PREDICTOR=3 (big-endian byte-plane shuffle + horizontal diff) to a 1D float32 row."""
    assert arr.dtype == np.float32 and arr.ndim == 1
    n = arr.size
    # TIFF Predictor=3 orders bytes MSB->LSB per sample (big-endian byte order)
    be_bytes = np.frombuffer(arr.astype(">f4").tobytes(), dtype=np.uint8).reshape(n, 4)
    planes = be_bytes.T.reshape(4 * n)
    diff = np.empty_like(planes)
    diff[0] = planes[0]
    diff[1:] = (planes[1:].astype(np.int16) - planes[:-1].astype(np.int16)) & 0xFF
    return diff


def fp32_predictor3_decode_row(diff: np.ndarray) -> np.ndarray:
    """Invert TIFF PREDICTOR=3 byte-plane horizontal differencing back to float32."""
    n = diff.size // 4
    planes = np.cumsum(diff.astype(np.uint64), dtype=np.uint64) & 0xFF
    be_bytes = planes.astype(np.uint8).reshape(4, n).T.copy()
    return np.frombuffer(be_bytes.tobytes(), dtype=">f4").astype(np.float32)


def compare_tiff_predictors(size: int = 128) -> dict[str, int]:
    """Compare compressed TIFF byte sizes on a smooth float32 terrain grid across predictors."""
    y, x = np.mgrid[0:size, 0:size]
    dem = (1200.0 + 40.0 * np.sin(x / 18.0) * np.cos(y / 22.0) + 0.15 * x).astype(np.float32)
    sizes: dict[str, int] = {}
    for pred, label in [(1, "deflate_pred1"), (3, "deflate_pred3")]:
        buf = io.BytesIO()
        tifffile.imwrite(buf, dem, compression="deflate", predictor=pred)
        sizes[label] = buf.tell()
    buf_zstd = io.BytesIO()
    tifffile.imwrite(buf_zstd, dem, compression="zstd", predictor=3)
    sizes["zstd_pred3"] = buf_zstd.tell()
    sizes["raw_bytes"] = dem.nbytes
    return sizes


def main() -> None:
    row = np.array([1222.29, 1222.31, 1222.35, 1222.38], dtype=np.float32)
    enc = fp32_predictor3_encode_row(row)
    dec = fp32_predictor3_decode_row(enc)
    assert np.array_equal(row, dec)
    print("Input float32:", row.tolist())
    print("Big-endian hex:", [row[i : i + 1].astype(">f4").tobytes().hex() for i in range(4)])
    print("PREDICTOR=3 bytes:", enc.tolist())
    print("zlib(raw) vs zlib(pred3):", len(zlib.compress(row.tobytes())), "vs", len(zlib.compress(enc.tobytes())))
    print("\n128x128 float32 terrain TIFF sizes:", compare_tiff_predictors(128))


if __name__ == "__main__":
    main()
