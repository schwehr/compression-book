"""Verify paper integrity, citation parity, live URLs/DOIs, and CSV number alignment."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[3]
PAPER_DIR = ROOT / "papers" / "lerc"
QMD_PATH = PAPER_DIR / "lerc-compression-paper.qmd"
BIB_PATH = PAPER_DIR / "lerc-compression-paper.bibtex"
RESULTS_DIR = PAPER_DIR / "results"
FIGURES_DIR = PAPER_DIR / "figures"


def _parse_bib_entries(bib_text: str) -> dict[str, dict[str, str]]:
    entries: dict[str, dict[str, str]] = {}
    blocks = re.split(r"(?m)^@", bib_text)
    for blk in blocks[1:]:
        m = re.match(r"[a-zA-Z]+\s*\{\s*([^,\s]+)\s*,", blk)
        if not m:
            continue
        key = m.group(1)
        fields: dict[str, str] = {}
        for fm in re.finditer(r"(?im)^\s*(url|doi)\s*=\s*\{([^}]+)\}", blk):
            fields[fm.group(1).lower()] = fm.group(2).strip()
        entries[key] = fields
    return entries


def _check_url_or_doi(key: str, fields: dict[str, str]) -> tuple[bool, str]:
    url = fields.get("url", "")
    doi = fields.get("doi", "")
    if not url:
        return False, f"{key}: missing url field"

    if doi:
        cr_url = f"https://api.crossref.org/works/{doi}"
        try:
            r = requests.get(cr_url, timeout=15, headers={"User-Agent": "LERC-Paper-Verify/1.0"})
            if r.status_code == 200:
                return True, f"Crossref 200 ({doi})"
        except requests.RequestException as exc:
            return False, f"{key}: Crossref request error ({exc})"

    try:
        r = requests.get(
            url,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0"},
            stream=True,
            allow_redirects=True,
        )
        code = r.status_code
        r.close()
        if code in (200, 202, 206):
            return True, f"HTTP {code} ({url})"
        return False, f"{key}: HTTP {code} ({url})"
    except requests.RequestException as exc:
        return False, f"{key}: URL request error ({exc})"


def main() -> int:
    errors: list[str] = []
    qmd = QMD_PATH.read_text(encoding="utf-8")
    bib = BIB_PATH.read_text(encoding="utf-8")

    # 1. Zero (verify) tokens
    if "(verify)" in qmd or "(verify)" in bib:
        errors.append("Found unresolved '(verify)' token in paper or bibtex.")

    # 2. Strictly lowercase 'lidar' in paper prose/captions
    # Allow explicit capitalized occurrences only if none in .qmd
    if re.search(r"\bLiDAR\b|\bLidar\b", qmd):
        for i, ln in enumerate(qmd.splitlines(), 1):
            if re.search(r"\bLiDAR\b|\bLidar\b", ln):
                errors.append(f"L{i}: non-lowercase 'LiDAR'/'Lidar' found: {ln.strip()}")

    # 3. Never confuse hydrography (bathymetry) with hydrology
    if re.search(r"\bhydrolog\w*", qmd, re.IGNORECASE):
        for i, ln in enumerate(qmd.splitlines(), 1):
            if re.search(r"\bhydrolog\w*", ln, re.IGNORECASE):
                errors.append(f"L{i}: 'hydrolog*' found (verify hydrography vs hydrology): {ln.strip()}")

    # 4. Pure-ASCII / pdflatex safety check (no emoji/non-BMP characters)
    non_ascii = [(i + 1, ch) for i, ln in enumerate(qmd.splitlines()) for ch in ln if ord(ch) > 127]
    if non_ascii:
        errors.append(f"Found {len(non_ascii)} non-ASCII chars in .qmd (first: {non_ascii[:5]}).")

    # 5. BibTeX parity & primary link checks
    bib_entries = _parse_bib_entries(bib)
    cited_keys = set(re.findall(r"@([A-Za-z][A-Za-z0-9_-]*)", qmd))
    # Remove Pandoc structural cross-ref prefixes (fig-, tbl-, sec-, eq-)
    cite_keys = {k for k in cited_keys if not k.startswith(("fig-", "tbl-", "sec-", "eq-"))}

    missing_in_bib = sorted(cite_keys - set(bib_entries.keys()))
    if missing_in_bib:
        errors.append(f"Citations missing from .bibtex: {missing_in_bib}")

    unused_in_bib = sorted(set(bib_entries.keys()) - cite_keys)
    if unused_in_bib:
        errors.append(f"Unused entries in .bibtex: {unused_in_bib}")

    # Verify live URLs/DOIs
    print(f"Checking {len(bib_entries)} BibTeX URLs/DOIs live...")
    for key, fields in sorted(bib_entries.items()):
        ok, msg = _check_url_or_doi(key, fields)
        if not ok:
            errors.append(f"Dead BibTeX link: {msg}")

    # 6. Verify every figure image exists in PNG and PDF form
    fig_refs = re.findall(r"\((figures/[^)]+\.png)\)", qmd)
    for rel in fig_refs:
        png_p = PAPER_DIR / rel
        pdf_p = png_p.with_suffix(".pdf")
        if not png_p.exists() or not pdf_p.exists():
            errors.append(f"Missing figure pair: {png_p} / {pdf_p}")
    if len(fig_refs) != 6:
        errors.append(f"Expected 6 figures referenced, found {len(fig_refs)}: {fig_refs}")

    # 7. Spot-check headline empirical invariants against summary_tables.json + CSVs
    summary = json.loads((RESULTS_DIR / "summary_tables.json").read_text(encoding="utf-8"))
    if not summary.get("all_lossless_bit_exact"):
        errors.append("summary_tables.json reports all_lossless_bit_exact != True")
    if summary.get("max_nodata_leaked_pixels") != 0 or summary.get("max_valid_dropped_pixels") != 0:
        errors.append("summary_tables.json reports non-zero leaked or dropped pixels")

    df = pd.read_csv(RESULTS_DIR / "benchmark_results.csv", keep_default_na=False)
    bt_p2 = float(
        df[(df["dataset_id"] == "sonar_slope_bluetopo") & (df["codec"] == "gtiff_zstd_p2")]["ratio"].iloc[0]
    )
    if abs(bt_p2 - 11.6763) > 0.01:
        errors.append(f"BlueTopo ZSTD P2 ratio mismatch: {bt_p2}")

    # 8. Regression checks against Stage 3 adversarial review corrections
    stale_patterns = [
        r"76-Byte",
        r"~619",
        r"(?<!imagecodecs\.)numcodecs\.Lerc",
        r"\bLonberg\b",
        r"\b1638 m\b",
        r"Ninth Incubator",
        r"2\.7--48\.2 ms",
        r"<= 0\.421",
    ]
    for pat in stale_patterns:
        if re.search(pat, qmd) or re.search(pat, bib):
            errors.append(f"Found stale Stage 3 pattern '{pat}' in paper or bibtex.")

    sperr_01 = df[(df["codec"] == "sperr_pwe") & (df["max_z_error_req"] == 0.01)]
    sperr_med_bpp = float(sperr_01["bpp"].median())
    if abs(sperr_med_bpp - 3.774964) > 0.01:
        errors.append(f"sperr_pwe 0.01m median bpp mismatch: {sperr_med_bpp:.6f}")

    zfp_lossy = df[df["codec"] == "zfp_accuracy"]
    zfp_rel = float((zfp_lossy["max_abs_err"] / zfp_lossy["max_z_error_req"]).max())
    if zfp_rel > 0.489:
        errors.append(f"zfp_accuracy max relative error {zfp_rel:.6f} > 0.489")

    sperr_all = df[df["codec"] == "sperr_pwe"]
    sperr_rel = float((sperr_all["max_abs_err"] / sperr_all["max_z_error_req"]).max())
    if abs(sperr_rel - 1.007080) > 0.001:
        errors.append(f"sperr_pwe max relative error mismatch: {sperr_rel:.6f}")

    lerc_zstd_01 = df[(df["codec"] == "gtiff_lerc_zstd") & (df["max_z_error_req"] == 0.01)]
    lerc_zstd_med_ratio = float(lerc_zstd_01["ratio"].median())
    if abs(lerc_zstd_med_ratio - 5.71) > 0.02:
        errors.append(f"gtiff_lerc_zstd 0.01m median ratio mismatch: {lerc_zstd_med_ratio:.4f}")

    # 9. Typographic & Pandoc citation hygiene checks
    for i, ln in enumerate(qmd.splitlines(), 1):
        if re.match(r"^#+\s+\d+\.", ln):
            errors.append(f"L{i}: manual numbered heading conflicts with number-sections: {ln.strip()}")
        stripped_cites = re.sub(r"\[[^\]]*\]", "", ln)
        bare_cites = [
            m.group(1)
            for m in re.finditer(r"(?<![A-Za-z0-9_])@([A-Za-z][A-Za-z0-9_-]*)", stripped_cites)
            if not m.group(1).startswith(("fig-", "tbl-", "sec-", "eq-"))
        ]
        if bare_cites:
            errors.append(f"L{i}: unbracketed bibliography citation(s) {bare_cites}")
        for m in re.finditer(r"`([^`]+)`", ln):
            code_span = m.group(1)
            if re.search(r"(\^\{|\\text\{|\\le\b|\\ge\b|\\times\b)", code_span):
                errors.append(f"L{i}: literal LaTeX escape inside backticks: `{code_span}`")

    if errors:
        print("FAILED VERIFICATION:")
        for e in errors:
            print(" -", e)
        return 1

    print(
        f"VERIFIED! {len(cite_keys)} BibTeX keys 100% matched & reachable, "
        f"{len(fig_refs)} figures present, 0 style/citation/data errors."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
