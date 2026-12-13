"""Chapter 15 companion script: 8x8 DCT quantization, JPEG vs JXL, and OpenEXR PXR24 float trap."""

from __future__ import annotations

import imagecodecs
import numpy as np
from scipy.fft import dctn, idctn

# ITU-T T.81 Annex K.1 standard luminance quantization table
JPEG_LUMA_Q50 = np.array(
    [
        [16, 11, 10, 16, 24, 40, 51, 61],
        [12, 12, 14, 19, 26, 58, 60, 55],
        [14, 13, 16, 24, 40, 57, 69, 56],
        [14, 17, 22, 29, 51, 87, 80, 62],
        [18, 22, 37, 56, 68, 109, 103, 77],
        [24, 35, 55, 64, 81, 104, 113, 92],
        [49, 64, 78, 87, 103, 121, 120, 101],
        [72, 92, 95, 98, 112, 100, 103, 99],
    ],
    dtype=np.float64,
)


def dct_quantize_8x8(block: np.ndarray, q_table: np.ndarray = JPEG_LUMA_Q50) -> tuple[np.ndarray, np.ndarray, float]:
    """Level-shift by -128, apply 2D DCT-II, quantize, and reconstruct."""
    shifted = block.astype(np.float64) - 128.0
    coeffs = dctn(shifted, type=2, norm="ortho")
    q_coeffs = np.round(coeffs / q_table).astype(np.int32)
    rec = np.clip(np.round(idctn(q_coeffs * q_table, type=2, norm="ortho") + 128.0), 0, 255).astype(np.uint8)
    rmse = float(np.sqrt(np.mean((rec.astype(np.float64) - block.astype(np.float64)) ** 2)))
    return q_coeffs, rec, rmse


def openexr_pxr24_vs_piz_float32() -> dict[str, float]:
    """Compare lossless PIZ vs. lossy float32->24-bit PXR24 via imagecodecs if OpenEXR is built."""
    y, x = np.mgrid[0:64, 0:64]
    hdr = (1000.0 + 0.000123456 * (x + y)).astype(np.float32)
    piz_bytes = imagecodecs.exr_encode(hdr, compression="piz")
    pxr24_bytes = imagecodecs.exr_encode(hdr, compression="pxr24")
    piz_dec = imagecodecs.exr_decode(piz_bytes)
    pxr24_dec = imagecodecs.exr_decode(pxr24_bytes)
    return {
        "piz_bytes": float(len(piz_bytes)),
        "pxr24_bytes": float(len(pxr24_bytes)),
        "piz_linf": float(np.max(np.abs(piz_dec - hdr))),
        "pxr24_linf": float(np.max(np.abs(pxr24_dec - hdr))),
    }


def jxl_lossless_jpeg_transcode_demo() -> dict[str, int]:
    """Demonstrate bit-exact lossless JPEG-to-JPEG XL transcoding via imagecodecs."""
    y, x = np.mgrid[0:128, 0:128]
    rgb = np.stack(
        [
            ((x * 2 + y) % 256).astype(np.uint8),
            ((x + y * 3) % 256).astype(np.uint8),
            (128 + 60 * np.sin(x / 10.0) * np.cos(y / 12.0)).astype(np.uint8),
        ],
        axis=-1,
    )
    jpg_bytes = imagecodecs.jpeg8_encode(rgb, level=90)
    jxl_bytes = imagecodecs.jpegxl_encode_jpeg(jpg_bytes)
    rec_jpg = imagecodecs.jpegxl_decode_jpeg(jxl_bytes)
    assert rec_jpg == jpg_bytes
    return {"jpeg_bytes": len(jpg_bytes), "jxl_recompressed_bytes": len(jxl_bytes)}


def main() -> None:
    y, x = np.mgrid[0:8, 0:8]
    patch = np.clip(60 + 16 * x + 8 * y, 0, 255).astype(np.uint8)
    q_coeffs, _rec, rmse = dct_quantize_8x8(patch)
    nnz = int(np.count_nonzero(q_coeffs))
    print(f"8x8 smooth patch: non-zero quantized DCT coeffs = {nnz}/64, RMSE = {rmse:.2f}")
    print("Top-left 4x4 quantized coeffs:\n", q_coeffs[:4, :4])
    print("\nOpenEXR PIZ vs PXR24 (float32):", openexr_pxr24_vs_piz_float32())
    print("JXL lossless JPEG transcode:", jxl_lossless_jpeg_transcode_demo())


if __name__ == "__main__":
    main()
