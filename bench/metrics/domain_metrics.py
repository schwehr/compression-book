"""Scientific and engineering downstream-task fidelity metrics."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import ndimage


def _valid_mask(ref: np.ndarray, test: np.ndarray, nodata: float | None = None) -> np.ndarray:
    """Return boolean mask of finite, non-nodata pixels across ref and test."""
    m = np.isfinite(ref) & np.isfinite(test)
    if nodata is not None:
        m &= (ref != nodata) & (test != nodata)
    return m


def _horn_slope_aspect(
    dem: np.ndarray, cellsize: float = 1.0, nodata: float | None = None
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute Horn (1981) 3x3 finite-difference slope (deg) and aspect (deg, 0-360)."""
    z = np.asarray(dem, dtype=np.float64)
    invalid = ~np.isfinite(z)
    if nodata is not None:
        invalid |= z == nodata

    z_fill = np.where(invalid, np.nanmedian(z[~invalid]) if np.any(~invalid) else 0.0, z)
    padded = np.pad(z_fill, 1, mode="edge")

    z1 = padded[:-2, :-2]
    z2 = padded[:-2, 1:-1]
    z3 = padded[:-2, 2:]
    z4 = padded[1:-1, :-2]
    z6 = padded[1:-1, 2:]
    z7 = padded[2:, :-2]
    z8 = padded[2:, 1:-1]
    z9 = padded[2:, 2:]

    dz_dx = ((z3 + 2.0 * z6 + z9) - (z1 + 2.0 * z4 + z7)) / (8.0 * cellsize)
    dz_dy = ((z7 + 2.0 * z8 + z9) - (z1 + 2.0 * z2 + z3)) / (8.0 * cellsize)

    slope_deg = np.degrees(np.arctan(np.hypot(dz_dx, dz_dy)))
    aspect_deg = np.degrees(np.arctan2(dz_dy, -dz_dx)) % 360.0

    # Mark 3x3 neighborhood of invalid cells as invalid for derivatives
    inv_dilated = ndimage.binary_dilation(invalid, structure=np.ones((3, 3), dtype=bool))
    return slope_deg, aspect_deg, ~inv_dilated


def _d8_flow_accumulation(dem: np.ndarray, nodata: float | None = None) -> np.ndarray:
    """Compute deterministic D8 steepest-descent flow accumulation (cell counts)."""
    z = np.asarray(dem, dtype=np.float64)
    h, w = z.shape
    valid = np.isfinite(z)
    if nodata is not None:
        valid &= z != nodata

    # 8 neighbor offsets: (dy, dx, distance_weight)
    offsets = [
        (-1, 0, 1.0),
        (-1, 1, math.sqrt(2.0)),
        (0, 1, 1.0),
        (1, 1, math.sqrt(2.0)),
        (1, 0, 1.0),
        (1, -1, math.sqrt(2.0)),
        (0, -1, 1.0),
        (-1, -1, math.sqrt(2.0)),
    ]

    best_slope = np.zeros((h, w), dtype=np.float64)
    recv_y = np.full((h, w), -1, dtype=np.int32)
    recv_x = np.full((h, w), -1, dtype=np.int32)

    for dy, dx, dist in offsets:
        y0 = max(0, -dy)
        y1 = min(h, h - dy)
        x0 = max(0, -dx)
        x1 = min(w, w - dx)
        ny0, ny1 = y0 + dy, y1 + dy
        nx0, nx1 = x0 + dx, x1 + dx

        nbr_valid = valid[ny0:ny1, nx0:nx1] & valid[y0:y1, x0:x1]
        drop = (z[y0:y1, x0:x1] - z[ny0:ny1, nx0:nx1]) / dist
        better = nbr_valid & (drop > best_slope[y0:y1, x0:x1])
        best_slope[y0:y1, x0:x1] = np.where(better, drop, best_slope[y0:y1, x0:x1])
        ry = np.broadcast_to(np.arange(ny0, ny1, dtype=np.int32)[:, None], (y1 - y0, x1 - x0))
        rx = np.broadcast_to(np.arange(nx0, nx1, dtype=np.int32)[None, :], (y1 - y0, x1 - x0))
        recv_y[y0:y1, x0:x1] = np.where(better, ry, recv_y[y0:y1, x0:x1])
        recv_x[y0:y1, x0:x1] = np.where(better, rx, recv_x[y0:y1, x0:x1])

    # Sort valid cells in descending order of elevation (acyclic because drop > 0)
    ys, xs = np.where(valid)
    order = np.argsort(-z[ys, xs], kind="mergesort")
    accum = np.where(valid, 1.0, 0.0)

    ry_flat = recv_y
    rx_flat = recv_x
    for idx in order:
        cy = int(ys[idx])
        cx = int(xs[idx])
        ny = int(ry_flat[cy, cx])
        if ny >= 0:
            nx = int(rx_flat[cy, cx])
            accum[ny, nx] += accum[cy, cx]

    return accum


def compute_dem_metrics(
    ref: np.ndarray,
    test: np.ndarray,
    *,
    cellsize: float = 1.0,
    nodata: float | None = -9999.0,
    compute_flow: bool = True,
) -> dict[str, float]:
    """Compute DEM geomorphometry & hydrology error (slope, aspect, TPI, D8 flow)."""
    r = np.asarray(ref, dtype=np.float64)
    t = np.asarray(test, dtype=np.float64)
    if r.ndim != 2 or r.shape != t.shape:
        raise ValueError(f"Expected matching 2D DEM arrays, got {r.shape} vs {t.shape}")

    sr, ar, mr = _horn_slope_aspect(r, cellsize=cellsize, nodata=nodata)
    st, at, mt = _horn_slope_aspect(t, cellsize=cellsize, nodata=nodata)
    valid_deriv = mr & mt

    if np.any(valid_deriv):
        slope_diff = st[valid_deriv] - sr[valid_deriv]
        slope_rmse = float(np.sqrt(np.mean(slope_diff**2)))
        slope_mae = float(np.mean(np.abs(slope_diff)))

        sloped = valid_deriv & (sr > 1.0)
        if np.any(sloped):
            ang_diff = (at[sloped] - ar[sloped] + 180.0) % 360.0 - 180.0
            aspect_mae_deg = float(np.mean(np.abs(ang_diff)))
        else:
            aspect_mae_deg = 0.0
    else:
        slope_rmse = 0.0
        slope_mae = 0.0
        aspect_mae_deg = 0.0

    # Topographic Position Index (TPI): z - 3x3 neighborhood mean
    valid = _valid_mask(r, t, nodata=nodata)
    fill_r = np.where(valid, r, np.nanmedian(r[valid]) if np.any(valid) else 0.0)
    fill_t = np.where(valid, t, np.nanmedian(t[valid]) if np.any(valid) else 0.0)
    tpi_r = fill_r - ndimage.uniform_filter(fill_r, size=3, mode="nearest")
    tpi_t = fill_t - ndimage.uniform_filter(fill_t, size=3, mode="nearest")
    tpi_rmse = float(np.sqrt(np.mean((tpi_t[valid] - tpi_r[valid]) ** 2))) if np.any(valid) else 0.0

    flow_log_rmse = 0.0
    flow_stream_dice = 1.0
    if compute_flow and r.size <= 1024 * 1024:
        acc_r = _d8_flow_accumulation(r, nodata=nodata)
        acc_t = _d8_flow_accumulation(t, nodata=nodata)
        if np.any(valid):
            flow_log_rmse = float(
                np.sqrt(np.mean((np.log1p(acc_t[valid]) - np.log1p(acc_r[valid])) ** 2))
            )
            thresh = max(10.0, float(np.percentile(acc_r[valid], 95)))
            sr_mask = (acc_r >= thresh) & valid
            st_mask = (acc_t >= thresh) & valid
            denom = float(np.sum(sr_mask) + np.sum(st_mask))
            flow_stream_dice = (
                2.0 * float(np.sum(sr_mask & st_mask)) / denom if denom > 0.0 else 1.0
            )

    return {
        "slope_rmse_deg": slope_rmse,
        "slope_mae_deg": slope_mae,
        "aspect_mae_deg": aspect_mae_deg,
        "tpi_rmse": tpi_rmse,
        "flow_accum_log_rmse": flow_log_rmse,
        "flow_stream_dice": flow_stream_dice,
    }


def _to_spectral_hwc(arr: np.ndarray) -> np.ndarray:
    """Normalize spectral cube to (H, W, Bands) float64."""
    a = np.asarray(arr, dtype=np.float64)
    if a.ndim != 3:
        raise ValueError(f"Expected 3D spectral cube, got shape {a.shape}")
    if a.shape[0] < a.shape[1] and a.shape[0] <= a.shape[2] and a.shape[0] <= 512:
        # Likely (Bands, H, W)
        return np.moveaxis(a, 0, -1)
    return a


def compute_hyperspectral_metrics(
    ref: np.ndarray,
    test: np.ndarray,
    *,
    red_band: int | None = None,
    nir_band: int | None = None,
) -> dict[str, float]:
    """Compute Spectral Angle Mapper (SAM), SID, and NDVI drift for multi/hyperspectral cubes."""
    r = _to_spectral_hwc(ref)
    t = _to_spectral_hwc(test)
    if r.shape != t.shape:
        raise ValueError(f"Shape mismatch: {r.shape} vs {t.shape}")

    n_bands = r.shape[-1]
    r_flat = r.reshape(-1, n_bands)
    t_flat = t.reshape(-1, n_bands)
    finite_rows = np.all(np.isfinite(r_flat), axis=1) & np.all(np.isfinite(t_flat), axis=1)
    r_v = r_flat[finite_rows]
    t_v = t_flat[finite_rows]
    if r_v.shape[0] == 0:
        return {"sam_rad": 0.0, "sam_deg": 0.0, "sid": 0.0, "ndvi_drift_mae": 0.0, "ndvi_drift_rmse": 0.0}

    # SAM
    norm_r = np.linalg.norm(r_v, axis=1)
    norm_t = np.linalg.norm(t_v, axis=1)
    denom = norm_r * norm_t
    nz = denom > 1e-12
    if np.any(nz):
        cos_theta = np.clip(np.sum(r_v[nz] * t_v[nz], axis=1) / denom[nz], -1.0, 1.0)
        angles = np.arccos(cos_theta)
        sam_rad = float(np.mean(angles))
    else:
        sam_rad = 0.0
    sam_deg = float(np.degrees(sam_rad))

    # SID (Spectral Information Divergence) on non-negative normalized probability spectra
    eps = 1e-12
    rp = np.maximum(r_v, 0.0) + eps
    tp = np.maximum(t_v, 0.0) + eps
    p = rp / np.sum(rp, axis=1, keepdims=True)
    q = tp / np.sum(tp, axis=1, keepdims=True)
    sid_vals = np.sum(p * np.log(p / q), axis=1) + np.sum(q * np.log(q / p), axis=1)
    sid = float(np.mean(sid_vals))

    # NDVI drift
    if n_bands >= 2:
        rb = red_band if red_band is not None else min(2 if n_bands >= 4 else 0, n_bands - 1)
        nb = nir_band if nir_band is not None else min(3 if n_bands >= 4 else n_bands - 1, n_bands - 1)
        ndvi_r = (r_v[:, nb] - r_v[:, rb]) / (r_v[:, nb] + r_v[:, rb] + 1e-9)
        ndvi_t = (t_v[:, nb] - t_v[:, rb]) / (t_v[:, nb] + t_v[:, rb] + 1e-9)
        diff_ndvi = ndvi_t - ndvi_r
        ndvi_mae = float(np.mean(np.abs(diff_ndvi)))
        ndvi_rmse = float(np.sqrt(np.mean(diff_ndvi**2)))
    else:
        ndvi_mae = 0.0
        ndvi_rmse = 0.0

    return {
        "sam_rad": sam_rad,
        "sam_deg": sam_deg,
        "sid": sid,
        "ndvi_drift_mae": ndvi_mae,
        "ndvi_drift_rmse": ndvi_rmse,
    }


def compute_sar_metrics(ref: np.ndarray, test: np.ndarray) -> dict[str, float]:
    """Compute SAR Equivalent Number of Looks (ENL) error and interferometric phase coherence."""
    r = np.asarray(ref)
    t = np.asarray(test)
    if r.shape != t.shape:
        raise ValueError(f"Shape mismatch: {r.shape} vs {t.shape}")

    is_complex = np.iscomplexobj(r) or np.iscomplexobj(t)
    if is_complex:
        rc = r.astype(np.complex128)
        tc = t.astype(np.complex128)
        valid = np.isfinite(rc) & np.isfinite(tc)
        rv, tv = rc[valid], tc[valid]
        if rv.size == 0:
            return {
                "enl_ref": 0.0,
                "enl_test": 0.0,
                "enl_rel_err": 0.0,
                "phase_coherence": 1.0,
                "phase_coherence_err": 0.0,
                "phase_mae_rad": 0.0,
            }
        int_r = np.abs(rv) ** 2
        int_t = np.abs(tv) ** 2
        num = np.abs(np.mean(rv * np.conj(tv)))
        den = math.sqrt(float(np.mean(int_r)) * float(np.mean(int_t)))
        coherence = float(np.clip(num / den, 0.0, 1.0)) if den > 1e-18 else 1.0
        phase_diff = np.angle(rv * np.conj(tv))
        phase_mae = float(np.mean(np.abs(phase_diff)))
    else:
        rf = r.astype(np.float64)
        tf = t.astype(np.float64)
        valid = np.isfinite(rf) & np.isfinite(tf)
        rv, tv = rf[valid], tf[valid]
        if rv.size == 0:
            return {
                "enl_ref": 0.0,
                "enl_test": 0.0,
                "enl_rel_err": 0.0,
                "phase_coherence": 1.0,
                "phase_coherence_err": 0.0,
                "phase_mae_rad": 0.0,
            }
        # If real-valued wrapped phase in [-pi, pi], measure circular phase error; else intensity ENL
        is_phase = float(np.min(rv)) >= -math.pi - 1e-3 and float(np.max(rv)) <= math.pi + 1e-3 and float(np.min(rv)) < 0.0
        if is_phase:
            int_r = np.ones_like(rv)
            int_t = np.ones_like(tv)
            coherence = float(np.abs(np.mean(np.exp(1j * (rv - tv)))))
            phase_mae = float(np.mean(np.abs((rv - tv + math.pi) % (2.0 * math.pi) - math.pi)))
        else:
            int_r = rv**2
            int_t = tv**2
            coherence = 1.0
            phase_mae = 0.0

    var_r = float(np.var(int_r))
    var_t = float(np.var(int_t))
    mean_r = float(np.mean(int_r))
    mean_t = float(np.mean(int_t))
    enl_r = (mean_r * mean_r) / var_r if var_r > 1e-18 else 0.0
    enl_t = (mean_t * mean_t) / var_t if var_t > 1e-18 else 0.0
    enl_rel_err = abs(enl_t - enl_r) / enl_r if enl_r > 1e-12 else 0.0

    return {
        "enl_ref": enl_r,
        "enl_test": enl_t,
        "enl_rel_err": enl_rel_err,
        "phase_coherence": coherence,
        "phase_coherence_err": 1.0 - coherence,
        "phase_mae_rad": phase_mae,
    }


def compute_hycom_metrics(
    u_ref: np.ndarray,
    v_ref: np.ndarray,
    u_test: np.ndarray,
    v_test: np.ndarray,
    *,
    dx: float = 1.0,
    dy: float = 1.0,
) -> dict[str, float]:
    """Compute ocean flow velocity, divergence, vorticity, KE conservation, and mask integrity."""
    ur = np.asarray(u_ref, dtype=np.float64)
    vr = np.asarray(v_ref, dtype=np.float64)
    ut = np.asarray(u_test, dtype=np.float64)
    vt = np.asarray(v_test, dtype=np.float64)
    if not (ur.shape == vr.shape == ut.shape == vt.shape):
        raise ValueError("All velocity component arrays must have identical shape")

    ref_nan = ~np.isfinite(ur) | ~np.isfinite(vr)
    test_nan = ~np.isfinite(ut) | ~np.isfinite(vt)
    land_mask_exact = float(np.array_equal(ref_nan, test_nan))

    valid = ~ref_nan & ~test_nan
    if not np.any(valid):
        return {
            "vel_mag_rmse": 0.0,
            "vel_angle_mae_deg": 0.0,
            "divergence_rmse": 0.0,
            "vorticity_rmse": 0.0,
            "ke_rel_err": 0.0,
            "land_mask_exact": land_mask_exact,
        }

    mag_r = np.hypot(ur[valid], vr[valid])
    mag_t = np.hypot(ut[valid], vt[valid])
    vel_mag_rmse = float(np.sqrt(np.mean((mag_t - mag_r) ** 2)))

    moving = mag_r > 1e-9
    if np.any(moving):
        ang_r = np.degrees(np.arctan2(vr[valid][moving], ur[valid][moving]))
        ang_t = np.degrees(np.arctan2(vt[valid][moving], ut[valid][moving]))
        ang_diff = (ang_t - ang_r + 180.0) % 360.0 - 180.0
        vel_angle_mae = float(np.mean(np.abs(ang_diff)))
    else:
        vel_angle_mae = 0.0

    ke_r = 0.5 * float(np.sum(ur[valid] ** 2 + vr[valid] ** 2))
    ke_t = 0.5 * float(np.sum(ut[valid] ** 2 + vt[valid] ** 2))
    ke_rel_err = abs(ke_t - ke_r) / ke_r if ke_r > 1e-18 else 0.0

    # Central differences on interior valid 2D (or last 2 dims of ND) grid
    du_dx_r = (np.roll(ur, -1, axis=-1) - np.roll(ur, 1, axis=-1)) / (2.0 * dx)
    dv_dy_r = (np.roll(vr, -1, axis=-2) - np.roll(vr, 1, axis=-2)) / (2.0 * dy)
    dv_dx_r = (np.roll(vr, -1, axis=-1) - np.roll(vr, 1, axis=-1)) / (2.0 * dx)
    du_dy_r = (np.roll(ur, -1, axis=-2) - np.roll(ur, 1, axis=-2)) / (2.0 * dy)

    du_dx_t = (np.roll(ut, -1, axis=-1) - np.roll(ut, 1, axis=-1)) / (2.0 * dx)
    dv_dy_t = (np.roll(vt, -1, axis=-2) - np.roll(vt, 1, axis=-2)) / (2.0 * dy)
    dv_dx_t = (np.roll(vt, -1, axis=-1) - np.roll(vt, 1, axis=-1)) / (2.0 * dx)
    du_dy_t = (np.roll(ut, -1, axis=-2) - np.roll(ut, 1, axis=-2)) / (2.0 * dy)

    interior_mask = ~ndimage.binary_dilation(ref_nan | test_nan, iterations=1)
    if ur.shape[-1] >= 3 and ur.shape[-2] >= 3:
        sl = [slice(None)] * ur.ndim
        sl[-1] = slice(1, -1)
        sl[-2] = slice(1, -1)
        m_int = interior_mask[tuple(sl)]
        if np.any(m_int):
            div_r = (du_dx_r + dv_dy_r)[tuple(sl)][m_int]
            div_t = (du_dx_t + dv_dy_t)[tuple(sl)][m_int]
            vort_r = (dv_dx_r - du_dy_r)[tuple(sl)][m_int]
            vort_t = (dv_dx_t - du_dy_t)[tuple(sl)][m_int]
            div_rmse = float(np.sqrt(np.mean((div_t - div_r) ** 2)))
            vort_rmse = float(np.sqrt(np.mean((vort_t - vort_r) ** 2)))
        else:
            div_rmse = 0.0
            vort_rmse = 0.0
    else:
        div_rmse = 0.0
        vort_rmse = 0.0

    return {
        "vel_mag_rmse": vel_mag_rmse,
        "vel_angle_mae_deg": vel_angle_mae,
        "divergence_rmse": div_rmse,
        "vorticity_rmse": vort_rmse,
        "ke_rel_err": ke_rel_err,
        "land_mask_exact": land_mask_exact,
    }


def compute_astro_metrics(
    ref: np.ndarray,
    test: np.ndarray,
    *,
    aperture_radius: float = 5.0,
) -> dict[str, float]:
    """Compute aperture photometry flux error and centroid astrometry error around brightest star."""
    r = np.asarray(ref, dtype=np.float64)
    t = np.asarray(test, dtype=np.float64)
    if r.ndim > 2:
        r = r[r.shape[0] // 2]
        t = t[t.shape[0] // 2]

    valid = np.isfinite(r) & np.isfinite(t)
    if not np.any(valid):
        return {"aperture_flux_rel_err": 0.0, "centroid_err_px": 0.0, "sky_bg_bias": 0.0}

    bg_r = float(np.median(r[valid]))
    bg_t = float(np.median(t[valid]))
    r_sub = np.where(valid, r - bg_r, 0.0)
    t_sub = np.where(valid, t - bg_t, 0.0)

    peak_y, peak_x = np.unravel_index(int(np.argmax(r_sub)), r_sub.shape)
    yy, xx = np.ogrid[: r.shape[0], : r.shape[1]]
    dist2 = (yy - peak_y) ** 2 + (xx - peak_x) ** 2
    ap = (dist2 <= aperture_radius**2) & valid

    flux_r = float(np.sum(r_sub[ap]))
    flux_t = float(np.sum(t_sub[ap]))
    flux_rel_err = abs(flux_t - flux_r) / abs(flux_r) if abs(flux_r) > 1e-12 else 0.0

    # Flux-weighted centroid over positive aperture weights
    w_r = np.maximum(r_sub * ap, 0.0)
    w_t = np.maximum(t_sub * ap, 0.0)
    sum_wr = float(np.sum(w_r))
    sum_wt = float(np.sum(w_t))
    if sum_wr > 1e-12 and sum_wt > 1e-12:
        y_grid, x_grid = np.indices(r.shape, dtype=np.float64)
        cy_r = float(np.sum(w_r * y_grid) / sum_wr)
        cx_r = float(np.sum(w_r * x_grid) / sum_wr)
        cy_t = float(np.sum(w_t * y_grid) / sum_wt)
        cx_t = float(np.sum(w_t * x_grid) / sum_wt)
        centroid_err = math.hypot(cy_t - cy_r, cx_t - cx_r)
    else:
        centroid_err = 0.0

    return {
        "aperture_flux_rel_err": flux_rel_err,
        "centroid_err_px": centroid_err,
        "sky_bg_bias": bg_t - bg_r,
    }


def compute_medical_metrics(
    ref: np.ndarray,
    test: np.ndarray,
    *,
    threshold: float | None = None,
) -> dict[str, float]:
    """Compute medical Hounsfield Unit (HU) MAE/Linf and segmentation threshold Dice."""
    r = np.asarray(ref, dtype=np.float64)
    t = np.asarray(test, dtype=np.float64)
    valid = np.isfinite(r) & np.isfinite(t)
    if not np.any(valid):
        return {"hu_mae": 0.0, "hu_linf": 0.0, "threshold_dice": 1.0}

    rv, tv = r[valid], t[valid]
    abs_err = np.abs(tv - rv)
    hu_mae = float(np.mean(abs_err))
    hu_linf = float(np.max(abs_err))

    # Default threshold: 400 HU for CT bone if range spans >500, else midpoint/75th percentile
    if threshold is None:
        if float(np.min(rv)) < -200.0 and float(np.max(rv)) > 400.0:
            thr = 300.0
        else:
            thr = float(np.percentile(rv, 75))
    else:
        thr = float(threshold)

    mr = rv >= thr
    mt = tv >= thr
    denom = float(np.sum(mr) + np.sum(mt))
    dice = 2.0 * float(np.sum(mr & mt)) / denom if denom > 0.0 else 1.0

    return {
        "hu_mae": hu_mae,
        "hu_linf": hu_linf,
        "threshold_dice": dice,
    }


def compute_cad_metrics(
    ref: np.ndarray,
    test: np.ndarray,
    *,
    foreground_threshold: float | None = None,
) -> dict[str, float]:
    """Compute CAD/blueprint symmetric edge Hausdorff distance and pixel F1."""
    r = np.asarray(ref, dtype=np.float64)
    t = np.asarray(test, dtype=np.float64)
    if r.ndim == 3:
        r = np.mean(r[..., :3], axis=-1) if r.shape[-1] <= 4 else r[0]
        t = np.mean(t[..., :3], axis=-1) if t.shape[-1] <= 4 else t[0]

    if np.issubdtype(ref.dtype, np.bool_):
        fg_r = r > 0.5
        fg_t = t > 0.5
    else:
        thr = (
            float(foreground_threshold)
            if foreground_threshold is not None
            else 0.5 * (float(np.min(r)) + float(np.max(r)))
        )
        # Assume lines are minority class relative to background
        mr = r <= thr
        fg_r = mr if np.mean(mr) <= 0.5 else (r > thr)
        fg_t = (t <= thr) if np.mean(mr) <= 0.5 else (t > thr)

    # Extract 1-px edges via morphological gradient if solid shapes, or direct binary foreground if thin
    edge_r = fg_r ^ ndimage.binary_erosion(fg_r)
    edge_t = fg_t ^ ndimage.binary_erosion(fg_t)
    if not np.any(edge_r):
        edge_r = fg_r
    if not np.any(edge_t):
        edge_t = fg_t

    if not np.any(edge_r) and not np.any(edge_t):
        hausdorff = 0.0
    elif not np.any(edge_r) or not np.any(edge_t):
        hausdorff = float(math.hypot(*r.shape))
    else:
        # Exact O(N) symmetric Hausdorff via Euclidean distance transform
        dt_r = ndimage.distance_transform_edt(~edge_r)
        dt_t = ndimage.distance_transform_edt(~edge_t)
        d_rt = float(np.max(dt_t[edge_r]))
        d_tr = float(np.max(dt_r[edge_t]))
        hausdorff = max(d_rt, d_tr)

    tp = float(np.sum(fg_r & fg_t))
    denom = float(np.sum(fg_r) + np.sum(fg_t))
    f1 = (2.0 * tp / denom) if denom > 0.0 else 1.0

    return {
        "edge_hausdorff_px": hausdorff,
        "pixel_f1": f1,
    }


def compute_domain_metrics(
    domain: str,
    ref: np.ndarray,
    test: np.ndarray,
    **kwargs: Any,
) -> dict[str, Any]:
    """Dispatch domain-specific scientific/engineering fidelity evaluation."""
    d = domain.lower().strip()
    if any(k in d for k in ("dem", "elev", "bathym", "terrain", "lidar")):
        res = compute_dem_metrics(ref, test, **kwargs)
        return {
            "domain_metric_name": "slope_rmse_deg",
            "domain_metric_val": res["slope_rmse_deg"],
            "domain_task_pass": bool(res["slope_rmse_deg"] <= 0.5 and res["flow_stream_dice"] >= 0.9),
            **res,
        }
    if any(k in d for k in ("hyper", "multi", "spectral", "landsat", "sentinel2", "aviris", "enmap")):
        res = compute_hyperspectral_metrics(ref, test, **kwargs)
        return {
            "domain_metric_name": "sam_deg",
            "domain_metric_val": res["sam_deg"],
            "domain_task_pass": bool(res["sam_deg"] <= 1.0 and res["ndvi_drift_mae"] <= 0.02),
            **res,
        }
    if (np.iscomplexobj(ref) and "sar" in d) or any(k in d for k in ("insar", "radar", "geophys")):
        res = compute_sar_metrics(ref, test)
        return {
            "domain_metric_name": "phase_coherence_err",
            "domain_metric_val": res["phase_coherence_err"],
            "domain_task_pass": bool(res["phase_coherence_err"] <= 0.05 and res["enl_rel_err"] <= 0.1),
            **res,
        }
    if any(k in d for k in ("hycom", "flow", "ocean", "navier", "turbul")):
        # Accept (2, ...) or (..., 2) or separate u,v in kwargs
        if {"u_test", "v_ref", "v_test"}.issubset(kwargs):
            res = compute_hycom_metrics(ref, kwargs["v_ref"], kwargs["u_test"], kwargs["v_test"])
        else:
            r_arr = np.asarray(ref)
            t_arr = np.asarray(test)
            if r_arr.shape[0] >= 2 and r_arr.ndim >= 3:
                res = compute_hycom_metrics(r_arr[0], r_arr[1], t_arr[0], t_arr[1])
            elif r_arr.shape[-1] >= 2 and r_arr.ndim >= 3:
                res = compute_hycom_metrics(r_arr[..., 0], r_arr[..., 1], t_arr[..., 0], t_arr[..., 1])
            else:
                # Scalar advection / flow proxy
                res = compute_hycom_metrics(r_arr, np.zeros_like(r_arr), t_arr, np.zeros_like(t_arr))
        return {
            "domain_metric_name": "divergence_rmse",
            "domain_metric_val": res["divergence_rmse"],
            "domain_task_pass": bool(res["ke_rel_err"] <= 0.02 and res["land_mask_exact"] == 1.0),
            **res,
        }
    if any(k in d for k in ("astro", "fits", "jwst")):
        res = compute_astro_metrics(ref, test, **kwargs)
        return {
            "domain_metric_name": "aperture_flux_rel_err",
            "domain_metric_val": res["aperture_flux_rel_err"],
            "domain_task_pass": bool(res["aperture_flux_rel_err"] <= 0.01 and res["centroid_err_px"] <= 0.1),
            **res,
        }
    if any(k in d for k in ("med", "ct", "mri", "xray", "wsi")):
        res = compute_medical_metrics(ref, test, **kwargs)
        return {
            "domain_metric_name": "hu_mae",
            "domain_metric_val": res["hu_mae"],
            "domain_task_pass": bool(res["threshold_dice"] >= 0.98),
            **res,
        }
    if any(k in d for k in ("cad", "blueprint", "vector", "map", "chart")):
        res = compute_cad_metrics(ref, test, **kwargs)
        return {
            "domain_metric_name": "edge_hausdorff_px",
            "domain_metric_val": res["edge_hausdorff_px"],
            "domain_task_pass": bool(res["edge_hausdorff_px"] <= 1.0),
            **res,
        }

    # Generic fallback: NRMSE
    r_f = np.asarray(ref, dtype=np.float64)
    t_f = np.asarray(test, dtype=np.float64)
    valid = np.isfinite(r_f) & np.isfinite(t_f)
    rmse = float(np.sqrt(np.mean((t_f[valid] - r_f[valid]) ** 2))) if np.any(valid) else 0.0
    return {
        "domain_metric_name": "rmse",
        "domain_metric_val": rmse,
        "domain_task_pass": bool(rmse == 0.0),
    }
