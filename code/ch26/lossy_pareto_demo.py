"""Chapter 26 companion: lossy rate-distortion & Pareto-inversion demonstration.

Evaluates JPEG-1, WebP, JPEG XL, JPEG 2000 (OpenJPEG), LERC, and ZFP across
both human visual similarity metrics (PSNR, SSIM) and scientific fidelity
metrics (L_inf, terrain slope MAE, and threshold contour displacement) on a
synthetic mountain/coastal DEM and a sharp CAD/UI step tile.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import imagecodecs
import numpy as np
from skimage.metrics import structural_similarity as ssim

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


@dataclass(frozen=True)
class RDPoint:
    """One rate-distortion point combining HVS and scientific metrics."""

    dataset: str
    codec: str
    setting: str
    bpp: float
    psnr_db: float
    ssim: float
    linf: float
    slope_mae: float
    contour_flip_pct: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def make_dem_and_cad(n: int = 256, seed: int = 2601) -> tuple[np.ndarray, np.ndarray]:
    """Builds a smooth mountain DEM [0, 1000 m] and a crisp RGB CAD/UI tile."""
    rng = np.random.Generator(np.random.PCG64(seed))
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    xn = (xx - n * 0.45) / (n * 0.25)
    yn = (yy - n * 0.50) / (n * 0.28)
    dem = (
        620.0 * np.exp(-(xn**2 + yn**2))
        + 180.0 * np.sin(xx / 24.0) * np.cos(yy / 29.0)
        + 120.0 * (xx / n)
        + 80.0
    ).astype(np.float32)

    # Crisp geometric CAD + thin lines tile (uint8 RGB)
    cad = np.full((n, n, 3), 245, dtype=np.uint8)
    cad[16 : n - 16 : 16, :, :] = [30, 30, 30]
    cad[:, 16 : n - 16 : 16, :] = [30, 30, 30]
    cad[n // 4 : n // 2, n // 4 : (3 * n) // 4] = [210, 45, 45]
    cad[(n // 2) + 8 : (n // 2) + 20, 20 : n - 20] = [20, 160, 180]
    # Add isolated subtle markers
    for _k in range(8):
        cy, cx = int(rng.integers(20, n - 20)), int(rng.integers(20, n - 20))
        cad[cy - 2 : cy + 2, cx - 2 : cx + 2] = [25, 90, 200]
    return dem, cad


def _slope_magnitude(arr: np.ndarray) -> np.ndarray:
    gy, gx = np.gradient(arr.astype(np.float64))
    return np.hypot(gx, gy)


def _eval_dem_point(dem_f32: np.ndarray, dec_f32: np.ndarray, codec: str, setting: str, comp_bytes: int) -> RDPoint:
    n_px = dem_f32.size
    data_range = float(dem_f32.max() - dem_f32.min())
    diff = np.abs(dem_f32.astype(np.float64) - dec_f32.astype(np.float64))
    rmse = math.sqrt(float(np.mean(diff**2)))
    psnr_db = 99.99 if rmse == 0.0 else 20.0 * math.log10(data_range / rmse)
    ssim_val = float(ssim(dem_f32.astype(np.float64), dec_f32.astype(np.float64), data_range=data_range))
    linf = float(np.max(diff))
    slope_mae = float(np.mean(np.abs(_slope_magnitude(dem_f32) - _slope_magnitude(dec_f32))))
    contour_flip = float(np.mean((dem_f32 >= 350.0) != (dec_f32 >= 350.0)) * 100.0)
    return RDPoint(
        dataset="terrain_dem_f32",
        codec=codec,
        setting=setting,
        bpp=round((comp_bytes * 8.0) / n_px, 3),
        psnr_db=round(psnr_db, 2),
        ssim=round(ssim_val, 4),
        linf=round(linf, 3),
        slope_mae=round(slope_mae, 4),
        contour_flip_pct=round(contour_flip, 3),
    )


def _eval_cad_point(cad_u8: np.ndarray, dec_u8: np.ndarray, codec: str, setting: str, comp_bytes: int) -> RDPoint:
    n_px = cad_u8.shape[0] * cad_u8.shape[1]
    diff = np.abs(cad_u8.astype(np.float64) - dec_u8.astype(np.float64))
    rmse = math.sqrt(float(np.mean(diff**2)))
    psnr_db = 99.99 if rmse == 0.0 else 20.0 * math.log10(255.0 / rmse)
    ssim_val = float(ssim(cad_u8, dec_u8, channel_axis=2, data_range=255))
    linf = float(np.max(diff))
    luma_ref = np.mean(cad_u8.astype(np.float64), axis=2)
    luma_dec = np.mean(dec_u8.astype(np.float64), axis=2)
    slope_mae = float(np.mean(np.abs(_slope_magnitude(luma_ref) - _slope_magnitude(luma_dec))))
    contour_flip = float(np.mean((luma_ref >= 128.0) != (luma_dec >= 128.0)) * 100.0)
    return RDPoint(
        dataset="cad_rgb_u8",
        codec=codec,
        setting=setting,
        bpp=round((comp_bytes * 8.0) / n_px, 3),
        psnr_db=round(psnr_db, 2),
        ssim=round(ssim_val, 4),
        linf=round(linf, 3),
        slope_mae=round(slope_mae, 4),
        contour_flip_pct=round(contour_flip, 3),
    )


def run_lossy_pareto_sweep(n: int = 256) -> list[RDPoint]:
    """Sweeps consumer visual codecs vs. scientific error-bounded codecs."""
    dem_f32, cad_u8 = make_dem_and_cad(n=n)
    points: list[RDPoint] = []

    # Rescale DEM [dmin, dmax] to uint8 [0..255] for visual codecs and map back
    dmin, dmax = float(dem_f32.min()), float(dem_f32.max())
    scale = (dmax - dmin) / 255.0
    dem_u8 = np.clip(np.round((dem_f32 - dmin) / scale), 0, 255).astype(np.uint8)

    for q in (40, 75, 92):
        blob = imagecodecs.jpeg8_encode(dem_u8, level=q)
        rec_f32 = imagecodecs.jpeg8_decode(blob).astype(np.float32) * scale + dmin
        points.append(_eval_dem_point(dem_f32, rec_f32, "jpeg1", f"q={q}", len(blob)))

        blob_w = imagecodecs.webp_encode(np.repeat(dem_u8[:, :, None], 3, axis=2), level=q)
        rec_w = imagecodecs.webp_decode(blob_w)[:, :, 0].astype(np.float32) * scale + dmin
        points.append(_eval_dem_point(dem_f32, rec_w, "webp", f"q={q}", len(blob_w)))

        blob_jxl = imagecodecs.jpegxl_encode(dem_u8, level=q)
        rec_jxl = imagecodecs.jpegxl_decode(blob_jxl).astype(np.float32) * scale + dmin
        points.append(_eval_dem_point(dem_f32, rec_jxl, "jxl_vardct", f"q={q}", len(blob_jxl)))

    for lvl in (20, 40, 80):
        blob_jp2 = imagecodecs.jpeg2k_encode(dem_u8, level=lvl)
        rec_jp2 = imagecodecs.jpeg2k_decode(blob_jp2).astype(np.float32) * scale + dmin
        points.append(_eval_dem_point(dem_f32, rec_jp2, "jpeg2k", f"ratio={lvl}", len(blob_jp2)))

    # Scientific codecs directly on float32 meters
    for eps in (5.0, 1.0, 0.25):
        blob_lerc = imagecodecs.lerc_encode(dem_f32, level=eps, compression="zstd")
        rec_lerc = imagecodecs.lerc_decode(blob_lerc)
        points.append(_eval_dem_point(dem_f32, rec_lerc, "lerc_zstd", f"maxzerror={eps}", len(blob_lerc)))

        blob_zfp = imagecodecs.zfp_encode(dem_f32, mode=imagecodecs.ZFP.MODE.FIXED_ACCURACY, level=eps)
        rec_zfp = imagecodecs.zfp_decode(blob_zfp)
        points.append(_eval_dem_point(dem_f32, rec_zfp, "zfp_accuracy", f"tol={eps}", len(blob_zfp)))

    # Sharp CAD/UI RGB sweep comparing JPEG-1 vs WebP vs JPEG XL vs JPEG 2000
    for q in (50, 80, 95):
        b_jpg = imagecodecs.jpeg8_encode(cad_u8, level=q)
        points.append(_eval_cad_point(cad_u8, imagecodecs.jpeg8_decode(b_jpg), "jpeg1", f"q={q}", len(b_jpg)))
        b_webp = imagecodecs.webp_encode(cad_u8, level=q)
        points.append(_eval_cad_point(cad_u8, imagecodecs.webp_decode(b_webp), "webp", f"q={q}", len(b_webp)))
        b_jxl = imagecodecs.jpegxl_encode(cad_u8, level=q)
        points.append(_eval_cad_point(cad_u8, imagecodecs.jpegxl_decode(b_jxl), "jxl", f"q={q}", len(b_jxl)))
    for lvl in (10, 30):
        b_jp2 = imagecodecs.jpeg2k_encode(cad_u8, level=lvl)
        points.append(_eval_cad_point(cad_u8, imagecodecs.jpeg2k_decode(b_jp2), "jpeg2k", f"ratio={lvl}", len(b_jp2)))

    return points


def main() -> None:
    pts = [p.to_dict() for p in run_lossy_pareto_sweep(n=256)]
    print(json.dumps(pts, indent=2))


if __name__ == "__main__":
    main()
