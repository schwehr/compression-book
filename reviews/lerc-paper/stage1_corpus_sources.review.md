# Stage 1 Adversarial Review: Corpus, Provenance, and Benchmark Harness

- **Reviewer Role:** Stage 1 Adversarial Reviewer
- **Target Artifacts:**
  - `papers/lerc/scripts/download_datasets.py`
  - `papers/lerc/results/dataset_manifest.json`
  - `papers/lerc/scripts/run_lerc_benchmarks.py`
  - `data/raw/lerc_paper/*.tif` (8 staged GeoTIFFs)
- **Toolchain Observed:** Python `.venv/bin/python`, GDAL `3.13.2`, `imagecodecs` `2026.11.11` (`lerc 4.3.0`, `libtiff 4.7.2`, `libaec 1.1.8`, `zstd 1.5.7`, `libdeflate 1.26`, `zfp 1.0.1`, `sz3 3.4.0`, `sperr 0.8.5`, `pcodec 1.1.0`, `openjph 0.33.0`), `blosc2` `4.17.0` (`c-blosc2 3.6.1`), `h5py` `3.16.0`.

---

## Executive Verdict

**HOLD Stage 2 execution until the two `P0 Blocking` correctness/fairness bugs in `run_lerc_benchmarks.py` are fixed and Ruff lint passes.**

1. **Corpus & Provenance (`PASS` with minor caveats):** All 8 datasets in `data/raw/lerc_paper/*.tif` are authentic, real-world `2048x2048` `float32` rasters matching their SHA-256 digests in `dataset_manifest.json`, covering all 4 required modalities (satellite optical stereo including Google GEM-15, topographic lidar, bathymetric/topobathy lidar, and multibeam sonar) across distinct land and underwater Earth locations with zero synthetic shortcuts.
2. **Benchmark Harness (`FAIL` — 2 P0 bugs, 4 P1 methodological/lint issues, 5 P2 improvements):**
   - `liblerc_v26_raw` and `liblerc_v26_zstd9` silently drop NoData masks on decode (`1.83M` leaked pixels on `lidar_bathy_maine_coast`) because `imagecodecs.lerc_decode(b, out=out)` is called without `masks=...`.
   - `libaec_cm_i32` fills NoData with `-2147483648` (`-2^31`), creating a 2.15-billion step discontinuity at coastlines that inflates compressed size by up to **+27.6% (+390.9 KB)** on `lidar_bathy_maine_coast` and **+8.7% (+538.9 KB)** on `gem15_alps_dsm`; `htj2k_dm_i16` similarly suffers up to **+9.1% (+300.0 KB)** wavelet bloat from its `-32768` sentinel cliff.

---

## Part 1: Corpus & Provenance Verification

All 8 GeoTIFFs in `data/raw/lerc_paper/` were inspected directly via GDAL and NumPy:

| `dataset_id` | Modality | Env | SHA-256 Match | Valid % | `z` Range (m) | Native Decimal Quantization | CRS / Pixel Size |
|---|---|---|---:|---:|---|---|---|
| `gem15_sonora_dtm` | `satellite_topography` | `land` | Yes | 99.86% | `[833.25, 2452.25]` | Unquantized f32 | EPSG:32612, 15.0 m |
| `gem15_alps_dsm` | `satellite_topography` | `land` | Yes | 96.06% | `[532.30, 3713.97]` | Unquantized f32 | EPSG:32632, 15.0 m |
| `lidar_topo_rockies` | `lidar_topography` | `land` | Yes | 100.00% | `[3261.60, 4096.56]` | Unquantized f32 | EPSG:26913, 1.0 m |
| `lidar_topo_delta` | `lidar_topography` | `land` | Yes | 97.05% | `[-0.13, 35.50]` | Unquantized f32 | EPSG:26915, 1.0 m |
| `lidar_bathy_coral_reef` | `lidar_bathymetry` | `underwater` | Yes | 65.49% | `[-21.81, -0.32]` | **0.01 m** (`max_dev=1.37e-4`) | EPSG:32617, 1.0 m |
| `lidar_bathy_maine_coast` | `lidar_bathymetry` | `underwater` | Yes | 56.30% | `[-3.325, 19.381]` | **0.001 m** (`max_dev=1.85e-3`) | NAD83(2011) UTM19N+NAVD88, 1.0 m |
| `sonar_slope_bluetopo` | `sonar_bathymetry` | `underwater` | Yes | 100.00% | `[-613.42, -68.44]` | **0.01 m** (`max_dev=2.93e-3`) | NAD83 UTM17N+NAVD88, 16.0 m |
| `sonar_deep_monterey_gmrt` | `sonar_bathymetry` | `underwater` | Yes | 100.00% | `[-3558.65, +612.96]` | Unquantized f32 | EPSG:4326, ~49.1×48.8 m |

**Provenance Notes for Paper Prose (Non-Blocking):**
- **Operational Pre-Quantization:** Three real NOAA products (`lidar_bathy_coral_reef`, `sonar_slope_bluetopo` at 1 cm; `lidar_bathy_maine_coast` at 1 mm) store decimal-rounded elevations in `float32`. This is authentic operational data and directly explains why predictive integer/lossless codecs (and LERC `MAX_Z_ERROR=0` / Pcodec) compress these three far better than unquantized `float32` rasters. The paper should note this explicitly rather than treating all 8 rasters as having 23 full random mantissa bits.
- **Mixed Land/Submarine Margin in GMRT:** `sonar_deep_monterey_gmrt` (`z_max = +612.96 m`) spans Monterey Submarine Canyon and the adjacent coastal Santa Cruz Mountains margin, though tagged `environment: "underwater"`. Note this accurately in the corpus description.
- **Band-2 Uncertainty on BlueTopo:** `sonar_slope_bluetopo.tif` is `33 MB` on disk (2 bands: `Elevation_m` and `Uncertainty_m`), while `run_lerc_benchmarks.py` compresses only Band 1 (`16,777,216 B`) and uses Band 2 solely to compute `pct_within_survey_unc`. State this explicitly.
- **All `dm_i16` ranges fit `[-32767, +32767]`:** Verified empirically across all 8 datasets (`clipped_dm_px = 0` everywhere; tightest margins are `sonar_deep_monterey_gmrt` at `[-17567, +24149]` and `gem15_alps_dsm` at `[-19586, +12231]`).

---

## Part 2: Findings & Concrete Fixes

### P0 Blocking

#### [P0-1] `liblerc_v26_raw` and `liblerc_v26_zstd9` silently discard NoData masks on decode
- **Location:** `papers/lerc/scripts/run_lerc_benchmarks.py:326-332` (`_dec_lerc`) and `362-369` (`_dec_lerc_z`).
- **Evidence:** Both functions call `res = imagecodecs.lerc_decode(b, out=out)` without passing `masks=...`, expecting `isinstance(res, tuple)`. Empirically verified on `imagecodecs 2026.11.11`: when `masks` is omitted, `lerc_decode(b, out=out)` returns a bare `np.ndarray` (`tuple=False`) and writes `0.0` into every invalid pixel. On `lidar_bathy_maine_coast`, `out_finite = 4,194,304` instead of `2,361,488` (`1,832,816` leaked NoData pixels!). Consequently, `mask_exact` and `bit_exact` are `False` on all 5 masked datasets, and `summary["all_lossless_bit_exact"]` (line 695) becomes `False`.
- **Note on unmasked blobs:** When `masks=True` is passed on an *unmasked* LERC blob (`lidar_topo_rockies`), `lerc_decode` returns `(arr, None)`.
- **Concrete Fix:** Preallocate `out = np.empty_like(arr)` and `out_mask = np.empty(arr.shape, dtype=bool)` outside the closure, and decode as:
  ```python
  def _dec_lerc(b: bytes | str, ...) -> np.ndarray:
      if has_nodata:
          dec_a, dec_m = imagecodecs.lerc_decode(b, out=out, masks=out_mask)
          return np.where(dec_m, dec_a, np.float32(np.nan))
      return np.asarray(imagecodecs.lerc_decode(b, out=out), dtype=np.float32)
  ```
  (Apply the same fix inside `_dec_lerc_z` after `zstd_decode`.)

#### [P0-2] `-2147483648` (`-2^31`) and `-32768` NoData sentinels inject artificial cliff jumps into `libaec_cm_i32` and `htj2k_dm_i16`
- **Location:** `papers/lerc/scripts/run_lerc_benchmarks.py:244-245`, `413-423`, `523-532`.
- **Evidence:** Filling invalid cells with `-2147483648` inside `int32` before `libaec` (`DATA_PREPROCESS` delta prediction) creates a `~2.15e9` jump at every NoData/valid coastline crossing. Likewise, `-32768` inside `int16` creates a `~32,768` step discontinuity across the 5/3 reversible wavelet in `htj2k_dm_i16`. Measured byte penalties:
  - `lidar_bathy_maine_coast` (`libaec_cm_i32`): `1,806,366 B` with `-2^31` vs `1,415,496 B` with tight sentinel `z_min - 1 = -218` (**+390,870 B / +27.6% bloat**).
  - `gem15_alps_dsm` (`libaec_cm_i32`): `6,741,013 B` with `-2^31` vs `6,202,084 B` with `z_min - 1 = -195861` (**+538,929 B / +8.7% bloat**).
  - `lidar_bathy_coral_reef` (`libaec_cm_i32`): `1,829,537 B` with `-2^31` vs `1,791,280 B` with `z_min - 1 = -1456` (**+38,257 B / +2.1% bloat**). *(Note: `inpaint + zstd9_mask` is `2,024,716 B` on `coral_reef` because nearest-neighbor terrain inpaint has non-zero residuals across 35% of the image, whereas a constant tight sentinel compresses as 0-residuals except at boundaries.)*
  - `gem15_alps_dsm` (`htj2k_dm_i16`): `3,587,439 B` with `-32768` vs `3,287,452 B` with `inpaint + zstd9_mask` (**+299,987 B / +9.1% bloat**).
  - `lidar_bathy_maine_coast` (`htj2k_dm_i16`): `666,079 B` with `-32768` vs `611,219 B` with `inpaint + zstd9_mask` (**+54,860 B / +9.0% bloat**).
- **Concrete Fix:**
  - For `libaec_cm_i32`: use tight sentinel `s_near = int(np.min(cm_valid)) - 1` (checked to stay within `int32` bounds, which is guaranteed on Earth elevations) instead of `-2147483648` (and record `s_near` in `params` or metadata).
  - For `htj2k_dm_i16`: on masked datasets, use `inpainted` (`dm_inp`) + `zstd9_mask` via `_run_masked_lossy_or_rev` (matching `zfp`/`sz3`/`sperr`), or check whether `z_min - 1` vs `inpaint + zstd9_mask` is preferred; `inpaint + zstd9_mask` is empirically smaller on all 5 masked datasets for wavelet coding!

---

### P1 Important

#### [P1-1] Asymmetric preprocessing and type-conversion timing across codecs
- **Location:** `papers/lerc/scripts/run_lerc_benchmarks.py:238-245`, `417-420`, `455`, `471-484`, `527-529`.
- **Evidence:**
  1. `_nearest_inpaint` (`distance_transform_edt`) takes **~322–325 ms** per masked dataset—over **3–4× longer** than encoding itself (`zfp_0.01 = 87.6 ms`, `sz3_0.01 = 78.5 ms`, `lerc_v6 = 70.9 ms` on `maine_coast`)—yet it runs once *outside* `_time_encode_decode`, whereas `lerc_encode` encodes its bitmask inside the timed loop. `packed_mask = np.packbits(...)` (`~0.3–0.5 ms`) is also outside `_e()`.
  2. Conversely, `_dec_aec_cm` and `_dec_htj2k` run `(i.astype(np.float64) / scale + z_ref).astype(np.float32)` + `np.where(...)` **inside** decode timing (`27.6 ms` conversion vs `42.5 ms` `aec_decode` = 39% of decode time; `16.7 ms` conversion vs `15.2 ms` `htj2k_decode` = **52% of decode time**), while float-to-int quantization on encode (`cm_i32`, `dm_i16`) is excluded!
  3. `blosc2` runs `raw_b = arr.tobytes()` outside `_time_encode_decode`.
- **Concrete Fix:** Add explicit `inpaint_preproc_ms` and `quant_conv_ms` fields (or time raw codec and end-to-end masked/scaled throughput consistently) and state the exact timing boundary in the paper's methodology table so readers are not misled on masked ZFP/SZ3/SPERR encode speeds or `htj2k`/`libaec_cm` decode speeds.

#### [P1-2] Container / library-version asymmetry (`GDAL GTiff` LERC 2.4 `512x512` vs `libLerc` 4.3.0 v2.6 `2048x2048`, and `h5py` core driver)
- **Location:** `papers/lerc/scripts/run_lerc_benchmarks.py:182-205`, `275-287`, `316-391`, `426-438`.
- **Evidence:**
  1. `GDAL 3.13.2` / `libtiff 4.7.2` writes `LERC_VERSION=2.4` by default across 16 `512x512` tiles (`16` LERC blobs + TIFF IFD). On `lidar_topo_rockies` at `MAX_Z_ERROR=0.0`, LERC v2.4 and v2.5 fall back to uncompressed raw (`16,777,295 B`, 1.00×), whereas direct `liblerc` v2.6 achieves `6,166,967 B` (2.72×). On `lidar_bathy_maine_coast` (`tol=0.01`), `512x512` GTiff LERC (`1,564,899 B`, `58.25 ms`) vs `2048x2048` GTiff LERC (`1,558,546 B`, `67.81 ms`) vs raw `liblerc` v2.6 (`1,558,272 B`, `70.91 ms`) show modest framing differences (`~6.6 KB` / `~0.4%`) but measurable speed differences.
  2. `hdf5_szip_nn16` uses `h5py` `core` driver (`get_file_image()` on encode, `io.BytesIO` on decode) with `512x512` chunks, adding **~51 ms encode / ~41 ms decode** and **~475 KB** HDF5 container overhead compared to raw `libaec_f32_prep` (`84.1 ms / 95.5 ms` and `7,140,035 B` vs `32.6 ms / 54.5 ms` and `6,664,799 B` on `rockies`).
- **Concrete Fix:** Explicitly label container-wrapped baselines (`GTiff` 16-tile `LERC v2.4`, `HDF5` 16-chunk `SZIP`) vs raw single-buffer codecs (`libLerc v2.6`, `libaec`, `ZFP`, `SZ3`, `SPERR`, `Pcodec`, `Blosc2`, `HTJ2K`) in `family`/prose, and mention the `v2.4 -> v2.6` lossless float32 gap directly via `lerc_versions_comparison.csv`.

#### [P1-3] Tolerance ULP / SPERR overshoot (`max_abs_err > max_z_error_req`)
- **Location:** `papers/lerc/scripts/run_lerc_benchmarks.py:496-532`, `109`.
- **Evidence:** Empirical tests show:
  - `sperr_pwe` with `level=0.01` on `sonar_deep_monterey_gmrt` yields `max_abs_err = 0.010009766` (`3,714` pixels exceed `0.01`).
  - `gtiff_lerc_zstd` with `MAX_Z_ERROR=0.01` on `lidar_bathy_maine_coast` yields `max_abs_err = 0.010000229` (`~1` float32 ULP above `0.01`).
  - `htj2k_dm_i16` (`tol=0.05`) on `sonar_deep_monterey_gmrt` yields `max_abs_err = 0.05023` due to `float32 -> float64 -> int16 -> float32` rounding at `z ~ -3558 m`.
- **Concrete Fix:** Do not assert strict `max_abs_err <= max_z_error_req` without float32 ULP slack; record `max_abs_err` directly and document SPERR's slight pointwise overshoot (`~1e-5` to `1e-4` relative to `level`) and float32 ULP rounding in the paper.

#### [P1-4] Ruff lint fails with 53 violations
- **Location:** `papers/lerc/scripts/run_lerc_benchmarks.py` (52 errors: 49× `B023`, 2× `F541`, 1× `UP035`), `papers/lerc/scripts/download_datasets.py` (1 error: `UP017` on line 371; plus unused `wgs` on lines 205–206).
- **Concrete Fix:** Refactor per-dataset helper closures inside `run_lerc_benchmarks.py` into module-level functions or bind loop variables explicitly (eliminating all 49 `B023` errors), replace `typing.Callable` with `collections.abc.Callable`, remove extraneous `f` prefixes on lines 354 and 391, and use `dt.UTC` in `download_datasets.py`.

---

### P2 Minor

1. **Dead code & inline `__import__` (`run_lerc_benchmarks.py:434`):** Replace `h5py.h5f.open(img) if False else __import__("io").BytesIO(img)` with top-level `import io` and `io.BytesIO(img)`.
2. **Slope mask guard (`run_lerc_benchmarks.py:117`):** Use `both_valid` (`both_valid[:-1, :-1] & both_valid[:-1, 1:] & both_valid[1:, :-1]`) instead of `orig_valid` for defensive `NaN` safety.
3. **`GDAL_NUM_THREADS` exception safety (`run_lerc_benchmarks.py:656-658`):** Wrap `gdal.SetConfigOption("GDAL_NUM_THREADS", ...)` in `try ... finally: gdal.SetConfigOption("GDAL_NUM_THREADS", "1")`.
4. **Duplicate `CreateCopy` in `predictor_interaction` (`run_lerc_benchmarks.py:621-625`):** `_gdal_gtiff_bench` already runs `CreateCopy`; returning `IMAGE_STRUCTURE` metadata from the benchmark helper avoids a redundant 7th `CreateCopy` per configuration (and note that GDAL emits expected `Warning 6: PREDICTOR option is ignored for COMPRESS=LERC*`).
5. **Unused `osr.SpatialReference` (`download_datasets.py:205-206`) & environment provenance:** Remove unused `wgs` in `_compute_stats`, and record exact library versions (`GDAL`, `libLerc`, `libtiff`, `imagecodecs`, `zfp`, `sz3`, `sperr`, `pcodec`, `libaec`, `blosc2`, `h5py`, CPU model) in `summary_tables.json` for reproducibility.
