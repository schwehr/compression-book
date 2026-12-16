# Stage 2 Independent Adversarial Review: LERC Empirical Benchmark Artifacts & Figures

- **Reviewer**: Independent Stage 2 Adversarial Reviewer
- **Date**: 2026-12-16
- **Scope**:
  - Code & manifest: `papers/lerc/scripts/run_lerc_benchmarks.py`, `papers/lerc/scripts/make_paper_figures.py`, `papers/lerc/results/dataset_manifest.json`
  - Result tables: `benchmark_results.csv` (480 rows), `level_sweep.csv` (156 rows), `lerc_versions_comparison.csv` (192 rows), `predictor_interaction.csv` (128 rows), `thread_scaling.csv` (64 rows), `summary_tables.json`
  - Visual & numeric audit: `papers/lerc/figures/fig1_corpus_overview.png` .. `fig6_modality_heatmap.png`
- **Lint check**: `.venv/bin/ruff check papers/lerc/scripts` -> `All checks passed!` (exit code 0)

## Overall Verdict: **CONDITIONAL PASS (0 P0 Blocking, 5 P1 Important, 5 P2 Minor)**

All benchmark CSVs and JSON summaries are **numerically consistent and integrity-clean**—there are **no `P0 Blocking` data-corruption bugs**:
- `0` `NaN`/`Inf` values in `ratio`, `bpp`, `enc_mb_s`, `dec_mb_s`, `compressed_bytes`, `max_abs_err`, `rmse`, `mae`, or `slope_rmse_deg` across all 1,020 data rows in the 5 CSVs.
- `0` `nodata_leaked_pixels`, `0` `valid_dropped_pixels`, and `100%` `mask_exact == True` across all rows containing those columns.
- `100%` of lossless runs (`max_z_error_req == 0.0`) are `bit_exact == True` (`184/184` in `benchmark_results.csv`, `104/104` in `level_sweep.csv`, `48/48` in `lerc_versions_comparison.csv`).
- `summary_tables.json` matches `benchmark_results.csv` medians identically, and every plotted value in Figures 3, 4, 5, and 6 matches the underlying CSVs.

However, **five `P1 Important` visual, clipping, error-bound disclosure, and throughput-fairness issues MUST be fixed or explicitly disclosed** before/during prose drafting (Figures 1, 2, and 4 should be regenerated with the fixes below).

---

## Findings

### P0 Blocking
*None.* No data corruption, NoData leakage, silent lossless failure, or figure-vs-CSV numerical fabrication was found.

---

### P1 Important

#### [P1-1] Figure 1 renders `-0` in two panel subtitles and rounds `97.05%` to `97.0%`
- **Evidence**:
  - `papers/lerc/scripts/make_paper_figures.py:123-127` formats `z_min_m`, `z_max_m`, and `valid_fraction * 100` using `:.0f` and `:.1f`.
  - In `papers/lerc/results/dataset_manifest.json:186` (`lidar_topo_delta`), `z_min_m = -0.134`, which renders in `fig1_corpus_overview.png` as `z: [-0, 36] m`, and `valid_fraction = 0.9705` (line 180) renders via IEEE-754 round-to-even as `valid: 97.0%` (`4070572 / 4194304 = 97.0500%`).
  - In `papers/lerc/results/dataset_manifest.json:237` (`lidar_bathy_coral_reef`), `z_max_m = -0.32`, which renders in `fig1_corpus_overview.png` as `z: [-22, -0] m`.
- **Concrete Fix**:
  - In `make_paper_figures.py:123-127`, normalize near-zero values (`0.0 if abs(v) < 0.5 else v` when formatting `:.0f`, or format elevations to 1 decimal place for shallow coastal tiles, or clamp `-0` with `int(round(v))`) so `-0` never appears. Use `Decimal`/explicit rounding or note `97.05%`.

#### [P1-2] Figure 2 clips `0.0001 m` LERC points off the right x-limit and drops `0.0`/`1.9e-6 m` points off the bottom y-limit
- **Evidence**:
  - `papers/lerc/scripts/make_paper_figures.py:204-205` hardcodes `ax.set_ylim(5e-5, 2.5)` and `ax.set_xlim(0.2, 17.5)`, while line 161 computes `cs["max_abs_err"].clip(lower=1e-6)`.
  - **Right-edge x-clipping (`bpp > 17.5`)**:
    - `gem15_sonora_dtm` (`benchmark_results.csv` lines 3, 11, 19): `gtiff_lerc` (`18.675 bpp`), `gtiff_lerc_deflate` (`18.508 bpp`), `gtiff_lerc_zstd` (`18.676 bpp`) at `max_z_error_req = 0.0001` are clipped off the right border of Panel (a).
    - `sonar_deep_monterey_gmrt` (`benchmark_results.csv` lines 423, 431, 439): `gtiff_lerc` (`18.372 bpp`), `gtiff_lerc_deflate` (`18.200 bpp`), `gtiff_lerc_zstd` (`18.372 bpp`) at `0.0001` are clipped off the right border of Panel (d).
  - **Bottom-edge y-clipping (`max_abs_err < 5e-5`)**:
    - `lidar_topo_rockies` (`benchmark_results.csv` lines 123, 131, 139): at `max_z_error_req = 0.0001`, all three `gtiff_lerc*` variants yield `max_abs_err = 0.0` (`bit_exact = True`) at `15.16–15.46 bpp`; line 161 clips `0.0` to `1e-6`, causing the green lines in Panel (b) to plunge vertically off the bottom axis.
    - `lidar_bathy_coral_reef` (`benchmark_results.csv` lines 243–244, 251–252, 259–260): at both `0.0001` and `0.001`, all three `gtiff_lerc*` variants yield identical `max_abs_err = 1.9073e-6 m` at `4.10–4.37 bpp` (because the source tile is cm-quantized), plunging vertically off the bottom of Panel (c).
- **Concrete Fix**:
  - Either widen `xlim` to `(0.2, 19.5)` and `ylim` to `(1e-6, 2.5)` with a clearly labeled floor/break marker for `max_abs_err == 0` (bit-exact), OR restrict Figure 2 curves to `max_z_error_req >= 1e-3` (matching `SCI_TOLERANCES`) and annotate the `1e-4 m` lossless/cm-quantized collapse in the caption/text.

#### [P1-3] `max_abs_err > max_z_error_req` in 139/480 main rows due to <= 0.50 ULP float32 rounding (must be disclosed accurately in prose)
- **Evidence**:
  - Across `benchmark_results.csv`, **139 rows** have `max_abs_err > max_z_error_req` (plus `52/156` in `level_sweep.csv` and `108/192` in `lerc_versions_comparison.csv`). Every single excess is `<= 0.50` IEEE-754 float32 ULP at dataset `max(|z|)`:
    - `gtiff_lerc`, `gtiff_lerc_deflate`, `gtiff_lerc_zstd` (each `32/64` rows): max absolute excess `9.766e-5 m` (`0.40 ULP`) at `req=0.1` (`0.10009765625 m`); max relative excess `+22.07%` (`2.207e-5 m`, `0.09 ULP`) at `req=0.0001` (`0.0001220703125 m` on `gem15_sonora_dtm` line 3, `gem15_alps_dsm` line 63, `sonar_deep_monterey_gmrt` line 423, where `|z| in [2048, 4096)` has `1 ULP = 2^-12 = 2.441e-4 m`); max ULP fraction `0.50 ULP` (`9.537e-7 m`) on `lidar_bathy_maine_coast` at `req=0.5` (`benchmark_results.csv` line 308).
    - `liblerc_v26_raw`, `liblerc_v26_zstd9` (each `7/16` rows): max excess `9.766e-6 m` (`<= 0.16 ULP`) at `req=0.01`.
    - `sperr_pwe` (`17/32` rows): max excess `9.766e-5 m` (`<= 0.40 ULP`) at `req=0.1`, `9.766e-6 m` at `req=0.01`, `7.080e-6 m` at `req=0.001`.
    - `libaec_cm_i32` (`6/8` rows): `req=0.005`, max error `0.0050048828125 m` (`+4.883e-6 m`, `<= 0.06 ULP`) from float32 reconstruction of `z_mid + i32/100`.
    - `htj2k_dm_i16` (`6/8` rows): `req=0.05`, max error `0.050048828125 m` (`+4.883e-5 m`, `<= 0.20 ULP`) from float32 reconstruction of `z_mid + i16/10`.
    - `zfp_accuracy` (`0/32` exceedances; `max_abs_err <= 0.421 * req` due to conservative negabinary bitplane truncation) and `sz3_abs` (`0/32` exceedances; `max_abs_err <= 1.0 * req`).
  - Also notable for prose accuracy: on `lidar_topo_rockies` at `max_z_error_req = 0.0001` (`benchmark_results.csv` lines 123, 131, 139), `gtiff_lerc*` achieves `2.07–2.11x` compression with `bit_exact = True` and `max_abs_err = 0.0`—not because LERC fell back to uncompressed mode (`MAX_Z_ERROR=0` is `1.00x`), but because `2 * 0.0001 = 0.0002 < ULP(3261..4096) = 2.44e-4..4.88e-4`, so block-offset quantization maps every distinct float32 to a unique code that rounds back bit-identically.
- **Concrete Fix**:
  - Disclose in Methodology & Results that `max_z_error_req` is evaluated in `float64` against `float32`-reconstructed outputs, so binary-decimal non-representability (`0.01`, `0.1`, `0.0001`) plus `float32` rounding produces `<= 0.50 ULP` overshoots (`<= 1e-4 m`), and explicitly note the `lidar_topo_rockies` `1e-4 m` sub-ULP quantization behavior.

#### [P1-4] `preproc_ms` is excluded from `enc_mb_s`, and container vs. raw-buffer timing is asymmetric
- **Evidence**:
  - `papers/lerc/scripts/run_lerc_benchmarks.py:456-479` times nearest-neighbor EDT inpainting (`inpaint_ms`) and integer quantization (`quant_cm_ms`, `quant_dm_ms`) once *outside* `_time_encode_decode` (`lines 179-213, 759-886`).
  - On the 5 masked datasets (`valid_fraction < 1.0`), `preproc_ms` is `304.1–529.1 ms` (median `307.6 ms`) for `zfp_reversible`, `zfp_accuracy`, `sz3_abs`, and `sperr_pwe`; `304.1–577.3 ms` (median `322.2 ms`) for `htj2k_dm_i16`; and `9.4–47.9 ms` (median `19.1 ms`) for `libaec_cm_i32`.
  - Meanwhile, median codec-only `enc_mb_s` vs. end-to-end effective `enc_mb_s` (including `preproc_ms`, across all 8 datasets where unmasked datasets have `preproc_ms = 0` or quant-only):
    - `htj2k_dm_i16`: `721.7 MB/s` -> **`48.3 MB/s`** (15.0x drop)
    - `sz3_abs`: `194.9 MB/s` -> **`42.4 MB/s`** (4.6x drop)
    - `zfp_accuracy`: `181.7 MB/s` -> **`40.5 MB/s`** (4.5x drop)
    - `zfp_reversible`: `135.0 MB/s` -> **`38.8 MB/s`** (3.5x drop)
    - `sperr_pwe`: `30.7 MB/s` -> **`18.3 MB/s`** (1.7x drop)
    - `libaec_cm_i32`: `499.4 MB/s` -> **`302.0 MB/s`** (1.7x drop)
  - Furthermore, EDT inpainting fills up to `43.7%` NoData (`lidar_bathy_maine_coast`) with smooth continuous values before `ZFP`/`SZ3`/`SPERR`/`HTJ2K` see the array, whereas `LERC` and `GTiff` encode native bitmasks (`preproc_ms = 0.0`).
  - **Container vs. raw asymmetry**: `gtiff_*` rows include GDAL `GTiff` `512x512` 16-tile container I/O (`CreateCopy` + `Open`/`ReadAsArray` in `/vsimem/`), `hdf5_szip_nn16` includes HDF5 `core` `512x512` chunking, while `liblerc_v26_*`, `pcodec_lossless`, `blosc2_*`, `libaec_*`, `zfp_*`, `sz3_abs`, `sperr_pwe`, and `htj2k_dm_i16` operate on single contiguous `2048x2048` in-memory buffers.
- **Concrete Fix**:
  - Do not plot `enc_mb_s` without `preproc_ms` in main comparison claims; in tables and prose, report both **kernel throughput** and **end-to-end masked throughput** (`16.78 MB / (enc_s + preproc_ms/1000)`), and explicitly separate `GTiff` 512x512 container runs from raw single-buffer codec runs (as `liblerc_v26_*` vs `gtiff_lerc` already illustrates: e.g., `1102.7` vs `942.0 MB/s` median decode at `0.01 m`).

#### [P1-5] Figure 4(c) y-axis uses the 8-dataset max (`5.79`) for a 4-dataset plot (`2.98` max), and Panels (a)-(b) have floating legends omitting dotted lines
- **Evidence**:
  - `papers/lerc/scripts/make_paper_figures.py:421` sets `ax2.set_ylim(0, max(v_sub["ratio"].max() * 1.18, 3.6))` using `v_sub` across all 8 datasets (`sonar_slope_bluetopo` v2.6 = `4.908x`, so `ylim = 5.79`), whereas Panel (c) only plots `rep_order` (4 datasets, max `2.98x` on `NOAA FL Keys`), leaving ~45% of Panel (c) empty whitespace.
  - `make_paper_figures.py:366, 394` places legends at `bbox_to_anchor=(0.5, 1.12)`, creating a large gap above the subplot titles, and neither legend explains the dotted `Encode MB/s` curves plotted on `ax0_spd`/`ax1_spd`.
- **Concrete Fix**:
  - Filter `v_sub` to `rep_order` before computing `ylim` (giving `ylim(0, ~3.52)`), move legends inside/below or tighten `bbox_to_anchor`, and add a linestyle note/legend entry (`Solid = Ratio (left), Dotted = Encode MB/s (right)`).

---

### P2 Minor

#### [P2-1] Figure 3(a) annotation collision between `libLerc v2.6 raw (0)` and `libLerc v2.6+ZSTD9 (0)`
- **Evidence**:
  - In `fig3_throughput_vs_ratio.png` panel (a) (`make_paper_figures.py:243-244`), `liblerc_v26_raw` at `(2.168, 122.4)` with offset `(6, -10), ha="left"` extends rightward closely beneath the green square marker of `liblerc_v26_zstd9` at `(2.412, 119.2)`.
- **Concrete Fix**:
  - Change `liblerc_v26_raw` offset/alignment to `(-6, -4), ha="right"` (or `(-6, 5), ha="right"`).

#### [P2-2] `thread_scaling.csv` / Figure 5(b) exhibits single-host sub-10 ms timing jitter
- **Evidence**:
  - In `thread_scaling.csv:54` (`sonar_deep_monterey_gmrt`, `16_tiles_512`, `threads=4`, `LERC`), `dec_mb_s = 1087.2` and `enc_mb_s = 289.1`, vs. `2893.4 / 530.3` at `threads=2` (line 52) and `2776.7 / 1263.3` at `threads=8` (line 56). This pulls the 4-dataset median `16x512 LERC Decode` down from `2234.1 MB/s` (`threads=2`) to `2139.2 MB/s` (`threads=4`) in Figure 5(b).
  - Similarly, `thread_scaling.csv:34` (`lidar_bathy_coral_reef`, `16_tiles_512`, `threads=1`, `LERC`) records `dec_mb_s = 274.0 MB/s`, vs. `1046.4 MB/s` for the identical configuration in `predictor_interaction.csv:70`.
- **Concrete Fix**:
  - Disclose in prose that 16.78 MB decodes at 2–3 GB/s take only `5–8 ms`, making `TIMED_TRIALS=3` medians sensitive to OS scheduling jitter (or optionally re-run `thread_scaling` with more trials if regenerating data).

#### [P2-3] Lowercase `lidar` capitalization inconsistency across Figures 1–2 and `dataset_manifest.json`
- **Evidence**:
  - `make_paper_figures.py:27-30, 48-49` and `dataset_manifest.json:104, 151, 202, 249` use lowercase `lidar` (`USGS Rockies lidar`, `Topographic lidar`, etc.) alongside uppercase `DTM`, `DSM`, `LERC`, `ZSTD`, `HTJ2K`.
- **Concrete Fix**:
  - Standardize on `LiDAR` (or explicitly follow USGS/NOAA lowercase `lidar` convention uniformly across all figures, tables, and prose).

#### [P2-4] Figure 6 heatmap x-tick labels wrap mid-token; `dataset_manifest.json` `native_nodata` vs. normalized `NaN`
- **Evidence**:
  - `make_paper_figures.py:517, 523-524` produces `GTiff DEF\n+P3 (0)`, `GTiff LERC\n_ZSTD (.01)`, and `GTiff LERC\n_ZSTD (.1)` in `fig6_modality_heatmap.png`.
  - `dataset_manifest.json:119, 166, 213, 260` lists `native_nodata` (`-3.4028e+38`, `-999999.0`, `-9999.0`), whereas all cached GeoTIFFs under `data/raw/lerc_paper/*.tif` have already been normalized to `gdal_nodata = nan` (`finite_cnt == valid_pixels`).
- **Concrete Fix**:
  - Clean x-tick labels in `fig6` (e.g., `GTiff\nLERC+ZSTD\n(0.01m)`) and clarify in prose/Methods that `native_nodata` sentinels from upstream archives were normalized to IEEE-754 `NaN` in the benchmark tiles.

#### [P2-5] Asymmetric `dec_valid` threshold predicate in `_compute_metrics`
- **Evidence**:
  - `papers/lerc/scripts/run_lerc_benchmarks.py:78` defines `orig_valid = np.isfinite(arr)`, while line 108 defines `dec_valid = np.isfinite(dec) & (dec > -12000.0) & (dec < 10000.0)`.
- **Concrete Fix**:
  - Safe for the current corpus (`z` in `[-3558.65, 4096.56] m`), but note in code/methods that the `(-12000, 10000)` guard is an elevation-domain plausibility check rather than a general raster predicate.
