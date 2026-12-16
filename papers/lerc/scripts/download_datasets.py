"""Download and stage 8 real-world multi-sensor 2048x2048 float32 GeoTIFF datasets.

Covers four distinct sensor modalities across contrasting terrestrial and
underwater Earth environments:
  1. Satellite stereo topography (Google GEM-15 v1.1.0 DTM & DSM)
  2. Topographic lidar (USGS 3DEP 1 m alpine Rockies & coastal delta plain)
  3. Bathymetric / topobathy lidar (NOAA Digital Coast FL Keys coral reef & Maine fjord)
  4. Hydrographic & deep-ocean sonar (NOAA BlueTopo continental slope & GMRT Monterey Canyon)

All outputs are stored in gitignored `data/raw/lerc_paper/`, and full metadata +
SHA-256 provenance are written to `papers/lerc/results/dataset_manifest.json`.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import requests
from osgeo import gdal, osr

gdal.UseExceptions()

ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = ROOT / "data" / "raw" / "lerc_paper"
RESULTS_DIR = ROOT / "papers" / "lerc" / "results"
MANIFEST_PATH = RESULTS_DIR / "dataset_manifest.json"

TILE_SIZE = 2048

DATASETS: list[dict[str, Any]] = [
    {
        "dataset_id": "gem15_sonora_dtm",
        "title": "GEM-15 Bare-Earth DTM — Sonoran Sky Islands, Mexico/Arizona",
        "modality": "satellite_topography",
        "environment": "land",
        "location": "Sonora, Mexico (30.8N, 110.7W)",
        "source_program": "Google Research GEM-15 v1.1.0 (optical stereo DTM)",
        "source_url": "https://storage.googleapis.com/climate-and-sustainability/gem-15_v1.1.0/p30_m120/wm111s30/dtm/zall/mosaic.tif",
        "license": "CC-BY-4.0",
        "mode": "vsicurl_best",
        "prefer_mid_valid": False,
        "offset": [1536, 1024],
    },
    {
        "dataset_id": "gem15_alps_dsm",
        "title": "GEM-15 Surface Model DSM — Tyrolean/Oetztal Alps, Austria/Italy",
        "modality": "satellite_topography",
        "environment": "land",
        "location": "Tyrolean Alps, Austria/Italy (46.7N, 10.8E)",
        "source_program": "Google Research GEM-15 v1.1.0 (optical stereo DSM)",
        "source_url": "https://storage.googleapis.com/climate-and-sustainability/gem-15_v1.1.0/p40_p10/w10s46/dsm/zall/mosaic.tif",
        "license": "CC-BY-4.0",
        "mode": "vsicurl_best",
        "prefer_mid_valid": False,
        "offset": [3584, 1920],
    },
    {
        "dataset_id": "lidar_topo_rockies",
        "title": "USGS 3DEP 1 m Topographic lidar — San Juan Mountains, Colorado",
        "modality": "lidar_topography",
        "environment": "land",
        "location": "San Juan NF, Colorado, USA (37.8N, 107.8W)",
        "source_program": "USGS 3DEP 1-Meter DEM (CO_SanJuan_NF_2017)",
        "source_url": "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/CO_SanJuan_NF_2017/TIFF/USGS_one_meter_x25y419_CO_SanJuan_NF_2017.tif",
        "license": "Public Domain (U.S. Government Work)",
        "mode": "vsicurl_best",
        "prefer_mid_valid": False,
        "offset": [4096, 4096],
    },
    {
        "dataset_id": "lidar_topo_delta",
        "title": "USGS 3DEP 1 m Topographic lidar — Atchafalaya / Mississippi Delta Plain, Louisiana",
        "modality": "lidar_topography",
        "environment": "land",
        "location": "Greater New Orleans / Atchafalaya, Louisiana, USA (30.2N, 91.5W)",
        "source_program": "USGS 3DEP 1-Meter DEM (LA_2021GreaterNewOrleans_C22)",
        "source_url": "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/LA_2021GreaterNewOrleans_C22/TIFF/USGS_1M_15_x64y336_LA_2021GreaterNewOrleans_C22.tif",
        "license": "Public Domain (U.S. Government Work)",
        "mode": "vsicurl_best",
        "prefer_mid_valid": False,
        "offset": None,
    },
    {
        "dataset_id": "lidar_bathy_coral_reef",
        "title": "NOAA Topobathy lidar — Florida Keys Outer Coral Reef Tract",
        "modality": "lidar_bathymetry",
        "environment": "underwater",
        "location": "Lower Florida Keys Outer Reef, USA (24.5N, 81.6W)",
        "source_program": "NOAA NGS Topobathy lidar (NGS_FL_keys_outer_reef_block1_2016_6365)",
        "source_url": "https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/dem/NGS_FL_keys_outer_reef_block1_2016_6365/keys_block1_mosaic.tif",
        "license": "Public Domain (U.S. Government Work)",
        "mode": "vsicurl_best",
        "prefer_mid_valid": True,
        "offset": [32406, 41343],
    },
    {
        "dataset_id": "lidar_bathy_maine_coast",
        "title": "NOAA Topobathy RIEGL lidar — Blue Hill Bay Rocky Coast, Maine",
        "modality": "lidar_bathymetry",
        "environment": "underwater",
        "location": "Blue Hill Bay, Maine, USA (44.3N, 68.5W)",
        "source_program": "NOAA NGS Topobathy lidar (ME_Blue_Hill_Bay_RIEGL_DEM_2017_8527)",
        "source_url": "https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/dem/ME_Blue_Hill_Bay_RIEGL_DEM_2017_8527/rielg_dtm.tif",
        "license": "Public Domain (U.S. Government Work)",
        "mode": "vsicurl_best",
        "prefer_mid_valid": True,
        "offset": [481, 4529],
    },
    {
        "dataset_id": "sonar_slope_bluetopo",
        "title": "NOAA BlueTopo Multibeam Bathymetry (+ Uncertainty) — Blake Plateau Atlantic Margin",
        "modality": "sonar_bathymetry",
        "environment": "underwater",
        "location": "Blake Plateau, Western Atlantic Margin (31.7N, 79.4W)",
        "source_program": "NOAA OCS BlueTopo National Bathymetric Source (BC26526R)",
        "source_url": "https://noaa-ocs-nationalbathymetry-pds.s3.amazonaws.com/BlueTopo/BC26526R/BlueTopo_BC26526R_20261127.tiff",
        "license": "Public Domain (U.S. Government Work)",
        "mode": "vsicurl_best",
        "prefer_mid_valid": False,
        "offset": None,
        "keep_band2_uncertainty": True,
    },
    {
        "dataset_id": "sonar_deep_monterey_gmrt",
        "title": "GMRT Multibeam Sonar Bathymetry — Monterey Submarine Canyon & Margin",
        "modality": "sonar_bathymetry",
        "environment": "underwater",
        "location": "Monterey Submarine Canyon, Eastern Pacific (36.5N, 122.5W)",
        "source_program": "Global Multi-Resolution Topography (GMRT GridServer high/max synthesis)",
        "source_url": "https://www.gmrt.org/services/GridServer?minlongitude=-123.1&maxlongitude=-121.8&minlatitude=36.0&maxlatitude=37.1&format=geotiff&resolution=max&layer=topo",
        "license": "CC-BY-4.0 / Open Scientific Archive (MGDS/LDEO)",
        "mode": "http_download",
        "prefer_mid_valid": False,
        "offset": [160, 220],
    },
]


def _valid_mask(arr: np.ndarray, nodata: float | None) -> np.ndarray:
    mask = np.isfinite(arr)
    if nodata is not None and not np.isnan(nodata):
        mask &= arr != np.float32(nodata)
    # Guard sentinels outside physical Earth elevations (-12000 m .. +10000 m)
    mask &= (arr > -12000.0) & (arr < 10000.0)
    return mask


def _find_best_offset(ds: gdal.Dataset, prefer_mid_valid: bool) -> tuple[int, int]:
    w, h = ds.RasterXSize, ds.RasterYSize
    b = ds.GetRasterBand(1)
    nd = b.GetNoDataValue()
    sw, sh = min(256, w), min(256, h)
    ov = b.ReadAsArray(0, 0, w, h, sw, sh).astype(np.float32)
    v = _valid_mask(ov, nd)
    bw = max(1, int(round(TILE_SIZE / w * sw)))
    bh = max(1, int(round(TILE_SIZE / h * sh)))
    best_score = -1.0
    best_xy = (0, 0)
    step_y = max(1, bh // 4)
    step_x = max(1, bw // 4)
    for y in range(0, sh - bh + 1, step_y):
        for x in range(0, sw - bw + 1, step_x):
            patch = ov[y : y + bh, x : x + bw]
            pv = v[y : y + bh, x : x + bw]
            vf = float(np.mean(pv))
            if vf < 0.35:
                continue
            std = float(np.std(patch[pv])) if np.sum(pv) > 10 else 0.0
            if prefer_mid_valid:
                score = (1.0 - abs(vf - 0.65)) * (std + 1.0)
            else:
                score = (vf**2) * (np.log1p(std) + 1.0)
            if score > best_score:
                best_score = score
                rx = min(w - TILE_SIZE, int(x / sw * w))
                ry = min(h - TILE_SIZE, int(y / sh * h))
                best_xy = (rx, ry)
    return best_xy


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _compute_stats(arr: np.ndarray, valid: np.ndarray, gt: tuple[float, ...], srs_wkt: str) -> dict[str, Any]:
    vals = arr[valid].astype(np.float64)
    srs = osr.SpatialReference(wkt=srs_wkt)
    is_geo = bool(srs.IsGeographic())
    dx = abs(gt[1])
    dy = abs(gt[5])
    if is_geo:
        # Approximate meter spacing at center latitude
        lat_mid = gt[3] + (TILE_SIZE / 2.0) * gt[5]
        dx_m = dx * 111_320.0 * float(np.cos(np.deg2rad(lat_mid)))
        dy_m = dy * 110_574.0
    else:
        dx_m, dy_m = dx, dy

    gx = (arr[:, 1:] - arr[:, :-1]) / dx_m
    gy = (arr[1:, :] - arr[:-1, :]) / dy_m
    vx = valid[:, 1:] & valid[:, :-1]
    vy = valid[1:, :] & valid[:-1, :]
    vc = vx[:-1, :] & vy[:, :-1]
    slope_deg = np.rad2deg(np.arctan(np.hypot(gx[:-1, :][vc], gy[:, :-1][vc])))

    return {
        "valid_pixels": int(np.sum(valid)),
        "total_pixels": int(arr.size),
        "valid_fraction": round(float(np.mean(valid)), 6),
        "nodata_fraction": round(float(1.0 - np.mean(valid)), 6),
        "approx_pixel_size_m": [round(dx_m, 3), round(dy_m, 3)],
        "z_min_m": round(float(np.min(vals)), 4),
        "z_p05_m": round(float(np.percentile(vals, 5)), 4),
        "z_median_m": round(float(np.median(vals)), 4),
        "z_p95_m": round(float(np.percentile(vals, 95)), 4),
        "z_max_m": round(float(np.max(vals)), 4),
        "z_mean_m": round(float(np.mean(vals)), 4),
        "z_std_m": round(float(np.std(vals)), 4),
        "median_slope_deg": round(float(np.median(slope_deg)), 3),
        "p95_slope_deg": round(float(np.percentile(slope_deg, 95)), 3),
    }


def _wgs84_bbox(gt: tuple[float, ...], w: int, h: int, srs_wkt: str) -> list[float]:
    srs = osr.SpatialReference(wkt=srs_wkt)
    srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    wgs = osr.SpatialReference()
    wgs.ImportFromEPSG(4326)
    wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    ct = osr.CoordinateTransformation(srs, wgs)
    xs = [gt[0], gt[0] + w * gt[1]]
    ys = [gt[3] + h * gt[5], gt[3]]
    corners = [ct.TransformPoint(x, y) for x in xs for y in ys]
    lons = [c[0] for c in corners]
    lats = [c[1] for c in corners]
    return [round(min(lons), 4), round(min(lats), 4), round(max(lons), 4), round(max(lats), 4)]


def stage_all() -> dict[str, Any]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    records: list[dict[str, Any]] = []
    for spec in DATASETS:
        did = spec["dataset_id"]
        out_tif = RAW_DIR / f"{did}.tif"
        src_path = spec["source_url"]

        if spec["mode"] == "http_download":
            raw_full = RAW_DIR / f"{did}_source.tif"
            if not raw_full.exists():
                print(f"Downloading full source for {did}...")
                resp = requests.get(src_path, timeout=120)
                resp.raise_for_status()
                raw_full.write_bytes(resp.content)
            open_path = str(raw_full)
        else:
            open_path = "/vsicurl/" + src_path

        print(f"Processing {did} ...")
        ds = gdal.Open(open_path)
        if spec["offset"] is None:
            ox, oy = _find_best_offset(ds, spec["prefer_mid_valid"])
        else:
            ox, oy = int(spec["offset"][0]), int(spec["offset"][1])

        b1 = ds.GetRasterBand(1)
        native_nd = b1.GetNoDataValue()
        arr = b1.ReadAsArray(ox, oy, TILE_SIZE, TILE_SIZE).astype(np.float32)
        valid = _valid_mask(arr, native_nd)

        # If a manual offset still landed in low coverage, refine automatically
        if float(np.mean(valid)) < 0.35:
            ox, oy = _find_best_offset(ds, spec["prefer_mid_valid"])
            arr = b1.ReadAsArray(ox, oy, TILE_SIZE, TILE_SIZE).astype(np.float32)
            valid = _valid_mask(arr, native_nd)

        # Store uncompressed float32 GeoTIFF with canonical NaN nodata cleanly isolated
        # so downstream LERC/ZSTD/ZFP/SZ3 runs observe exact original floats on valid cells.
        out_arr = np.where(valid, arr, np.float32(np.nan))
        gt = list(ds.GetGeoTransform())
        sub_gt = (
            gt[0] + ox * gt[1],
            gt[1],
            0.0,
            gt[3] + oy * gt[5],
            0.0,
            gt[5],
        )
        srs_wkt = ds.GetProjection()
        srs = osr.SpatialReference(wkt=srs_wkt)
        epsg = srs.GetAuthorityCode(None) or srs.GetName()

        nbands = 2 if spec.get("keep_band2_uncertainty") and ds.RasterCount >= 2 else 1
        drv = gdal.GetDriverByName("GTiff")
        ods = drv.Create(str(out_tif), TILE_SIZE, TILE_SIZE, nbands, gdal.GDT_Float32)
        ods.SetGeoTransform(sub_gt)
        ods.SetProjection(srs_wkt)
        ob1 = ods.GetRasterBand(1)
        ob1.SetNoDataValue(float("nan"))
        ob1.SetDescription("Elevation_m")
        ob1.WriteArray(out_arr)

        uncertainty_stats = None
        if nbands == 2:
            b2 = ds.GetRasterBand(2)
            u_arr = b2.ReadAsArray(ox, oy, TILE_SIZE, TILE_SIZE).astype(np.float32)
            u_valid = np.isfinite(u_arr) & (u_arr >= 0.0) & (u_arr < 1000.0)
            ob2 = ods.GetRasterBand(2)
            ob2.SetNoDataValue(float("nan"))
            ob2.SetDescription("Uncertainty_m")
            ob2.WriteArray(np.where(u_valid, u_arr, np.float32(np.nan)))
            uvals = u_arr[valid & u_valid]
            uncertainty_stats = {
                "unc_min_m": round(float(np.min(uvals)), 4),
                "unc_median_m": round(float(np.median(uvals)), 4),
                "unc_p95_m": round(float(np.percentile(uvals, 95)), 4),
                "unc_max_m": round(float(np.max(uvals)), 4),
            }

        ods.FlushCache()
        ods = None
        ds = None

        stats = _compute_stats(out_arr, valid, sub_gt, srs_wkt)
        bbox = _wgs84_bbox(sub_gt, TILE_SIZE, TILE_SIZE, srs_wkt)
        rec = {
            "dataset_id": did,
            "title": spec["title"],
            "modality": spec["modality"],
            "environment": spec["environment"],
            "location": spec["location"],
            "source_program": spec["source_program"],
            "source_url": spec["source_url"],
            "license": spec["license"],
            "local_path": str(out_tif.relative_to(ROOT)),
            "sha256": _sha256(out_tif),
            "shape": [TILE_SIZE, TILE_SIZE],
            "bands": nbands,
            "dtype": "float32",
            "native_nodata": "NaN" if (native_nd is None or np.isnan(native_nd)) else float(native_nd),
            "source_pixel_offset": [ox, oy],
            "crs": str(epsg),
            "wgs84_bbox": bbox,
            **stats,
        }
        if uncertainty_stats is not None:
            rec["uncertainty_stats"] = uncertainty_stats
        records.append(rec)
        print(
            f"  -> {did}: valid={stats['valid_fraction']:.1%}, "
            f"z=[{stats['z_min_m']}, {stats['z_max_m']}] m, "
            f"med_slope={stats['median_slope_deg']} deg, bbox={bbox}"
        )

    manifest = {
        "generated_at": dt.datetime.now(dt.UTC).isoformat(),
        "tile_dimensions": [TILE_SIZE, TILE_SIZE],
        "datasets": records,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote manifest: {MANIFEST_PATH}")
    return manifest


if __name__ == "__main__":
    stage_all()
