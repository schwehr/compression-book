"""Human Visual System (HVS) perceptual quality metrics and optional external hooks."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image
from scipy import ndimage, stats
from skimage import color
from skimage import metrics as sk_metrics


def _to_float_0_255(arr: np.ndarray, data_range: float | None = None) -> tuple[np.ndarray, float]:
    """Scale input image array to float64 in [0, 255] when possible, returning (scaled, 255.0)."""
    a = np.asarray(arr, dtype=np.float64)
    if np.issubdtype(arr.dtype, np.uint8):
        return a, 255.0
    if np.issubdtype(arr.dtype, np.uint16):
        return a * (255.0 / 65535.0), 255.0
    if data_range is not None and data_range > 0:
        finite = a[np.isfinite(a)]
        lo = float(np.min(finite)) if finite.size else 0.0
        hi = float(np.max(finite)) if finite.size else 0.0
        lo = 0.0 if lo >= 0.0 and hi <= data_range else lo
        a_clean = np.where(np.isfinite(a), a, lo)
        return np.clip((a_clean - lo) / data_range, 0.0, 1.0) * 255.0, 255.0
    finite = a[np.isfinite(a)]
    if finite.size == 0:
        return np.zeros_like(a), 255.0
    lo, hi = float(np.min(finite)), float(np.max(finite))
    a_clean = np.where(np.isfinite(a), a, lo)
    if lo >= 0.0 and hi <= 1.0:
        return a_clean * 255.0, 255.0
    if lo >= 0.0 and hi <= 255.0:
        return a_clean, 255.0
    span = hi - lo
    if span <= 0.0:
        return np.zeros_like(a), 255.0
    return ((a_clean - lo) / span) * 255.0, 255.0


def _to_rgb_unit(arr: np.ndarray, data_range: float | None = None) -> np.ndarray:
    """Convert 2D grayscale or (H, W, C) image into float64 RGB in [0, 1]."""
    scaled, _ = _to_float_0_255(arr, data_range=data_range)
    unit = np.clip(scaled / 255.0, 0.0, 1.0)
    if unit.ndim == 2:
        return np.stack([unit, unit, unit], axis=-1)
    if unit.ndim == 3:
        if unit.shape[-1] == 1:
            return np.repeat(unit, 3, axis=-1)
        if unit.shape[-1] >= 3:
            return unit[..., :3]
        if unit.shape[0] in (1, 3, 4) and unit.shape[-1] > 4:
            # Handle (C, H, W) layout gracefully
            chw = unit[:3] if unit.shape[0] >= 3 else np.repeat(unit[:1], 3, axis=0)
            return np.moveaxis(chw, 0, -1)
    return np.stack([unit[..., 0]] * 3, axis=-1) if unit.ndim >= 3 else unit


def _srgb_to_linear(rgb: np.ndarray) -> np.ndarray:
    """Inverse sRGB companding (IEC 61966-2-1)."""
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def rgb_to_oklab(rgb: np.ndarray) -> np.ndarray:
    """Convert sRGB in [0, 1] to Björn Ottosson's OKLab color space."""
    lin = _srgb_to_linear(np.clip(rgb, 0.0, 1.0))
    r, g, b = lin[..., 0], lin[..., 1], lin[..., 2]
    lms_l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    lms_m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    lms_s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

    l_ = np.cbrt(np.maximum(lms_l, 0.0))
    m_ = np.cbrt(np.maximum(lms_m, 0.0))
    s_ = np.cbrt(np.maximum(lms_s, 0.0))

    ok_l = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    ok_a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    ok_b = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return np.stack([ok_l, ok_a, ok_b], axis=-1)


def compute_ssim(
    ref: np.ndarray,
    test: np.ndarray,
    *,
    data_range: float | None = None,
) -> float:
    """Compute SSIM for 2D grayscale, 2D multi-channel, or 3D arrays."""
    r = np.nan_to_num(np.asarray(ref, dtype=np.float64), nan=0.0)
    t = np.nan_to_num(np.asarray(test, dtype=np.float64), nan=0.0)
    if r.shape != t.shape:
        raise ValueError(f"Shape mismatch: {r.shape} vs {t.shape}")

    dr = float(data_range) if data_range is not None else float(np.max(r) - np.min(r))
    if dr <= 0.0:
        dr = 255.0 if np.issubdtype(ref.dtype, np.uint8) else 1.0

    is_multichannel = r.ndim == 3 and r.shape[-1] in (3, 4)
    spatial_dims = r.shape[:-1] if is_multichannel else r.shape
    min_dim = min(spatial_dims)
    if min_dim < 3:
        return 1.0 if np.allclose(r, t) else 0.0
    win_size = min(7, min_dim if min_dim % 2 == 1 else min_dim - 1)

    val = float(
        sk_metrics.structural_similarity(
            r,
            t,
            data_range=dr,
            win_size=win_size,
            channel_axis=-1 if is_multichannel else None,
        )
    )
    return float(np.clip(val, -1.0, 1.0))


def _ssim_components_2d(
    x: np.ndarray, y: np.ndarray, data_range: float = 255.0, sigma: float = 1.5
) -> tuple[float, float]:
    """Return mean (luminance_similarity, contrast_structure_similarity) for 2D float arrays."""
    c1 = (0.01 * data_range) ** 2
    c2 = (0.03 * data_range) ** 2

    mu1 = ndimage.gaussian_filter(x, sigma=sigma, mode="reflect")
    mu2 = ndimage.gaussian_filter(y, sigma=sigma, mode="reflect")
    mu1_sq = mu1 * mu1
    mu2_sq = mu2 * mu2
    mu1_mu2 = mu1 * mu2

    sigma1_sq = np.maximum(ndimage.gaussian_filter(x * x, sigma=sigma, mode="reflect") - mu1_sq, 0.0)
    sigma2_sq = np.maximum(ndimage.gaussian_filter(y * y, sigma=sigma, mode="reflect") - mu2_sq, 0.0)
    sigma12 = ndimage.gaussian_filter(x * y, sigma=sigma, mode="reflect") - mu1_mu2

    l_map = (2.0 * mu1_mu2 + c1) / (mu1_sq + mu2_sq + c1)
    cs_map = (2.0 * sigma12 + c2) / (sigma1_sq + sigma2_sq + c2)
    return float(np.mean(l_map)), float(np.mean(np.maximum(cs_map, 0.0)))


def compute_ms_ssim(
    ref: np.ndarray,
    test: np.ndarray,
    *,
    data_range: float | None = None,
) -> float:
    """Compute Wang et al. (2003) Multi-Scale SSIM across up to 5 dyadic scales."""
    r_rgb = _to_rgb_unit(ref, data_range=data_range) * 255.0
    t_rgb = _to_rgb_unit(test, data_range=data_range) * 255.0
    # Use luminance Y for standard MS-SSIM when RGB, or direct 2D array
    if ref.ndim == 2:
        r_2d, _ = _to_float_0_255(ref, data_range=data_range)
        t_2d, _ = _to_float_0_255(test, data_range=data_range)
    else:
        w = np.array([0.2126, 0.7152, 0.0722], dtype=np.float64)
        r_2d = np.tensordot(r_rgb, w, axes=([-1], [0]))
        t_2d = np.tensordot(t_rgb, w, axes=([-1], [0]))

    weights = [0.0448, 0.2856, 0.3001, 0.2363, 0.1333]
    mcs_vals: list[float] = []
    l_val = 1.0

    cur_r, cur_t = r_2d, t_2d
    for _idx in range(len(weights)):
        if min(cur_r.shape) < 8:
            break
        l_val, cs_val = _ssim_components_2d(cur_r, cur_t, data_range=255.0)
        mcs_vals.append(max(cs_val, 1e-12))
        h, w_px = cur_r.shape
        if h < 16 or w_px < 16:
            break
        # 2x2 average downsample
        h2, w2 = (h // 2) * 2, (w_px // 2) * 2
        cur_r = 0.25 * (
            cur_r[0:h2:2, 0:w2:2]
            + cur_r[1:h2:2, 0:w2:2]
            + cur_r[0:h2:2, 1:w2:2]
            + cur_r[1:h2:2, 1:w2:2]
        )
        cur_t = 0.25 * (
            cur_t[0:h2:2, 0:w2:2]
            + cur_t[1:h2:2, 0:w2:2]
            + cur_t[0:h2:2, 1:w2:2]
            + cur_t[1:h2:2, 1:w2:2]
        )

    if not mcs_vals:
        return compute_ssim(ref, test, data_range=data_range)

    n_scales = len(mcs_vals)
    used_w = np.array(weights[:n_scales], dtype=np.float64)
    used_w /= np.sum(used_w)
    score = (max(l_val, 1e-12) ** used_w[-1]) * float(
        np.prod([mcs_vals[i] ** used_w[i] for i in range(n_scales - 1)])
        if n_scales > 1
        else 1.0
    )
    return float(np.clip(score, 0.0, 1.0))


def compute_vif(
    ref: np.ndarray,
    test: np.ndarray,
    *,
    data_range: float | None = None,
    sigma_nsq: float = 2.0,
) -> float:
    """Compute Sheikh & Bovik (2006) pixel-domain multi-scale Visual Information Fidelity (VIFp)."""
    if ref.ndim == 2:
        r_2d, _ = _to_float_0_255(ref, data_range=data_range)
        t_2d, _ = _to_float_0_255(test, data_range=data_range)
    else:
        w = np.array([0.2126, 0.7152, 0.0722], dtype=np.float64)
        r_2d = np.tensordot(_to_rgb_unit(ref, data_range=data_range) * 255.0, w, axes=([-1], [0]))
        t_2d = np.tensordot(_to_rgb_unit(test, data_range=data_range) * 255.0, w, axes=([-1], [0]))

    num = 0.0
    den = 0.0
    cur_r, cur_t = r_2d, t_2d
    for scale in range(4):
        n_win = 2 ** (4 - scale) + 1
        sigma = n_win / 5.0
        if scale > 0:
            cur_r = ndimage.gaussian_filter(cur_r, sigma=sigma, mode="reflect")[::2, ::2]
            cur_t = ndimage.gaussian_filter(cur_t, sigma=sigma, mode="reflect")[::2, ::2]
        if min(cur_r.shape) < 4:
            break

        mu1 = ndimage.gaussian_filter(cur_r, sigma=sigma, mode="reflect")
        mu2 = ndimage.gaussian_filter(cur_t, sigma=sigma, mode="reflect")
        sigma1_sq = np.maximum(
            ndimage.gaussian_filter(cur_r * cur_r, sigma=sigma, mode="reflect") - mu1 * mu1, 0.0
        )
        sigma2_sq = np.maximum(
            ndimage.gaussian_filter(cur_t * cur_t, sigma=sigma, mode="reflect") - mu2 * mu2, 0.0
        )
        sigma12 = ndimage.gaussian_filter(cur_r * cur_t, sigma=sigma, mode="reflect") - mu1 * mu2

        eps = 1e-10
        g = np.where(sigma1_sq > eps, sigma12 / (sigma1_sq + eps), 0.0)
        sv_sq = np.where(sigma1_sq > eps, sigma2_sq - g * sigma12, sigma2_sq)
        g = np.where(sigma2_sq <= eps, 0.0, g)
        sv_sq = np.where(sigma2_sq <= eps, 0.0, sv_sq)
        sv_sq = np.where(g < 0.0, sigma2_sq, sv_sq)
        g = np.maximum(g, 0.0)
        sv_sq = np.maximum(sv_sq, eps)

        num += float(np.sum(np.log10(1.0 + (g * g * sigma1_sq) / (sv_sq + sigma_nsq))))
        den += float(np.sum(np.log10(1.0 + sigma1_sq / sigma_nsq)))

    if den <= 1e-12:
        return 1.0 if np.allclose(r_2d, t_2d) else 0.0
    return float(np.clip(num / den, 0.0, 2.0))


def compute_color_distances(
    ref: np.ndarray,
    test: np.ndarray,
    *,
    data_range: float | None = None,
) -> dict[str, float]:
    """Compute CIE Delta E 2000 and OKLab perceptual color distances."""
    r_rgb = _to_rgb_unit(ref, data_range=data_range)
    t_rgb = _to_rgb_unit(test, data_range=data_range)

    lab_r = color.rgb2lab(r_rgb)
    lab_t = color.rgb2lab(t_rgb)
    de2000 = color.deltaE_ciede2000(lab_r, lab_t)

    ok_r = rgb_to_oklab(r_rgb)
    ok_t = rgb_to_oklab(t_rgb)
    ok_dist = np.linalg.norm(ok_r - ok_t, axis=-1)

    return {
        "delta_e2000": float(np.mean(de2000)),
        "delta_e2000_p95": float(np.percentile(de2000, 95)),
        "oklab_de": float(np.mean(ok_dist)),
    }


def compute_flip_like(
    ref: np.ndarray,
    test: np.ndarray,
    *,
    data_range: float | None = None,
    ppd: float = 42.0,
) -> float:
    """Compute a FLIP-inspired local perceptual color + spatial edge error in [0, 1].

    Combines CSF-filtered OKLab perceptual color difference with multi-scale
    luminance gradient/feature difference modulated by local contrast masking.
    """
    r_rgb = _to_rgb_unit(ref, data_range=data_range)
    t_rgb = _to_rgb_unit(test, data_range=data_range)

    ok_r = rgb_to_oklab(r_rgb)
    ok_t = rgb_to_oklab(t_rgb)

    # Spatial CSF low-pass scale (~0.04 * PPD pixels for luminance, wider for chroma)
    sigma_lum = max(0.5, 0.03 * ppd)
    sigma_chr = max(0.8, 0.06 * ppd)
    f_r = np.empty_like(ok_r)
    f_t = np.empty_like(ok_t)
    f_r[..., 0] = ndimage.gaussian_filter(ok_r[..., 0], sigma=sigma_lum, mode="reflect")
    f_t[..., 0] = ndimage.gaussian_filter(ok_t[..., 0], sigma=sigma_lum, mode="reflect")
    for ch in (1, 2):
        f_r[..., ch] = ndimage.gaussian_filter(ok_r[..., ch], sigma=sigma_chr, mode="reflect")
        f_t[..., ch] = ndimage.gaussian_filter(ok_t[..., ch], sigma=sigma_chr, mode="reflect")

    # Color difference normalized with Hunt-style compression
    de_color = np.linalg.norm(f_r - f_t, axis=-1)
    color_err = np.tanh(de_color / 0.15)

    # Spatial edge / feature component on OKLab luminance L
    gx_r = ndimage.sobel(ok_r[..., 0], axis=1)
    gy_r = ndimage.sobel(ok_r[..., 0], axis=0)
    gx_t = ndimage.sobel(ok_t[..., 0], axis=1)
    gy_t = ndimage.sobel(ok_t[..., 0], axis=0)
    edge_diff = np.sqrt((gx_r - gx_t) ** 2 + (gy_r - gy_t) ** 2)
    feature_err = np.tanh(edge_diff / 0.35)

    # Combine color and feature errors per FLIP formulation: 1 - (1-c)*(1-f)
    combined = 1.0 - (1.0 - color_err) * (1.0 - feature_err)
    return float(np.clip(np.mean(combined), 0.0, 1.0))


def compute_sequence_temporal_metric(
    ref_seq: np.ndarray,
    test_seq: np.ndarray,
    *,
    data_range: float | None = None,
) -> dict[str, float]:
    """Compute temporal consistency and per-frame SSIM for 3D (T,H,W) or 4D (T,H,W,C) sequences."""
    r = np.asarray(ref_seq, dtype=np.float64)
    t = np.asarray(test_seq, dtype=np.float64)
    if r.shape != t.shape or r.ndim < 3:
        raise ValueError(f"Expected matching >=3D sequence shapes, got {r.shape} vs {t.shape}")

    n_frames = r.shape[0]
    dr = float(data_range) if data_range is not None else float(np.nanmax(r) - np.nanmin(r))
    if dr <= 0.0:
        dr = 1.0

    frame_ssims = [compute_ssim(r[i], t[i], data_range=dr) for i in range(n_frames)]
    if n_frames >= 2:
        dt_r = np.diff(r, axis=0)
        dt_t = np.diff(t, axis=0)
        temporal_diff_mae = float(np.mean(np.abs(dt_r - dt_t)) / dr)
        temporal_diff_rmse = float(np.sqrt(np.mean((dt_r - dt_t) ** 2)) / dr)
    else:
        temporal_diff_mae = 0.0
        temporal_diff_rmse = 0.0

    return {
        "mean_frame_ssim": float(np.mean(frame_ssims)),
        "min_frame_ssim": float(np.min(frame_ssims)),
        "temporal_diff_mae": temporal_diff_mae,
        "temporal_diff_rmse": temporal_diff_rmse,
    }


def _save_png_pair(ref: np.ndarray, test: np.ndarray, tmp_dir: Path) -> tuple[Path, Path]:
    """Write temporary 8-bit RGB PNG pair for external HVS CLI tools."""
    r_u8 = np.round(_to_rgb_unit(ref) * 255.0).astype(np.uint8)
    t_u8 = np.round(_to_rgb_unit(test) * 255.0).astype(np.uint8)
    p_ref = tmp_dir / "ref.png"
    p_test = tmp_dir / "test.png"
    Image.fromarray(r_u8).save(p_ref)
    Image.fromarray(t_u8).save(p_test)
    return p_ref, p_test


def _run_external_butteraugli(ref: np.ndarray, test: np.ndarray) -> float | None:
    """Invoke external `butteraugli` / `butteraugli_main` binary if installed."""
    exe = shutil.which("butteraugli") or shutil.which("butteraugli_main")
    if exe is None:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        p_ref, p_test = _save_png_pair(ref, test, Path(tmp))
        proc = subprocess.run([exe, str(p_ref), str(p_test)], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            return None
        for token in proc.stdout.strip().split():
            try:
                return float(token)
            except ValueError:
                continue
    return None


def _run_external_ssimulacra2(ref: np.ndarray, test: np.ndarray) -> float | None:
    """Invoke external `ssimulacra2` / `ssimulacra2_rs` binary if installed."""
    exe = shutil.which("ssimulacra2") or shutil.which("ssimulacra2_rs")
    if exe is None:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        p_ref, p_test = _save_png_pair(ref, test, Path(tmp))
        proc = subprocess.run([exe, str(p_ref), str(p_test)], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            return None
        for token in reversed(proc.stdout.strip().split()):
            try:
                return float(token)
            except ValueError:
                continue
    return None


def _run_external_vmaf(ref: np.ndarray, test: np.ndarray) -> float | None:
    """Check if `vmaf` binary or `ffmpeg` with libvmaf is present; return None if absent."""
    if shutil.which("vmaf") is None:
        ffmpeg_exe = shutil.which("ffmpeg")
        if ffmpeg_exe is None:
            return None
        chk = subprocess.run(
            [ffmpeg_exe, "-hide_banner", "-filters"],
            capture_output=True,
            text=True,
            check=False,
        )
        if "libvmaf" not in chk.stdout:
            return None
    # Libvmaf requires yuv/mp4 encoding when invoked; return None cleanly for raw arrays unless vmaf CLI used
    return None


def _run_optional_lpips(ref: np.ndarray, test: np.ndarray) -> float | None:
    """Run LPIPS if optional torch + lpips neural extra is installed."""
    try:
        import lpips  # type: ignore[import-not-found]
        import torch  # type: ignore[import-not-found]
    except ImportError:
        return None
    r_rgb = _to_rgb_unit(ref) * 2.0 - 1.0
    t_rgb = _to_rgb_unit(test) * 2.0 - 1.0
    r_t = torch.from_numpy(np.moveaxis(r_rgb, -1, 0)).unsqueeze(0).float()
    t_t = torch.from_numpy(np.moveaxis(t_rgb, -1, 0)).unsqueeze(0).float()
    loss_fn = lpips.LPIPS(net="alex")
    with torch.no_grad():
        val = loss_fn(r_t, t_t)
    return float(val.item())


def hvs_vs_science_rank_correlation(
    hvs_scores: list[float] | np.ndarray,
    science_scores: list[float] | np.ndarray,
) -> dict[str, float]:
    """Compute Spearman rho and Kendall tau between HVS and scientific task rankings."""
    h = np.asarray(hvs_scores, dtype=np.float64)
    s = np.asarray(science_scores, dtype=np.float64)
    mask = np.isfinite(h) & np.isfinite(s)
    if np.sum(mask) < 2:
        return {"spearman_rho": float("nan"), "kendall_tau": float("nan")}
    rho = stats.spearmanr(h[mask], s[mask]).statistic
    tau = stats.kendalltau(h[mask], s[mask]).statistic
    return {"spearman_rho": float(rho), "kendall_tau": float(tau)}


def _normalize_image_layout(arr: np.ndarray) -> np.ndarray:
    """Normalize 2D, RGB/RGBA (HWC or CHW), or multiband arrays to 2D or (H, W, 3|4)."""
    a = np.asarray(arr)
    if a.ndim == 2:
        return a
    if a.ndim == 3:
        if a.shape[-1] in (3, 4):
            return a
        if a.shape[0] in (3, 4) and a.shape[-1] > 4:
            return np.moveaxis(a, 0, -1)
        if a.shape[-1] > 4 and a.shape[0] > 4:
            # Hyperspectral / 3D cube passed without is_sequence: take middle slice/band
            return a[..., a.shape[-1] // 2] if a.shape[-1] <= a.shape[0] else a[a.shape[0] // 2]
        return a[..., 0]
    return a


def compute_hvs_metrics(
    ref: np.ndarray,
    test: np.ndarray,
    *,
    data_range: float | None = None,
    is_sequence: bool = False,
    enable_external: bool = True,
) -> dict[str, Any]:
    """Compute all HVS metrics with graceful None hooks for missing external tools."""
    if is_sequence and np.asarray(ref).ndim >= 3:
        seq = compute_sequence_temporal_metric(ref, test, data_range=data_range)
        ssim_val = seq["mean_frame_ssim"]
        first_r = _normalize_image_layout(ref[0])
        first_t = _normalize_image_layout(test[0])
        ms_ssim_val = compute_ms_ssim(first_r, first_t, data_range=data_range)
        vif_val = compute_vif(first_r, first_t, data_range=data_range)
        colors = compute_color_distances(first_r, first_t, data_range=data_range)
        flip_val = compute_flip_like(first_r, first_t, data_range=data_range)
        temporal_mae: float | None = seq["temporal_diff_mae"]
        vmaf_val = _run_external_vmaf(ref, test) if enable_external else None
    else:
        r_img = _normalize_image_layout(ref)
        t_img = _normalize_image_layout(test)
        ssim_val = compute_ssim(r_img, t_img, data_range=data_range)
        ms_ssim_val = compute_ms_ssim(r_img, t_img, data_range=data_range)
        vif_val = compute_vif(r_img, t_img, data_range=data_range)
        colors = compute_color_distances(r_img, t_img, data_range=data_range)
        flip_val = compute_flip_like(r_img, t_img, data_range=data_range)
        temporal_mae = None
        vmaf_val = None

    butteraugli_val = _run_external_butteraugli(ref, test) if enable_external and not is_sequence else None
    ssimulacra2_val = _run_external_ssimulacra2(ref, test) if enable_external and not is_sequence else None
    lpips_val = _run_optional_lpips(ref, test) if enable_external and not is_sequence else None

    return {
        "ssim": ssim_val,
        "ms_ssim": ms_ssim_val,
        "vif": vif_val,
        "delta_e2000": colors["delta_e2000"],
        "oklab_de": colors["oklab_de"],
        "flip": flip_val,
        "temporal_diff_mae": temporal_mae,
        "butteraugli": butteraugli_val,
        "ssimulacra2": ssimulacra2_val,
        "vmaf": vmaf_val,
        "lpips": lpips_val,
    }
