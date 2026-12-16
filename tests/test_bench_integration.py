"""Integration and unit tests for bench.harness and figures.make_figures."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from bench.harness.profiler import (
    can_measure_cpu_instructions,
    check_disk_preflight,
    measure_callable,
)
from bench.harness.runner import (
    BENCH_RESULTS_COLS,
    COMPLEXITY_CENSUS_COLS,
    CORRUPTION_MATRIX_COLS,
    DISTORTION_RESULTS_COLS,
    LANG_COMPARISON_COLS,
    RANDOM_ACCESS_COLS,
)
from figures.make_figures import generate_all_figures, render_diagnostic_diff_rgba


def test_profiler_measure_and_preflight(tmp_path: Path) -> None:
    def work(n: int) -> int:
        return sum(range(n))

    stats = measure_callable(work, 1000, warmup=1, repeats=3)
    assert stats.result == 499500
    assert stats.wall_s_med >= 0.0
    assert stats.wall_s_iqr >= 0.0
    assert stats.peak_rss_mb > 0.0
    assert isinstance(can_measure_cpu_instructions(), bool)

    check_disk_preflight(tmp_path, profile="small", force=False)


def test_diagnostic_diff_colors_and_figures(tmp_path: Path) -> None:
    orig = np.array([[0.0, 0.5], [1.0, np.nan]], dtype=np.float64)
    recon = np.array([[-0.2, 0.5], [1.3, np.nan]], dtype=np.float64)
    rgba = render_diagnostic_diff_rgba(orig, recon, vmin=0.0, vmax=1.0)

    assert tuple(rgba[0, 0, :3]) == (0, 114, 178)  # Blue undershoot
    assert rgba[0, 1, 0] == rgba[0, 1, 1] == rgba[0, 1, 2]  # Grayscale valid
    assert tuple(rgba[1, 0, :3]) == (213, 94, 0)  # Red overshoot
    assert tuple(rgba[1, 1, :3]) == (255, 0, 255)  # Magenta NaN

    res_dir = tmp_path / "results"
    res_dir.mkdir()
    pd.DataFrame(
        [{"codec": "ZSTD", "domain": "01_noise", "mode_cfg": '{"lossless": true}', "threads": 1, "ratio": 2.4, "enc_mb_s": 350.0, "dec_mb_s": 900.0}]
    ).to_parquet(res_dir / "bench_results.parquet", index=False)
    pd.DataFrame(
        [{"codec": "JPEG", "bpp": 1.2, "psnr": 34.5, "ssim": 0.96, "nrmse": 0.04}]
    ).to_parquet(res_dir / "distortion_results.parquet", index=False)
    pd.DataFrame(
        [{"codec": "QOI", "c_cpp_rust_loc": 350}]
    ).to_csv(res_dir / "complexity_census.csv", index=False)
    pd.DataFrame(
        [{"language": "Rust", "encode_mb_s": 420.0, "decode_mb_s": 780.0}]
    ).to_parquet(res_dir / "lang_comparison.parquet", index=False)
    pd.DataFrame(
        [{"container": "COG", "read_amp": 1.2, "decode_amp": 1.5}]
    ).to_parquet(res_dir / "random_access.parquet", index=False)
    pd.DataFrame(
        [{"codec": "HTJ2K", "fault_type": "truncate_50", "pixels_recovered_pct": 62.0}]
    ).to_parquet(res_dir / "corruption_matrix.parquet", index=False)

    fig_dir = tmp_path / "figures"
    created = generate_all_figures(res_dir, fig_dir)
    assert len(created) == 10
    for p in created:
        assert p.exists()
        assert p.stat().st_size > 0
    with Image.open(fig_dir / "ch26" / "overshoot_contact_sheet.png") as im:
        assert im.size == (264, 128)


def test_runner_small_profile_all_schemas(tmp_path: Path) -> None:
    """Run `python -m bench.harness.runner --profile=small` and verify all 6 outputs."""
    out_dir = tmp_path / "small_results"
    cmd = [
        sys.executable,
        "-m",
        "bench.harness.runner",
        "--profile=small",
        f"--output_dir={out_dir}",
        "--suites=all",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert proc.returncode == 0, f"stderr:\n{proc.stderr}\nstdout:\n{proc.stdout}"

    expected_schemas = {
        "bench_results.parquet": BENCH_RESULTS_COLS,
        "distortion_results.parquet": DISTORTION_RESULTS_COLS,
        "random_access.parquet": RANDOM_ACCESS_COLS,
        "corruption_matrix.parquet": CORRUPTION_MATRIX_COLS,
        "complexity_census.csv": COMPLEXITY_CENSUS_COLS,
        "lang_comparison.parquet": LANG_COMPARISON_COLS,
    }
    for fname, expected_cols in expected_schemas.items():
        path = out_dir / fname
        assert path.exists(), f"Missing output table: {fname}"
        df = pd.read_csv(path) if fname.endswith(".csv") else pd.read_parquet(path)
        assert list(df.columns) == expected_cols
        assert len(df) > 0, f"Output table {fname} is empty"

    manifest = json.loads((out_dir / "run_manifest.json").read_text(encoding="utf-8"))
    assert manifest["profile"] == "small"
    assert (out_dir / "hvs_science_correlations.csv").exists()
    assert len(manifest["outputs"]) == 7
