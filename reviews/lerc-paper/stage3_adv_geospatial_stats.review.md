# Stage 3 Adversarial Review (Axis 2: Empirical Statistics, Geospatial Physics, Hydrography & Style)

- **Target Manuscript:** [lerc-compression-paper.qmd](file:///usr/local/google/home/schwehr/sdd-books/compression/papers/lerc/lerc-compression-paper.qmd)
- **Ground-Truth Artifacts Audited:**
  - [dataset_manifest.json](file:///usr/local/google/home/schwehr/sdd-books/compression/papers/lerc/results/dataset_manifest.json)
  - [summary_tables.json](file:///usr/local/google/home/schwehr/sdd-books/compression/papers/lerc/results/summary_tables.json)
  - [benchmark_results.csv](file:///usr/local/google/home/schwehr/sdd-books/compression/papers/lerc/results/benchmark_results.csv) (`480` rows)
  - [level_sweep.csv](file:///usr/local/google/home/schwehr/sdd-books/compression/papers/lerc/results/level_sweep.csv) (`156` rows)
  - [lerc_versions_comparison.csv](file:///usr/local/google/home/schwehr/sdd-books/compression/papers/lerc/results/lerc_versions_comparison.csv) (`192` rows)
  - [predictor_interaction.csv](file:///usr/local/google/home/schwehr/sdd-books/compression/papers/lerc/results/predictor_interaction.csv) (`128` rows)
  - [thread_scaling.csv](file:///usr/local/google/home/schwehr/sdd-books/compression/papers/lerc/results/thread_scaling.csv) (`64` rows)
  - [run_lerc_benchmarks.py](file:///usr/local/google/home/schwehr/sdd-books/compression/papers/lerc/scripts/run_lerc_benchmarks.py) & [make_paper_figures.py](file:///usr/local/google/home/schwehr/sdd-books/compression/papers/lerc/scripts/make_paper_figures.py)
- **Verdict:** **REVISE (Major Revisions — 4 `P0 Blocking` empirical/mathematical errors, 7 `P1 Important` statistical/geospatial framing issues, 7 `P2 Minor` polish items)**

---

## Executive Summary

A programmatic cell-by-cell and claim-by-claim audit across all `1,020` benchmark rows (`336` lossless runs, `0` leaked/dropped pixels, `100%` lossless `bit_exact == True`) confirms that **all cells in Table 1 (`tbl-corpus`) and Table 2 (`tbl-lossless`), and 69 of 70 numeric cells in Table 3 (`tbl-lossy`)**, as well as the headline `level_sweep.csv`, `predictor_interaction.csv`, `lerc_versions_comparison.csv`, and `thread_scaling.csv` metrics, trace accurately to the on-disk CSV/JSON artifacts. Domain terminology strictly enforces lowercase `lidar` (`0` violations) and `hydrography`/`hydrographic` (`0` `hydrolog*` occurrences).

However, four **demonstrably false numeric/mathematical claims** (`P0 Blocking`) contradict the on-disk CSVs or IEEE-754 `float32` arithmetic—specifically an erroneous `htj2k_dm_i16` preprocessing range (`2.7--48.2 ms`), two understated upper bounds in the `139`-row exceedance paragraph (`sperr_pwe` `1.00098 * req` vs. `1.00708 * req`; `zfp_accuracy` `<= 0.421 * req` vs. `<= 0.488 * req`), and an incorrect IEEE-754 `float32` ULP elevation threshold (`1638` m vs. `2048` m) paired with an unqualified lossless density claim. In addition, seven `P1` issues involve scope conflations (e.g., calling `BlueTopo` sonar `coastal lidar` in the Conclusion, quoting 8-dataset medians as `1 m` DEM or `5/8` masked-only figures, conflating IHO S-44 total survey TVU budgets with compression-only error, and an inverted/mean-mixed HDF5 overhead figure).

---

## Detailed Findings

### `P0 Blocking` — Direct Empirical or Mathematical Contradictions

1. **`P0` — Incorrect `htj2k_dm_i16` Preprocessing Time Range in Sec. 4.1 (`#sec-protocol`, line 130)**
   - **Paper claim:** `while integer scaling for libaec_cm_i32 (9.4--47.9 ms, median 19.1 ms) and htj2k_dm_i16 (2.7--48.2 ms) runs outside enc_mb_s`
   - **Ground truth (`benchmark_results.csv`):** Total `preproc_ms` (`inpaint_ms + quant_dm_ms`) for `htj2k_dm_i16` spans **`13.11`--`577.34 ms`** (median `322.20 ms`). Even isolating `quant_dm_ms = htj2k_dm_i16.preproc_ms - sz3_abs.preproc_ms` gives **`13.11`--`135.05 ms`** (`lidar_topo_rockies = 13.109 ms` min, `lidar_bathy_maine_coast = 135.054 ms` max, median `18.35 ms`). Neither total `preproc_ms` nor isolated `quant_dm_ms` matches `2.7--48.2 ms`.
   - **Concrete fix:** Replace `(2.7--48.2 ms)` with `(13.1--135.1 ms quantization; 13.1--577.3 ms combined with EDT inpainting, median 322.2 ms)`.

2. **`P0` — Understated `sperr_pwe` Maximum Relative Exceedance in Sec. 5.2 Takeaway 5 (line 223)**
   - **Paper claim:** ``(`max excess 9.77e-5 m` at `0.1` m; `1.00098 * req` on `sperr_pwe`, `libaec_cm_i32`, `htj2k_dm_i16`; ...)``
   - **Ground truth (`benchmark_results.csv`):** While `libaec_cm_i32` (`0.005005 / 0.005`) and `htj2k_dm_i16` (`0.050049 / 0.05`) peak at `1.000977 * req`, **`sperr_pwe` reaches `1.007080 * req`** (`max_abs_err = 0.00100708` m at `max_z_error_req = 0.001` m on both `sonar_slope_bluetopo` and `sonar_deep_monterey_gmrt`, representing a `7.08e-6` m excess that remains `< 0.50 ULP` at those depths).
   - **Concrete fix:** State `1.00098 * req` on `libaec_cm_i32` and `htj2k_dm_i16`, and up to **`1.00708 * req`** on `sperr_pwe` (at `0.001` m on `BlueTopo` and `Monterey`, still `< 0.50 ULP`).

3. **`P0` — False Upper Bound on `zfp_accuracy` in Sec. 5.2 Takeaway 5 (line 223)**
   - **Paper claim:** ``Only `zfp_accuracy` (`0/32` exceedances, `max_abs_err <= 0.421 * req`) and `sz3_abs` (`0/32` exceedances) remained strictly <= req.``
   - **Ground truth (`benchmark_results.csv`):** Across all 32 `zfp_accuracy` rows, `max_abs_err / max_z_error_req` reaches **`0.488281`** (`0.00048828` m at `req = 0.001` m on `gem15_sonora_dtm`, `gem15_alps_dsm`, `lidar_topo_rockies`, and `sonar_deep_monterey_gmrt`) and `0.471191` at `req = 1.0` m on `sonar_deep_monterey_gmrt`. (`0.421` reflects only `gem15_sonora_dtm` at `1.0` m, `0.420654`.)
   - **Concrete fix:** Change `max_abs_err <= 0.421 * req` to `max_abs_err <= 0.488 * req`.

4. **`P0` — IEEE-754 `float32` ULP Threshold Error (`1638` m vs. `2048` m) and Unqualified Lossless Density Claim in Sec. 2.1 (line 60)**
   - **Paper claim:** `When \Delta = 2\varepsilon < ULP(|z|) (for example \varepsilon = 10^{-4} m on elevations above 1638 m), @eq-lerc-quant maps every distinct float32 input to a distinct integer code that rounds back bit-identically in float32, yielding lossless reconstruction at compressed density higher than MAX_Z_ERROR = 0.`
   - **Ground truth (IEEE-754 binary32 & `benchmark_results.csv`):**
     1. In IEEE-754 `float32` (`24`-bit significand), for $|z| \in [1024, 2048)$, $1\;\text{ULP} = 2^{-13} = 1.2207 \times 10^{-4}$ m, which is **smaller** than $\Delta = 2 \times 10^{-4}$ m! Thus $\Delta < \text{ULP}(|z|)$ holds only for **`|z| >= 2048` m** (where $\text{ULP} = 2^{-12} = 2.4414 \times 10^{-4}$ m $> 2 \times 10^{-4}$ m). Indeed, on `gem15_sonora_dtm` (`[833, 2452]` m) and `gem15_alps_dsm` (`[532, 3714]` m), `gtiff_lerc` at `10^{-4}` m is **not** bit-exact (`max_abs_err = 0.000122` m).
     2. Furthermore, `2.07x` (`gtiff_lerc` at `10^{-4}` m on `Rockies`) beats `MAX_Z_ERROR = 0` **only under `Lerc2 v2.4`/`libtiff`** (`1.00x`); under `Lerc2 v2.6` (`fpl_Lerc2Ext`), `MAX_Z_ERROR = 0` achieves `2.72x` raw (`2.95x` with `Zstd-9`) on `Rockies`.
   - **Concrete fix:** Correct `1638 m` to **`|z| >= 2048 m`** and qualify the density comparison as `higher than Lerc2 v2.4's raw MAX_Z_ERROR = 0 fallback`.

---

### `P1 Important` — Statistical Scope Conflations, Physics/Hydrography Caveats & Provenance

5. **`P1` — Conflating Total IHO S-44 Order 1a TVU Budget & `BlueTopo` Survey Uncertainty with Compression-Only Error (Sec. 5.2 Takeaway 4 line 222, Table 4 line 243, Sec. 9 line 325)**
   - **Paper claim:** `all 4 underwater datasets achieve 100.00% pixel compliance up through MAX_Z_ERROR = 0.50 m... Against sonar_slope_bluetopo's empirical Band-2 survey uncertainty (min 0.66 m, median 14.72 m), 100.00% of cells stay strictly inside published survey uncertainty through 0.50 m (99.55% at 1.00 m).`
   - **Issue (Geospatial/Hydrographic Physics):**
     1. IHO S-44 Ed. 6.1.0 Order 1a $\text{TVU}_{\max}(d) = \sqrt{0.5^2 + (0.013d)^2}$ is the **total** vertical uncertainty budget at 95% confidence (sonar/lidar sensor, sound speed, heave/pitch/roll, tide/datum, and processing combined). Showing `|z_hat - z| <= TVU_max(d)` proves only that **compression error alone** does not exceed the entire budget; because survey and compression uncertainties combine (in quadrature or worst-case addition), compressing at `MAX_Z_ERROR = 0.50` m leaves zero margin for existing survey uncertainty in shallow water (`0` m to `20` m).
     2. In `run_lerc_benchmarks.py` (line 156), `pct_within_s44_order1a` is evaluated strictly on submerged cells (`ov <= 0.0` m), excluding intertidal/land pixels in `Maine Coast` (`z_max = 19.38` m) and `Monterey` (`z_max = 612.96` m). Also, `BlueTopo` Band-2 `Uncertainty_m` (`min 0.66` m, `median 14.72` m, `p95 59.73` m, `max 347.43` m) is already above `0.50` m everywhere on this Blake Plateau tile (`16` m spacing, sparse/legacy offshore soundings).
   - **Concrete fix:** Reframe `"100% IHO S-44 Order 1a compliance"` as `"compression-induced vertical error alone stays strictly below the IHO S-44 Order 1a TVU_max envelope on 100.00% of submerged (z <= 0 m) pixels up to MAX_Z_ERROR = 0.50 m"`, and add the standard quadrature/error-budget caveat (operational surveys should allocate only a small fraction of $\text{TVU}_{\max}$—typically $\le 0.01$--$0.05$ m—to quantization/compression). Note also in `tbl-corpus` or Sec. 5.2 what `BlueTopo` Band-2 `Uncertainty_m` represents (pre-existing NBS survey/interpolation vertical uncertainty).

6. **`P1` — Conclusion Mislabels `BlueTopo` Multibeam Sonar (`9.20x`) as "Coastal Lidar" (Sec. 9, line 325)**
   - **Paper claim:** `(reaching 9.2x--12.0x on coastal lidar ...)`
   - **Ground truth (`benchmark_results.csv`):** At `MAX_Z_ERROR = 0.01` m for `gtiff_lerc_zstd`, `9.197x` is **`sonar_slope_bluetopo`** (16 m multibeam sonar), while the two coastal lidar tiles are **`9.46x`** (`lidar_bathy_coral_reef`) and **`11.95x`** (`lidar_bathy_maine_coast`). (The Abstract line 7 correctly wrote `9.20x--11.95x on quantized coastal bathymetry`.)
   - **Concrete fix:** Change `on coastal lidar` in Sec. 9 to `on quantized coastal bathymetry` (matching the Abstract) or `9.5x--12.0x on coastal lidar (9.2x on BlueTopo sonar)`.

7. **`P1` — `0.0026 deg` Slope RMSE Cited for `1 m` DEMs Is Actually the 8-Dataset Median (Sec. 5.2 Takeaway 3, line 221)**
   - **Paper claim:** `Practitioners computing terrain curvature, slope, or shaded relief from 1 m DEMs should therefore cap MAX_Z_ERROR <= 0.01 m (<= 0.001 m for steep micro-geomorphology, slope RMSE = 0.0026 deg median).`
   - **Ground truth (`benchmark_results.csv`):** `0.0026 deg` (`0.00257`) is the **8-dataset median** (pulled down by `15`--`49` m DEMs and `0.01` m quantized grids). On the actual `1 m` unquantized/`0.001 m` lidar DEMs at `MAX_Z_ERROR = 0.001` m, slope RMSE is **`0.0396 deg` (`Rockies`), `0.0449 deg` (`Delta`), and `0.0533 deg` (`Maine Coast`)** (~`15x`--`20x` larger than `0.0026 deg`), while `FL Keys` is `0.000031 deg` because it is already `0.01 m`-quantized.
   - **Concrete fix:** State `0.040--0.053 deg on 1 m unquantized/mm lidar DEMs (0.0026 deg 8-dataset median)`.

8. **`P1` — Masked-Only vs. 8-Dataset E2E Median Conflation & Table 3 Reproducibility Footnote (Sec. 5.2 Takeaway 1 line 219 & Table 3 line 196)**
   - **Paper claim (line 219):** `However, on masked coastal rasters (5/8 datasets), spatial EDT inpainting (304.1--529.1 ms) dominates encoding latency, dropping end-to-end encode throughput from 193.0 -> 43.3 MB/s (SZ3), 147.3 -> 42.6 MB/s (ZFP), 27.8 -> 20.0 MB/s (SPERR), and 721.7 -> 48.3 MB/s (HTJ2K).`
   - **Ground truth (`benchmark_results.csv`):** Those quoted pairs are **8-dataset medians** (3 of which have `0 ms` EDT inpaint time). On the **5 masked datasets alone**, E2E encode medians drop further to **`42.25` (`SZ3`), `38.88` (`ZFP`), `17.05` (`SPERR`), and `47.41 MB/s` (`HTJ2K`)**, vs. `194.22 MB/s` (`gtiff_lerc_zstd`) and `255.86 MB/s` (`gtiff_lerc`). Also note that `HTJ2K` (`48.3 MB/s` overall) suffers quantization latency (`13.1--20.4 ms`) even on unmasked tiles.
   - **Table 3 (`tbl-lossy`) reproducibility:** In Table 3, `E2E Enc (MB/s)` (`43.3`, `42.6`, `20.0`, `48.3`, `302.0`) is the median of per-dataset E2E throughputs (`median(16.78 / (t_enc,i + preproc_i))`), which differs slightly from plugging the table's median `Kernel Enc` and median `Preproc` into the formula (`42.7`, `40.0`, `18.5`, `48.6`, `318.6`).
   - **Concrete fix:** Clarify in line 219 that the quoted `193.0 -> 43.3` etc. values are 8-dataset medians (and optionally add the 5-masked-dataset medians `42.3`, `38.9`, `17.1`, `47.4 MB/s`), and add a Table 3 caption/footnote specifying that `E2E Enc` is the median of per-dataset E2E rates.

9. **`P1` — HDF5 vs. Raw `libaec` Overhead (`~51 ms` encode / `~41 ms` decode) Does Not Match `benchmark_results.csv` Medians (Sec. 4.1, line 129)**
   - **Paper claim:** ``(`~51 ms` encode / `~41 ms` decode overhead relative to raw `libaec`)``
   - **Ground truth (`benchmark_results.csv`):** Computing per-dataset latency differences (`16.777216 / hdf5_szip_nn16 - 16.777216 / libaec_f32_prep`) yields a **median overhead of `45.8 ms` encode and `47.8 ms` decode** (mean: `50.3 ms` encode / `55.8 ms` decode; range `28.3--105.6 ms` encode, `19.1--133.3 ms` decode). Using the 8-dataset median throughputs (`226.0` vs. `567.5` encode; `153.8` vs. `305.7` decode) gives `44.7 ms` encode / `54.2 ms` decode. Decode overhead is larger than encode overhead, not smaller (`41 ms`).
   - **Concrete fix:** Update to `~46 ms encode / ~48 ms decode median overhead (mean 50 ms / 56 ms)`.

10. **`P1` — Incorrect `c-blosc2` Library Version Cited in Sec. 4.1 (line 125)**
    - **Paper claim:** `c-blosc2 3.6.1 @blosc2_repo`
    - **Ground truth (`run_lerc_benchmarks.py` & environment check):** `run_lerc_benchmarks.py` imports `blosc2` (`Python-Blosc2 4.17.0`, backed by `C-Blosc2 3.8.1.dev`, per `blosc2.print_versions()`), whereas `c-blosc2 3.6.1` in `summary_tables.json` comes from `imagecodecs_components` (unused by the Blosc2 benchmark).
    - **Concrete fix:** Replace `c-blosc2 3.6.1` with `blosc2 4.17.0 (C-Blosc2 3.8.1.dev)`.

11. **`P1` — Apples-to-Oranges Tolerance Framing for `htj2k_dm_i16` in Table 3 (`tbl-lossy`, line 198)**
    - **Issue:** Table 3 compares codecs "around the common `0.01 m` (`1 cm`) topographic/hydrographic tolerance," placing `htj2k_dm_i16` at the top with `14.21x` (`2.29 bpp`) at `~0.050 m` (`5x` looser error than the `0.010 m` rows, with `1.0640 deg` slope RMSE vs. `0.2111 deg` for `0.010 m` LERC). At the matching **`0.050 m`** tolerance, `gtiff_lerc_zstd` already reaches **`10.16x`** (`3.74 bpp`, `1.0537 deg` slope RMSE) without needing range-centered `int16` scaling (which also restricts total elevation span to $\le 6553.4$ m at decimeter resolution).
    - **Concrete fix:** Explicitly note in Sec. 5.2 / Table 3 caption that `htj2k_dm_i16`'s `14.21x` at `~0.050 m` should be compared against `LERC_ZSTD` at `0.050 m` (`10.16x`, `1.0537 deg` slope RMSE) rather than `0.010 m` (`5.71x`), and mention the `<= 6553.4 m` dynamic-range limit of decimeter `int16`.

---

### `P2 Minor` — Rounding, Precision, & Terminology Polish

12. **`P2` — Table 3 (`tbl-lossy`) `sperr_pwe` `Med. Rate (bpp)` Rounding (line 200)**
    - **Paper:** `3.78` bpp.
    - **CSV (`benchmark_results.csv`):** Exact 8-dataset median is `3.7749643325805664` (`3.77` under round-to-nearest-even to 2 decimal places). Update `3.78` -> `3.77` for consistency with standard 2-decimal rounding.

13. **`P2` — Abstract Baseline Count (`15 lossless and error-bounded baselines`, line 7)**
    - **Issue:** `benchmark_results.csv` contains **`23` non-LERC codec configurations** (`11` distinct baseline families: `NONE`, `PackBits`, `LZW`, `DEFLATE`, `ZSTD`, `LZMA`, `libaec/SZIP`, `Pcodec`, `Blosc2`, `ZFP`, `SZ3`, `SPERR`, `HTJ2K` — or `12` excluding `NONE`), and Tables 2+3 tabulate **`17` non-LERC baselines** (`12` lossless + `5` lossy). Clarify the exact count (`17` tabulated / `23` tested non-LERC baselines) instead of `15`.

14. **`P2` — Conflated `LERC_DEFLATE` vs. `DEFLATE+P3` Slowdown Range in Sec. 6 (line 256)**
    - **Paper claim:** `For LERC_DEFLATE (libdeflate), use ZLEVEL=6 (ZLEVEL >= 9 sacrifices 2x--18x write speed for < 0.04x ratio gain).`
    - **Ground truth (`level_sweep.csv`):** `LERC_DEFLATE (0.01 m)` slows by `1.6x`--`2.0x` (`133.5 -> 82.9 -> 68.1 MB/s`, `+0.023x` ratio), whereas the `18x` (`18.9x`) collapse (`71.2 -> 3.77 MB/s`, `+0.039x` ratio) occurs on **`DEFLATE+P3`**. Separate the two clauses (`~2x` on `LERC_DEFLATE`, up to `19x` on `DEFLATE+P3`).

15. **`P2` — Fair Framing Caveats for `Pcodec`, `SZ3`, and `SPERR` Container Granularity (Sec. 4.1 / Sec. 5.1--5.2)**
    - `Pcodec` (`1.1.0`) is a 1D columnar numeric array codec (no 2D spatial tiling/random sub-tile access and no lossy `MaxZError` mode), which explains its exceptional `9.16x` ratio on quantized `FL Keys` alongside raw-buffer framing. Similarly, `SZ3` and `SPERR` were timed on whole `2048x2048` buffers rather than `16` independent `512x512` random-access tiles. Adding a single sentence in Sec. 4.1 (`#sec-protocol`) noting 1D/monolithic vs. `512x512` tiled access makes the comparison even fairer.

16. **`P2` — Table 2 (`tbl-lossless`) Column Header `BlueTopo 1cm (x)` (line 163)**
    - While clear from context to mean `0.01 m` vertical quantization, `1cm` next to spatial datasets (`1 m`, `16 m`) could be misread as spatial resolution. Prefer `BlueTopo 0.01m (x)`.

17. **`P2` — `lidar_topo_delta` Coordinate Label (`30.2N, 91.5W` vs. `30.33N, 91.51W`) in `tbl-corpus` (line 141)**
    - Inherited verbatim from `dataset_manifest.json` `"location"`, whereas `"wgs84_bbox"` is `[-91.5227, 30.322, -91.5011, 30.3407]` (center `30.33N, 91.51W`). Minor label cleanup if desired.

18. **`P2` — `libaec_cm_i32` Throughput Balance in Table 4 (`tbl-recommendations`, line 248)**
    - Table 4 highlights `499 MB/s kernel` for `libaec_cm_i32`; adding `302 MB/s E2E, 286 MB/s decode` gives practitioners the complete latency picture.

---

## Verification Matrix Summary

| Artifact / Section | Scope Checked | Result |
|---|---|---|
| `tbl-corpus` (Table 1) | All 8 rows vs. `dataset_manifest.json` | **PASS** (minor `30.2N` vs. `30.33N` bbox center inherited from manifest) |
| `tbl-lossless` (Table 2) | All 17 rows x 7 numeric cols + `E2E Enc` | **PASS** (100% exact match to `benchmark_results.csv` / `summary_tables.json`) |
| `tbl-lossy` (Table 3) | All 10 rows x 8 numeric cols + `E2E Enc` | **1 `P2` rounding diff** (`sperr_pwe` `3.78` vs. `3.77 bpp`); `HTJ2K` `0.05 m` framing caveat (`P1`) |
| Abstract & Sec. 2--3 | All inline ratios, throughputs, ULP math | **1 `P0`** (`1638 m` -> `2048 m` ULP + `v2.4` qualifier); **1 `P2`** (`15 baselines`) |
| Sec. 4 (`#sec-methodology`) | Protocol, `preproc_ms`, HDF5 overhead, library versions | **1 `P0`** (`htj2k_dm_i16` `2.7--48.2 ms`); **2 `P1`** (HDF5 `~51/~41 ms`, `c-blosc2 3.6.1`) |
| Sec. 5.1 (`#sec-lossless`) | All inline ratios, `PREDICTOR` comparisons, speeds | **PASS** (100% exact match) |
| Sec. 5.2 (`#sec-lossy`) | Tolerances, slopes, IHO S-44, BlueTopo Unc, `139` rows | **2 `P0`** (`sperr_pwe` `1.00708*req`, `zfp_accuracy` `0.488*req`); **3 `P1`** (S-44 TVU budget, `0.0026 deg` scope, 8-vs-5 masked E2E) |
| Sec. 5.3 (`#sec-sweeps`) | `level_sweep`, `predictor_interaction`, `thread_scaling` | **PASS** (100% exact match including bit-identical LERC `compressed_bytes`) |
| Sec. 6, 8, 9 | Recommendations, threats, conclusion | **1 `P1`** (`9.2x--12.0x` labeled `coastal lidar` in Sec. 9); **2 `P2`** (`2x--18x`, `499 MB/s` kernel) |
| Domain Style | `lidar` lowercase, `hydrography` vs. `hydrology`, pure ASCII | **PASS** (`0` violations) |
