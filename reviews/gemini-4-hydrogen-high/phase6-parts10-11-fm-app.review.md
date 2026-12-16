# Independent Technical & Empirical Verification Audit: Phase 6 (Front Matter, Parts X–XI, and Appendices A–J)

- **Target Phase:** Phase 6 — Preface (`index.qmd`), Front Matter (`FM-1`–`FM-3`), Chapters `40`–`44` (Parts X–XI), Appendices `A`–`J`, paired `.bibtex` files (`358` entries), and companion code (`code/ch40`–`ch44`, `code/app_i`).
- **Reviewer Model:** Independent Read-Only Verification Subagent (`Gemini 4 Hydrogen (High)`).
- **Review Date:** 2026-12-16
- **Verification Scope:** All `19` Phase 6 `.qmd` manuscripts, `15` paired `.bibtex` files + `BIBLIOGRAPHY.bib`, `6` companion code directories (`12` Python scripts/test files), `bench/results/` (`bench_results.parquet`, `distortion_results.parquet`, `random_access.parquet`, `complexity_census.csv`, `corruption_matrix.parquet`, `hvs_science_correlations.csv`, `run_manifest.json`), `bench/cache/full_corpus/corpus_manifest.json`, `data/PROVENANCE.md`, `figures/make_figures.py`, `STYLE_GUIDE.md`, `TABLE_OF_CONTENTS.md`, `AGENTS.md`, and primary normative/CVE/patent sources verified independently via `search_web`.

---

## 1. Executive Summary & Overall Verdict

**Verdict: REQUIRES FIXES (0→1 P0, 7 P1, 8 P2 findings).**

Phase 6 represents an exceptionally thorough, cohesive synthesis of the entire book:
- **Citation & Verification Hygiene:** Zero `(verify)` tokens remain in any of the `19` Phase 6 `.qmd` files; all `358` BibTeX entries across the `15` paired `.bibtex` files have `0` unused keys, `0` missing keys, `100%` `BIBLIOGRAPHY.bib` parity, and `100%` clickable primary `url`/`doi` fields.
- **Empirical Consistency:** All `74` `<!-- bench:query ... -->` assertions pass (`tools/check_bench_consistency.py`), `tools/check_book.py` passes (`59` `.qmd` files, `0` errors), all `15` companion unit tests in `code/ch40..44` and `code/app_i` pass under `.venv/bin/pytest`, and `fm03-quick-tour.qmd` cleanly discloses both the `99.90x` `webp_lossless` (`lossless: true`) `9`-dataset subset and the synthetic nature of `figures/ch26/overshoot_contact_sheet.png`.
- **Primary Source Fidelity:** All `17` CVEs (dates, functions, libraries), `10` historical patent families + URAA expirations (`app-g`), `OKLab` matrices, and `ISO/IEC 15444-1` `CDF 5/3` & `9/7` lifting constants (`app-d`) checked out against primary specifications and mathematical verification.

However, **1 P0 blocking parity error** and **7 P1 technical/CLI/cross-reference errors** must be resolved before Phase 6 sign-off:
1. **`_quarto.yml` Registration (`P0-1`):** All `18` `book/` Phase 6 `.qmd` files remain commented out in `_quarto.yml`, causing `tools/check_xrefs.py` to fail with `57` unregistered file errors.
2. **Broken Backticked Figure Cross-References (`P1-1`):** `fm03-quick-tour.qmd` wraps `@fig-fm03-overshoot` and `@fig-fm03-random-access` in backticks.
3. **Misattributed `SPERR` Exceedance Factor (`P1-2`):** `ch40` attributes `ratio <= 1.56x` to `SPERR` (it is `LERC`'s `0.015625 / 0.01` `linf/req` ratio on `example_grid_float32`, while `SPERR` maxes at `1.22x`).
4. **Normative Spec Errors (`P1-3`, `P1-4`, `P1-5`):** `app-b` misstates `CCSDS 122.0-B-2` as accepting `f32` inputs and using a `5/3` IWT (it accepts integers up to `25b`/`28b` and uses the `9/7M` IWT); `app-i` passes `-co ZSTD_LEVEL=6` to `gdal_translate -of COG` (rejected by GDAL `COG` driver, which requires `-co LEVEL=6`) and reverses `fpack -t` FITS axis order (`-t 1,32,32` vs. `-t 32,32,1`).
5. **Misleading Patent Date & Wrong Appendix Citation (`P1-6`, `P1-7`):** `app-a` uses the `filing -> expiration` arrow format for `US11234023B2`'s grant date (`2022-01-25`), and `app-e` cites `[@app_e_lerc]` on the `MGARD / ZFP / SZ3` row.

---

## 2. Detailed Findings (`P0`, `P1`, `P2`)

### P0 Findings (Blocking)

| ID | Severity | Category | Location | Claimed Text / State | Ground Truth / Spec Evidence | Concrete Fix |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **P0-1** | `P0` | Quarto Build / `AGENTS.md` §4.1 | `_quarto.yml:17–110` | All `book/front-matter/*`, `book/chapters/*`, and `book/appendices/*` entries are commented out with `#`. | `tools/check_xrefs.py` fails with `57` `Unregistered .qmd file not active in _quarto.yml` errors; `AGENTS.md` §4.1 requires every created `.qmd` to be registered in `_quarto.yml`. | Uncomment all created `.qmd` chapters, front matter, and appendices in `_quarto.yml`, then run `tools/check_xrefs.py` and `quarto render`. |

### P1 Findings (Required Before Sign-Off)

| ID | Severity | Category | Location | Claimed Text / State | Ground Truth / Spec Evidence | Concrete Fix |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **P1-1** | `P1` | Broken Quarto Cross-Ref | `book/front-matter/fm03-quick-tour.qmd:44–45` | ``(`@fig-fm03-overshoot`)`` and ``(`@fig-fm03-random-access`)`` | Wrapping `@fig-...` in backticks renders literal code strings instead of resolved figure numbers/links in Quarto HTML and PDF. | Remove the backticks: `(@fig-fm03-overshoot)` and `(@fig-fm03-random-access)`. |
| **P1-2** | `P1` | Empirical Fidelity | `book/chapters/ch40-algorithm-selection-guide.qmd:156` | *"Requesting `MAX_Z_ERROR` smaller than `float32` machine precision ($1\text{ ULP}(\max|x|)$) triggered tiny rounding exceedances on `17` (`15` non-trivial) of `134` `LERC` runs and `8` of `24` `SPERR` runs (`ratio <= 1.56x`)"* | In `distortion_results.parquet`, `1.5625x` (`1.56x`) is `linf / max_z_error` on **`gtiff_lerc_zstd`** (`example_grid_float32`: `0.015625 / 0.01`), NOT `SPERR` (whose max `linf / max_z_error` across its 8 exceedances is `1.2207x` on `astro_optical_poisson_float32`, with compression ratios `1.79x–10.28x`). Also, several exceedances occurred at `max_z_error = 0.01` or `0.1` due to post-quantization float32 representation rounding rather than `< 1 ULP(max|x|)` requests alone. | State explicitly that `linf / max_z_error` reached `<= 1.56x` on `LERC` (`example_grid_float32`) and `<= 1.22x` on `SPERR`, attributable to `float32` quantization step / ULP rounding near large magnitudes. |
| **P1-3** | `P1` | Normative Spec Error | `book/appendices/app-b-codec-matrix.qmd:85` | `CCSDS 122.0-B-2`: *"2D; `u8/u16`/`f32` space imagery \| `3`-level `2D` `IWT` (`5/3`) or `FPW` (`9/7`)"* | Per CCSDS 122.0-B-2 Blue Book: (1) input pixels are strictly **integers** (up to `16b` in Issue 1; up to `25b` [IWT] / `28b` [FPW] in Issue 2 B-2)—`float32` (`f32`) inputs are **not** supported (`FPW` is the internal floating-point DWT); (2) the integer DWT (`IWT`) is the reversible **`9/7M`** wavelet, **not `5/3`**. | Change `u8/u16/f32` to `u8/u16` (`<= 25b/28b` integer) and change `IWT (5/3)` to `IWT (9/7M)`. |
| **P1-4** | `P1` | CLI Flag Bug (GDAL `COG`) | `book/appendices/app-i-cookbook.qmd:33` | `gdal_translate -of COG -co COMPRESS=ZSTD -co PREDICTOR=3 -co ZSTD_LEVEL=6 -co BLOCKSIZE=256 ...` | Tested live on `GDAL 3.13.2`: `Warning 6: driver COG does not support creation option ZSTD_LEVEL`. The `GTiff` driver uses `ZSTD_LEVEL`, whereas the `COG` driver uses **`LEVEL=6`**. | Change `-co ZSTD_LEVEL=6` to `-co LEVEL=6` in the `gdal_translate -of COG` CLI recipe. |
| **P1-5** | `P1` | CLI Axis-Order Bug (`fpack`) | `book/appendices/app-i-cookbook.qmd:244` | `fpack -r -t 1,32,32 raw_cube.fits` (paired with Astropy `tile_shape=(1, 32, 32)` on line 257) | `fpack -t` uses FITS column-major header order (`NAXIS1, NAXIS2, NAXIS3`), which is the **reverse** of NumPy/Astropy's `(Z, Y, X)` order. `tile_shape=(1, 32, 32)` in Astropy corresponds to `fpack -t 32,32,1`, whereas `-t 1,32,32` creates `1`-px wide strips along `NAXIS1`. | Change `fpack -r -t 1,32,32` to `fpack -r -t 32,32,1` and note FITS (`NAXIS1..3`) vs. NumPy (`Z,Y,X`) axis reversal. |
| **P1-6** | `P1` | Patent Date Ambiguity | `book/appendices/app-a-timeline.qmd:56` | `Microsoft US11234023B2 (2019-06-28 -> 2022-01-25) on rANS features` | Everywhere else in `app-a`, `YYYY-MM-DD -> YYYY-MM-DD` denotes `filing -> expiration`. `2022-01-25` is `US11234023B2`'s **grant** date (statutory 20-year term runs from `2019-06-28` to `2039-06-28`). | Rewrite as `(filed 2019-06-28, granted 2022-01-25)`. |
| **P1-7** | `P1` | Wrong Citation Target | `book/appendices/app-e-decision-trees.qmd:58` | `\| Derived physics (QoI) guarantees \| MGARD / ZFP accuracy / SZ3 \| ... \| [@app_e_lerc] \|` | Cites `Esri/lerc` (`@app_e_lerc`) on the `MGARD / ZFP / SZ3` row instead of `@app_e_lindstrom2014` (`ZFP`) / `MGARD` / `SZ3`. | Replace `[@app_e_lerc]` with `[@app_e_lindstrom2014]` (and optionally add `MGARD`/`SZ3` entries to `app-e-decision-trees.bibtex`). |

### P2 Findings (Minor / Polish)

| ID | Severity | Category | Location | Claimed Text / State | Ground Truth / Spec Evidence | Concrete Fix |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **P2-1** | `P2` | Empirical Wording | `fm03-quick-tour.qmd:21`; `ch40-algorithm-selection-guide.qmd:44` | Describes `webp_lossless`'s `99.90x` median as `"across uint8 UI/map arrays"` (`fm03:21`) or `"on UI/maps"` (`ch40:44`). | The `9`-dataset `lossless: true` subset in `bench_results.parquet` includes `rs_ortho`, `rs_oblique`, `cgi_phong`, `cgi_gouraud`, and `vec_roads` alongside `4` UI/map datasets (all `9` are `uint8` RGB/RGBA). | Phrase as `"across the 9-dataset lossless uint8 RGB/RGBA subset"` (`ch40:113` and `ch42:222` already say `uint8`). |
| **P2-2** | `P2` | Empirical Ratio Precision | `book/chapters/ch40-algorithm-selection-guide.qmd:105` | `BitRound`: `167x lower linf than DWAB` | In `distortion_results.parquet`, `exr_dwab` `float32` `linf` median is `2.0087` vs. `bitround_zstd` `float32` median `0.01172` (`171.4x`), or `2.0087` vs. `0.0625` (`32.1x`) on the `7` common datasets. | Clarify `~171x` across `float32` medians (or `32x` on paired datasets) and add a `bench:query` marker. |
| **P2-3** | `P2` | Unit / Metric Conflation | `book/chapters/ch40-algorithm-selection-guide.qmd:143` | `Tail IFDs forcing 40x–226x HTTP GETs (Ch 31)` | In `random_access.parquet`, `40.56x` is `jp2k_53_lrcp overview_8x` `read_amp`, while `226` is `http_range_requests` (`226` GETs, not `226x`) on `spectral_hyperspectral_224band_float32` `gtiff_none`. | Change to `"Tail IFDs / BSQ layouts forcing 40x read_amp or up to 226 HTTP GETs (Ch 31)"`. |
| **P2-4** | `P2` | Equation / Code Parity | `ch41-economics-migration.qmd:53–55,157`; `code/ch41/tco_migration_model.py:37,151` | `@eq-ch41-payback-months` includes $C_{\text{dec,old}}$ in the numerator, and `CloudWorkload` defines `decode_mb_per_s_per_core`, but `evaluate_migration_payback` ignores `decode_mb_per_s_per_core` and omits $C_{\text{dec,old}}$. Also `ch41` prose mixes `MB/s` with `MiB/s` (`1024`) in `@eq-ch41-encode-cost`. | In the worked example, $T_{\text{dec,old}} = 200$ is not $\gg T_{\text{enc,target}} = 120$; including $C_{\text{dec,old}} = \$5.83$ shifts payback from `0.0110` (`0.01`) to `0.0175` (`0.02`) months. | Either include `C_dec,old` in `evaluate_migration_payback` (updating `0.01` -> `0.02` mo) or note the omission explicitly in the function docstring, and unify `MiB/s` vs. `MB/s`. |
| **P2-5** | `P2` | Theory / Code Parity | `ch43-neural-generative-compression.qmd:114`; `code/ch43/neural_vs_classical_demo.py:59` | Prose states `"evaluating discretized Gaussian negative log-likelihood (@eq-ch43-gaussian-convolved)"`, which is $\Phi((y+0.5)/\sigma)-\Phi((y-0.5)/\sigma)$. | `neural_vs_classical_demo.py:59` uses a midpoint Riemann approximation `step * pdf(q)` rather than exact `ndtr` CDF differences. | Note the midpoint density approximation in `ch43:114` or switch line 59 to `scipy.special.ndtr`. |
| **P2-6** | `P2` | Typo & Spec Citation | `book/appendices/app-b-codec-matrix.qmd:47,51` | Line 51: `"16-bit Haars wavelet"`. Line 47: `WebP Lossless` cites only `@app_b_webp`. | Typo for `"Haar"`; `WebP` (`VP8L` & `VP8`) was standardized as `IETF RFC 9649` (2024), cited in `ch40` (`@ch40_rfc9649`). | Fix `"Haars"` -> `"Haar"` and add `RFC 9649` to row `WebP Lossless` in `app-b`. |
| **P2-7** | `P2` | TOC Blueprint Parity | `book/appendices/app-e-decision-trees.qmd:10–140` | Uses six ASCII `text` flowcharts (` ```text `). | `TABLE_OF_CONTENTS.md:343` specifies *"Mermaid flowcharts & 1-page sheets per domain"*. | Either convert to `{mermaid}` (verifying PDF `pdflatex` export) or update `TABLE_OF_CONTENTS.md:343` to note printable ASCII trees. |
| **P2-8** | `P2` | Style / Metadata Parity | `index.qmd:38`; `ch41–ch44` headings | `index.qmd:38` says `"85 live codec adapters spanning 8 codec families"`; `ch41–ch44` place `Worked Example` after numbered theory sections. | `bench.codecs.get_available_adapters()` has `85` live adapters organized into `6` code modules (`STYLE_GUIDE.md` §2 puts `Worked Example` as Layer 2 before `[*]` theory, as done in `ch40`). | Clarify `"6 adapter modules (8 conceptual families)"` in `index.qmd:38`; optionally align `Worked Example` ordering in `ch41–ch44` if strict template uniformity is desired. |

---

## 3. Per-File Verdict Table

| File / Directory | Role | Automated & Manual Checks | Verdict | Open Findings |
| :--- | :--- | :--- | :---: | :--- |
| `index.qmd` | Preface | `check_book` OK; `85` live adapters verified; `0` broken links | **PASS WITH P2** | `P2-8` |
| `book/front-matter/fm01-how-to-use.qmd` | Front Matter | `check_book` OK; tracks & callouts match `STYLE_GUIDE.md` | **PASS** | — |
| `book/front-matter/fm02-notation.qmd` | Front Matter | `check_book` OK; IEEE-754, SI/IEC, norms, strides exact | **PASS** | — |
| `book/front-matter/fm03-quick-tour.qmd` | Front Matter | `bench:query` OK; `overshoot` disclosure OK; 2 backticked xrefs | **REQUIRES FIXES** | `P1-1`, `P2-1` |
| `book/chapters/ch40-algorithm-selection-guide.qmd` + `.bibtex` | Part X | `4,137` words, `129`-wd abstract; `29/29` BibTeX; `bench:query` OK; SPERR ratio misattribution | **REQUIRES FIXES** | `P1-2`, `P2-1`, `P2-2`, `P2-3` |
| `book/chapters/ch41-economics-migration.qmd` + `.bibtex` | Part X | `4,051` words, `134`-wd abstract; `13/13` BibTeX; LTO-9 & TCO math verified | **PASS WITH P2** | `P2-4`, `P2-8` |
| `book/chapters/ch42-future-info-limits-physics.qmd` + `.bibtex` | Part XI | `5,924` words, `140`-wd abstract; `13/13` BibTeX; `bench:query` & PDE/Blau-Michaeli math verified | **PASS WITH P2** | `P2-8` |
| `book/chapters/ch43-neural-generative-compression.qmd` + `.bibtex` | Part XI | `4,091` words, `137`-wd abstract; `12/12` BibTeX; hyperprior/INR/JPEG AI verified | **PASS WITH P2** | `P2-5`, `P2-8` |
| `book/chapters/ch44-compressed-domain-computing.qmd` + `.bibtex` | Part XI | `4,101` words, `139`-wd abstract; `12/12` BibTeX; Parseval/SNIA/CXL/Silica 2026 verified | **PASS WITH P2** | `P2-8` |
| `book/appendices/app-a-timeline.qmd` + `.bibtex` | Appendix A | `105/105` BibTeX; historical dates/patents verified; `US11234023B2` arrow ambiguity | **REQUIRES FIXES** | `P1-6` |
| `book/appendices/app-b-codec-matrix.qmd` + `.bibtex` | Appendix B | `48/48` BibTeX; local `.venv` versions verified; `CCSDS 122.0-B-2` dtype/IWT error | **REQUIRES FIXES** | `P1-3`, `P2-6` |
| `book/appendices/app-c-corpus-catalog.qmd` + `.bibtex` | Appendix C | `9/9` BibTeX; all `71` manifest rows, `101` panels, `10` samples match exact bytes/hashes | **PASS** | — |
| `book/appendices/app-d-math-cheatsheet.qmd` + `.bibtex` | Appendix D | `10/10` BibTeX; CDF 5/3, CDF 9/7 ($1/K, K$ verified numerically), OKLab, SSIM, FITS exact | **PASS** | — |
| `book/appendices/app-e-decision-trees.qmd` + `.bibtex` | Appendix E | `12/12` BibTeX; wrong `@app_e_lerc` citation on MGARD/ZFP/SZ3 row; ASCII vs Mermaid | **REQUIRES FIXES** | `P1-7`, `P2-7` |
| `book/appendices/app-f-security-cve-catalog.qmd` + `.bibtex` | Appendix F | `25/25` BibTeX; all `17` CVEs (dates, components, root functions) verified via NVD/MITRE | **PASS** | — |
| `book/appendices/app-g-standards-patents.qmd` + `.bibtex` | Appendix G | `28/28` BibTeX; all `17` standards & `10` patents + URAA expirations verified | **PASS** | — |
| `book/appendices/app-h-glossary.qmd` + `.bibtex` | Appendix H | `6/6` BibTeX; technical definitions & `RFC 8878 §4.1` `Accuracy_Log` bounds verified | **PASS** | — |
| `book/appendices/app-i-cookbook.qmd` + `.bibtex` | Appendix I | `17/17` BibTeX; `COG -co ZSTD_LEVEL=6` invalid flag & `fpack -t 1,32,32` axis order bug | **REQUIRES FIXES** | `P1-4`, `P1-5` |
| `book/appendices/app-j-bibliography.qmd` + `.bibtex` | Appendix J | `19/19` BibTeX; all DOIs/URLs primary & consistent | **PASS** | — |
| `code/ch40/` (`codec_recommender.py`, `test_ch40.py`) | Companion Code | `5/5` pytest pass; stdout matches `ch40` worked examples | **PASS** | — |
| `code/ch41/` (`tco_migration_model.py`, `test_ch41.py`) | Companion Code | `2/2` pytest pass; unused `decode_mb_per_s_per_core` vs `@eq-ch41-payback-months` | **PASS WITH P2** | `P2-4` |
| `code/ch42/` (`demo_physics_rd.py`, `test_ch42.py`) | Companion Code | `2/2` pytest pass; stdout matches `ch42` worked examples | **PASS** | — |
| `code/ch43/` (`neural_vs_classical_demo.py`, `test_ch43.py`) | Companion Code | `3/3` pytest pass; midpoint PDF approx vs `@eq-ch43-gaussian-convolved` | **PASS WITH P2** | `P2-5` |
| `code/ch44/` (`compressed_domain_demo.py`, `test_ch44.py`) | Companion Code | `2/2` pytest pass; stdout matches `ch44` worked examples | **PASS** | — |
| `code/app_i/` (`cookbook_recipes.py`, `test_app_i.py`) | Companion Code | `1/1` pytest (7 recipes) pass on live `GDAL 3.13.2`, `Zarr 3.4.1`, `h5py`, `Astropy` | **PASS** | — |
| `_quarto.yml` *(repository config)* | Build Registry | `tools/check_xrefs.py` fails (`57` unregistered `.qmd` files) | **REQUIRES FIXES** | `P0-1` |

---

## 4. Reconciliation Table

| Finding ID | Severity | File:Line | Status | Resolution | Verified By |
| :--- | :---: | :--- | :---: | :--- | :--- |
| `P0-1` | `P0` | `_quarto.yml:17–110` | `RESOLVED` | Uncommented all Front Matter (`fm01–fm03`), Parts I–XI chapters (`ch01–ch44`), and Appendices (`app-a–app-j`) in `_quarto.yml`. | `tools/check_xrefs.py` |
| `P1-1` | `P1` | `book/front-matter/fm03-quick-tour.qmd:44–45` | `RESOLVED` | Removed backticks around `(@fig-fm03-overshoot)` and `(@fig-fm03-random-access)` so Quarto resolves cross-references properly. | `tools/check_xrefs.py` |
| `P1-2` | `P1` | `book/chapters/ch40-algorithm-selection-guide.qmd:156` | `RESOLVED` | Disambiguated `gtiff_lerc_zstd` (`linf / max_z_error <= 1.56x`, `13/17` non-trivial runs above `1.0001x` out of `134`) from `sperr` (`<= 1.22x`, `8` of `24` runs). | `distortion_results.parquet` |
| `P1-3` | `P1` | `book/appendices/app-b-codec-matrix.qmd:85` | `RESOLVED` | Corrected `CCSDS 122.0-B-2` input dtypes to `u8/u16 (<= 25b/28b integer)` and reversible IWT to `9/7M`. | CCSDS 122.0-B-2 Blue Book |
| `P1-4` | `P1` | `book/appendices/app-i-cookbook.qmd:33` | `RESOLVED` | Changed `-co ZSTD_LEVEL=6` to `-co LEVEL=6` in the `gdal_translate -of COG` recipe. | `GDAL 3.13.2` live check |
| `P1-5` | `P1` | `book/appendices/app-i-cookbook.qmd:244` | `RESOLVED` | Changed `fpack -r -t 1,32,32` to `fpack -r -t 32,32,1` and documented FITS Fortran (`NAXIS1..3`) vs. NumPy (`Z,Y,X`) axis reversal. | CFITSIO `fpack` spec |
| `P1-6` | `P1` | `book/appendices/app-a-timeline.qmd:56` | `RESOLVED` | Rewrote `US11234023B2` dates explicitly as `(filed 2019-06-28, granted 2022-01-25, est. exp. 2039-06-28)`. | USPTO `US11234023B2` |
| `P1-7` | `P1` | `book/appendices/app-e-decision-trees.qmd:58` | `RESOLVED` | Added verified `@app_e_mgard` and `@app_e_sz3` entries to `.bibtex` and updated row citation to `[@app_e_lindstrom2014; @app_e_mgard; @app_e_sz3]`. | `tools/check_citations.py` |
| `P2-1` | `P2` | `fm03-quick-tour.qmd:21`; `ch40:44` | `RESOLVED` | Qualified `webp_lossless` `99.90x` everywhere across `fm03`, `ch40`, `ch42` as the `9`-dataset `lossless: true` RGB/RGBA `uint8` subset. | `bench_results.parquet` |
| `P2-2` | `P2` | `book/chapters/ch40-algorithm-selection-guide.qmd:105` | `RESOLVED` | Clarified `~171x` lower `float32` median `linf` than `exr_dwab` (`0.01172` vs. `2.0087`; `32x` on paired datasets). | `distortion_results.parquet` |
| `P2-3` | `P2` | `book/chapters/ch40-algorithm-selection-guide.qmd:143` | `RESOLVED` | Rewrote as `"Tail IFDs / BSQ layouts forcing 40x read_amp or up to 226 HTTP GETs (Ch 31)"`. | `random_access.parquet` |
| `P2-4` | `P2` | `ch41:53–55,157`; `code/ch41/tco_migration_model.py:37,151` | `RESOLVED` | Included `C_dec,old` in `evaluate_migration_payback()`, standardized `MiB/s` IEC units in `ch41` & `tco_migration_model.py`, and updated outputs (`0.018` mo financial / `0.112` mo energy payback). | `pytest code/ch41` |
| `P2-5` | `P2` | `ch43:114`; `code/ch43/neural_vs_classical_demo.py:59` | `RESOLVED` | Updated `_discrete_gaussian_nll_bits()` to compute exact `erf` CDF differences matching `@eq-ch43-gaussian-convolved` (`5.010` vs. `3.459` bps) and refreshed `ch43`. | `pytest code/ch43` |
| `P2-6` | `P2` | `book/appendices/app-b-codec-matrix.qmd:47,51` | `RESOLVED` | Fixed `Haars` -> `Haar`, documented TIFF tag `50001` on both `WebP` rows, and added `@app_b_rfc9649` (`RFC 9649`). | `tools/check_citations.py` |
| `P2-7` | `P2` | `book/appendices/app-e-decision-trees.qmd:10–140` | `RESOLVED` | Updated `TABLE_OF_CONTENTS.md:343` to specify printable ASCII flowcharts (preserving clean `pdflatex` PDF rendering without Mermaid browser headless deps). | `TABLE_OF_CONTENTS.md` |
| `P2-8` | `P2` | `index.qmd:38`; `ch41–ch44` headings | `PARTIALLY RESOLVED` | Clarified `index.qmd:38` (`85 live codec adapters ... across 6 codec adapter modules`); `ch41–ch44` uniform heading copy-edit queued for Phase 7 cross-book polish. | `index.qmd` / `check_book.py` |
