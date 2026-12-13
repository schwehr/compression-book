"""Chapter 8 companion demo: spatial predictors (Paeth, MED, GAP, Lorenzo) and TIFF PREDICTOR=2/3."""

from __future__ import annotations

import imagecodecs
import numpy as np


def shannon_entropy_bytes(data: bytes) -> float:
    """Zero-order Shannon entropy (bits/byte) over byte histogram."""
    arr = np.frombuffer(data, dtype=np.uint8)
    counts = np.bincount(arr, minlength=256)
    probs = counts[counts > 0] / arr.size
    return float(-np.sum(probs * np.log2(probs)))


def predict_paeth_u8(img: np.ndarray) -> np.ndarray:
    """Apply PNG Paeth predictor (RFC 2083) returning uint8 modulo-256 residuals."""
    h, w = img.shape
    out = np.zeros_like(img, dtype=np.uint8)
    x = img.astype(np.int32)
    for r in range(h):
        for c in range(w):
            a = int(x[r, c - 1]) if c > 0 else 0
            b = int(x[r - 1, c]) if r > 0 else 0
            c_nw = int(x[r - 1, c - 1]) if (r > 0 and c > 0) else 0
            p = a + b - c_nw
            pa, pb, pc = abs(p - a), abs(p - b), abs(p - c_nw)
            pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c_nw)
            out[r, c] = (int(x[r, c]) - pred) & 0xFF
    return out


def predict_med_i16(img: np.ndarray) -> np.ndarray:
    """Apply JPEG-LS Median Edge Detector (MED) returning signed int32 residuals."""
    h, w = img.shape
    res = np.zeros((h, w), dtype=np.int32)
    x = img.astype(np.int32)
    for r in range(h):
        for c in range(w):
            a = int(x[r, c - 1]) if c > 0 else 0
            b = int(x[r - 1, c]) if r > 0 else 0
            c_nw = int(x[r - 1, c - 1]) if (r > 0 and c > 0) else 0
            if c_nw >= max(a, b):
                pred = min(a, b)
            elif c_nw <= min(a, b):
                pred = max(a, b)
            else:
                pred = a + b - c_nw
            res[r, c] = int(x[r, c]) - pred
    return res


def predict_gap_calic(img: np.ndarray) -> np.ndarray:
    """Apply CALIC Gradient-Adjusted Predictor (GAP) using second-ring WW, NN, NNE."""
    h, w = img.shape
    res = np.zeros((h, w), dtype=np.int32)
    x = img.astype(np.int32)
    for r in range(h):
        for c in range(w):
            w1 = int(x[r, c - 1]) if c > 0 else 0
            ww = int(x[r, c - 2]) if c > 1 else w1
            n1 = int(x[r - 1, c]) if r > 0 else 0
            nw = int(x[r - 1, c - 1]) if (r > 0 and c > 0) else n1
            ne = int(x[r - 1, c + 1]) if (r > 0 and c + 1 < w) else n1
            nn = int(x[r - 2, c]) if r > 1 else n1
            nne = int(x[r - 2, c + 1]) if (r > 1 and c + 1 < w) else ne
            dh = abs(w1 - ww) + abs(n1 - nw) + abs(ne - n1)
            dv = abs(w1 - nw) + abs(n1 - nn) + abs(ne - nne)
            diff = dv - dh
            if diff > 80:
                pred = w1
            elif diff < -80:
                pred = n1
            else:
                pred_base = (w1 + n1) / 2.0 + (ne - nw) / 4.0
                if diff > 32:
                    pred = round(0.5 * pred_base + 0.5 * w1)
                elif diff > 8:
                    pred = round(0.75 * pred_base + 0.25 * w1)
                elif diff < -32:
                    pred = round(0.5 * pred_base + 0.5 * n1)
                elif diff < -8:
                    pred = round(0.75 * pred_base + 0.25 * n1)
                else:
                    pred = round(pred_base)
            res[r, c] = int(x[r, c]) - int(pred)
    return res


def tiff_predictor3_encode(arr: np.ndarray) -> bytes:
    """TIFF PREDICTOR=3: byte-shuffle rows (MSB->LSB) then apply horizontal byte delta."""
    # Convert to big-endian byte planes per row, then horizontal byte diff
    be = arr.astype(arr.dtype.newbyteorder(">"), copy=False)
    h, w = be.shape
    raw_bytes = np.frombuffer(be.tobytes(), dtype=np.uint8).reshape(h, w, be.itemsize)
    shuffled = np.transpose(raw_bytes, (0, 2, 1)).reshape(h, be.itemsize * w)
    delta = np.empty_like(shuffled)
    delta[:, 0] = shuffled[:, 0]
    delta[:, 1:] = (shuffled[:, 1:].astype(np.int16) - shuffled[:, :-1].astype(np.int16)).astype(np.uint8)
    return delta.tobytes()


def run_predictor_comparison() -> dict[str, float]:
    """Measure byte entropy and Zstd compression across predictors on synthetic terrain+step."""
    yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, 64), np.linspace(-1.0, 1.0, 64), indexing="ij")
    terrain = np.clip(128 + 80 * np.sin(3 * xx) * np.cos(2 * yy) + np.where(xx > 0.2, 40, 0), 0, 255).astype(np.uint8)
    paeth = predict_paeth_u8(terrain)
    med = predict_med_i16(terrain)
    gap = predict_gap_calic(terrain)

    f32 = (14.5 + 3.0 * np.sin(3 * xx) * np.cos(2 * yy)).astype(np.float32)
    p3_bytes = tiff_predictor3_encode(f32)
    return {
        "raw_u8_entropy": shannon_entropy_bytes(terrain.tobytes()),
        "paeth_u8_entropy": shannon_entropy_bytes(paeth.tobytes()),
        "raw_abs_mean": float(np.mean(np.abs(terrain.astype(np.int32)))),
        "med_abs_mean": float(np.mean(np.abs(med))),
        "gap_abs_mean": float(np.mean(np.abs(gap))),
        "f32_raw_zstd_bytes": float(len(imagecodecs.zstd_encode(f32.tobytes(), level=3))),
        "f32_pred3_zstd_bytes": float(len(imagecodecs.zstd_encode(p3_bytes, level=3))),
    }


if __name__ == "__main__":
    print(run_predictor_comparison())
