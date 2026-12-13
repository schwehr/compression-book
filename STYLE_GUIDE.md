# Editorial & Technical Style Guide (`STYLE_GUIDE.md`)

This style guide governs every `.qmd` chapter, front-matter section, appendix, `.bibtex` file, companion code snippet, and generated figure in *Compression for Raster Images and Multidimensional Matrices*. Compliance is enforced programmatically by `tools/check_book.py`, `tools/check_xrefs.py`, `tools/check_citations.py`, `tools/build_bibliography.py`, and `tools/check_bench_consistency.py`.

---

## 1. Four-Layer Novice-to-Expert Pedagogy

Every chapter progresses intentionally through four layers so novices build intuition before encountering formal proofs or bit-level state machines, while experts still get complete rigor:

1. **Layer 1 — Concrete Intuition & Everyday Analogy**: Visual comparison, physical/paper exercise, or plain-language mental model requiring no prerequisites beyond basic arithmetic.
2. **Layer 2 — Worked Numerical / Bit-Level Example**: Hand-traceable `4×4` or `8×8` pixel patch, exact Huffman/Golomb-Rice/rANS step, IEEE-754 bit breakdown, or runnable CLI/Python snippet (`gdal_translate`, `tiffinfo`, Python).
3. **Layer 3 — Formal Mathematical & Algorithmic Specification (`[*]`)**: Mark advanced derivations (e.g., Shannon $R(D)$, DCT/lifting matrices, MQ-coder renormalization, Lagrangian RDO) with `[*]` in the subsection heading so Track A readers can skim them on a first pass without losing continuity.
4. **Layer 4 — Systems, Hardware, Adversarial & Production Reality**: Empirical benchmark tables/figures from `bench/results/`, memory/SIMD/cloud I/O behavior, parser security/CVE surfaces, corruption resilience, and actionable selection guidance.

---

## 2. Standardized Quarto Chapter Template

Target length: **4,000–7,500 words** per chapter (deep-technical codec or empirical benchmark chapters may extend up to **10,000 words**).

Every `book/chapters/chNN-slug.qmd` MUST include YAML front matter, a 120–180-word abstract, numbered `#sec-chNN-*` anchors, and the exact heading skeleton below:

```markdown
---
title: "Chapter N: Title"
subtitle: "Part X — Part Title"
---

**In this chapter.** 120–180-word abstract stating learning outcomes and relevant reader tracks (Track A–E).

## N.1 Core Intuition & Concrete Problem {#sec-chNN-intuition}

## N.2 Worked Example (Hand Calculation / Bits / Pixels) {#sec-chNN-worked}

## N.3 Deep Technical & Algorithmic Foundations [*] {#sec-chNN-theory}

<!-- Additional numbered sections N.4..N.k as needed -->

## Benchmark Spotlight {#sec-chNN-benchmark}

<!-- Link figures and tables directly to bench/results/ using bench:query markers -->

## Media, Hardware & Access {#sec-chNN-media-hardware}

## Failure, Security & Lineage {#sec-chNN-failure-security}

## Try It Yourself {#sec-chNN-try-it}

<!-- Tested snippet in code/chNN/ -->

## Key Takeaways {#sec-chNN-takeaways}

<!-- 5–8 concise, actionable bullets -->

## Exercises {#sec-chNN-exercises}

### Novice (Conceptual)
### Intermediate (Coding & Empirical)
### Expert (Research & Mathematics)

## References {#sec-chNN-references}

::: {#refs}
:::
```

### Recurring Quarto Callout Blocks

Use standardized Quarto callout blocks consistently across chapters:

- `::: {.callout-note title="Intuition Check"}` — plain-language sanity check for novices.
- `::: {.callout-tip title="Bits on the Wire"}` — exact header layout, TIFF tag, marker byte, or IEEE-754 bit structure.
- `::: {.callout-warning title="Trap Alert"}` — common real-world misuse (e.g., `4:2:0` on categorical maps, `NoData` bleeding into lossy wavelets).
- `::: {.callout-note title="Historical Note"}` — historical context cross-linked to `Appendix A`.
- `::: {.callout-important title="Security & Resilience"}` — CVE pattern, decompression bomb vector, or truncation limit.

---

## 3. Terminology, Acronyms & Cross-References

- **Define on First Use**: Spell out every acronym on first appearance in each Part/chapter (e.g., *Cloud Optimized GeoTIFF (COG)*, *Signal-to-Quantization-Noise Ratio (SQNR)*) and cross-link technical terms to `Appendix H` (Glossary).
- **Quarto Cross-Reference Prefixes**:
  - Sections: `{#sec-...}` referenced via `@sec-...`
  - Figures: `{#fig-...}` referenced via `@fig-...`
  - Tables: `{#tbl-...}` referenced via `@tbl-...`
  - Equations: `{#eq-...}` referenced via `@eq-...`
- **Units & Bit Conventions**: Follow `FM-2` strictly (`b` for bits, `B` for bytes, `bpp` for bits/pixel, `bpv` for bits/value, SI `MB` = $10^6$ B vs. IEC `MiB` = $2^{20}$ B).

---

## 4. Honesty, `(verify)` Lifecycle & 100% Linked Primary Citations

1. **`(verify)` Token Policy**: Any uncertain date, patent ID, CVE ID, standard clause, or external figure MUST carry `(verify)` inline during drafting. Phase 7 enforces `0` remaining `(verify)` tokens via `tools/check_citations.py`.
2. **Paired `.bibtex` Files**: Every `chNN-slug.qmd` and `app-X-slug.qmd` has a paired `.bibtex` file in the same directory (`chNN-slug.bibtex`, `app-X-slug.bibtex`). Run `python tools/build_bibliography.py` to merge them into `BIBLIOGRAPHY.bib`.
3. **100% Clickable Primary Links**:
   - Every `.bibtex` entry MUST include a `url` or `doi` field pointing directly to the primary source (DOI resolver `https://doi.org/...`, RFC/ISO/ITU/CCSDS/OGC/DICOM spec URL, NVD/MITRE/vendor CVE advisory, USPTO/EPO/Google Patents URL, or upstream source repository).
   - Every prose primary citation and research dossier entry MUST include a clickable Markdown link `[Label](https://...)` or Pandoc `[@key]` backed by a linked `.bibtex` record.
   - `tools/check_citations.py --require-primary-links --check-urls` validates key parity and HTTP/DOI reachability.

---

## 5. Benchmark Consistency Markers (`check_bench_consistency.py`)

Any table, callout, or prose block quoting empirical numbers from `bench/results/` MUST include a machine-readable HTML comment immediately preceding or surrounding the block so `tools/check_bench_consistency.py` can verify exact numeric agreement (within specified rounding tolerance):

```markdown
<!-- bench:query file="bench_results.parquet" filter="codec=='ZSTD' and dtype=='float32'" metric="ratio" agg="median" expected="1.42" tol="0.02" -->
```

Supported files: `bench_results.parquet`, `distortion_results.parquet`, `random_access.parquet`, `corruption_matrix.parquet`, `lang_comparison.parquet`, and `complexity_census.csv`.

---

## 6. Visual, Palette & Diagnostic Colormap Standards

1. **Colorblind-Safe Palettes**: All categorical charts use the **Okabe-Ito** 8-color palette; continuous heatmaps and sequential surfaces use **`viridis`** or **`cividis`** (never `jet` or rainbow colormaps).
2. **`example_grid` Diagnostic Overshoot & `NoData` Convention**: Residual, overview, and lossy difference contact sheets follow Kurt Schwehr's `example_grid` diagnostic standard:
   - **Grayscale**: Values strictly inside valid input `[min, max]` bounds.
   - **Red**: Positive overshoot above valid maximum (ringing / Gibbs / spline overshoot).
   - **Blue**: Negative undershoot below valid minimum.
   - **Magenta**: `NaN` or `NoData` sentinel pixels (must remain isolated and never bleed across valid boundaries).
3. **Vector + Raster Output**: Charts are generated deterministically by `figures/make_figures.py` as **SVG** (primary for HTML and PDF vector fidelity) plus **PNG** contact sheets for pixel-level diagnostics, with provenance recorded in `figures/LICENSES.md`.
