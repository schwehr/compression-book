"""Generate publication SVG charts and diagnostic contact sheets from bench/results/."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

# Colorblind-safe Okabe-Ito 8-color palette (STYLE_GUIDE.md §6)
OKABE_ITO = [
    "#0072B2",  # Blue
    "#D55E00",  # Vermilion
    "#009E73",  # Bluish green
    "#E69F00",  # Orange
    "#CC79A7",  # Reddish purple
    "#56B4E9",  # Sky blue
    "#F0E442",  # Yellow
    "#000000",  # Black
]


def render_diagnostic_diff_rgba(
    orig: np.ndarray,
    recon: np.ndarray,
    vmin: float | None = None,
    vmax: float | None = None,
) -> np.ndarray:
    """Render an example_grid-style diagnostic image (RGBA uint8).

    - Grayscale inside valid [vmin, vmax] bounds
    - Red (#D55E00) for positive overshoot (recon > vmax)
    - Blue (#0072B2) for negative undershoot (recon < vmin)
    - Magenta (255, 0, 255) for NaN / non-finite pixels
    """
    orig_f = np.asarray(orig, dtype=np.float64)
    recon_f = np.asarray(recon, dtype=np.float64)
    finite_orig = orig_f[np.isfinite(orig_f)]
    if vmin is None:
        vmin = float(np.min(finite_orig)) if finite_orig.size else 0.0
    if vmax is None:
        vmax = float(np.max(finite_orig)) if finite_orig.size else 1.0
    span = max(vmax - vmin, 1e-12)

    h, w = recon_f.shape[:2]
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., 3] = 255

    nan_mask = ~np.isfinite(recon_f) | ~np.isfinite(orig_f)
    over_mask = np.isfinite(recon_f) & (recon_f > vmax)
    under_mask = np.isfinite(recon_f) & (recon_f < vmin)
    valid_mask = ~(nan_mask | over_mask | under_mask)

    norm = np.clip((np.where(valid_mask, recon_f, vmin) - vmin) / span, 0.0, 1.0)
    gray = np.round(norm * 255.0).astype(np.uint8)
    rgba[valid_mask, 0] = gray[valid_mask]
    rgba[valid_mask, 1] = gray[valid_mask]
    rgba[valid_mask, 2] = gray[valid_mask]

    rgba[over_mask, 0:3] = np.array([213, 94, 0], dtype=np.uint8)
    rgba[under_mask, 0:3] = np.array([0, 114, 178], dtype=np.uint8)
    rgba[nan_mask, 0:3] = np.array([255, 0, 255], dtype=np.uint8)
    return rgba


def _plot_corpus_summary(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    sub_df = df
    if not sub_df.empty and "mode_cfg" in sub_df.columns:
        ll = sub_df[sub_df["mode_cfg"].str.contains('"lossless": true', na=False)]
        if not ll.empty:
            sub_df = ll
    if not sub_df.empty and "threads" in sub_df.columns:
        t1 = sub_df[sub_df["threads"] == 1]
        if not t1.empty:
            sub_df = t1
    if sub_df.empty:
        ax.set_title("Lossless Compressibility Across Domains (no data)")
    else:
        sub = (
            sub_df.groupby("domain", as_index=False)["ratio"]
            .median()
            .sort_values("ratio", ascending=True)
        )
        y = np.arange(len(sub))
        ax.barh(y, sub["ratio"], color=OKABE_ITO[0])
        ax.set_yticks(y)
        ax.set_yticklabels([str(d) for d in sub["domain"]], fontsize=8)
        ax.set_xlabel("Median Lossless Compression Ratio (raw / compressed)")
        ax.set_title("Lossless Compressibility Across Benchmark Corpus Domains (1 Thread)")
        ax.grid(True, axis="x", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_lossless_pareto(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9.0, 5.6))
    ll = df[df["mode_cfg"].str.contains('"lossless": true', na=False)] if not df.empty else df
    if not ll.empty and "threads" in ll.columns:
        t1 = ll[ll["threads"] == 1]
        if not t1.empty:
            ll = t1
    if ll.empty:
        ax.set_title("Lossless Pareto Frontier (no data)")
    else:
        grouped = (
            ll.groupby("codec", as_index=False)
            .agg(
                ratio=("ratio", "median"),
                enc_mb_s=("enc_mb_s", "median"),
                dec_mb_s=("dec_mb_s", "median"),
                n_ds=("dataset_id", "nunique") if "dataset_id" in ll.columns else ("ratio", "count"),
            )
        )
        broad = grouped[grouped["n_ds"] >= 10]
        base = broad if len(broad) >= 12 else grouped
        top = base.sort_values("ratio", ascending=False).head(18).reset_index(drop=True)
        placed: list[tuple[float, float]] = []
        offsets = [(5, 4), (5, -8), (-44, 4), (-44, -8), (6, 10), (6, -12)]
        x_span = max(float(np.ptp(np.log10(top["enc_mb_s"].clip(lower=1e-3).to_numpy(dtype=float)))), 1.0)
        y_span = max(float(np.ptp(top["ratio"].to_numpy(dtype=float))), 1.0)
        for idx, row in top.iterrows():
            color = OKABE_ITO[idx % len(OKABE_ITO)]
            x_val = max(float(row["enc_mb_s"]), 1e-3)
            y_val = float(row["ratio"])
            ax.scatter(x_val, y_val, color=color, s=65, zorder=3)
            lx = float(np.log10(x_val)) / x_span
            ly = y_val / y_span
            chosen_off = None
            for cand_dx, cand_dy in offsets:
                cx = lx + cand_dx * 0.004
                cy = ly + cand_dy * 0.006
                if all(abs(cx - px) > 0.11 or abs(cy - py) > 0.055 for px, py in placed):
                    chosen_off = (cand_dx, cand_dy)
                    placed.append((cx, cy))
                    break
            if chosen_off is not None:
                ax.annotate(
                    str(row["codec"]),
                    (x_val, y_val),
                    textcoords="offset points",
                    xytext=chosen_off,
                    fontsize=7.5,
                )
        ax.set_xscale("log")
        ax.set_xlabel("Median Encode Throughput (MB/s, 1 thread, log scale)")
        ax.set_ylabel("Median Compression Ratio (raw / compressed)")
        ax.set_title("Lossless Compression Ratio vs. 1-Thread Encode Speed (Broad-Coverage Codecs)")
        ax.grid(True, linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_thread_scaling(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    if df.empty or "threads" not in df.columns or df["threads"].nunique() < 2:
        ax.set_title("Multi-Thread Encode Scaling (single thread only)")
    else:
        multi_codecs = {
            "gtiff_deflate", "gtiff_zstd_9", "gtiff_lerc_zstd", "cog_zstd",
            "cog_lerc_zstd", "jxl_modular", "jxl_vardct", "blosc2_lz4_bitshuffle",
            "blosc2_zstd_bitshuffle", "zfp_accuracy", "sperr", "x264", "x265", "svt_av1",
        }
        sub = df[df["codec"].isin(multi_codecs)] if len(df) > 10 else df
        if sub.empty:
            sub = df
        cols = sorted(sub["threads"].unique())
        t_lo, t_hi = cols[0], cols[-1]
        if {"dataset_id", "mode_cfg"}.issubset(sub.columns):
            sub_p = sub.copy()
            sub_p["base_cfg"] = (
                sub_p["mode_cfg"]
                .astype(str)
                .str.replace(r',?\s*"threads":\s*\d+', "", regex=True)
            )
            piv = sub_p.pivot_table(
                index=["codec", "dataset_id", "base_cfg"],
                columns="threads",
                values="enc_mb_s",
                aggfunc="median",
            ).dropna(subset=[t_lo, t_hi])
            piv["speedup"] = piv[t_hi] / piv[t_lo].clip(lower=1e-6)
            grouped = (
                piv.reset_index()
                .groupby("codec", as_index=False)
                .agg(speedup=("speedup", "median"), n=("speedup", "count"))
            )
            if len(grouped[grouped["n"] >= 2]) >= 1:
                grouped = grouped[grouped["n"] >= 2]
            top = grouped.sort_values("speedup", ascending=False).head(15).set_index("codec")
        else:
            piv = sub.pivot_table(index="codec", columns="threads", values="enc_mb_s", aggfunc="median").dropna()
            piv["speedup"] = piv[t_hi] / piv[t_lo].clip(lower=1e-6)
            top = piv.sort_values("speedup", ascending=False).head(15)
        y = np.arange(len(top))
        ax.barh(y, top["speedup"], color=OKABE_ITO[2])
        ax.axvline(1.0, color="#000000", linestyle="--", linewidth=1)
        ax.set_yticks(y)
        ax.set_yticklabels([str(c) for c in top.index], fontsize=8)
        ax.invert_yaxis()
        ax.set_xlabel(f"Paired Median Encode Speedup ({t_hi} threads / {t_lo} thread)")
        ax.set_title("Codec Multi-Thread Encode Scaling (Paired Median)")
        ax.grid(True, axis="x", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_lossy_rd(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    finite_df = df.dropna(subset=["bpp", "psnr"]) if not df.empty else df
    finite_df = finite_df[np.isfinite(finite_df["psnr"])] if not finite_df.empty else finite_df
    if finite_df.empty:
        fig, ax = plt.subplots(figsize=(8.5, 5.4))
        ax.set_title("Lossy Rate-Distortion Curves (no data)")
        fig.tight_layout()
        fig.savefig(out_path, format="svg")
        plt.close(fig)
        return

    img_codecs = ["jpeg1_444", "webp_lossy", "jxl_vardct", "avif", "jp2k_97_rlcp", "htj2k"]
    sci_codecs = ["gtiff_lerc_zstd", "zfp_accuracy", "sz3", "sperr", "bitround_zstd"]
    avail = set(finite_df["codec"].unique())
    has_both = (
        {"dataset_id", "mode_cfg"}.issubset(finite_df.columns)
        and any(c in avail for c in img_codecs)
        and any(c in avail for c in sci_codecs)
    )

    if has_both:
        fig, axes = plt.subplots(1, 2, figsize=(11.8, 5.0))
        panels = [
            (axes[0], [c for c in img_codecs if c in avail], "Image / Perceptual Codecs (uint8/uint16)"),
            (axes[1], [c for c in sci_codecs if c in avail], "Scientific Error-Bounded Codecs (float32/float64)"),
        ]
        for ax, chosen, title in panels:
            sub_all = finite_df[finite_df["codec"].isin(chosen)]
            counts = sub_all.groupby(["codec", "dataset_id"])["mode_cfg"].transform("nunique")
            multi = sub_all[counts >= 2]
            if not multi.empty:
                sub_all = multi
            grouped = sub_all.groupby(["codec", "mode_cfg"], as_index=False)[["bpp", "psnr"]].median()
            for idx, (codec, sub) in enumerate(grouped.groupby("codec")):
                sub_sorted = sub.sort_values("bpp")
                ax.plot(
                    sub_sorted["bpp"],
                    sub_sorted["psnr"],
                    marker="o",
                    markersize=4.5,
                    linewidth=1.6,
                    color=OKABE_ITO[idx % len(OKABE_ITO)],
                    label=str(codec),
                )
            ax.set_xlabel("Median Bits per Pixel / Value (bpp)")
            ax.set_ylabel("Median PSNR (dB)")
            ax.set_title(title, fontsize=10)
            ax.legend(fontsize=7.5, loc="lower right", ncol=2)
            ax.grid(True, linestyle="--", alpha=0.35)
        fig.suptitle("Lossy Rate-Distortion Frontiers Stratified by Codec Family", fontsize=11.5)
        fig.tight_layout()
        fig.savefig(out_path, format="svg")
        plt.close(fig)
        return

    fig, ax = plt.subplots(figsize=(8.5, 5.4))
    chosen = list(
        finite_df.groupby("codec")["bpp"].nunique().sort_values(ascending=False).head(8).index
    )
    sub_all = finite_df[finite_df["codec"].isin(chosen)]
    if "mode_cfg" in sub_all.columns:
        grouped = sub_all.groupby(["codec", "mode_cfg"], as_index=False)[["bpp", "psnr"]].median()
    else:
        grouped = sub_all.groupby(["codec", "bpp"], as_index=False)["psnr"].median()
    for idx, (codec, sub) in enumerate(grouped.groupby("codec")):
        sub_sorted = sub.sort_values("bpp")
        ax.plot(
            sub_sorted["bpp"],
            sub_sorted["psnr"],
            marker="o",
            markersize=4.5,
            linewidth=1.6,
            color=OKABE_ITO[idx % len(OKABE_ITO)],
            label=str(codec),
        )
    ax.set_xlabel("Median Bits per Pixel / Value (bpp)")
    ax.set_ylabel("Median PSNR (dB)")
    ax.set_title("Lossy Rate-Distortion Frontiers")
    ax.legend(fontsize=7.5, loc="lower right", ncol=2)
    ax.grid(True, linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_hvs_vs_science_divergence(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    sub = df.dropna(subset=["ssim", "nrmse"]) if not df.empty else df
    sub = (
        sub[
            np.isfinite(sub["ssim"])
            & np.isfinite(sub["nrmse"])
            & (sub["ssim"] >= 0.0)
            & (sub["ssim"] <= 1.0001)
            & (sub["nrmse"] <= 10.0)
        ]
        if not sub.empty
        else sub
    )
    if sub.empty:
        ax.set_title("HVS (SSIM) vs. Numerical Error (NRMSE) Divergence (no data)")
    else:
        preferred = [
            "jpeg1_444",
            "webp_lossy",
            "jxl_vardct",
            "avif",
            "jp2k_97_rlcp",
            "htj2k",
            "zfp_accuracy",
            "sz3",
        ]
        avail = set(sub["codec"].unique())
        chosen = [c for c in preferred if c in avail]
        if len(chosen) < 3:
            chosen = sorted(avail)[:8]
        for idx, codec in enumerate(chosen):
            grp = sub[sub["codec"] == codec]
            ax.scatter(
                grp["ssim"],
                grp["nrmse"].clip(lower=1e-6),
                color=OKABE_ITO[idx % len(OKABE_ITO)],
                alpha=0.75,
                s=36,
                label=str(codec),
            )
        ax.set_yscale("log")
        ax.set_xlabel("Perceptual SSIM (higher = visually closer)")
        ax.set_ylabel("Normalized RMSE (log scale, lower = scientifically closer)")
        ax.set_title("HVS SSIM vs. Scientific Numerical Error Divergence")
        ax.legend(fontsize=7.5, loc="lower left", ncol=2)
        ax.grid(True, linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_complexity_census(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.8, 5.0))
    if df.empty:
        ax.set_title("Code Complexity Census (no data)")
    else:
        sub = df.sort_values("c_cpp_rust_loc", ascending=False).head(15)
        y = np.arange(len(sub))
        ax.barh(y, sub["c_cpp_rust_loc"].fillna(0), color=OKABE_ITO[0])
        ax.set_yticks(y)
        ax.set_yticklabels([str(c) for c in sub["codec"]], fontsize=8)
        ax.invert_yaxis()
        ax.set_xlabel("Source / Wrapper Lines of Code (LOC)")
        ax.set_title("Codec Implementation Footprint")
        ax.grid(True, axis="x", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_lang_comparison(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if df.empty:
        fig, ax = plt.subplots(figsize=(8.0, 4.8))
        ax.set_title("Cross-Language Throughput (no data)")
        fig.tight_layout()
        fig.savefig(out_path, format="svg")
        plt.close(fig)
        return

    if "algorithm" in df.columns and df["algorithm"].nunique() >= 2:
        algs = sorted(df["algorithm"].unique())
        fig, axes = plt.subplots(1, len(algs), figsize=(11.2, 4.8), sharey=False)
        for ax, alg in zip(axes, algs, strict=True):
            sub = df[df["algorithm"] == alg].sort_values("language")
            x = np.arange(len(sub))
            width = 0.36
            ax.bar(x - width / 2, sub["encode_mb_s"], width, label="Encode", color=OKABE_ITO[0])
            ax.bar(x + width / 2, sub["decode_mb_s"], width, label="Decode", color=OKABE_ITO[1])
            ax.set_xticks(x)
            ax.set_xticklabels([str(lang) for lang in sub["language"]], fontsize=8, rotation=22, ha="right")
            ax.set_ylabel("Median Throughput (MB/s)")
            ax.set_title(f"Algorithm: {alg}", fontsize=10)
            ax.legend(fontsize=8)
            ax.grid(True, axis="y", linestyle="--", alpha=0.35)
        fig.suptitle("Cross-Language Compression Throughput by Algorithm (Ch 28)", fontsize=11.5)
    else:
        fig, ax = plt.subplots(figsize=(8.0, 4.8))
        grouped = df.groupby("language", as_index=False)[["encode_mb_s", "decode_mb_s"]].median()
        x = np.arange(len(grouped))
        width = 0.36
        ax.bar(x - width / 2, grouped["encode_mb_s"], width, label="Encode", color=OKABE_ITO[0])
        ax.bar(x + width / 2, grouped["decode_mb_s"], width, label="Decode", color=OKABE_ITO[1])
        ax.set_xticks(x)
        ax.set_xticklabels([str(lang) for lang in grouped["language"]], fontsize=8, rotation=20)
        ax.set_ylabel("Median Throughput (MB/s)")
        ax.set_title("Cross-Language Compression Throughput (Ch 28)")
        ax.legend(fontsize=8)
        ax.grid(True, axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_random_access(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if df.empty:
        fig, ax = plt.subplots(figsize=(8.8, 5.2))
        ax.set_title("Random-Access Read & Decode Amplification (no data)")
        fig.tight_layout()
        fig.savefig(out_path, format="svg")
        plt.close(fig)
        return

    has_2d_and_3d = (
        {"codec", "query_type", "container"}.issubset(df.columns)
        and not df[(df["container"] == "COG/GeoTIFF") & (df["query_type"] == "overview_4x")].empty
        and not df[df["query_type"].isin(["slice_xy", "drill_t"])].empty
    )
    if has_2d_and_3d:
        fig, axes = plt.subplots(1, 2, figsize=(11.6, 5.0))
        sub_2d = df[
            (df["container"] == "COG/GeoTIFF")
            & (df["query_type"] == "overview_4x")
            & (df["codec"].isin(["cog_zstd", "cog_lerc_zstd", "gtiff_zstd_9", "gtiff_zstd_striped"]))
        ]
        g2d = sub_2d.groupby("codec", as_index=False)[["read_amp", "decode_amp"]].median()
        x2 = np.arange(len(g2d))
        w = 0.36
        axes[0].bar(x2 - w / 2, g2d["read_amp"], w, label="Read Amp", color=OKABE_ITO[2])
        axes[0].bar(x2 + w / 2, g2d["decode_amp"], w, label="Decode Amp", color=OKABE_ITO[3])
        axes[0].set_xticks(x2)
        axes[0].set_xticklabels([str(c) for c in g2d["codec"]], fontsize=8, rotation=20, ha="right")
        axes[0].set_yscale("log")
        axes[0].set_ylabel("Amplification Factor (log scale)")
        axes[0].set_title("2D HTTP /vsicurl/ 4x Overview Retrieval", fontsize=10)
        axes[0].legend(fontsize=8)
        axes[0].grid(True, axis="y", linestyle="--", alpha=0.35)

        sub_3d = df[
            df["codec"].isin(["zarr_v2", "zarr_v3", "zarr_v3_sharded", "hdf5_zstd", "hdf5_bitshuffle"])
            & df["query_type"].isin(["slice_xy", "drill_t"])
        ]
        piv3d = sub_3d.pivot_table(index="codec", columns="query_type", values="decode_amp", aggfunc="median").reset_index()
        x3 = np.arange(len(piv3d))
        axes[1].bar(x3 - w / 2, piv3d.get("slice_xy", 1.0), w, label="slice_xy (decode amp)", color=OKABE_ITO[0])
        axes[1].bar(x3 + w / 2, piv3d.get("drill_t", 1.0), w, label="drill_t (decode amp)", color=OKABE_ITO[1])
        axes[1].set_xticks(x3)
        axes[1].set_xticklabels([str(c) for c in piv3d["codec"]], fontsize=8, rotation=20, ha="right")
        axes[1].set_yscale("log")
        axes[1].set_ylabel("Decode Amplification Factor (log scale)")
        axes[1].set_title("3D Cube Orthogonal Slice vs. 1D Time Drill", fontsize=10)
        axes[1].legend(fontsize=8)
        axes[1].grid(True, axis="y", linestyle="--", alpha=0.35)
        fig.suptitle("Random-Access Subset & Overview Retrieval Amplification (Ch 29 / Ch 31)", fontsize=11.5)
    else:
        fig, ax = plt.subplots(figsize=(8.8, 5.2))
        grouped = df.groupby("container", as_index=False)[["read_amp", "decode_amp"]].median()
        labels = [str(c) for c in grouped["container"]]
        x = np.arange(len(grouped))
        width = 0.36
        ax.bar(x - width / 2, grouped["read_amp"], width, label="Read Amp", color=OKABE_ITO[2])
        ax.bar(x + width / 2, grouped["decode_amp"], width, label="Decode Amp", color=OKABE_ITO[3])
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=8, rotation=20)
        ax.set_yscale("log")
        ax.set_ylabel("Amplification Factor (log scale)")
        ax.set_title("Subset & Overview Retrieval Amplification (Ch 29 / Ch 31)")
        ax.legend(fontsize=8)
        ax.grid(True, axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_corruption_resilience(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9.2, 5.4))
    if df.empty:
        ax.set_title("Corruption & Truncation Recovery (no data)")
    else:
        pivot = df.pivot_table(
            index="codec",
            columns="fault_type",
            values="pixels_recovered_pct",
            aggfunc="median",
        )
        preferred_order = [
            "truncate_10",
            "truncate_25",
            "truncate_50",
            "truncate_75",
            "truncate_90",
            "truncate_99",
            "drop_chunk_1pct",
            "drop_chunk_10pct",
            "drop_chunk_25pct",
            "bitflip_header",
            "bitflip_payload",
        ]
        ordered_cols = [c for c in preferred_order if c in pivot.columns] + [
            c for c in pivot.columns if c not in preferred_order
        ]
        pivot = pivot[ordered_cols]
        raw_vals = pivot.to_numpy(dtype=float)
        masked_vals = np.ma.masked_invalid(raw_vals)
        cmap = matplotlib.colormaps["viridis"].copy()
        cmap.set_bad(color="#D9D9D9")
        im = ax.imshow(masked_vals, cmap=cmap, vmin=0.0, vmax=100.0, aspect="auto")
        for r_i in range(raw_vals.shape[0]):
            for c_i in range(raw_vals.shape[1]):
                if not np.isfinite(raw_vals[r_i, c_i]):
                    ax.text(c_i, r_i, "N/A", ha="center", va="center", fontsize=6.5, color="#333333")
        ax.set_xticks(np.arange(len(pivot.columns)))
        ax.set_xticklabels([str(c) for c in pivot.columns], rotation=28, ha="right", fontsize=8)
        ax.set_yticks(np.arange(len(pivot.index)))
        ax.set_yticklabels([str(i) for i in pivot.index], fontsize=8)
        ax.set_title("Corruption & Truncation Recovery (% Pixels Returned, Gray = N/A, Ch 35)")
        fig.colorbar(im, ax=ax, label="Recovered (%)")
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _generate_overshoot_contact_sheet(out_path: Path, corpus_dir: Path | None = None) -> None:
    """Create a 2-panel diagnostic contact sheet showing valid grayscale, overshoot, undershoot, and NaN."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    n = 128
    orig: np.ndarray | None = None
    if corpus_dir is not None:
        dem_path = corpus_dir / "domains" / "04_elevation_dem" / "dem_bathymetry_coast_float32.npy"
        if dem_path.exists():
            arr = np.load(dem_path)
            stride = max(1, min(arr.shape) // n)
            orig = arr[::stride, ::stride][:n, :n].astype(np.float64)

    if orig is None:
        yy, xx = np.mgrid[0:n, 0:n]
        orig = ((xx + yy) / (2.0 * n)).astype(np.float64)
        orig[96:120, 96:120] = np.nan

    finite_mask = np.isfinite(orig)
    finite_vals = orig[finite_mask]
    vmin = float(np.min(finite_vals)) if finite_vals.size else 0.0
    vmax = float(np.max(finite_vals)) if finite_vals.size else 1.0
    span = max(vmax - vmin, 1.0)

    # Panel A: exact reference (valid grayscale + magenta NaN coastline)
    # Panel B: overshoot/undershoot Gibbs ringing artifacts on finite pixels + 2px coastal NaN bleed
    ring = orig.copy()
    if finite_vals.size:
        hi_thresh = float(np.percentile(finite_vals, 82))
        lo_thresh = float(np.percentile(finite_vals, 18))
        ring[finite_mask & (orig >= hi_thresh)] = vmax + 0.15 * span
        ring[finite_mask & (orig <= lo_thresh)] = vmin - 0.15 * span

    nan_mask = ~finite_mask
    if np.any(nan_mask):
        bleed = nan_mask.copy()
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-2, -1, 0, 1, 2):
                if dy == 0 and dx == 0:
                    continue
                shifted = np.roll(nan_mask, shift=(dy, dx), axis=(0, 1))
                if dy > 0:
                    shifted[:dy, :] = False
                elif dy < 0:
                    shifted[dy:, :] = False
                if dx > 0:
                    shifted[:, :dx] = False
                elif dx < 0:
                    shifted[:, dx:] = False
                bleed |= shifted
        ring[bleed] = np.nan

    panel_a = render_diagnostic_diff_rgba(orig, orig, vmin=vmin, vmax=vmax)
    panel_b = render_diagnostic_diff_rgba(orig, ring, vmin=vmin, vmax=vmax)
    sep = np.full((n, 8, 4), 255, dtype=np.uint8)
    sheet = np.concatenate([panel_a, sep, panel_b], axis=1)
    Image.fromarray(sheet, mode="RGBA").save(out_path)


def generate_all_figures(
    results_dir: Path,
    output_dir: Path,
    corpus_dir: Path | None = None,
) -> list[Path]:
    """Generate all benchmark charts and contact sheets from results_dir into output_dir."""
    generated: list[Path] = []
    specs = [
        ("bench_results.parquet", output_dir / "ch24" / "corpus_entropy_summary.svg", _plot_corpus_summary),
        ("bench_results.parquet", output_dir / "ch25" / "lossless_pareto.svg", _plot_lossless_pareto),
        ("bench_results.parquet", output_dir / "ch25" / "thread_scaling.svg", _plot_thread_scaling),
        ("distortion_results.parquet", output_dir / "ch26" / "lossy_rd_curves.svg", _plot_lossy_rd),
        (
            "distortion_results.parquet",
            output_dir / "ch26" / "hvs_vs_science_divergence.svg",
            _plot_hvs_vs_science_divergence,
        ),
        ("complexity_census.csv", output_dir / "ch27" / "complexity_census.svg", _plot_complexity_census),
        ("lang_comparison.parquet", output_dir / "ch28" / "lang_comparison.svg", _plot_lang_comparison),
        ("random_access.parquet", output_dir / "ch29" / "random_access_amp.svg", _plot_random_access),
        ("corruption_matrix.parquet", output_dir / "ch35" / "corruption_resilience.svg", _plot_corruption_resilience),
    ]
    for filename, out_path, plotter in specs:
        src = results_dir / filename
        if src.exists():
            df = pd.read_csv(src) if src.suffix == ".csv" else pd.read_parquet(src)
        else:
            df = pd.DataFrame()
        plotter(df, out_path)
        generated.append(out_path)

    sheet_path = output_dir / "ch26" / "overshoot_contact_sheet.png"
    default_corpus = corpus_dir or Path("bench/cache/full_corpus")
    _generate_overshoot_contact_sheet(
        sheet_path, corpus_dir=default_corpus if default_corpus.exists() else None
    )
    generated.append(sheet_path)
    return generated


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate publication figures from bench/results/.")
    parser.add_argument("--results-dir", "--results_dir", dest="results_dir", type=Path, default=Path("bench/results"))
    parser.add_argument("--output-dir", "--output_dir", dest="output_dir", type=Path, default=Path("figures"))
    parser.add_argument("--corpus-dir", "--corpus_dir", dest="corpus_dir", type=Path, default=None)
    args = parser.parse_args(argv)

    created = generate_all_figures(
        args.results_dir.resolve(),
        args.output_dir.resolve(),
        corpus_dir=args.corpus_dir.resolve() if args.corpus_dir else None,
    )
    print(f"Generated {len(created)} figure(s) in {args.output_dir}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
