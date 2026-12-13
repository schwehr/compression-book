"""Chapter 11 companion script: SSIM hand-patch demo and 4:2:0 text chroma bleed."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image


def patch_ssim(x: np.ndarray, y: np.ndarray, data_range: float = 255.0) -> dict[str, float]:
    """Compute unweighted SSIM components (luminance, contrast, structure) on a patch."""
    xf = x.astype(np.float64)
    yf = y.astype(np.float64)
    c1 = (0.01 * data_range) ** 2
    c2 = (0.03 * data_range) ** 2
    c3 = c2 / 2.0

    mx = float(np.mean(xf))
    my = float(np.mean(yf))
    vx = float(np.var(xf, ddof=1))
    vy = float(np.var(yf, ddof=1))
    cov = float(np.sum((xf - mx) * (yf - my)) / (xf.size - 1))

    lum = (2.0 * mx * my + c1) / (mx**2 + my**2 + c1)
    con = (2.0 * np.sqrt(vx * vy) + c2) / (vx + vy + c2)
    strc = (cov + c3) / (np.sqrt(vx * vy) + c3)
    ssim_val = ((2.0 * mx * my + c1) * (2.0 * cov + c2)) / (
        (mx**2 + my**2 + c1) * (vx + vy + c2)
    )
    return {"mu_x": mx, "mu_y": my, "l": lum, "c": con, "s": strc, "ssim": ssim_val}


def chroma_subsampling_text_bleed() -> dict[str, float]:
    """Measure RGB vs. 4:2:0 JPEG error on a crisp 1-px red stroke on blue background."""
    img = np.zeros((64, 64, 3), dtype=np.uint8)
    img[:, :, 2] = 220  # crisp blue background
    img[32, 8:56, :] = [235, 20, 20]  # 1-px red horizontal line

    out = {}
    for subsampling, label in [(0, "jpeg_444"), (2, "jpeg_420")]:
        buf = io.BytesIO()
        Image.fromarray(img).save(buf, format="JPEG", quality=92, subsampling=subsampling)
        buf.seek(0)
        dec = np.asarray(Image.open(buf), dtype=np.float64)
        err = np.abs(dec - img.astype(np.float64))
        out[f"{label}_linf"] = float(np.max(err))
        out[f"{label}_line_red_mean"] = float(np.mean(dec[32, 16:48, 0]))
    return out


def main() -> None:
    ref = np.array([[40, 80, 120], [40, 80, 120], [40, 80, 120]], dtype=np.float64)
    shifted = ref + 25.0
    inverted = 160.0 - ref

    print("=== 3x3 Patch SSIM ===")
    print("Brightness shift (+25):", patch_ssim(ref, shifted))
    print("Contrast inversion:   ", patch_ssim(ref, inverted))

    print("\n=== 1-px Red-on-Blue Stroke Under JPEG Q=92 ===")
    print(chroma_subsampling_text_bleed())


if __name__ == "__main__":
    main()
