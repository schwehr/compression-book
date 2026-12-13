"""Tests for bench/corpus/ generators, provenance, contracts, and --profile=small bounds."""

from __future__ import annotations

import json
import math
import time
from pathlib import Path

import numpy as np
from osgeo import gdal

from bench.corpus import (
    DEFAULT_SEED,
    DOMAIN_CATEGORIES,
    PANELS,
    build_corpus_manifest,
    ensure_corpus,
    fetch_open_samples,
    generate_domain_datasets,
    generate_synthetic_grid,
    load_dataset_array,
    verify_corpus_manifest,
)
from bench.corpus.make_synthetic_grid import ORIGINAL_ROWS, ROWS, Layout

gdal.UseExceptions()


def test_panel_registry_and_layout() -> None:
    orig_panels = [p for p in PANELS.values() if p.row < ORIGINAL_ROWS]
    ext_panels = [p for p in PANELS.values() if p.row >= ORIGINAL_ROWS]
    assert len(orig_panels) == 83
    assert len(ext_panels) == 18
    assert len(PANELS) == 101

    small_layout = Layout(panel_px=256, guard_px=100, margin_px=100, columns=6, rows=ROWS)
    full_layout = Layout(panel_px=1024, guard_px=100, margin_px=100, columns=6, rows=ROWS)
    small_layout.validate()
    full_layout.validate()
    assert small_layout.width % 32 == 0 and small_layout.height % 32 == 0
    assert full_layout.width % 32 == 0 and full_layout.height % 32 == 0


def test_synthetic_grid_determinism_guards_and_nodata(tmp_path: Path) -> None:
    out_a = tmp_path / "grid_a"
    out_b = tmp_path / "grid_b"

    m_a = generate_synthetic_grid(
        out_a,
        profile="small",
        seed=DEFAULT_SEED,
        dtypes=("uint8", "int16", "float32", "float64", "complex64", "uint8_rgb", "uint16_spectral"),
    )
    m_b = generate_synthetic_grid(
        out_b,
        profile="small",
        seed=DEFAULT_SEED,
        dtypes=("uint8", "int16", "float32", "float64", "complex64", "uint8_rgb", "uint16_spectral"),
    )

    assert m_a["grid"]["panel_count"] == 101
    assert m_a["grid"]["original_panel_count"] == 83
    assert m_a["grid"]["extended_panel_count"] == 18

    for key in m_a["files"]:
        assert m_a["files"][key]["sha256"] == m_b["files"][key]["sha256"], f"Non-deterministic {key}"

    # Verify guard isolation and NoData contracts on int16 and float32
    ds_i16 = gdal.Open(str(out_a / "example_grid_int16.tif"))
    ds_f32 = gdal.Open(str(out_a / "example_grid_float32.tif"))
    ds_u8 = gdal.Open(str(out_a / "example_grid_uint8.tif"))
    try:
        assert ds_i16.GetRasterBand(1).GetNoDataValue() == -9999.0
        assert math.isnan(ds_f32.GetRasterBand(1).GetNoDataValue())
        assert ds_u8.GetRasterBand(1).GetNoDataValue() == 255.0

        arr_i16 = ds_i16.GetRasterBand(1).ReadAsArray()
        arr_f32 = ds_f32.GetRasterBand(1).ReadAsArray()
        arr_u8 = ds_u8.GetRasterBand(1).ReadAsArray()
    finally:
        ds_i16 = None
        ds_f32 = None
        ds_u8 = None

    panel_mask = np.zeros(arr_i16.shape, dtype=bool)
    nodata_row_mask = np.zeros(arr_i16.shape, dtype=bool)
    for p in m_a["panels"]:
        x, y, w, h = p["x"], p["y"], p["width"], p["height"]
        panel_mask[y : y + h, x : x + w] = True
        if p["uses_nodata"]:
            nodata_row_mask[y : y + h, x : x + w] = True

    # Guard pixels outside all panels must be strictly guard_value (0)
    assert np.all(arr_i16[~panel_mask] == 0)
    assert np.all(arr_f32[~panel_mask] == 0.0)
    assert np.all(arr_u8[~panel_mask] == 0)

    # NoData contracts: -9999 / NaN / 255 present ONLY inside Row 13
    assert np.any(arr_i16[nodata_row_mask] == -9999)
    assert not np.any(arr_i16[~nodata_row_mask] == -9999)
    assert np.any(np.isnan(arr_f32[nodata_row_mask]))
    assert not np.any(np.isnan(arr_f32[~nodata_row_mask]))
    assert np.any(arr_u8[nodata_row_mask] == 255)
    assert not np.any(arr_u8[~nodata_row_mask] == 255)

    # IEEE-754 subnormal panel preserves subnormals in float64
    ds_f64 = gdal.Open(str(out_a / "example_grid_float64.tif"))
    try:
        sub_p = next(p for p in m_a["panels"] if p["id"] == "quant_ieee754_subnormal")
        sub_arr = ds_f64.GetRasterBand(1).ReadAsArray(sub_p["x"], sub_p["y"], sub_p["width"], sub_p["height"])
    finally:
        ds_f64 = None
    assert np.any((sub_arr > 0.0) & (sub_arr < 1e-308))
    assert np.any(np.signbit(sub_arr) & (sub_arr == 0.0))


def test_domain_datasets_15_categories_and_contracts(tmp_path: Path) -> None:
    recs = generate_domain_datasets(tmp_path, profile="small", seed=DEFAULT_SEED)
    cats = sorted({r["category_num"] for r in recs})
    assert cats == [c[0] for c in DOMAIN_CATEGORIES]
    assert len(cats) == 15

    # Check determinism on a second run
    tmp_b = tmp_path / "run_b"
    recs_b = generate_domain_datasets(tmp_b, profile="small", seed=DEFAULT_SEED)
    assert [(r["dataset_id"], r["sha256"]) for r in recs] == [(r["dataset_id"], r["sha256"]) for r in recs_b]

    by_id = {r["dataset_id"]: r for r in recs}

    # Check all 5 CGI modes
    for cgi_id in ("cgi_gouraud_rgb_uint8", "cgi_phong_rgb_uint8", "cgi_raytraced_hdr_float32", "cgi_radiosity_rgb_uint8", "cgi_game_hud_rgb_uint8"):
        assert cgi_id in by_id

    # Check DEM NoData contracts
    srtm = np.load(by_id["dem_srtm_terrain_int16"]["abs_path"])
    assert np.any(srtm == -9999)
    lidar = np.load(by_id["dem_lidar_dsm_float32"]["abs_path"])
    assert np.any(np.isnan(lidar))

    # Check HYCOM 4D masked ocean fields
    hycom_u = np.load(by_id["hycom_u_4d_float32"]["abs_path"])
    assert hycom_u.ndim == 4
    assert np.any(np.isnan(hycom_u))
    assert np.any(np.isfinite(hycom_u))

    # Check temporal correlation ordering rho in {0.99, 0.8, 0.3, 0.0}
    rhos = []
    for seq_id in ("seq_rho_099_uint8", "seq_rho_080_uint8", "seq_rho_030_uint8", "seq_rho_000_uint8"):
        arr = np.load(by_id[seq_id]["abs_path"]).astype(np.float64)
        lag1 = float(np.mean([np.corrcoef(arr[t].ravel(), arr[t + 1].ravel())[0, 1] for t in range(arr.shape[0] - 1)]))
        rhos.append(lag1)
    assert rhos[0] > 0.95
    assert rhos[0] > rhos[1] > rhos[2] > rhos[3]
    assert abs(rhos[3]) < 0.15


def test_open_samples_and_provenance(tmp_path: Path) -> None:
    repo_samples = Path("data/samples")
    repo_prov = Path("data/PROVENANCE.md")
    assert repo_samples.exists() and repo_prov.exists()

    total_bytes = sum(p.stat().st_size for p in repo_samples.iterdir() if p.is_file())
    assert 0 < total_bytes < 10 * 1024 * 1024

    prov_text = repo_prov.read_text(encoding="utf-8")
    for p in repo_samples.iterdir():
        if p.is_file() and not p.name.startswith("."):
            assert p.name in prov_text

    # Also test offline fetch_open_samples execution in tmp_path
    out_samples = tmp_path / "samples"
    out_prov = tmp_path / "PROVENANCE.md"
    entries = fetch_open_samples(out_samples, out_prov, online=False, seed=DEFAULT_SEED)
    assert len(entries) >= 8
    assert out_prov.exists()


def test_end_to_end_small_profile_speed_disk_and_manifest(tmp_path: Path) -> None:
    t0 = time.perf_counter()
    manifest = ensure_corpus(tmp_path, profile="small", seed=DEFAULT_SEED, samples_dir="data/samples", force=True)
    elapsed = time.perf_counter() - t0

    assert elapsed < 60.0, f"--profile=small took too long: {elapsed:.2f}s"
    assert manifest["total_bytes"] < 150 * 1024 * 1024, f"Corpus too large: {manifest['total_bytes']}"
    assert manifest["all_15_categories_present"] is True

    mpath = tmp_path / "corpus_manifest.json"
    assert verify_corpus_manifest(mpath) == []

    # Verify load_dataset_array works on both .tif and .npy entries
    u8_entry = next(d for d in manifest["datasets"] if d["dataset_id"] == "example_grid_uint8")
    u8_arr = load_dataset_array(u8_entry)
    assert u8_arr.dtype == np.uint8 and list(u8_arr.shape) == u8_entry["shape"]

    ct_entry = next(d for d in manifest["datasets"] if d["dataset_id"] == "med_ct_hu_3d_int16")
    ct_arr = load_dataset_array(ct_entry)
    assert ct_arr.dtype == np.int16 and list(ct_arr.shape) == ct_entry["shape"]

    # Tampering a file must fail manifest verification
    target = Path(ct_entry["abs_path"])
    raw = bytearray(target.read_bytes())
    raw[-1] ^= 0xFF
    target.write_bytes(bytes(raw))
    errs = verify_corpus_manifest(mpath)
    assert any("SHA-256 mismatch" in e for e in errs)

    # Rebuild manifest picks up new checksum cleanly
    manifest_rebuilt = build_corpus_manifest(tmp_path, profile="small", seed=DEFAULT_SEED)
    assert json.loads(mpath.read_text(encoding="utf-8"))["dataset_count"] == manifest_rebuilt["dataset_count"]
    assert verify_corpus_manifest(mpath) == []
