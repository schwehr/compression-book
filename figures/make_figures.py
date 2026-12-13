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


def _plot_lossless_pareto(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    if df.empty:
        ax.set_title("Lossless Pareto Frontier (no data)")
    else:
        grouped = df.groupby("codec", as_index=False)[["ratio", "enc_mb_s", "dec_mb_s"]].median()
        for idx, row in grouped.iterrows():
            color = OKABE_ITO[idx % len(OKABE_ITO)]
            ax.scatter(
                row["enc_mb_s"],
                row["ratio"],
                color=color,
                s=70,
                label=str(row["codec"]),
                zorder=3,
            )
            ax.annotate(
                str(row["codec"]),
                (row["enc_mb_s"], row["ratio"]),
                textcoords="offset points",
                xytext=(5, 4),
                fontsize=8,
            )
        ax.set_xscale("log")
        ax.set_xlabel("Median Encode Throughput (MB/s, log scale)")
        ax.set_ylabel("Median Compression Ratio (raw / compressed)")
        ax.set_title("Lossless Compression Ratio vs. Encode Speed")
        ax.grid(True, linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_lossy_rd(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    finite_df = df.dropna(subset=["bpp", "psnr"]) if not df.empty else df
    if finite_df.empty:
        ax.set_title("Lossy Rate-Distortion Curves (no data)")
    else:
        grouped = finite_df.groupby(["codec", "bpp"], as_index=False)["psnr"].median()
        for idx, (codec, sub) in enumerate(grouped.groupby("codec")):
            sub_sorted = sub.sort_values("bpp")
            ax.plot(
                sub_sorted["bpp"],
                sub_sorted["psnr"],
                marker="o",
                color=OKABE_ITO[idx % len(OKABE_ITO)],
                label=str(codec),
            )
        ax.set_xlabel("Bits per Pixel / Value (bpp)")
        ax.set_ylabel("PSNR (dB)")
        ax.set_title("Lossy Rate-Distortion Frontiers")
        ax.legend(fontsize=8, loc="lower right")
        ax.grid(True, linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_complexity_census(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    if df.empty:
        ax.set_title("Code Complexity Census (no data)")
    else:
        sub = df.head(15)
        y = np.arange(len(sub))
        ax.barh(y, sub["c_cpp_rust_loc"].fillna(0), color=OKABE_ITO[0])
        ax.set_yticks(y)
        ax.set_yticklabels([str(c) for c in sub["codec"]], fontsize=8)
        ax.invert_yaxis()
        ax.set_xlabel("Source Lines of Code (LOC)")
        ax.set_title("Codec Implementation Footprint")
        ax.grid(True, axis="x", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_lang_comparison(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    if df.empty:
        ax.set_title("Cross-Language Throughput (no data)")
    else:
        grouped = df.groupby("language", as_index=False)[["encode_mb_s", "decode_mb_s"]].median()
        x = np.arange(len(grouped))
        width = 0.36
        ax.bar(x - width / 2, grouped["encode_mb_s"], width, label="Encode", color=OKABE_ITO[0])
        ax.bar(x + width / 2, grouped["decode_mb_s"], width, label="Decode", color=OKABE_ITO[1])
        ax.set_xticks(x)
        ax.set_xticklabels([str(lang) for lang in grouped["language"]], fontsize=8, rotation=20)
        ax.set_ylabel("Throughput (MB/s)")
        ax.set_title("Cross-Language Compression Throughput")
        ax.legend(fontsize=8)
        ax.grid(True, axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_random_access(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    if df.empty:
        ax.set_title("Random-Access Read & Decode Amplification (no data)")
    else:
        grouped = df.groupby("container", as_index=False)[["read_amp", "decode_amp"]].median()
        x = np.arange(len(grouped))
        width = 0.36
        ax.bar(x - width / 2, grouped["read_amp"], width, label="Read Amp", color=OKABE_ITO[2])
        ax.bar(x + width / 2, grouped["decode_amp"], width, label="Decode Amp", color=OKABE_ITO[3])
        ax.set_xticks(x)
        ax.set_xticklabels([str(c) for c in grouped["container"]], fontsize=8, rotation=20)
        ax.set_yscale("log")
        ax.set_ylabel("Amplification Factor (log scale)")
        ax.set_title("Subset & Overview Retrieval Amplification")
        ax.legend(fontsize=8)
        ax.grid(True, axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _plot_corruption_resilience(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    if df.empty:
        ax.set_title("Corruption & Truncation Recovery (no data)")
    else:
        pivot = df.pivot_table(
            index="codec",
            columns="fault_type",
            values="pixels_recovered_pct",
            aggfunc="median",
            fill_value=0.0,
        )
        im = ax.imshow(pivot.to_numpy(dtype=float), cmap="viridis", vmin=0.0, vmax=100.0, aspect="auto")
        ax.set_xticks(np.arange(len(pivot.columns)))
        ax.set_xticklabels([str(c) for c in pivot.columns], rotation=25, ha="right", fontsize=8)
        ax.set_yticks(np.arange(len(pivot.index)))
        ax.set_yticklabels([str(i) for i in pivot.index], fontsize=8)
        ax.set_title("Corruption & Truncation Recovery (% Pixels Recovered)")
        fig.colorbar(im, ax=ax, label="Recovered (%)")
    fig.tight_layout()
    fig.savefig(out_path, format="svg")
    plt.close(fig)


def _generate_overshoot_contact_sheet(out_path: Path) -> None:
    """Create a deterministic diagnostic contact sheet illustrating valid, overshoot, undershoot, and NaN."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    n = 128
    yy, xx = np.mgrid[0:n, 0:n]
    orig = ((xx + yy) / (2.0 * n)).astype(np.float64)
    # Inject valid boundary, Gibbs-like overshoot (>1), undershoot (<0), and NaN corner
    recon = orig.copy()
    recon[20:44, 20:44] = 1.15
    recon[56:80, 56:80] = -0.15
    recon[92:116, 92:116] = np.nan
    orig[92:116, 92:116] = np.nan

    rgba = render_diagnostic_diff_rgba(orig, recon, vmin=0.0, vmax=1.0)
    Image.fromarray(rgba, mode="RGBA").save(out_path)


def generate_all_figures(results_dir: Path, output_dir: Path) -> list[Path]:
    """Generate all benchmark charts and contact sheets from results_dir into output_dir."""
    generated: list[Path] = []
    specs = [
        ("bench_results.parquet", output_dir / "ch25" / "lossless_pareto.svg", _plot_lossless_pareto),
        ("distortion_results.parquet", output_dir / "ch26" / "lossy_rd_curves.svg", _plot_lossy_rd),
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
    _generate_overshoot_contact_sheet(sheet_path)
    generated.append(sheet_path)
    return generated


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate publication figures from bench/results/.")
    parser.add_argument("--results-dir", type=Path, default=Path("bench/results"))
    parser.add_argument("--output-dir", type=Path, default=Path("figures"))
    args = parser.parse_args(argv)

    created = generate_all_figures(args.results_dir.resolve(), args.output_dir.resolve())
    print(f"Generated {len(created)} figure(s) in {args.output_dir}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
