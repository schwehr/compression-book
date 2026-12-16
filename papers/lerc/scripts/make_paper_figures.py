"""Generate six publication-grade PDF + PNG figures for the LERC paper."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LightSource
from osgeo import gdal

gdal.UseExceptions()

ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = ROOT / "data" / "raw" / "lerc_paper"
RESULTS_DIR = ROOT / "papers" / "lerc" / "results"
FIGURES_DIR = ROOT / "papers" / "lerc" / "figures"

SHORT_NAMES = {
    "gem15_sonora_dtm": "GEM-15 Sonora DTM\n(15 m sat stereo, land)",
    "gem15_alps_dsm": "GEM-15 Alps DSM\n(15 m sat stereo, land)",
    "lidar_topo_rockies": "USGS Rockies lidar\n(1 m topo lidar, land)",
    "lidar_topo_delta": "USGS LA Delta lidar\n(1 m topo lidar, land)",
    "lidar_bathy_coral_reef": "NOAA FL Keys lidar\n(1 m bathy lidar, reef)",
    "lidar_bathy_maine_coast": "NOAA Maine Coast lidar\n(1 m topobathy lidar)",
    "sonar_slope_bluetopo": "NOAA BlueTopo Sonar\n(16 m multibeam, slope)",
    "sonar_deep_monterey_gmrt": "GMRT Monterey Canyon\n(~49 m sonar, canyon)",
}

SHORT_LABELS = {
    "gem15_sonora_dtm": "GEM-15 Sonora",
    "gem15_alps_dsm": "GEM-15 Alps",
    "lidar_topo_rockies": "USGS Rockies",
    "lidar_topo_delta": "USGS LA Delta",
    "lidar_bathy_coral_reef": "NOAA FL Keys",
    "lidar_bathy_maine_coast": "NOAA Maine",
    "sonar_slope_bluetopo": "NOAA BlueTopo",
    "sonar_deep_monterey_gmrt": "GMRT Monterey",
}

REP_TITLES = {
    "gem15_sonora_dtm": "(a) Satellite Stereo: GEM-15 Sonora DTM",
    "lidar_topo_rockies": "(b) Topographic lidar: USGS Rockies",
    "lidar_bathy_coral_reef": "(c) Bathymetric lidar: NOAA FL Keys Reef",
    "sonar_deep_monterey_gmrt": "(d) Multibeam Sonar: GMRT Monterey Canyon",
}


def _configure_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.titlesize": 10,
            "axes.titleweight": "bold",
            "axes.labelsize": 9,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 7.5,
            "figure.dpi": 150,
            "savefig.dpi": 300,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linestyle": "--",
        }
    )


def _save_fig(fig: plt.Figure, stem: str) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(FIGURES_DIR / f"{stem}.{ext}", bbox_inches="tight", dpi=300)
    plt.close(fig)


def make_fig1_corpus_overview() -> None:
    manifest = json.loads((RESULTS_DIR / "dataset_manifest.json").read_text(encoding="utf-8"))
    datasets = manifest["datasets"]

    fig, axes = plt.subplots(2, 4, figsize=(13.8, 8.2))
    ls = LightSource(azdeg=315, altdeg=45)

    for ax, rec in zip(axes.flat, datasets, strict=True):
        did = rec["dataset_id"]
        ds = gdal.Open(str(ROOT / rec["local_path"]))
        arr = ds.GetRasterBand(1).ReadAsArray().astype(np.float32)
        ds = None

        # Downsample 4x for crisp rendering at 300 DPI without huge vector bloat
        sub = arr[::4, ::4]
        valid = np.isfinite(sub)
        fill_val = float(np.nanmedian(sub)) if np.any(valid) else 0.0
        filled = np.where(valid, sub, fill_val)
        vmin, vmax = float(np.percentile(sub[valid], 2)), float(np.percentile(sub[valid], 98))
        if vmax <= vmin:
            vmax = vmin + 1.0

        dx_m, dy_m = rec["approx_pixel_size_m"]
        cmap_name = "terrain" if rec["environment"] == "land" else "viridis"
        rgb = ls.shade(
            filled,
            cmap=plt.get_cmap(cmap_name),
            vert_exag=2.0,
            blend_mode="soft",
            dx=dx_m * 4.0,
            dy=dy_m * 4.0,
            vmin=vmin,
            vmax=vmax,
        )
        # Paint NoData cleanly in neutral light slate
        rgb[~valid] = [0.85, 0.87, 0.90, 1.0][: rgb.shape[2]]

        ax.imshow(rgb, origin="upper")
        ax.set_xticks([])
        ax.set_yticks([])
        title = SHORT_NAMES[did]
        ax.set_title(title, fontsize=8.8, pad=5)
        zmin = rec["z_min_m"]
        zmax = rec["z_max_m"]
        zmin_s = f"{zmin:.1f}" if abs(zmin) < 30 else f"{int(round(zmin))}"
        zmax_s = f"{zmax:.1f}" if abs(zmax) < 40 else f"{int(round(zmax))}"
        subtitle = (
            f"z: [{zmin_s}, {zmax_s}] m | "
            f"valid: {rec['valid_fraction'] * 100:.2f}% | "
            f"slope: {rec['median_slope_deg']:.1f} deg"
        )
        ax.set_xlabel(subtitle, fontsize=7.1, labelpad=4)

    fig.suptitle(
        "Figure 1. Multi-Sensor 2048x2048 Float32 Benchmark Corpus Across Land and Underwater Environments",
        fontsize=11.5,
        fontweight="bold",
        y=0.985,
    )
    fig.subplots_adjust(left=0.02, right=0.98, top=0.89, bottom=0.05, wspace=0.08, hspace=0.34)
    _save_fig(fig, "fig1_corpus_overview")


def make_fig2_rate_distortion(df_main: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.2))
    rep_ids = list(REP_TITLES.keys())

    styles = [
        ("gtiff_lerc", "GDAL GTiff LERC (v2.4)", "#1b9e77", "-o"),
        ("gtiff_lerc_zstd", "GDAL GTiff LERC_ZSTD (v2.4)", "#005a32", "-s"),
        ("gtiff_lerc_deflate", "GDAL GTiff LERC_DEFLATE", "#66c2a5", "--^"),
        ("zfp_accuracy", "ZFP accuracy", "#d95f02", "-D"),
        ("sz3_abs", "SZ3 abs", "#7570b3", "-v"),
        ("sperr_pwe", "SPERR pwe", "#e7298a", "-P"),
    ]

    for ax, did in zip(axes.flat, rep_ids, strict=True):
        sub = df_main[df_main["dataset_id"] == did]
        for cname, lbl, col, fmt in styles:
            cs = sub[(sub["codec"] == cname) & (sub["max_z_error_req"] >= 1e-3)].sort_values("bpp")
            if cs.empty:
                continue
            ax.plot(
                cs["bpp"],
                cs["max_abs_err"].clip(lower=1.5e-6),
                fmt,
                color=col,
                label=lbl,
                linewidth=1.6,
                markersize=4.5,
            )

        # Single-point quantized/integer codecs on same rate-distortion axes
        for pt_codec, pt_lbl, pt_col, pt_mk in [
            ("libaec_cm_i32", "libaec cm i32 (0.005 m)", "#1f78b4", "*"),
            ("htj2k_dm_i16", "HTJ2K dm i16 (~0.05 m)", "#a6761d", "X"),
        ]:
            ps = sub[sub["codec"] == pt_codec]
            if not ps.empty:
                r0 = ps.iloc[0]
                ax.scatter(
                    r0["bpp"],
                    max(r0["max_abs_err"], 1e-6),
                    color=pt_col,
                    marker=pt_mk,
                    s=70,
                    zorder=6,
                    label=pt_lbl,
                )

        # Reference vertical line for lossless GTiff ZSTD+P3
        zstd_ref = sub[sub["codec"] == "gtiff_zstd_p3"]
        if not zstd_ref.empty:
            zbpp = float(zstd_ref["bpp"].iloc[0])
            ax.axvline(zbpp, color="#475569", linestyle=":", linewidth=1.3, label="GTiff ZSTD+P3 (lossless)")

        if did in ("lidar_bathy_coral_reef", "sonar_deep_monterey_gmrt"):
            ax.axhline(
                0.5,
                color="#b91c1c",
                linestyle="-.",
                linewidth=1.1,
                alpha=0.75,
                label="IHO S-44 Order 1a min TVU (0.5 m)",
            )

        ax.set_yscale("log")
        ax.set_ylim(1e-6, 2.5)
        ax.set_xlim(0.2, 17.5)
        ax.set_title(REP_TITLES[did], fontsize=9.8)
        ax.set_xlabel("Bit Rate (bits per sample, bpp)")
        ax.set_ylabel("Max Absolute Error |dz| (m, log scale)")

    handles, labels = axes.flat[0].get_legend_handles_labels()
    # Add S-44 legend handle from panel (c)
    h2, l2 = axes.flat[2].get_legend_handles_labels()
    for h, lb in zip(h2, l2, strict=True):
        if lb not in labels:
            handles.append(h)
            labels.append(lb)

    fig.legend(
        handles,
        labels,
        loc="lower center",
        ncol=4,
        frameon=True,
        bbox_to_anchor=(0.5, -0.02),
    )
    fig.suptitle(
        "Figure 2. Rate-Distortion Trade-Off Across Real-World Land and Underwater Modalities",
        fontsize=11.5,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0.08, 1, 0.95])
    _save_fig(fig, "fig2_rate_distortion_pareto")


def make_fig3_throughput_vs_ratio(df_main: pd.DataFrame) -> None:
    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(13.2, 5.4))

    # Panel (a): Lossless MAX_Z_ERROR=0 with explicit non-overlapping offsets
    lossless_codecs = [
        ("gtiff_lerc", "GTiff LERC (0)", (6, 5), "left"),
        ("gtiff_lerc_zstd", "GTiff LERC_ZSTD (0)", (6, 5), "left"),
        ("liblerc_v26_raw", "libLerc v2.6 raw (0)", (-6, -4), "right"),
        ("liblerc_v26_zstd9", "libLerc v2.6+ZSTD9 (0)", (6, 4), "left"),
        ("gtiff_zstd_p3", "GTiff ZSTD+P3", (6, 5), "left"),
        ("gtiff_deflate_p3", "GTiff DEFLATE+P3", (6, 5), "left"),
        ("gtiff_lzw_p3", "GTiff LZW+P3", (-6, 5), "right"),
        ("libaec_f32_prep", "libaec f32 prep", (6, 5), "left"),
        ("hdf5_szip_nn16", "HDF5 SZIP", (-6, 3), "right"),
        ("pcodec_lossless", "Pcodec", (-6, 6), "right"),
        ("blosc2_zstd_bitshuffle", "Blosc2 Bitshuffle+ZSTD", (6, 5), "left"),
        ("blosc2_lz4_shuffle", "Blosc2 Shuffle+LZ4", (6, -3), "left"),
        ("zfp_reversible", "ZFP reversible", (-6, 6), "right"),
    ]
    sub0 = (
        df_main[
            (df_main["max_z_error_req"] == 0.0)
            & (df_main["codec"].isin([c[0] for c in lossless_codecs]))
        ]
        .groupby("codec")[["ratio", "dec_mb_s", "enc_mb_s"]]
        .median()
    )
    meta0 = {c[0]: (c[1], c[2], c[3]) for c in lossless_codecs}
    for cname, row in sub0.iterrows():
        col = (
            "#1b9e77"
            if "lerc" in cname
            else ("#1f78b4" if "aec" in cname or "szip" in cname else "#475569")
        )
        mk = "s" if "lerc" in cname else ("^" if "aec" in cname or "szip" in cname else "o")
        ax0.scatter(row["ratio"], row["dec_mb_s"], color=col, marker=mk, s=75, zorder=5)
        lbl, offset, ha = meta0[cname]
        ax0.annotate(
            lbl,
            (row["ratio"], row["dec_mb_s"]),
            textcoords="offset points",
            xytext=offset,
            ha=ha,
            fontsize=7.3,
        )
    ax0.set_yscale("log")
    ax0.set_xlim(0.95, 2.82)
    ax0.set_ylim(75, 6200)
    ax0.set_xlabel("Median Compression Ratio (x)")
    ax0.set_ylabel("Median Decode Throughput (MB/s, log)")
    ax0.set_title("(a) Lossless Mode (MAX_Z_ERROR = 0)")

    # Panel (b): Error-bounded 0.01 m + integer quantized baselines
    targets_b = [
        ("gtiff_lerc", 0.01, "GTiff LERC (0.01m)", "#1b9e77", "s", (-6, -4), "right"),
        ("gtiff_lerc_zstd", 0.01, "GTiff LERC_ZSTD (0.01m)", "#005a32", "s", (7, -6), "left"),
        ("gtiff_lerc_deflate", 0.01, "GTiff LERC_DEFLATE (0.01m)", "#66c2a5", "s", (7, 4), "left"),
        ("liblerc_v26_raw", 0.01, "libLerc v2.6 raw (0.01m)", "#2ca25f", "D", (7, 5), "left"),
        ("liblerc_v26_zstd9", 0.01, "libLerc v2.6+ZSTD9 (0.01m)", "#238b45", "D", (7, 6), "left"),
        ("zfp_accuracy", 0.01, "ZFP accuracy (0.01m)", "#d95f02", "o", (6, 5), "left"),
        ("sz3_abs", 0.01, "SZ3 abs (0.01m)", "#7570b3", "v", (6, 5), "left"),
        ("sperr_pwe", 0.01, "SPERR pwe (0.01m)", "#e7298a", "P", (6, 4), "left"),
        ("libaec_cm_i32", 0.005, "libaec cm i32 (0.005m)", "#1f78b4", "^", (6, 4), "left"),
        ("htj2k_dm_i16", 0.05, "HTJ2K dm i16 (~0.05m)", "#a6761d", "X", (-6, 7), "right"),
    ]
    for cname, tol, label, col, mk, offset, ha in targets_b:
        sel = df_main[(df_main["codec"] == cname) & (df_main["max_z_error_req"] == tol)]
        if sel.empty:
            continue
        r_med = float(sel["ratio"].median())
        d_med = float(sel["dec_mb_s"].median())
        ax1.scatter(r_med, d_med, color=col, marker=mk, s=80, zorder=5)
        ax1.annotate(
            label,
            (r_med, d_med),
            textcoords="offset points",
            xytext=offset,
            ha=ha,
            fontsize=7.3,
        )
    ax1.set_yscale("log")
    ax1.set_xlim(1.2, 15.6)
    ax1.set_ylim(35, 1650)
    ax1.set_xlabel("Median Compression Ratio (x)")
    ax1.set_ylabel("Median Decode Throughput (MB/s, log)")
    ax1.set_title("(b) Error-Bounded (~0.01 m) & Quantized Baselines")

    fig.suptitle(
        "Figure 3. Compression Ratio vs. Decode Throughput Across 8-Dataset Medians",
        fontsize=11.5,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    _save_fig(fig, "fig3_throughput_vs_ratio")


def make_fig4_level_sweep_and_versions(df_lvl: pd.DataFrame, df_ver: pd.DataFrame) -> None:
    fig = plt.figure(figsize=(13.6, 5.2))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 1.0, 1.15])
    ax0 = fig.add_subplot(gs[0, 0])
    ax1 = fig.add_subplot(gs[0, 1])
    ax2 = fig.add_subplot(gs[0, 2])

    # Panel (a): ZSTD_LEVEL sweep median across 4 representative datasets
    z_sub = df_lvl[df_lvl["level_param"] == "ZSTD_LEVEL"]
    z_series = [
        ("LERC_ZSTD", "none", 0.01, "LERC_ZSTD (0.01m)", "#1b9e77", "-o"),
        ("LERC_ZSTD", "none", 0.0, "LERC_ZSTD (lossless)", "#66c2a5", "--s"),
        ("ZSTD", "3", 0.0, "ZSTD + PREDICTOR=3", "#7570b3", "-^"),
    ]
    ax0_spd = ax0.twinx()
    for cname, pred, mze, lbl, col, fmt in z_series:
        grp = (
            z_sub[(z_sub["codec"] == cname) & (z_sub["predictor"] == pred) & (z_sub["max_z_error_req"] == mze)]
            .groupby("level")[["ratio", "enc_mb_s"]]
            .median()
            .reset_index()
        )
        ax0.plot(grp["level"], grp["ratio"], fmt, color=col, label=f"{lbl}", linewidth=1.6, markersize=4.5)
        ax0_spd.plot(grp["level"], grp["enc_mb_s"], ":", color=col, alpha=0.8, linewidth=1.4)
    ax0.axvline(9, color="#b91c1c", linestyle="-.", linewidth=1.1, alpha=0.75)
    ax0.text(9.4, 2.58, "ZSTD_LEVEL=9 knee", fontsize=7.5, color="#b91c1c", fontweight="bold")
    ax0.set_ylim(1.1, 3.6)
    ax0.set_xlabel("ZSTD_LEVEL")
    ax0.set_ylabel("Median Compression Ratio (solid, x)")
    ax0_spd.set_ylabel("Encode MB/s (dotted, log)", color="#475569")
    ax0_spd.set_yscale("log")
    ax0_spd.grid(False)
    ax0.set_title("(a) ZSTD_LEVEL Sweep\n(Solid: Ratio | Dotted: Enc MB/s)")
    ax0.legend(loc="lower center", bbox_to_anchor=(0.5, 1.14), ncol=1, fontsize=7.2, frameon=True)

    # Panel (b): ZLEVEL (DEFLATE) sweep median
    d_sub = df_lvl[df_lvl["level_param"] == "ZLEVEL"]
    d_series = [
        ("LERC_DEFLATE", "none", 0.01, "LERC_DEFLATE (0.01m)", "#0284c7", "-o"),
        ("LERC_DEFLATE", "none", 0.0, "LERC_DEFLATE (lossless)", "#38bdf8", "--s"),
        ("DEFLATE", "3", 0.0, "DEFLATE + PREDICTOR=3", "#d95f02", "-^"),
    ]
    ax1_spd = ax1.twinx()
    for cname, pred, mze, lbl, col, fmt in d_series:
        grp = (
            d_sub[(d_sub["codec"] == cname) & (d_sub["predictor"] == pred) & (d_sub["max_z_error_req"] == mze)]
            .groupby("level")[["ratio", "enc_mb_s"]]
            .median()
            .reset_index()
        )
        ax1.plot(grp["level"], grp["ratio"], fmt, color=col, label=f"{lbl}", linewidth=1.6, markersize=4.5)
        ax1_spd.plot(grp["level"], grp["enc_mb_s"], ":", color=col, alpha=0.8, linewidth=1.4)
    ax1.axvline(6, color="#b91c1c", linestyle="-.", linewidth=1.1, alpha=0.75)
    ax1.text(6.3, 2.58, "ZLEVEL=6 knee", fontsize=7.5, color="#b91c1c", fontweight="bold")
    ax1.set_ylim(1.1, 3.6)
    ax1.set_xlabel("ZLEVEL (libdeflate 1..12)")
    ax1.set_ylabel("Median Compression Ratio (solid, x)")
    ax1_spd.set_ylabel("Encode MB/s (dotted, log)", color="#475569")
    ax1_spd.set_yscale("log")
    ax1_spd.grid(False)
    ax1.set_title("(b) DEFLATE ZLEVEL Sweep\n(Solid: Ratio | Dotted: Enc MB/s)")
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.14), ncol=1, fontsize=7.2, frameon=True)

    # Panel (c): Lerc2 v2.4 vs v2.5 vs v2.6 lossless float32 raw (none second stage)
    v_sub = df_ver[(df_ver["second_stage"] == "none") & (df_ver["max_z_error_req"] == 0.0)]
    rep_order = ["gem15_sonora_dtm", "lidar_topo_rockies", "lidar_bathy_coral_reef", "sonar_deep_monterey_gmrt"]
    v_rep = v_sub[v_sub["dataset_id"].isin(rep_order)]
    x = np.arange(len(rep_order))
    width = 0.25
    colors_v = {"v2.4": "#94a3b8", "v2.5": "#38bdf8", "v2.6": "#1b9e77"}
    for idx, ver in enumerate(["v2.4", "v2.5", "v2.6"]):
        vals = []
        for did in rep_order:
            row = v_rep[(v_rep["dataset_id"] == did) & (v_rep["codec_version"] == ver)]
            vals.append(float(row["ratio"].iloc[0]) if not row.empty else 1.0)
        bars = ax2.bar(x + (idx - 1) * width, vals, width, label=f"Lerc2 {ver}", color=colors_v[ver])
        for bar in bars:
            h = bar.get_height()
            ax2.text(
                bar.get_x() + bar.get_width() / 2.0,
                h + 0.06,
                f"{h:.2f}",
                ha="center",
                va="bottom",
                fontsize=6.5,
            )
    ax2.set_xticks(x)
    ax2.set_xticklabels([SHORT_LABELS[d] for d in rep_order], rotation=18, ha="right", fontsize=7.5)
    ax2.set_ylabel("Lossless Ratio (x)")
    ax2.set_ylim(0, float(v_rep["ratio"].max()) * 1.18)
    ax2.set_title("(c) Lerc2 v2.4 vs v2.5 vs v2.6 (Lossless)")
    ax2.legend(loc="upper left", fontsize=7.5)

    fig.suptitle(
        "Figure 4. Second-Stage Compression Level Sweeps and Lerc2 Bitstream Version Gains",
        fontsize=11.5,
        fontweight="bold",
        y=1.08,
    )
    fig.tight_layout()
    _save_fig(fig, "fig4_level_sweep_and_versions")


def make_fig5_predictor_and_threads(df_pred: pd.DataFrame, df_thr: pd.DataFrame) -> None:
    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(12.6, 4.9))

    # Panel (a): Median ratio across representative-4 for PREDICTOR=1, 2, 3
    codecs_p = [
        ("LERC", "MAX_Z_ERROR=0.01", "LERC (0.01m)"),
        ("LERC_ZSTD", "MAX_Z_ERROR=0.01;ZSTD_LEVEL=9", "LERC_ZSTD (0.01m)"),
        ("LERC_ZSTD", "MAX_Z_ERROR=0;ZSTD_LEVEL=9", "LERC_ZSTD (0)"),
        ("ZSTD", "ZSTD_LEVEL=9", "ZSTD"),
        ("DEFLATE", "ZLEVEL=6", "DEFLATE"),
        ("LZW", "", "LZW"),
    ]
    x = np.arange(len(codecs_p))
    width = 0.25
    pred_colors = {"1": "#94a3b8", "2": "#3b82f6", "3": "#16a34a"}
    pred_labels = {"1": "PREDICTOR=1 (None)", "2": "PREDICTOR=2 (Int Horiz)", "3": "PREDICTOR=3 (Float Byte)"}
    for idx, pval in enumerate(["1", "2", "3"]):
        ratios = []
        for cname, extra, _lbl in codecs_p:
            sel = df_pred[
                (df_pred["codec"] == cname)
                & (df_pred["extra"] == extra)
                & (df_pred["predictor_requested"] == pval)
            ]
            ratios.append(float(sel["ratio"].median()) if not sel.empty else 0.0)
        bars = ax0.bar(x + (idx - 1) * width, ratios, width, color=pred_colors[pval], label=pred_labels[pval])
        for bar in bars:
            h = bar.get_height()
            ax0.text(bar.get_x() + bar.get_width() / 2.0, h + 0.12, f"{h:.2f}", ha="center", va="bottom", fontsize=6.5)
    ax0.set_xticks(x)
    ax0.set_xticklabels([c[2] for c in codecs_p], rotation=18, ha="right", fontsize=7.8)
    ax0.set_ylim(0, 3.85)
    ax0.set_ylabel("Median Compression Ratio (x)")
    ax0.set_title("(a) TIFF PREDICTOR Tag Effect (Ignored by LERC)")
    ax0.legend(loc="upper right", fontsize=7.5)

    # Panel (b): Thread scaling (16x512 tiles vs single 2048 tile)
    t_series = [
        ("16_tiles_512", "LERC", "dec_mb_s", "16x512 LERC Decode", "#1b9e77", "-o"),
        ("16_tiles_512", "LERC_ZSTD", "dec_mb_s", "16x512 LERC_ZSTD Decode", "#0284c7", "-s"),
        ("16_tiles_512", "LERC_ZSTD", "enc_mb_s", "16x512 LERC_ZSTD Encode", "#7570b3", "--^"),
        ("single_tile_2048", "LERC", "dec_mb_s", "1x2048 LERC Decode", "#b91c1c", ":o"),
        ("single_tile_2048", "LERC_ZSTD", "dec_mb_s", "1x2048 LERC_ZSTD Decode", "#d97706", ":s"),
    ]
    for layout, cname, col_metric, lbl, col, fmt in t_series:
        grp = (
            df_thr[(df_thr["layout"] == layout) & (df_thr["codec"] == cname)]
            .groupby("threads")[col_metric]
            .median()
            .reset_index()
        )
        ax1.plot(grp["threads"], grp[col_metric], fmt, color=col, label=lbl, linewidth=1.8, markersize=5)

    ax1.set_xticks([1, 2, 4, 8])
    ax1.set_xlabel("GDAL_NUM_THREADS")
    ax1.set_ylabel("Median Throughput (MB/s)")
    ax1.set_title("(b) Tile-Level vs. Single-Tile Thread Scaling")
    ax1.legend(loc="upper left", fontsize=7.3)

    fig.suptitle(
        "Figure 5. Predictor Tag Interaction and Container Tile-Level Thread Scaling",
        fontsize=11.5,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    _save_fig(fig, "fig5_predictor_and_threads")


def make_fig6_modality_heatmap(df_main: pd.DataFrame) -> None:
    ds_order = [
        "gem15_sonora_dtm",
        "gem15_alps_dsm",
        "lidar_topo_rockies",
        "lidar_topo_delta",
        "lidar_bathy_coral_reef",
        "lidar_bathy_maine_coast",
        "sonar_slope_bluetopo",
        "sonar_deep_monterey_gmrt",
    ]
    col_specs = [
        ("gtiff_zstd_p3", 0.0, "GTiff\nZSTD+P3\n(0)"),
        ("gtiff_deflate_p3", 0.0, "GTiff\nDEFLATE+P3\n(0)"),
        ("liblerc_v26_zstd9", 0.0, "libLerc v2.6\n+ZSTD\n(0)"),
        ("libaec_f32_prep", 0.0, "libaec\nf32\n(0)"),
        ("pcodec_lossless", 0.0, "Pcodec\nf32\n(0)"),
        ("zfp_reversible", 0.0, "ZFP\nrev\n(0)"),
        ("gtiff_lerc", 0.01, "GTiff\nLERC\n(0.01m)"),
        ("gtiff_lerc_zstd", 0.01, "GTiff\nLERC_ZSTD\n(0.01m)"),
        ("gtiff_lerc_zstd", 0.1, "GTiff\nLERC_ZSTD\n(0.1m)"),
        ("zfp_accuracy", 0.01, "ZFP\nacc\n(0.01m)"),
        ("sz3_abs", 0.01, "SZ3\nabs\n(0.01m)"),
        ("sperr_pwe", 0.01, "SPERR\npwe\n(0.01m)"),
    ]

    mat = np.zeros((len(ds_order), len(col_specs)), dtype=float)
    for r, did in enumerate(ds_order):
        for c, (cname, tol, _lbl) in enumerate(col_specs):
            sel = df_main[
                (df_main["dataset_id"] == did)
                & (df_main["codec"] == cname)
                & (df_main["max_z_error_req"] == tol)
            ]
            mat[r, c] = float(sel["ratio"].iloc[0]) if not sel.empty else np.nan

    fig, ax = plt.subplots(figsize=(13.0, 5.6))
    # Use log1p color normalization so 1.5x..200x remain legible simultaneously
    norm_mat = np.log10(np.clip(mat, 1.0, None))
    im = ax.imshow(norm_mat, cmap="YlGnBu", aspect="auto")

    ax.set_xticks(np.arange(len(col_specs)))
    ax.set_xticklabels([c[2] for c in col_specs], fontsize=7.6)
    ax.set_yticks(np.arange(len(ds_order)))
    ax.set_yticklabels([SHORT_LABELS[d] for d in ds_order], fontsize=8.5)
    ax.grid(False)

    # Horizontal divider separating Land (rows 0..3) and Underwater (rows 4..7)
    ax.axhline(3.5, color="#dc2626", linewidth=1.8, linestyle="--")
    # Vertical divider separating Lossless (cols 0..5) and Error-Bounded (cols 6..11)
    ax.axvline(5.5, color="#0f172a", linewidth=1.8, linestyle="-")

    vmax_log = float(np.nanmax(norm_mat))
    for r in range(mat.shape[0]):
        for c in range(mat.shape[1]):
            val = mat[r, c]
            txt_col = "white" if norm_mat[r, c] > 0.58 * vmax_log else "#0f172a"
            ax.text(c, r, f"{val:.1f}x", ha="center", va="center", color=txt_col, fontsize=7.5, fontweight="bold")

    cbar = fig.colorbar(im, ax=ax, fraction=0.022, pad=0.02)
    cbar.set_label("log10(Compression Ratio)")

    fig.suptitle(
        "Figure 6. Compression Ratio Matrix (x) Across 8 Real-World Land & Underwater Datasets",
        fontsize=11.5,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    _save_fig(fig, "fig6_modality_heatmap")


def main() -> None:
    _configure_style()
    df_main = pd.read_csv(RESULTS_DIR / "benchmark_results.csv", keep_default_na=False)
    df_lvl = pd.read_csv(RESULTS_DIR / "level_sweep.csv", keep_default_na=False)
    df_ver = pd.read_csv(RESULTS_DIR / "lerc_versions_comparison.csv", keep_default_na=False)
    df_pred = pd.read_csv(RESULTS_DIR / "predictor_interaction.csv", keep_default_na=False)
    df_thr = pd.read_csv(RESULTS_DIR / "thread_scaling.csv", keep_default_na=False)

    make_fig1_corpus_overview()
    make_fig2_rate_distortion(df_main)
    make_fig3_throughput_vs_ratio(df_main)
    make_fig4_level_sweep_and_versions(df_lvl, df_ver)
    make_fig5_predictor_and_threads(df_pred, df_thr)
    make_fig6_modality_heatmap(df_main)
    print("Generated all 6 PDF + PNG figure pairs in", FIGURES_DIR)


if __name__ == "__main__":
    main()
