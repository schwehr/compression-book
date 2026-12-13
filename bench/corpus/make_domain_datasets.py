"""Deterministic domain dataset generators covering all 15 PRD categories.

Implements scaled dataset generation for ``--profile=small`` (fast CI smoke
profile) and ``--profile=full`` (publication benchmark profile) across all 15
categories specified in ``PRD.md §5.2`` (``REQ-BENCH-02``).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
import zlib
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import PIL.Image
import PIL.ImageDraw
import PIL.ImageFont
import scipy.ndimage

from bench.corpus.make_synthetic_grid import (
    DEFAULT_SEED,
    NLCD_CODES,
    Assets,
    perlin,
    quantize_codes,
    smooth_field,
)

DOMAIN_CATEGORIES: tuple[tuple[int, str, str], ...] = (
    (1, "01_noise_suite", "Wide range of noise types"),
    (2, "02_spectral_cubes", "Single-band, multispectral & hyperspectral"),
    (3, "03_scientific_dtypes", "Scientific & engineering data types"),
    (4, "04_elevation_dem", "Elevation models (DEMs & bathymetry)"),
    (5, "05_geophysical_insar", "Geophysical seismic & wrapped InSAR phase"),
    (6, "06_astronomy_fits", "Astronomical exposures & radio cubes"),
    (7, "07_ortho_oblique_sar", "Orthogonal, oblique & Radar/SAR SLC/GRD"),
    (8, "08_ui_screenshots", "Screenshots & computer screens"),
    (9, "09_rendered_cgi", "Rendered CGI (Gouraud, Phong, ray-traced, radiosity, HUD)"),
    (10, "10_temporal_sequences", "Image sequences with varying temporal correlation"),
    (11, "11_cad_blueprints", "1-bit & grayscale CAD/blueprints"),
    (12, "12_maps_charts_weather", "Topo, nautical, weather & NLCD maps"),
    (13, "13_vector_roads", "Rasterized vector road networks & footprints"),
    (14, "14_ocean_flow_hycom", "HYCOM-like 3D/4D masked ocean flow fields (u, v, T, S)"),
    (15, "15_medical_imaging", "Medical X-ray, 3D MRI, 3D CT HU & WSI patch"),
)


def _rng_for(seed: int, dataset_id: str) -> np.random.Generator:
    seq = np.random.SeedSequence([seed, zlib.crc32(dataset_id.encode("utf-8"))])
    return np.random.Generator(np.random.PCG64(seq))


def _save_npy(
    root: Path,
    category_num: int,
    domain: str,
    dataset_id: str,
    arr: np.ndarray,
    *,
    nodata: Any = None,
    tags: Sequence[str] = (),
    description: str = "",
) -> dict[str, Any]:
    sub = root / domain
    sub.mkdir(parents=True, exist_ok=True)
    path = sub / f"{dataset_id}.npy"
    np.save(path, np.ascontiguousarray(arr))
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "dataset_id": dataset_id,
        "category_num": category_num,
        "domain": domain,
        "description": description,
        "path": str(path.relative_to(root.parent)),
        "abs_path": str(path),
        "format": "npy",
        "shape": list(arr.shape),
        "dtype": str(arr.dtype),
        "nodata": nodata,
        "bytes": path.stat().st_size,
        "sha256": sha,
        "provenance": "synthetic_deterministic",
        "tags": list(tags),
    }


def _fft_noise_2d(n: int, exponent: float, rng: np.random.Generator) -> np.ndarray:
    white = rng.standard_normal((n, n))
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    f = np.hypot(fx, fy)
    filt = 1.0 / np.maximum(f, 1.0 / n) ** (exponent / 2.0)
    filt[0, 0] = 0.0
    out = np.fft.ifft2(np.fft.fft2(white) * filt).real
    out -= out.mean()
    std = float(out.std())
    return out / (std + 1e-12)


# ---------------------------------------------------------------------------
# Category 01: Noise suite
# ---------------------------------------------------------------------------


def _gen_01_noise(root: Path, profile: str, seed: int) -> list[dict[str, Any]]:
    n = 256 if profile == "small" else 1024
    dom = "01_noise_suite"
    records = []

    rng = _rng_for(seed, "noise_uniform_uint8")
    records.append(_save_npy(root, 1, dom, "noise_uniform_uint8", rng.integers(0, 256, (n, n), dtype=np.uint8), tags=["2d", "noise", "uniform"]))

    rng = _rng_for(seed, "noise_gaussian_float32")
    records.append(_save_npy(root, 1, dom, "noise_gaussian_float32", rng.normal(0.0, 1.0, (n, n)).astype(np.float32), tags=["2d", "noise", "gaussian"]))

    rng = _rng_for(seed, "noise_salt_pepper_uint8")
    sp = np.full((n, n), 128, dtype=np.uint8)
    hit = rng.random((n, n)) < 0.15
    sp[hit] = np.where(rng.random((n, n))[hit] < 0.5, 0, 255).astype(np.uint8)
    records.append(_save_npy(root, 1, dom, "noise_salt_pepper_uint8", sp, tags=["2d", "noise", "impulse"]))

    rng = _rng_for(seed, "noise_poisson_int16")
    lam = np.linspace(5.0, 500.0, n, dtype=np.float64)[None, :] * np.ones((n, 1))
    records.append(_save_npy(root, 1, dom, "noise_poisson_int16", rng.poisson(lam).astype(np.int16), tags=["2d", "noise", "poisson"]))

    rng = _rng_for(seed, "noise_speckle_1look_float32")
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    signal = 100.0 + 80.0 * np.sin(2 * np.pi * xx / (n / 4)) * np.cos(2 * np.pi * yy / (n / 4))
    records.append(_save_npy(root, 1, dom, "noise_speckle_1look_float32", (signal * rng.gamma(1.0, 1.0, (n, n))).astype(np.float32), tags=["2d", "noise", "speckle"]))

    rng = _rng_for(seed, "noise_speckle_4look_float32")
    records.append(_save_npy(root, 1, dom, "noise_speckle_4look_float32", (signal * rng.gamma(4.0, 0.25, (n, n))).astype(np.float32), tags=["2d", "noise", "speckle"]))

    rng = _rng_for(seed, "noise_fbm_perlin_float32")
    fbm_arr = sum((0.5**o) * perlin(n, max(64.0 / (2**o), 2.0), rng) for o in range(5))
    records.append(_save_npy(root, 1, dom, "noise_fbm_perlin_float32", fbm_arr.astype(np.float32), tags=["2d", "noise", "fbm"]))

    rng = _rng_for(seed, "noise_pink_1f_float32")
    records.append(_save_npy(root, 1, dom, "noise_pink_1f_float32", _fft_noise_2d(n, 1.0, rng).astype(np.float32), tags=["2d", "noise", "pink"]))

    rng = _rng_for(seed, "noise_red_1f2_float64")
    records.append(_save_npy(root, 1, dom, "noise_red_1f2_float64", _fft_noise_2d(n, 2.0, rng).astype(np.float64), tags=["2d", "noise", "red"]))

    rng = _rng_for(seed, "noise_detector_striping_int16")
    base = 1000.0 * smooth_field(n, n / 12.0, rng)
    stripes = rng.normal(0.0, 220.0, (1, n)) + 80.0 * np.sin(2 * np.pi * np.arange(n)[:, None] / 12.0)
    records.append(_save_npy(root, 1, dom, "noise_detector_striping_int16", np.clip(np.round(base + stripes), -30000, 30000).astype(np.int16), tags=["2d", "noise", "striping"]))

    return records


# ---------------------------------------------------------------------------
# Category 02: Single-band, multispectral & hyperspectral
# ---------------------------------------------------------------------------


def _gen_02_spectral(root: Path, profile: str, seed: int) -> list[dict[str, Any]]:
    dom = "02_spectral_cubes"
    n_pan = 512 if profile == "small" else 1024
    n_ms = 256 if profile == "small" else 1024
    n_hs = 64 if profile == "small" else 256
    records = []

    rng = _rng_for(seed, "spectral_pan_uint16")
    pan = 12000.0 + 4500.0 * smooth_field(n_pan, n_pan / 18.0, rng) + rng.normal(0, 150, (n_pan, n_pan))
    records.append(_save_npy(root, 2, dom, "spectral_pan_uint16", np.clip(pan, 0, 65000).astype(np.uint16), tags=["2d", "panchromatic"]))

    rng = _rng_for(seed, "spectral_sentinel2_13band_uint16")
    veg = 0.5 + 0.35 * np.tanh(smooth_field(n_ms, n_ms / 14.0, rng))
    water = smooth_field(n_ms, n_ms / 10.0, rng) < -0.6
    # Sentinel-2-inspired 13 bands: Coastal, B, G, R, RE1..3, NIR, NIRn, WV, Cirrus, SWIR1, SWIR2
    veg_curve = np.array([0.08, 0.09, 0.12, 0.07, 0.18, 0.42, 0.48, 0.52, 0.54, 0.15, 0.03, 0.24, 0.13])
    soil_curve = np.array([0.14, 0.17, 0.21, 0.26, 0.28, 0.30, 0.31, 0.33, 0.34, 0.12, 0.02, 0.38, 0.31])
    water_curve = np.array([0.10, 0.09, 0.07, 0.04, 0.03, 0.02, 0.02, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01])
    ms = np.empty((13, n_ms, n_ms), dtype=np.uint16)
    for b in range(13):
        refl = veg * veg_curve[b] + (1.0 - veg) * soil_curve[b]
        refl = np.where(water, water_curve[b], refl)
        ms[b] = np.clip(np.round(refl * 10000.0 + rng.normal(0, 35.0, (n_ms, n_ms))), 0, 15000).astype(np.uint16)
    records.append(_save_npy(root, 2, dom, "spectral_sentinel2_13band_uint16", ms, tags=["3d", "multispectral", "bsq"]))

    rng = _rng_for(seed, "spectral_hyperspectral_224band_float32")
    abund_veg = np.clip(0.5 + 0.4 * smooth_field(n_hs, n_hs / 8.0, rng), 0.0, 1.0)
    abund_min = 1.0 - abund_veg
    wl = np.linspace(400.0, 2500.0, 224)
    # Spectral endmembers with red-edge + O2/H2O absorption troughs
    atm_abs = 1.0 - 0.75 * np.exp(-(((wl - 1400.0) / 45.0) ** 2)) - 0.8 * np.exp(-(((wl - 1900.0) / 55.0) ** 2))
    em_veg = atm_abs * (0.06 + 0.42 / (1.0 + np.exp(-(wl - 710.0) / 15.0)) - 0.18 * np.exp(-(((wl - 1650.0) / 250.0) ** 2)))
    em_min = atm_abs * (0.18 + 0.20 * (wl - 400.0) / 2100.0 - 0.09 * np.exp(-(((wl - 2200.0) / 40.0) ** 2)))
    hs = (abund_veg[None, :, :] * em_veg[:, None, None] + abund_min[None, :, :] * em_min[:, None, None])
    hs += rng.normal(0.0, 0.0025, size=(224, n_hs, n_hs))
    records.append(_save_npy(root, 2, dom, "spectral_hyperspectral_224band_float32", hs.astype(np.float32), tags=["3d", "hyperspectral"]))

    return records


# ---------------------------------------------------------------------------
# Category 03: Scientific & engineering data types
# ---------------------------------------------------------------------------


def _gen_03_scientific(root: Path, profile: str, seed: int) -> list[dict[str, Any]]:
    dom = "03_scientific_dtypes"
    n = 128 if profile == "small" else 512
    records = []
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    base = np.sin(2 * np.pi * xx / (n / 3)) * np.cos(2 * np.pi * yy / (n / 4))

    records.append(_save_npy(root, 3, dom, "sci_int8_grid", np.round(100.0 * base).astype(np.int8), tags=["2d", "int8"]))
    records.append(_save_npy(root, 3, dom, "sci_uint32_grid", np.round((base + 1.5) * 1_000_000.0).astype(np.uint32), tags=["2d", "uint32"]))
    records.append(_save_npy(root, 3, dom, "sci_int32_grid", np.round(base * 100_000_000.0).astype(np.int32), tags=["2d", "int32"]))
    records.append(_save_npy(root, 3, dom, "sci_int64_grid", np.round(base * 1_000_000_000_000.0).astype(np.int64), tags=["2d", "int64"]))
    records.append(_save_npy(root, 3, dom, "sci_float16_grid", (base * 100.0).astype(np.float16), tags=["2d", "float16"]))

    rng = _rng_for(seed, "sci_float32_nan_mask")
    f32 = (base * 500.0 + rng.normal(0, 0.5, (n, n))).astype(np.float32)
    f32[rng.random((n, n)) < 0.10] = np.float32(np.nan)
    records.append(_save_npy(root, 3, dom, "sci_float32_nan_mask", f32, nodata="nan", tags=["2d", "float32", "nan"]))

    rng = _rng_for(seed, "sci_float64_subnormal")
    f64 = (base * 1e6).astype(np.float64)
    f64[: n // 4, : n // 4] = rng.uniform(1e-314, 1e-309, (n // 4, n // 4))
    f64[n // 4 : n // 2, : n // 4] = -0.0
    records.append(_save_npy(root, 3, dom, "sci_float64_subnormal", f64, tags=["2d", "float64", "subnormal"]))

    phase = np.pi * np.sin(2 * np.pi * xx / (n / 2)) + 0.5 * yy / n
    amp = 10.0 + 5.0 * np.exp(-(((xx - n / 2) ** 2 + (yy - n / 2) ** 2) / (2 * (n / 4) ** 2)))
    c64 = (amp * (np.cos(phase) + 1j * np.sin(phase))).astype(np.complex64)
    records.append(_save_npy(root, 3, dom, "sci_complex64_wavefield", c64, tags=["2d", "complex64"]))
    records.append(_save_npy(root, 3, dom, "sci_complex128_wavefield", c64.astype(np.complex128), tags=["2d", "complex128"]))

    return records


# ---------------------------------------------------------------------------
# Category 04: Elevation models (DEMs & bathymetry)
# ---------------------------------------------------------------------------


def _gen_04_dem(root: Path, profile: str, seed: int) -> list[dict[str, Any]]:
    dom = "04_elevation_dem"
    n = 256 if profile == "small" else 1024
    records = []

    rng = _rng_for(seed, "dem_lidar_dsm_float32")
    cx, cy = np.mgrid[0:n, 0:n].astype(np.float64) + 0.5
    dtm = 120.0 + 45.0 * smooth_field(n, n / 8.0, rng) + 0.15 * cx - 0.08 * cy
    dsm = dtm.copy()
    # Add sharp building pads & canopy patches
    for _ in range(18):
        bx, by = int(rng.integers(8, n - 40)), int(rng.integers(8, n - 40))
        bw, bh = int(rng.integers(10, max(14, n // 12))), int(rng.integers(10, max(14, n // 12)))
        dsm[by : by + bh, bx : bx + bw] += float(rng.uniform(8.0, 35.0))
    dsm = dsm.astype(np.float32)
    dsm[rng.random((n, n)) < 0.03] = np.float32(np.nan)
    records.append(_save_npy(root, 4, dom, "dem_lidar_dsm_float32", dsm, nodata="nan", tags=["2d", "dem", "lidar", "nan"]))

    rng = _rng_for(seed, "dem_srtm_terrain_int16")
    ridge = 800.0 + 650.0 * smooth_field(n, n / 10.0, rng) + 250.0 * np.sin(2 * np.pi * cx / (n / 2))
    srtm = np.clip(np.round(ridge), -200, 4000).astype(np.int16)
    void_mask = ((cx - n * 0.15) ** 2 + (cy - n * 0.2) ** 2) < (n * 0.08) ** 2
    srtm[void_mask] = -9999
    records.append(_save_npy(root, 4, dom, "dem_srtm_terrain_int16", srtm, nodata=-9999, tags=["2d", "dem", "srtm", "nodata"]))

    rng = _rng_for(seed, "dem_bathymetry_coast_float32")
    shelf = -20.0 - 3800.0 * (1.0 / (1.0 + np.exp(-(cx / n - 0.45) * 10.0)))
    seamount = 1400.0 * np.exp(-(((cx - n * 0.72) ** 2 + (cy - n * 0.55) ** 2) / (2 * (n * 0.08) ** 2)))
    swath_noise = rng.normal(0.0, 1.5, (n, n))
    bathy = (shelf + seamount + 80.0 * smooth_field(n, n / 16.0, rng) + swath_noise).astype(np.float32)
    land = (cx / n + 0.18 * smooth_field(n, n / 12.0, rng)) < 0.22
    bathy[land] = np.float32(np.nan)
    records.append(_save_npy(root, 4, dom, "dem_bathymetry_coast_float32", bathy, nodata="nan", tags=["2d", "dem", "bathymetry", "nan"]))

    return records


# ---------------------------------------------------------------------------
# Category 05: Geophysical (seismic 3D + InSAR wrapped phase + gravity)
# ---------------------------------------------------------------------------


def _gen_05_geophysical(root: Path, profile: str, seed: int) -> list[dict[str, Any]]:
    dom = "05_geophysical_insar"
    n2 = 256 if profile == "small" else 1024
    nt, ny, nx = (32, 64, 64) if profile == "small" else (128, 256, 256)
    records = []

    rng = _rng_for(seed, "geophys_seismic_3d_float32")
    tt = np.arange(nt, dtype=np.float64)[:, None, None]
    yy, xx = np.mgrid[0:ny, 0:nx].astype(np.float64)
    refl = np.zeros((nt, ny, nx), dtype=np.float64)
    for k in range(5):
        t0 = nt * (0.18 + 0.16 * k) + 0.12 * (xx - nx / 2) + 2.5 * np.sin(2 * np.pi * yy / ny)
        # Fault offset across x > nx/2
        t0 = np.where(xx > nx * 0.55, t0 + nt * 0.06, t0)
        dt = (tt - t0[None, :, :]) / max(nt / 28.0, 1.0)
        ricker = (1.0 - 2.0 * (math.pi**2) * (0.35**2) * dt**2) * np.exp(-(math.pi**2) * (0.35**2) * dt**2)
        refl += ((-1.0) ** k) * (1.0 + 0.2 * k) * ricker
    refl += rng.normal(0.0, 0.03, size=(nt, ny, nx))
    records.append(_save_npy(root, 5, dom, "geophys_seismic_3d_float32", refl.astype(np.float32), tags=["3d", "seismic", "bipolar"]))

    rng = _rng_for(seed, "geophys_insar_wrapped_float32")
    cy, cx = np.mgrid[0:n2, 0:n2].astype(np.float64)
    unwrapped = 18.0 * np.exp(-(((cx - n2 * 0.48) ** 2 + (cy - n2 * 0.52) ** 2) / (2 * (n2 * 0.16) ** 2)))
    unwrapped += 0.03 * cx - 0.02 * cy + 0.35 * rng.normal(0.0, 1.0, (n2, n2))
    wrapped = np.angle(np.exp(1j * unwrapped)).astype(np.float32)
    records.append(_save_npy(root, 5, dom, "geophys_insar_wrapped_float32", wrapped, tags=["2d", "insar", "wrapped_phase"]))

    rng = _rng_for(seed, "geophys_gravity_mag_float32")
    grav = 120.0 * smooth_field(n2, n2 / 8.0, rng) + rng.normal(0, 0.2, (n2, n2))
    records.append(_save_npy(root, 5, dom, "geophys_gravity_mag_float32", grav.astype(np.float32), tags=["2d", "gravity"]))

    return records


# ---------------------------------------------------------------------------
# Category 06: Astronomy exposures & radio synthesis cubes
# ---------------------------------------------------------------------------


def _gen_06_astronomy(root: Path, profile: str, seed: int) -> list[dict[str, Any]]:
    dom = "06_astronomy_fits"
    n2 = 256 if profile == "small" else 1024
    nf, ny, nx = (32, 64, 64) if profile == "small" else (64, 256, 256)
    records = []

    rng = _rng_for(seed, "astro_optical_poisson_float32")
    yy, xx = np.mgrid[0:n2, 0:n2].astype(np.float64)
    sky = np.full((n2, n2), 18.0, dtype=np.float64)
    n_stars = 60 if profile == "small" else 220
    for _ in range(n_stars):
        sx, sy = rng.uniform(8, n2 - 8), rng.uniform(8, n2 - 8)
        flux = float(10.0 ** rng.uniform(1.5, 4.8))
        sigma = float(rng.uniform(1.2, 2.8))
        r2 = (xx - sx) ** 2 + (yy - sy) ** 2
        sky += flux * (1.0 + r2 / (3.0 * sigma**2)) ** (-2.5)
    exposure = rng.poisson(np.clip(sky, 0.1, 1e6)).astype(np.float64)
    # Cosmic rays
    for _ in range(10):
        cx0, cy0 = int(rng.integers(2, n2 - 4)), int(rng.integers(2, n2 - 4))
        exposure[cy0 : cy0 + 2, cx0 : cx0 + 2] += 45000.0
    records.append(_save_npy(root, 6, dom, "astro_optical_poisson_float32", exposure.astype(np.float32), tags=["2d", "astronomy", "poisson", "hdr"]))

    rng = _rng_for(seed, "astro_radio_cube_float32")
    ff = np.arange(nf, dtype=np.float64)[:, None, None]
    y3, x3 = np.mgrid[0:ny, 0:nx].astype(np.float64)
    line_spec = np.exp(-(((ff - nf * 0.45) / max(nf * 0.08, 1.0)) ** 2))
    src = np.exp(-(((x3 - nx * 0.5) ** 2 + (y3 - ny * 0.5) ** 2) / (2 * (nx * 0.1) ** 2)))
    cube = (5.0 * line_spec * src[None, :, :] + rng.normal(0.0, 0.05, (nf, ny, nx))).astype(np.float32)
    records.append(_save_npy(root, 6, dom, "astro_radio_cube_float32", cube, tags=["3d", "astronomy", "radio"]))

    ccd = np.clip(np.round(1000.0 + exposure * 0.4), 0, 32767).astype(np.int16)
    records.append(_save_npy(root, 6, dom, "astro_ccd_int16", ccd, tags=["2d", "astronomy", "ccd"]))

    return records


# ---------------------------------------------------------------------------
# Category 07: Orthogonal, oblique & Radar/SAR (SLC + GRD)
# ---------------------------------------------------------------------------


def _gen_07_ortho_sar(root: Path, profile: str, seed: int) -> list[dict[str, Any]]:
    dom = "07_ortho_oblique_sar"
    n = 256 if profile == "small" else 1024
    records = []

    rng = _rng_for(seed, "rs_ortho_rgb_uint8")
    f1 = smooth_field(n, n / 16.0, rng)
    f2 = smooth_field(n, n / 48.0, rng)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    field_grid = ((xx // (n // 8) + yy // (n // 8)) % 2) * 0.25
    r = np.clip(95 + 45 * f1 + 35 * f2 + 40 * field_grid + rng.normal(0, 6, (n, n)), 0, 255)
    g = np.clip(115 + 50 * f1 - 20 * f2 + 30 * field_grid + rng.normal(0, 6, (n, n)), 0, 255)
    b = np.clip(80 + 30 * f1 + 40 * (f2 < -0.5) + rng.normal(0, 6, (n, n)), 0, 255)
    ortho = np.stack([r, g, b], axis=-1).astype(np.uint8)
    records.append(_save_npy(root, 7, dom, "rs_ortho_rgb_uint8", ortho, tags=["2d", "ortho", "rgb"]))

    # Oblique perspective with horizon sky gradient & depth-compressed ground plane
    horizon = n // 4
    oblique = np.zeros((n, n, 3), dtype=np.uint8)
    sky_t = np.linspace(0.0, 1.0, horizon)[:, None]
    oblique[:horizon, :, 0] = (110 + 90 * sky_t).astype(np.uint8)
    oblique[:horizon, :, 1] = (160 + 60 * sky_t).astype(np.uint8)
    oblique[:horizon, :, 2] = (230 + 20 * sky_t).astype(np.uint8)
    y_g = np.arange(1, n - horizon + 1, dtype=np.float64)[:, None]
    u_proj = (np.arange(n)[None, :] - n / 2) / (y_g / (n - horizon) + 0.15)
    v_proj = n / (y_g / (n - horizon) + 0.15)
    tex = 0.5 + 0.5 * np.sin(u_proj * 0.08) * np.cos(v_proj * 0.08)
    oblique[horizon:, :, 0] = np.clip(60 + 110 * tex, 0, 255).astype(np.uint8)
    oblique[horizon:, :, 1] = np.clip(95 + 100 * tex, 0, 255).astype(np.uint8)
    oblique[horizon:, :, 2] = np.clip(55 + 60 * tex, 0, 255).astype(np.uint8)
    records.append(_save_npy(root, 7, dom, "rs_oblique_rgb_uint8", oblique, tags=["2d", "oblique", "rgb"]))

    # SAR Single-Look Complex (complex64) and GRD amplitude (float32)
    rng = _rng_for(seed, "rs_sar_slc_complex64")
    sigma0 = 1.0 + 4.0 * (np.abs(f1) > 0.7) + 25.0 * (((xx - n * 0.4) ** 2 + (yy - n * 0.6) ** 2) < 9.0)
    amp = np.sqrt(sigma0 / 2.0)
    phase = 2.0 * math.pi * (0.23 * xx + 0.07 * yy)
    slc = (amp * (rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n))) * np.exp(1j * phase)).astype(np.complex64)
    records.append(_save_npy(root, 7, dom, "rs_sar_slc_complex64", slc, tags=["2d", "sar", "slc", "complex64"]))
    records.append(_save_npy(root, 7, dom, "rs_sar_grd_float32", np.abs(slc).astype(np.float32), tags=["2d", "sar", "grd"]))

    return records


# ---------------------------------------------------------------------------
# Category 08: Screenshots & computer screens
# ---------------------------------------------------------------------------


def _gen_08_screenshots(root: Path, profile: str, seed: int, assets: Assets) -> list[dict[str, Any]]:
    dom = "08_ui_screenshots"
    h, w = (540, 960) if profile == "small" else (1080, 1920)
    records = []

    img = PIL.Image.new("RGB", (w, h), (30, 34, 42))
    draw = PIL.ImageDraw.Draw(img)
    # Title bar & sidebar
    draw.rectangle([0, 0, w, 34], fill=(44, 49, 60))
    draw.rectangle([0, 34, w // 5, h], fill=(37, 41, 50))
    draw.rectangle([w // 5 + 16, 52, w - 16, h // 2 - 8], fill=(24, 27, 33), outline=(70, 78, 92))
    font = assets.font(16 if profile == "small" else 24)
    code_lines = [
        "import zarr, numpy as np",
        "arr = np.linspace(-1000.0, 1000.0, 1024, dtype=np.float32)",
        "z = zarr.open_array('cube.zarr', mode='w', shape=arr.shape)",
        "# Compression ratio = raw_bytes / compressed_bytes",
    ]
    y_txt = 66
    for idx, line in enumerate(code_lines):
        draw.text((w // 5 + 28, y_txt + idx * (26 if profile == "small" else 36)), line, font=font, fill=(198, 226, 255))
    # Dashboard chart panel
    draw.rectangle([w // 5 + 16, h // 2 + 8, w - 16, h - 16], fill=(250, 251, 252), outline=(200, 206, 214))
    pts = [(w // 5 + 40 + i * 28, h - 40 - int(60 * (1 + math.sin(i * 0.4)))) for i in range(18)]
    draw.line(pts, fill=(0, 114, 178), width=3)
    records.append(_save_npy(root, 8, dom, "ui_desktop_terminal_rgb_uint8", np.asarray(img, dtype=np.uint8), tags=["2d", "screenshot", "ui", "text"]))

    # Mixed browser RGBA with embedded Chelsea photo & translucent dialog
    rgba = PIL.Image.new("RGBA", (w, h), (245, 247, 250, 255))
    draw_b = PIL.ImageDraw.Draw(rgba)
    draw_b.rectangle([0, 0, w, 48], fill=(230, 234, 240, 255))
    cat_img = PIL.Image.fromarray(assets.cat_rgb, mode="RGB").resize((w // 3, h // 2), PIL.Image.Resampling.LANCZOS).convert("RGBA")
    rgba.paste(cat_img, (40, 80))
    draw_b.text((w // 3 + 70, 95), "Satellite & Codec Inspector v2.0", font=font, fill=(20, 24, 31, 255))
    draw_b.rectangle([w // 2, h // 3, w - 40, h - 40], fill=(15, 23, 42, 205), outline=(56, 189, 248, 255), width=2)
    records.append(_save_npy(root, 8, dom, "ui_browser_mixed_rgba_uint8", np.asarray(rgba, dtype=np.uint8), tags=["2d", "screenshot", "rgba", "mixed"]))

    return records


# ---------------------------------------------------------------------------
# Category 09: Rendered CGI (Gouraud, Phong, Ray-traced, Radiosity, Game HUD)
# ---------------------------------------------------------------------------


def _gen_09_cgi(root: Path, profile: str, seed: int, assets: Assets) -> list[dict[str, Any]]:
    dom = "09_rendered_cgi"
    h, w = (256, 512) if profile == "small" else (1080, 1920)
    h_rt, w_rt = (256, 512) if profile == "small" else (540, 960)
    records = []

    # 1. Gouraud-shaded mesh (piecewise-linear per-triangle barycentric interpolation)
    img_g = PIL.Image.new("RGB", (w, h), (18, 22, 30))
    draw_g = PIL.ImageDraw.Draw(img_g)
    cols, rows_m = 16, 10
    light = np.array([0.45, -0.55, 0.70])
    light /= np.linalg.norm(light)
    for r_i in range(rows_m):
        for c_i in range(cols):
            x0, y0 = int(c_i * w / cols), int(r_i * h / rows_m)
            x1, y1 = int((c_i + 1) * w / cols), int((r_i + 1) * h / rows_m)
            nx = (c_i / cols - 0.5) * 1.8
            ny = (r_i / rows_m - 0.5) * 1.8
            nz = math.sqrt(max(0.05, 1.0 - min(0.95, nx * nx + ny * ny)))
            nrm = np.array([nx, ny, nz])
            nrm /= np.linalg.norm(nrm)
            diff = max(0.08, float(np.dot(nrm, light)))
            col1 = (int(40 + 190 * diff), int(80 + 130 * diff), int(150 + 90 * diff))
            col2 = (max(0, col1[0] - 12), max(0, col1[1] - 10), max(0, col1[2] - 8))
            draw_g.polygon([(x0, y0), (x1, y0), (x1, y1)], fill=col1)
            draw_g.polygon([(x0, y0), (x1, y1), (x0, y1)], fill=col2)
    # Apply subtle per-vertex linear smoothing inside each triangle approximation
    g_arr = np.asarray(img_g, dtype=np.float32)
    g_arr = scipy.ndimage.gaussian_filter(g_arr, sigma=(1.0, 1.0, 0.0)).clip(0, 255).astype(np.uint8)
    records.append(_save_npy(root, 9, dom, "cgi_gouraud_rgb_uint8", g_arr, tags=["2d", "cgi", "gouraud"]))

    # 2. Phong-shaded specular spheres
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    ux = (xx - w * 0.5) / (h * 0.5)
    uy = (yy - h * 0.5) / (h * 0.5)
    r2 = ux**2 + uy**2
    inside = r2 <= 0.64
    nz = np.sqrt(np.maximum(0.0, 0.64 - r2)) / 0.8
    nx, ny = ux / 0.8, uy / 0.8
    ndotl = np.maximum(0.0, nx * light[0] + ny * light[1] + nz * light[2])
    half_v = light + np.array([0.0, 0.0, 1.0])
    half_v /= np.linalg.norm(half_v)
    spec = np.maximum(0.0, nx * half_v[0] + ny * half_v[1] + nz * half_v[2]) ** 48
    bg_grad = np.linspace(25.0, 75.0, h)[:, None] * np.ones((1, w))
    phong = np.zeros((h, w, 3), dtype=np.float64)
    phong[..., 0] = np.where(inside, 35.0 + 175.0 * ndotl + 230.0 * spec, bg_grad * 0.7)
    phong[..., 1] = np.where(inside, 20.0 + 120.0 * ndotl + 230.0 * spec, bg_grad * 0.9)
    phong[..., 2] = np.where(inside, 50.0 + 190.0 * ndotl + 240.0 * spec, bg_grad * 1.2)
    records.append(_save_npy(root, 9, dom, "cgi_phong_rgb_uint8", np.clip(phong, 0, 255).astype(np.uint8), tags=["2d", "cgi", "phong"]))

    # 3. Monte Carlo path-traced HDR linear RGB (soft shadow + glossy reflection + fireflies)
    yy_r, xx_r = np.mgrid[0:h_rt, 0:w_rt].astype(np.float64)
    rx = (xx_r - w_rt * 0.5) / (h_rt * 0.5)
    ry = (yy_r - h_rt * 0.5) / (h_rt * 0.5)
    rng_rt = _rng_for(seed, "cgi_raytraced_hdr_float32")
    sphere_mask = (rx**2 + (ry + 0.05) ** 2) <= 0.36
    floor_mask = ry > 0.30
    checker = (((np.floor(rx * 3.0 / np.maximum(ry - 0.25, 0.08)) + np.floor(1.5 / np.maximum(ry - 0.25, 0.08))) % 2) == 0)
    hdr = np.full((h_rt, w_rt, 3), 0.15, dtype=np.float64)
    hdr[floor_mask] = np.where(checker[floor_mask, None], 0.85, 0.20) * (1.0 - 0.65 * np.exp(-((rx[floor_mask, None] - 0.1) ** 2) / 0.18))
    snz = np.sqrt(np.maximum(0.0, 0.36 - (rx**2 + (ry + 0.05) ** 2))) / 0.6
    sndotl = np.maximum(0.08, (rx / 0.6) * 0.5 + ((ry + 0.05) / 0.6) * (-0.5) + snz * 0.7)
    hdr[sphere_mask, 0] = 2.4 * sndotl[sphere_mask]
    hdr[sphere_mask, 1] = 1.6 * sndotl[sphere_mask]
    hdr[sphere_mask, 2] = 0.7 * sndotl[sphere_mask]
    # Add Monte Carlo variance + rare HDR fireflies
    hdr += rng_rt.normal(0.0, 0.035, size=hdr.shape)
    fireflies = rng_rt.random((h_rt, w_rt)) < 0.0015
    hdr[fireflies] += rng_rt.uniform(6.0, 25.0, size=(int(fireflies.sum()), 3))
    records.append(_save_npy(root, 9, dom, "cgi_raytraced_hdr_float32", np.maximum(hdr, 0.0).astype(np.float32), tags=["2d", "cgi", "raytraced", "hdr"]))

    # 4. Radiosity Cornell-box-style diffuse color bleeding
    rad = np.zeros((h, w, 3), dtype=np.float64)
    nx_c, ny_c = xx / w, yy / h
    # Left wall red bleed, right wall green bleed, top area light bounce
    top_light = np.exp(-(((nx_c - 0.5) ** 2) / 0.08 + (ny_c**2) / 0.15))
    left_bleed = np.exp(-((nx_c**2) / 0.09)) * (0.4 + 0.6 * (1.0 - ny_c))
    right_bleed = np.exp(-(((1.0 - nx_c) ** 2) / 0.09)) * (0.4 + 0.6 * (1.0 - ny_c))
    rad[..., 0] = 75.0 + 130.0 * top_light + 95.0 * left_bleed
    rad[..., 1] = 70.0 + 135.0 * top_light + 95.0 * right_bleed
    rad[..., 2] = 68.0 + 125.0 * top_light + 20.0 * (left_bleed + right_bleed)
    records.append(_save_npy(root, 9, dom, "cgi_radiosity_rgb_uint8", np.clip(rad, 0, 255).astype(np.uint8), tags=["2d", "cgi", "radiosity"]))

    # 5. Video game framebuffer + crisp 1-px HUD overlay
    hud = np.clip(phong * 0.85, 0, 255).astype(np.uint8)
    hud_img = PIL.Image.fromarray(hud, mode="RGB")
    draw_h = PIL.ImageDraw.Draw(hud_img)
    # Health bar, minimap, crosshair, crisp HUD font
    draw_h.rectangle([16, 16, 216, 36], fill=(30, 30, 30), outline=(255, 255, 255), width=1)
    draw_h.rectangle([18, 18, 175, 34], fill=(46, 204, 113))
    draw_h.rectangle([w - 116, 16, w - 16, 116], fill=(15, 35, 55), outline=(0, 229, 255), width=2)
    draw_h.line([(w // 2 - 12, h // 2), (w // 2 + 12, h // 2)], fill=(255, 255, 0), width=1)
    draw_h.line([(w // 2, h // 2 - 12), (w // 2, h // 2 + 12)], fill=(255, 255, 0), width=1)
    draw_h.text((18, 42), "FPS: 120 | HP: 78% | Z: 412.5", font=assets.font(14 if profile == "small" else 20), fill=(255, 240, 120))
    records.append(_save_npy(root, 9, dom, "cgi_game_hud_rgb_uint8", np.asarray(hud_img, dtype=np.uint8), tags=["2d", "cgi", "game_hud"]))

    return records


# ---------------------------------------------------------------------------
# Category 10: Temporal sequences (rho in {0.99, 0.8, 0.3, 0.0})
# ---------------------------------------------------------------------------


def _gen_10_sequences(root: Path, profile: str, seed: int) -> list[dict[str, Any]]:
    dom = "10_temporal_sequences"
    t_len, n = (16, 128) if profile == "small" else (64, 256)
    records = []

    for rho in (0.99, 0.8, 0.3, 0.0):
        name = f"seq_rho_{int(round(rho * 100)):03d}_uint8"
        rng = _rng_for(seed, name)
        seq = np.empty((t_len, n, n), dtype=np.float64)
        cur = smooth_field(n, n / 12.0, rng)
        seq[0] = cur
        innov_scale = math.sqrt(max(0.0, 1.0 - rho * rho))
        for t in range(1, t_len):
            # Mild advection for rho=0.99, AR(1) spatial-temporal innovation otherwise
            prev = np.roll(cur, 1, axis=1) if rho > 0.9 else cur
            innov = smooth_field(n, n / 12.0, rng) if rho > 0.0 else rng.standard_normal((n, n))
            cur = rho * prev + innov_scale * innov
            seq[t] = cur
        seq_u8 = np.clip(np.round((seq + 3.0) / 6.0 * 255.0), 0, 255).astype(np.uint8)
        records.append(_save_npy(root, 10, dom, name, seq_u8, tags=["3d", "sequence", f"rho={rho}"]))
        if rho == 0.99:
            records.append(_save_npy(root, 10, dom, "seq_rho_099_float32", seq.astype(np.float32), tags=["3d", "sequence", "rho=0.99", "float32"]))

    return records


# ---------------------------------------------------------------------------
# Category 11: CAD & blueprints
# ---------------------------------------------------------------------------


def _gen_11_cad(root: Path, profile: str, seed: int, assets: Assets) -> list[dict[str, Any]]:
    dom = "11_cad_blueprints"
    n = 512 if profile == "small" else 2048
    records = []

    img = PIL.Image.new("1", (n, n), 0)
    draw = PIL.ImageDraw.Draw(img)
    s = n / 512.0
    # Outer border, walls, cross-hatching, arcs, dimension lines
    draw.rectangle([int(24 * s), int(24 * s), int(488 * s), int(488 * s)], outline=1, width=2)
    draw.rectangle([int(60 * s), int(60 * s), int(320 * s), int(260 * s)], outline=1, width=2)
    draw.ellipse([int(340 * s), int(80 * s), int(450 * s), int(190 * s)], outline=1, width=1)
    for k in range(int(64 * s), int(320 * s), int(12 * s)):
        draw.line([(k, int(280 * s)), (k + int(20 * s), int(440 * s))], fill=1, width=1)
    draw.line([(int(60 * s), int(25 * s)), (int(320 * s), int(25 * s))], fill=1, width=1)
    draw.text((int(140 * s), int(36 * s)), "SEC A-A 2600mm", font=assets.font(max(12, int(14 * s))), fill=1)
    records.append(_save_npy(root, 11, dom, "cad_bilevel_bool", np.asarray(img, dtype=bool), tags=["2d", "cad", "bilevel", "bool"]))

    gray = PIL.Image.new("L", (n, n), 248)
    draw_g = PIL.ImageDraw.Draw(gray)
    for i in range(12):
        y = int((40 + i * 36) * s)
        draw_g.line([(int(32 * s), y), (int(220 * s), y), (int(280 * s), y + int(24 * s)), (int(470 * s), y + int(24 * s))], fill=20, width=max(1, int(2 * s)))
        draw_g.ellipse([int(214 * s), y - int(6 * s), int(226 * s), y + int(6 * s)], outline=10, fill=140, width=1)
    draw_g.text((int(36 * s), int(16 * s)), "REV C - PCB ROUTING LAYER 1", font=assets.font(max(12, int(14 * s))), fill=0)
    records.append(_save_npy(root, 11, dom, "cad_schematic_gray_uint8", np.asarray(gray, dtype=np.uint8), tags=["2d", "cad", "grayscale"]))

    return records


# ---------------------------------------------------------------------------
# Category 12: Maps, charts, topo & weather maps
# ---------------------------------------------------------------------------


def _gen_12_maps(root: Path, profile: str, seed: int, assets: Assets) -> list[dict[str, Any]]:
    dom = "12_maps_charts_weather"
    n = 512 if profile == "small" else 1024
    records = []

    rng = _rng_for(seed, "map_topo_rgb_uint8")
    elev = 200.0 + 180.0 * smooth_field(n, n / 10.0, rng)
    contour = (np.floor(elev / 25.0) != np.floor(np.roll(elev, 1, axis=0) / 25.0)) | (np.floor(elev / 25.0) != np.floor(np.roll(elev, 1, axis=1) / 25.0))
    topo = np.full((n, n, 3), [235, 244, 218], dtype=np.uint8)
    topo[elev > 260] = [214, 232, 188]
    topo[contour] = [145, 92, 52]
    topo_img = PIL.Image.fromarray(topo, mode="RGB")
    draw_t = PIL.ImageDraw.Draw(topo_img)
    draw_t.line([(0, n // 3), (n // 2, n // 2), (n, n // 4)], fill=(200, 40, 40), width=3)
    draw_t.text((n // 3, n // 2 - 20), "PEAK 1420m", font=assets.font(14), fill=(30, 30, 30))
    records.append(_save_npy(root, 12, dom, "map_topo_rgb_uint8", np.asarray(topo_img, dtype=np.uint8), tags=["2d", "map", "topo"]))

    # Nautical chart
    chart = PIL.Image.new("RGB", (n, n), (212, 235, 250))
    draw_c = PIL.ImageDraw.Draw(chart)
    draw_c.polygon([(0, 0), (n // 3, 0), (n // 4, n // 2), (0, int(n * 0.7))], fill=(242, 230, 175), outline=(80, 70, 50))
    draw_c.line([(n // 2, 0), (int(n * 0.65), n)], fill=(180, 40, 160), width=2)
    for k in range(4):
        draw_c.text((n // 2 + 25 * k, 60 + 85 * k), f"{12 + 4 * k}", font=assets.font(13), fill=(25, 65, 130))
    records.append(_save_npy(root, 12, dom, "map_nautical_chart_rgb_uint8", np.asarray(chart, dtype=np.uint8), tags=["2d", "map", "nautical"]))

    # Synoptic weather radar + isobars RGBA
    rng_w = _rng_for(seed, "map_weather_radar_rgba_uint8")
    dbz = 30.0 + 25.0 * smooth_field(n, n / 12.0, rng_w)
    wx = np.zeros((n, n, 4), dtype=np.uint8)
    wx[..., 3] = 255
    wx[dbz > 20] = [40, 200, 60, 255]
    wx[dbz > 35] = [245, 220, 40, 255]
    wx[dbz > 48] = [230, 40, 40, 255]
    wx[dbz > 60] = [210, 40, 220, 255]
    wx_img = PIL.Image.fromarray(wx, mode="RGBA")
    draw_w = PIL.ImageDraw.Draw(wx_img)
    for r_iso in range(40, n // 2, 48):
        draw_w.ellipse([n // 2 - r_iso, n // 2 - int(r_iso * 0.7), n // 2 + r_iso, n // 2 + int(r_iso * 0.7)], outline=(240, 240, 240, 255), width=2)
    records.append(_save_npy(root, 12, dom, "map_weather_radar_rgba_uint8", np.asarray(wx_img, dtype=np.uint8), tags=["2d", "map", "weather"]))

    # NLCD categorical codes
    rng_nlcd = _rng_for(seed, "map_nlcd_categorical_uint8")
    nlcd = quantize_codes(smooth_field(n, n / 24.0, rng_nlcd), NLCD_CODES).astype(np.uint8)
    records.append(_save_npy(root, 12, dom, "map_nlcd_categorical_uint8", nlcd, tags=["2d", "map", "categorical", "nlcd"]))

    return records


# ---------------------------------------------------------------------------
# Category 13: Rasterized vector road networks & footprints
# ---------------------------------------------------------------------------


def _gen_13_vectors(root: Path, profile: str, seed: int) -> list[dict[str, Any]]:
    dom = "13_vector_roads"
    n = 512 if profile == "small" else 1024
    records = []
    rng = _rng_for(seed, "vec_roads")

    img_aa = PIL.Image.new("RGB", (n, n), (242, 240, 234))
    draw_aa = PIL.ImageDraw.Draw(img_aa)
    mask_img = PIL.Image.new("L", (n, n), 0)
    draw_m = PIL.ImageDraw.Draw(mask_img)

    # Building footprints
    for _ in range(90):
        bx, by = int(rng.integers(10, n - 40)), int(rng.integers(10, n - 40))
        bw, bh = int(rng.integers(12, 36)), int(rng.integers(12, 36))
        draw_aa.rectangle([bx, by, bx + bw, by + bh], fill=(215, 208, 198), outline=(170, 162, 152))
        draw_m.rectangle([bx, by, bx + bw, by + bh], fill=128)
    # Intersecting road network
    for _ in range(45):
        x0, y0 = int(rng.integers(0, n)), int(rng.integers(0, n))
        x1, y1 = int(rng.integers(0, n)), int(rng.integers(0, n))
        w_rd = int(rng.choice([1, 2, 3, 5]))
        col = (248, 184, 72) if w_rd >= 3 else (255, 255, 255)
        draw_aa.line([(x0, y0), (x1, y1)], fill=(120, 115, 110), width=w_rd + 2)
        draw_aa.line([(x0, y0), (x1, y1)], fill=col, width=w_rd)
        draw_m.line([(x0, y0), (x1, y1)], fill=255, width=w_rd)

    records.append(_save_npy(root, 13, dom, "vec_roads_aa_rgb_uint8", np.asarray(img_aa, dtype=np.uint8), tags=["2d", "vectors", "roads"]))
    records.append(_save_npy(root, 13, dom, "vec_roads_aliased_mask_uint8", np.asarray(mask_img, dtype=np.uint8), tags=["2d", "vectors", "mask"]))
    return records


# ---------------------------------------------------------------------------
# Category 14: HYCOM-like 3D/4D masked ocean flow fields (u, v, T, S)
# ---------------------------------------------------------------------------


def _gen_14_hycom(root: Path, profile: str, seed: int) -> list[dict[str, Any]]:
    dom = "14_ocean_flow_hycom"
    t_len, z_len, ny, nx = (4, 8, 64, 64) if profile == "small" else (16, 16, 128, 128)
    records = []
    rng = _rng_for(seed, "hycom_4d")

    yy, xx = np.mgrid[0:ny, 0:nx].astype(np.float64)
    # Realistic fractal continental shelf land mask + seamount at deeper z
    topo = smooth_field(ny, ny / 10.0, rng) + (xx / nx - 0.5) * 2.2
    land_2d = topo < -0.55

    u = np.empty((t_len, z_len, ny, nx), dtype=np.float32)
    v = np.empty((t_len, z_len, ny, nx), dtype=np.float32)
    temp = np.empty((t_len, z_len, ny, nx), dtype=np.float32)
    sal = np.empty((t_len, z_len, ny, nx), dtype=np.float32)

    for t in range(t_len):
        phase = 2.0 * math.pi * t / max(t_len, 1)
        for z in range(z_len):
            depth_decay = math.exp(-z / max(z_len * 0.45, 1.0))
            psi = depth_decay * (
                1.5 * np.sin(2.0 * math.pi * xx / (nx * 0.5) + phase) * np.cos(2.0 * math.pi * yy / (ny * 0.5))
                + 0.7 * np.cos(2.0 * math.pi * (xx - yy) / (nx * 0.7) - 0.5 * phase)
            )
            # Divergence-free velocity from streamfunction: u = -dpsi/dy, v = dpsi/dx
            uz = -np.gradient(psi, axis=0)
            vz = np.gradient(psi, axis=1)
            tz = 26.0 * depth_decay + 2.0 * np.cos(2.0 * math.pi * yy / ny) + 0.8 * psi
            sz = 34.5 + 1.2 * (1.0 - depth_decay) + 0.3 * np.sin(2.0 * math.pi * xx / nx + phase)
            mask = land_2d | (topo < (-0.55 + 0.45 * (z / max(z_len - 1, 1))))
            uz[mask] = np.nan
            vz[mask] = np.nan
            tz[mask] = np.nan
            sz[mask] = np.nan
            u[t, z] = uz.astype(np.float32)
            v[t, z] = vz.astype(np.float32)
            temp[t, z] = tz.astype(np.float32)
            sal[t, z] = sz.astype(np.float32)

    records.append(_save_npy(root, 14, dom, "hycom_u_4d_float32", u, nodata="nan", tags=["4d", "ocean", "hycom", "velocity"]))
    records.append(_save_npy(root, 14, dom, "hycom_v_4d_float32", v, nodata="nan", tags=["4d", "ocean", "hycom", "velocity"]))
    records.append(_save_npy(root, 14, dom, "hycom_temp_4d_float32", temp, nodata="nan", tags=["4d", "ocean", "hycom", "temperature"]))
    records.append(_save_npy(root, 14, dom, "hycom_salinity_4d_float32", sal, nodata="nan", tags=["4d", "ocean", "hycom", "salinity"]))
    return records


# ---------------------------------------------------------------------------
# Category 15: Medical imaging (X-ray, 3D MRI, 3D CT HU, WSI patch)
# ---------------------------------------------------------------------------


def _gen_15_medical(root: Path, profile: str, seed: int) -> list[dict[str, Any]]:
    dom = "15_medical_imaging"
    n2 = 512 if profile == "small" else 1024
    nz, ny, nx = (16, 128, 128) if profile == "small" else (64, 256, 256)
    records = []

    rng = _rng_for(seed, "med_xray_uint16")
    yy, xx = np.mgrid[0:n2, 0:n2].astype(np.float64)
    cx, cy = (xx - n2 / 2) / (n2 / 2), (yy - n2 / 2) / (n2 / 2)
    thorax = np.exp(-(cx**2 / 0.55 + cy**2 / 0.85))
    lungs = np.exp(-(((np.abs(cx) - 0.34) ** 2) / 0.06 + (cy**2) / 0.25))
    ribs = 0.25 * (np.sin(2 * np.pi * cy * 5.0) > 0.4) * (np.abs(cx) < 0.72)
    xray = 3500.0 + 36000.0 * (thorax - 0.55 * lungs + ribs) + rng.poisson(120.0, (n2, n2))
    records.append(_save_npy(root, 15, dom, "med_xray_uint16", np.clip(xray, 0, 65535).astype(np.uint16), tags=["2d", "medical", "xray"]))

    # 3D MRI (soft-tissue brain ellipsoid + ventricles + noise)
    rng_mri = _rng_for(seed, "med_mri_3d_int16")
    zz, y3, x3 = np.mgrid[0:nz, 0:ny, 0:nx].astype(np.float64)
    zn, yn, xn = (zz - nz / 2) / (nz / 2), (y3 - ny / 2) / (ny / 2), (x3 - nx / 2) / (nx / 2)
    r_ell = xn**2 / 0.65 + yn**2 / 0.80 + zn**2 / 0.85
    brain = np.where(r_ell <= 1.0, 1200.0, 30.0)
    brain = np.where(r_ell <= 0.82, 950.0, brain)
    vent = ((np.abs(xn) - 0.14) ** 2 / 0.015 + yn**2 / 0.08 + zn**2 / 0.12) <= 1.0
    brain[vent] = 280.0
    brain += rng_mri.normal(0.0, 22.0, size=(nz, ny, nx))
    records.append(_save_npy(root, 15, dom, "med_mri_3d_int16", np.clip(np.round(brain), 0, 32767).astype(np.int16), tags=["3d", "medical", "mri"]))

    # 3D Chest CT in true Hounsfield Units (-1000 air, -700 lung, +40 soft tissue, +800 bone)
    rng_ct = _rng_for(seed, "med_ct_hu_3d_int16")
    ct = np.full((nz, ny, nx), -1000.0, dtype=np.float64)
    body = (xn**2 / 0.72 + yn**2 / 0.48) <= 1.0
    ct[body] = 40.0
    lung_ct = ((np.abs(xn) - 0.34) ** 2 / 0.07 + yn**2 / 0.16 + zn**2 / 0.65) <= 1.0
    ct[lung_ct] = -700.0
    spine = ((xn**2 + (yn - 0.28) ** 2) <= 0.012) & body
    ct[spine] = 820.0
    ct += rng_ct.normal(0.0, 14.0, size=(nz, ny, nx))
    records.append(_save_npy(root, 15, dom, "med_ct_hu_3d_int16", np.clip(np.round(ct), -1024, 3071).astype(np.int16), tags=["3d", "medical", "ct", "hounsfield"]))

    # WSI H&E stained pathology patch
    rng_wsi = _rng_for(seed, "med_wsi_patch_rgb_uint8")
    stroma = smooth_field(n2, n2 / 14.0, rng_wsi)
    wsi = np.empty((n2, n2, 3), dtype=np.float64)
    wsi[..., 0] = 225.0 + 18.0 * stroma
    wsi[..., 1] = 175.0 + 25.0 * stroma
    wsi[..., 2] = 215.0 + 20.0 * stroma
    n_nuclei = 350 if profile == "small" else 1400
    for _ in range(n_nuclei):
        nx0, ny0 = rng_wsi.uniform(4, n2 - 4), rng_wsi.uniform(4, n2 - 4)
        rad = rng_wsi.uniform(2.5, 5.5)
        y0, y1 = max(0, int(ny0 - rad - 1)), min(n2, int(ny0 + rad + 2))
        x0, x1 = max(0, int(nx0 - rad - 1)), min(n2, int(nx0 + rad + 2))
        sub_y, sub_x = np.mgrid[y0:y1, x0:x1]
        nuc = ((sub_x - nx0) ** 2 + (sub_y - ny0) ** 2) <= rad**2
        wsi[y0:y1, x0:x1][nuc] = [95.0, 50.0, 145.0]
    wsi += rng_wsi.normal(0.0, 5.0, size=wsi.shape)
    records.append(_save_npy(root, 15, dom, "med_wsi_patch_rgb_uint8", np.clip(wsi, 0, 255).astype(np.uint8), tags=["2d", "medical", "wsi", "rgb"]))

    return records


def generate_domain_datasets(
    output_dir: str | Path,
    profile: str = "small",
    seed: int = DEFAULT_SEED,
    samples_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Generates all 15 domain dataset categories under output_dir/domains/."""
    base_dir = Path(output_dir)
    domains_root = base_dir / "domains"
    domains_root.mkdir(parents=True, exist_ok=True)
    assets = Assets(samples_dir=Path(samples_dir) if samples_dir else None)

    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    records.extend(_gen_01_noise(domains_root, profile, seed))
    records.extend(_gen_02_spectral(domains_root, profile, seed))
    records.extend(_gen_03_scientific(domains_root, profile, seed))
    records.extend(_gen_04_dem(domains_root, profile, seed))
    records.extend(_gen_05_geophysical(domains_root, profile, seed))
    records.extend(_gen_06_astronomy(domains_root, profile, seed))
    records.extend(_gen_07_ortho_sar(domains_root, profile, seed))
    records.extend(_gen_08_screenshots(domains_root, profile, seed, assets))
    records.extend(_gen_09_cgi(domains_root, profile, seed, assets))
    records.extend(_gen_10_sequences(domains_root, profile, seed))
    records.extend(_gen_11_cad(domains_root, profile, seed, assets))
    records.extend(_gen_12_maps(domains_root, profile, seed, assets))
    records.extend(_gen_13_vectors(domains_root, profile, seed))
    records.extend(_gen_14_hycom(domains_root, profile, seed))
    records.extend(_gen_15_medical(domains_root, profile, seed))

    meta = {
        "profile": profile,
        "seed": seed,
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "categories_count": len({r["category_num"] for r in records}),
        "datasets_count": len(records),
        "datasets": records,
    }
    (domains_root / "domains_manifest.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return records


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Generate all 15 domain dataset categories.")
    parser.add_argument("--output_dir", required=True, help="Corpus root output directory.")
    parser.add_argument("--profile", choices=("small", "full"), default="small")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--samples_dir", default=None)
    args = parser.parse_args(argv)
    recs = generate_domain_datasets(args.output_dir, profile=args.profile, seed=args.seed, samples_dir=args.samples_dir)
    total_mb = sum(r["bytes"] for r in recs) / (1024 * 1024)
    print(json.dumps({"datasets": len(recs), "categories": len({r["category_num"] for r in recs}), "total_mb": round(total_mb, 2)}, indent=2))


if __name__ == "__main__":
    main()
