"""Unit tests for bench/metrics/ (math, HVS, domain scientific, and complexity)."""

from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np
import pytest

from bench.metrics.complexity import (
    ComplexityRecord,
    analyze_cyclomatic_complexity,
    collect_installed_codec_census,
    count_loc_by_language,
    count_shared_lib_deps,
    count_spec_pages,
    find_module_shared_object,
    measure_source_complexity,
    write_complexity_census_csv,
)
from bench.metrics.domain_metrics import (
    compute_astro_metrics,
    compute_cad_metrics,
    compute_dem_metrics,
    compute_domain_metrics,
    compute_hycom_metrics,
    compute_hyperspectral_metrics,
    compute_medical_metrics,
    compute_sar_metrics,
)
from bench.metrics.hvs_metrics import (
    compute_hvs_metrics,
    compute_sequence_temporal_metric,
    hvs_vs_science_rank_correlation,
)
from bench.metrics.math_metrics import (
    compute_math_metrics,
    compute_ulp_errors,
    shannon_entropy_bpp,
)


def test_math_metrics_exact_perturbation() -> None:
    ref = np.full((64, 64), 100, dtype=np.uint8)
    test = ref.copy()
    test[0, 0] = 104  # single pixel +4 error
    m = compute_math_metrics(ref, test, data_range=255.0)
    assert m["linf"] == pytest.approx(4.0)
    assert m["mae"] == pytest.approx(4.0 / 4096.0)
    assert m["mse"] == pytest.approx(16.0 / 4096.0)
    assert m["rmse"] == pytest.approx(4.0 / 64.0)
    assert m["bias"] == pytest.approx(4.0 / 4096.0)
    expected_psnr = 10.0 * math.log10((255.0**2) / (16.0 / 4096.0))
    assert m["psnr"] == pytest.approx(expected_psnr, rel=1e-6)
    assert m["shannon_entropy_bpp"] == pytest.approx(0.0)
    assert m["psd_err"] > 0.0


def test_math_metrics_ulp_and_entropy() -> None:
    a = np.array([1.0, 2.0, -0.0, 100.0], dtype=np.float32)
    b = np.array([np.nextafter(np.float32(1.0), np.float32(2.0)), 2.0, 0.0, 100.0], dtype=np.float32)
    max_ulp, mean_ulp = compute_ulp_errors(a, b)
    assert max_ulp == pytest.approx(1.0)
    assert mean_ulp == pytest.approx(0.25)

    # Four equiprobable symbols -> exactly 2.0 bits/symbol
    syms = np.array([0, 1, 2, 3] * 100, dtype=np.uint8)
    assert shannon_entropy_bpp(syms) == pytest.approx(2.0, abs=1e-9)

    # Float64 ULP check & NaN preservation
    f64_a = np.array([1.0, np.nan], dtype=np.float64)
    f64_b = np.array([np.nextafter(1.0, 2.0), np.nan], dtype=np.float64)
    u_max, _ = compute_ulp_errors(f64_a, f64_b)
    assert u_max == pytest.approx(1.0)


def test_hvs_metrics_ordering_and_graceful_hooks() -> None:
    yy, xx = np.mgrid[0:64, 0:64]
    ref = np.stack(
        [
            ((yy * 4) % 256).astype(np.uint8),
            ((xx * 4) % 256).astype(np.uint8),
            (((yy + xx) * 2) % 256).astype(np.uint8),
        ],
        axis=-1,
    )
    mild = np.clip(ref.astype(np.int16) + 2, 0, 255).astype(np.uint8)
    heavy = np.clip(ref.astype(np.int16) + 40, 0, 255).astype(np.uint8)

    h_id = compute_hvs_metrics(ref, ref, enable_external=False)
    h_mild = compute_hvs_metrics(ref, mild, enable_external=False)
    h_heavy = compute_hvs_metrics(ref, heavy, enable_external=False)

    assert h_id["ssim"] == pytest.approx(1.0, abs=1e-6)
    assert h_id["ms_ssim"] == pytest.approx(1.0, abs=1e-5)
    assert h_id["delta_e2000"] == pytest.approx(0.0, abs=1e-6)
    assert h_id["flip"] == pytest.approx(0.0, abs=1e-6)
    assert h_mild["ssim"] > h_heavy["ssim"]
    assert h_mild["vif"] > h_heavy["vif"]
    assert h_mild["delta_e2000"] < h_heavy["delta_e2000"]
    assert h_mild["flip"] < h_heavy["flip"]

    # External optional hooks return float or None cleanly without crashing
    h_ext = compute_hvs_metrics(ref, mild, enable_external=True)
    for k in ("butteraugli", "ssimulacra2", "vmaf", "lpips"):
        assert h_ext[k] is None or isinstance(h_ext[k], float)

    # Sequence temporal metric
    seq_ref = np.stack([ref + i for i in range(6)], axis=0).astype(np.uint8)
    seq_pert = seq_ref.copy()
    seq_pert[1::2] = np.clip(seq_pert[1::2].astype(np.int16) + 10, 0, 255).astype(np.uint8)
    seq_m = compute_sequence_temporal_metric(seq_ref, seq_pert)
    assert seq_m["temporal_diff_mae"] > 0.0
    assert 0.0 < seq_m["mean_frame_ssim"] < 1.0

    # Rank correlation helper
    corr = hvs_vs_science_rank_correlation([0.99, 0.90, 0.70], [0.1, 0.5, 2.0])
    assert corr["spearman_rho"] == pytest.approx(-1.0)
    assert corr["kendall_tau"] == pytest.approx(-1.0)


def test_domain_metrics_all_seven_domains() -> None:
    # 1. DEM: planar tilted surface with exact known slope + valley for D8 flow
    yy, xx = np.mgrid[0:64, 0:64].astype(np.float64)
    dem_ref = 100.0 + 0.5 * yy + 0.2 * np.abs(xx - 32.0)
    dem_ref[0, 0] = -9999.0
    dem_pert = dem_ref.copy()
    dem_pert[1:, 1:] += 0.3 * np.sin(xx[1:, 1:])
    dem_id = compute_dem_metrics(dem_ref, dem_ref, nodata=-9999.0)
    dem_err = compute_dem_metrics(dem_ref, dem_pert, nodata=-9999.0)
    assert dem_id["slope_rmse_deg"] == pytest.approx(0.0, abs=1e-9)
    assert dem_id["flow_stream_dice"] == pytest.approx(1.0)
    assert dem_err["slope_rmse_deg"] > 0.0
    assert dem_err["tpi_rmse"] > 0.0

    # 2. Hyperspectral: known angle rotation
    cube_r = np.ones((32, 32, 6), dtype=np.float64)
    cube_r[..., 3] = 3.0  # NIR
    cube_t = cube_r.copy()
    cube_t[..., 3] = 1.5
    hs = compute_hyperspectral_metrics(cube_r, cube_t, red_band=2, nir_band=3)
    assert hs["sam_deg"] > 1.0
    assert hs["sid"] > 0.0
    assert hs["ndvi_drift_mae"] > 0.1

    # 3. SAR complex I/Q
    rng = np.random.default_rng(42)
    sar_r = (rng.normal(size=(64, 64)) + 1j * rng.normal(size=(64, 64))).astype(np.complex64)
    sar_t = sar_r * np.exp(1j * 0.25)
    sar_m = compute_sar_metrics(sar_r, sar_t)
    assert sar_m["phase_coherence"] == pytest.approx(1.0, abs=1e-5)
    assert sar_m["phase_mae_rad"] == pytest.approx(0.25, abs=1e-4)

    # 4. HYCOM ocean flow with NaN land mask
    u_r = np.sin(xx / 8.0) * np.cos(yy / 8.0)
    v_r = -np.cos(xx / 8.0) * np.sin(yy / 8.0)
    u_r[:8, :8] = np.nan
    v_r[:8, :8] = np.nan
    hy_id = compute_hycom_metrics(u_r, v_r, u_r, v_r)
    assert hy_id["land_mask_exact"] == 1.0
    assert hy_id["divergence_rmse"] == pytest.approx(0.0)
    assert hy_id["ke_rel_err"] == pytest.approx(0.0)

    # 5. Astronomy point source aperture photometry
    star_r = np.full((64, 64), 10.0, dtype=np.float64)
    star_r += 1000.0 * np.exp(-((yy - 30.0) ** 2 + (xx - 30.0) ** 2) / 4.0)
    star_t = np.full((64, 64), 10.0, dtype=np.float64)
    star_t += 900.0 * np.exp(-((yy - 30.5) ** 2 + (xx - 30.0) ** 2) / 4.0)
    astro = compute_astro_metrics(star_r, star_t)
    assert astro["aperture_flux_rel_err"] == pytest.approx(0.1, abs=0.02)
    assert astro["centroid_err_px"] == pytest.approx(0.5, abs=0.05)

    # 6. Medical HU & Dice
    ct_r = np.full((64, 64), -800.0, dtype=np.int16)
    ct_r[20:40, 20:40] = 600
    ct_t = ct_r.copy()
    ct_t[20:40, 20:40] = 580
    med = compute_medical_metrics(ct_r, ct_t)
    assert med["hu_linf"] == pytest.approx(20.0)
    assert med["threshold_dice"] == pytest.approx(1.0)

    # 7. CAD edge Hausdorff shifted by 2 pixels
    cad_r = np.zeros((64, 64), dtype=bool)
    cad_r[20, 10:50] = True
    cad_t = np.zeros((64, 64), dtype=bool)
    cad_t[22, 10:50] = True
    cad = compute_cad_metrics(cad_r, cad_t)
    assert cad["edge_hausdorff_px"] == pytest.approx(2.0)

    # Unified dispatcher
    disp = compute_domain_metrics("elevation_dem", dem_ref, dem_pert, nodata=-9999.0)
    assert disp["domain_metric_name"] == "slope_rmse_deg"


def test_complexity_metrics(tmp_path: Path) -> None:
    c_file = tmp_path / "mini.c"
    c_file.write_text(
        "// comment\nint foo(int x) {\n  if (x > 0) { return x + 1; }\n  return 0;\n}\n",
        encoding="utf-8",
    )
    spec_txt = tmp_path / "spec.txt"
    spec_txt.write_text("Page 1\fPage 2\fPage 3", encoding="utf-8")

    loc = count_loc_by_language(tmp_path)
    assert loc["C"] == 4

    cyc = analyze_cyclomatic_complexity(tmp_path)
    assert cyc["function_count"] == 1
    assert cyc["cyclomatic_max"] >= 2

    assert count_spec_pages(spec_txt) == 3

    so_path = find_module_shared_object("imagecodecs._zstd")
    assert so_path is not None
    dep_cnt, dep_names = count_shared_lib_deps(so_path)
    assert dep_cnt >= 1
    assert len(dep_names) == dep_cnt

    rec = measure_source_complexity(
        "MINI", "mini_lib", "0.1", tmp_path, binary_or_so=so_path, spec_path=spec_txt
    )
    assert isinstance(rec, ComplexityRecord)
    assert rec.c_cpp_rust_loc == 4
    assert rec.spec_pages == 3

    census = collect_installed_codec_census()
    assert len(census) >= 10
    csv_path = write_complexity_census_csv([rec], tmp_path / "complexity_census.csv")
    with csv_path.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1
    assert rows[0]["codec"] == "MINI"


def test_hvs_nan_sanitization_and_optical_sar_routing() -> None:
    ref = np.linspace(1.0, 50.0, 64 * 64, dtype=np.float32).reshape(64, 64)
    ref[:10, :10] = np.nan
    test = ref.copy()
    test[10:, 10:] += np.float32(0.5)
    h = compute_hvs_metrics(ref, test, enable_external=False)
    for k in ("ssim", "ms_ssim", "vif", "delta_e2000", "flip"):
        assert np.isfinite(h[k]), f"HVS metric {k} returned non-finite on NaN-masked input: {h[k]}"

    rgb_u8 = np.zeros((32, 32, 3), dtype=np.uint8)
    d_res = compute_domain_metrics("07_ortho_oblique_sar", rgb_u8, rgb_u8)
    assert d_res["domain_metric_name"] != "phase_coherence_err"
