"""Chapter 24 demonstration: deterministic corpus design, stress panels, and size sweeps.

Verifies order-independent ``SeedSequence`` panel generation, contrasts natural
imagery against ``example_grid`` compression traps (4:2:0 chroma subsampling,
polynomial vs. IEEE-754 subnormal byte-plane predictors), and measures tile-size
window warm-up across ``64..1024`` px rasters.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import sys
import zlib
from pathlib import Path
from typing import Any

import numpy as np
import PIL.Image

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from bench.corpus.make_synthetic_grid import (  # noqa: E402
    DEFAULT_SEED,
    FAMILIES,
    ORIGINAL_ROWS,
    PANELS,
    Assets,
    Layout,
    PanelContext,
    _panel_to_dtype,
    panel_rng,
)


def layout_summary(panel_px: int = 1024) -> dict[str, Any]:
    """Computes aligned grid geometry and original vs. extended panel counts."""
    layout = Layout(panel_px=panel_px)
    layout.validate()
    original = sum(1 for spec in PANELS.values() if spec.row < ORIGINAL_ROWS)
    extended = sum(1 for spec in PANELS.values() if spec.row >= ORIGINAL_ROWS)
    return {
        "panel_px": layout.panel_px,
        "pitch": layout.pitch,
        "raw_dims": [layout.raw_width, layout.raw_height],
        "aligned_dims": [layout.width, layout.height],
        "align_multiple": layout.align,
        "total_panels": len(PANELS),
        "original_panels": original,
        "extended_panels": extended,
        "family_count": len(FAMILIES),
        "origin_0_0": list(layout.panel_origin(0, 0)),
        "origin_14_0": list(layout.panel_origin(14, 0)),
        "origin_16_5": list(layout.panel_origin(16, 5)),
    }


def _render_panel(panel_id: str, dtype: str, panel_px: int, seed: int = DEFAULT_SEED) -> np.ndarray:
    """Generates one panel deterministically in isolation."""
    spec = PANELS[panel_id]
    layout = Layout(panel_px=panel_px)
    assets = Assets(samples_dir=REPO_ROOT / "data" / "samples")
    ctx = PanelContext(
        size=panel_px,
        origin=layout.panel_origin(spec.row, spec.col),
        rng=panel_rng(seed, panel_id),
        assets=assets,
    )
    res = spec.generator(ctx)
    res.values = np.clip(np.asarray(res.values, dtype=np.float64), -1000.0, 1000.0)
    return _panel_to_dtype(res, dtype, panel_id)


def verify_order_independence(
    panel_ids: tuple[str, ...] = ("quant_ieee754_subnormal", "stress_chroma_subpixel", "noise_speckle_sar"),
    *,
    panel_px: int = 64,
    seed: int = DEFAULT_SEED,
) -> dict[str, dict[str, Any]]:
    """Confirms identical SHA-256 digests regardless of panel execution order."""
    forward = {
        pid: hashlib.sha256(np.ascontiguousarray(_render_panel(pid, "float64", panel_px, seed)).tobytes()).hexdigest()
        for pid in panel_ids
    }
    reverse = {
        pid: hashlib.sha256(np.ascontiguousarray(_render_panel(pid, "float64", panel_px, seed)).tobytes()).hexdigest()
        for pid in reversed(panel_ids)
    }
    return {
        pid: {"sha256_prefix": forward[pid][:16], "order_invariant": forward[pid] == reverse[pid]}
        for pid in panel_ids
    }


def _jpeg_metrics(rgb_chw: np.ndarray, quality: int, subsampling: str) -> dict[str, float]:
    """Encodes/decodes CHW uint8 RGB via JPEG and returns bpp, PSNR, and L_inf."""
    hwc = np.transpose(rgb_chw, (1, 2, 0))
    buf = io.BytesIO()
    PIL.Image.fromarray(hwc, mode="RGB").save(buf, format="JPEG", quality=quality, subsampling=subsampling)
    dec = np.asarray(PIL.Image.open(io.BytesIO(buf.getvalue())).convert("RGB"), dtype=np.int16)
    diff = hwc.astype(np.int16) - dec
    mse = float(np.mean(diff.astype(np.float64) ** 2))
    psnr = 99.99 if mse == 0.0 else 10.0 * math.log10((255.0**2) / mse)
    bpp = (len(buf.getvalue()) * 8.0) / (hwc.shape[0] * hwc.shape[1])
    return {"bytes": len(buf.getvalue()), "bpp": round(bpp, 3), "psnr_db": round(psnr, 2), "linf": int(np.max(np.abs(diff)))}


def chroma_trap_comparison(panel_px: int = 128, quality: int = 90) -> dict[str, dict[str, dict[str, float]]]:
    """Compares JPEG 4:4:4 vs. 4:2:0 on natural img_cat and stress_chroma_subpixel."""
    out: dict[str, dict[str, dict[str, float]]] = {}
    for pid in ("img_cat", "stress_chroma_subpixel"):
        rgb = _render_panel(pid, "uint8_rgb", panel_px)
        out[pid] = {
            "jpeg_444": _jpeg_metrics(rgb, quality=quality, subsampling="4:4:4"),
            "jpeg_420": _jpeg_metrics(rgb, quality=quality, subsampling="4:2:0"),
        }
    return out


def _predictor3_zlib_bytes(arr_f64: np.ndarray, level: int = 6) -> int:
    """Emulates TIFF PREDICTOR=3 (big-endian byte-plane transpose + flat diff) + DEFLATE."""
    raw_u8 = np.ascontiguousarray(arr_f64.astype(">f8")).view(np.uint8).reshape(-1, 8)
    planes = np.ascontiguousarray(raw_u8.T).ravel()
    diff = np.empty_like(planes)
    diff[0] = planes[0]
    diff[1:] = (planes[1:].astype(np.int16) - planes[:-1].astype(np.int16)) & 0xFF
    return len(zlib.compress(diff.tobytes(), level=level))


def float_predictor_probe(panel_px: int = 128) -> dict[str, dict[str, float]]:
    """Measures raw DEFLATE vs. PREDICTOR=3+DEFLATE across three float64 panels."""
    out: dict[str, dict[str, float]] = {}
    for pid in ("quant_poly_linear_quad", "quant_ieee754_subnormal", "noise_gaussian"):
        arr = np.ascontiguousarray(_render_panel(pid, "float64", panel_px))
        raw_bytes = arr.nbytes
        z_raw = len(zlib.compress(arr.tobytes(), level=6))
        z_pred3 = _predictor3_zlib_bytes(arr, level=6)
        out[pid] = {
            "raw_bytes": raw_bytes,
            "zlib_raw_bytes": z_raw,
            "zlib_pred3_bytes": z_pred3,
            "ratio_raw": round(raw_bytes / z_raw, 3),
            "ratio_pred3": round(raw_bytes / z_pred3, 3),
        }
    return out


def tile_size_sweep(sizes: tuple[int, ...] = (64, 128, 256, 512, 1024)) -> list[dict[str, float]]:
    """Measures DEFLATE + horizontal diff bpp vs. raster/tile edge N (warm-up probe)."""
    rows: list[dict[str, float]] = []
    for n in sizes:
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
        terrain = 400.0 * np.sin(xx / 28.0) * np.cos(yy / 31.0) + 120.0 * np.sin((xx + yy) / 64.0)
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([DEFAULT_SEED, n])))
        arr = np.clip(np.round(terrain + rng.normal(0.0, 1.5, (n, n))), -32768, 32767).astype(">i2")
        diff = np.empty_like(arr)
        diff[:, 0] = arr[:, 0]
        diff[:, 1:] = arr[:, 1:] - arr[:, :-1]
        comp_bytes = len(zlib.compress(diff.tobytes(), level=6)) + 32  # 32B mock IFD/chunk header
        raw_bytes = arr.nbytes
        rows.append(
            {
                "n": n,
                "raw_kib": round(raw_bytes / 1024.0, 1),
                "comp_bytes": comp_bytes,
                "bpp": round((comp_bytes * 8.0) / (n * n), 3),
                "ratio": round(raw_bytes / comp_bytes, 3),
            }
        )
    return rows


def main() -> None:
    report = {
        "layout_full": layout_summary(1024),
        "layout_small": layout_summary(256),
        "order_independence": verify_order_independence(),
        "chroma_trap": chroma_trap_comparison(),
        "float_predictor": float_predictor_probe(),
        "tile_size_sweep": tile_size_sweep(),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
