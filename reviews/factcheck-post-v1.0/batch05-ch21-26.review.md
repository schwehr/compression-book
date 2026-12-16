# Fact-check report: batch05-ch21-26 (post-v1.0 pass)

## Summary and decisions needed

The tables in chapters 24–26 reproduce from `bench/results/`; the problems are in what the harness measured and in how pooled medians were compared. Five findings change conclusions and need the author's attention:

1. **Some "lossless" rows are lossy.** `fits_gzip_1`, `fits_gzip_2`, and `jpegxr` are not bit-exact on `float32` (31 rows counted as lossless). The harness never checks bit-exactness during a run.
2. **Lossy `htj2k` rows contain a wraparound defect** (255 decodes as 0 on `uint8`). Lossy HTJ2K numbers anywhere in the book should not be used.
3. **Decode was never run multi-threaded.** The "decode does not scale" result in chapter 25 was an artifact; the chapter now says so.
4. **The HVS-vs-science correlations in chapter 26 rest on a metric dispatcher with four mis-assigned categories** and a pooled column that mixes units. The chapter keeps the numbers but presents them as screening values.
5. **Headline ratios compared medians over different dataset sets.** Zstd-22 "72x" is 54x on shared datasets; HTJ2K "6.6x faster decode" is 5.3x and comes with a lower ratio; byte-shuffle vs bit-shuffle is not a tie.

Decisions for the author or coordinator:

- Fix the `bench/` defects listed under Cross-batch and re-run, or keep the caveats now in the text. I could not edit `bench/`.
- Chapters 25 and 26 now cite two results from scratch runs made during this review (the lossless round-trip audit and the HTJ2K wraparound test), and chapter 21 cites three more. They are described in the text as review findings, but no committed script reproduces them. Either add them to `code/` or `tests/`, or remove the sentences.
- Run `tools/build_bibliography.py` (22 new keys in this batch).
- Chapter 26's radiology sentence and AV1 intra-mode count need a source if they are to say more than they now do.

## 1. Scope

Batch `batch05-ch21-26`: chapters 21–26 and their paired `.bibtex` files. No other repository file was edited.

How the work was split: I (the batch reviewer) did chapters 24, 25, and 26 myself. Chapters 21, 22, and 23 were each checked by a separate sub-reviewer working from the same instructions; their reports are merged below under "Chapter 21/22/23" headings. I read their reports and skimmed their change tables, but I did not independently re-verify their individual edits.

Chapters 24–26, what was done:

- Read all three chapters in full.
- Recomputed with pandas every table row and nearly every prose number quoted from `bench_results.parquet`, `distortion_results.parquet`, `hvs_science_correlations.csv`, `complexity_census.csv`, `lang_comparison.parquet`, and `bench/cache/full_corpus/corpus_manifest.json`. All three ch25 tables, both ch26 tables, and the ch24 corpus tables reproduce exactly; the errors were in what the numbers were said to mean.
- Read `bench/codecs/tiff_gdal.py`, `scientific_nd.py`, `containers.py`, the relevant parts of `image_codecs.py` and `wavelets_rs.py`, `bench/harness/runner.py`, `bench/harness/profiler.py`, the dispatcher in `bench/metrics/domain_metrics.py`, and the writer/typing parts of `bench/corpus/make_synthetic_grid.py` and `manifest.py`.
- Ran `code/ch24/corpus_audit_demo.py` (every number quoted in ch24 matches), `code/ch26/lossy_pareto_demo.py` (runs; ch26 quotes none of its numbers), and the `code/ch24`–`ch26` tests (4 passed).
- Ran three scratch experiments (scripts in `/tmp/factcheck-batch05-ch21-26/`): a bit-exact round-trip of every lossless adapter on small test arrays (`rt.py`), a lossy HTJ2K round-trip on a `uint8` test image, and GDAL `PREDICTOR=1/2/3` on `float32` and `uint8`.
- Fetched every URL in the ch24, ch25, and ch26 `.bibtex` files (all resolve; `r0k.us` and two ACM DOIs answer 403 to scripts), the Schwehr `example_grid` blog post, and the MRLC NLCD legend.

Not done or only skimmed in chapters 24–26:

- Bibliographic details (authors, volume, pages) of the ch24–26 entries were checked against my own knowledge and the resolving landing page, not against Crossref records.
- ch24: the per-panel descriptions in `@tbl-ch24-grid-rows` (101 panel names and what each stresses) were not checked against the generator one by one; only the counts, layout arithmetic, dtype mappings, and writer options were.
- ch25/ch26: the "architectural mechanism" prose (why a codec behaves as it does) was checked only where it contradicted the adapters or the data. Figures were not regenerated or inspected.
- The round-trip audit used small synthetic arrays, not the corpus, and skipped `gtiff_lzma`, `gtiff_zstd_22`, the two CCSDS reference coders, and the video adapters.

Tool results after all edits: `check_book.py` OK (59 files, 0 errors); `check_xrefs.py` OK; `check_bench_consistency.py` OK (228 assertions, 0 mismatches). `check_citations.py --require-primary-links` (without `--check-urls`) reports 22 new `ch21_`/`ch22_`/`ch23_`/`ch26_` keys as missing from `BIBLIOGRAPHY.bib`; that is expected until `tools/build_bibliography.py` is run. No verify-marker tokens. No git state was changed.

### Chapter 21 (`ch21-lossless-scientific-arrays`) (sub-reviewer report)

Files reviewed and edited: `book/chapters/ch21-lossless-scientific-arrays.qmd` and its paired `.bibtex`. No other file was touched.

How thoroughly:

- **Read in full**: the whole chapter and all 15 original bibtex entries.
- **Recomputed**: every IEEE-754 hex/bit breakdown, the Gorilla bit counts, the ALP `14.52` round trip, the NaN counts, all ratio-of-ratio claims (5x, 6x, 15x, 1.83x), and every benchmark number (pandas on `bench/results/bench_results.parquet`).
- **Ran**: `code/ch21/lossless_float_demo.py` (all 54 numbers in `@tbl-ch21-demo` match its output) and `code/ch21/test_ch21.py` (2 passed).
- **Read**: `bench/codecs/scientific_nd.py` (Blosc2, Pcodec, ZFP, FPZIP adapters), the HDF5 part of `bench/codecs/containers.py`, and the thread/codec lists in `bench/harness/runner.py`.
- **Fetched primary sources**: Crossref records for 8 DOIs; CCSDS 121.0-B-3 PDF; RFC 8878 text; Pcodec `format.md`; fpzip source (`pcmap.inl`, `pcencoder.inl`, `write.cpp`, README); C-Blosc2 `blosc2.h`, `delta.c`, `shuffle-avx2.c`, and the `blosc/` file listing; Bitshuffle README and `bitshuffle_core.h`; Chimp paper PDF (vldb.org); SPDP paper PDF (author's site); HDF5 2.0.0 `CHANGELOG.md`; HDF Group registered-filter list; `hdf5plugin` README; zfp `modes.rst`/`algorithm.rst`/`defs.rst`; Parquet `Encodings.md`; HDF5 `h5tools_dump.c`.
- **Only skimmed / not checked against a source**: the ALP paper itself (I relied on the Crossref record and the Parquet spec's summary of it; ALP_RD details were not checked); the Gorilla and FPC papers' text (bibliographic data checked via Crossref; the algorithm descriptions were checked only against my own knowledge and arithmetic, not re-read in the papers); the IEEE 754-2019 DOI (Crossref returns the title only). The general hardware statements (DRAM bandwidth, cache sizes) were not checked.

Tool results after edits: `check_book.py` OK (59 files, 0 errors); `check_xrefs.py` OK; `check_bench_consistency.py` OK (167 assertions, 0 mismatches). `check_citations.py --require-primary-links` (no `--check-urls`) reports my 6 new keys as "missing from BIBLIOGRAPHY.bib"; that is expected because I may not run `tools/build_bibliography.py`. The same error appears for ch13, ch17, ch18 keys from other reviewers.

### Chapter 22 (`ch22-lossy-scientific-arrays`) (sub-reviewer report)

Files reviewed and edited: `book/chapters/ch22-lossy-scientific-arrays.qmd` and `book/chapters/ch22-lossy-scientific-arrays.bibtex`. No other file was touched. Scratch (fetched sources, the edit script, pre-edit copies `orig.qmd` / `orig.bibtex`) is in `/tmp/factcheck-batch05-ch21-26/ch22/`.

How thoroughly:

- **Read in full**: the whole chapter, the bibtex file, `code/ch22/error_bounded_demo.py`, `code/ch22/test_ch22.py`, `bench/codecs/scientific_nd.py`. In `bench/harness/runner.py` I read only `_lossy_configs_for_adapter` and the thread-selection lines (about lines 290-372 and 440-450), not the rest.
- **Run**: `code/ch22/error_bounded_demo.py` and `pytest code/ch22/test_ch22.py` (2 passed). Every number in `@tbl-ch22-demo` and its prose was compared to the script output.
- **Recomputed with pandas**: every number in the Benchmark Spotlight paragraph, from `distortion_results.parquet` and `bench_results.parquet`.
- **Fetched**: Crossref records for all 10 DOI entries in the bibtex (plus the 2 I added); zfp `README.md`, `CHANGELOG.md`, `src/template/encode.c`, `revencode.c`, `docs/source/{modes,faq,algorithm,execution}.rst`; SZ3 `README.md`, `docs/advanced-guide.md`, `include/SZ3/utils/Config.hpp`; MGARD `README.md`, `doc/MGARD-X.md`; SPERR `README.md`; tthresh `README.md`; GDAL `gtiff.rst` and `gtiffdataset_write.cpp`; netcdf-c `docs/quantize.md`; numcodecs `bitround.py`; xbitinfo `README.md`; the Nature page of Klöwer et al. 2021; the arXiv abstract of cuSZ.
- **Not read**: the full text of any paper except Klöwer et al. (HTML page). For the ZFP, SZ2, SZ3, cuSZ, MGARD, SPERR, TTHRESH and ISABELA papers I verified bibliographic metadata only, and checked algorithm claims against upstream repositories/docs where those exist. Algorithm details that only the papers could confirm are listed in section 4.
- **Only skimmed / not checked**: cross-chapter pointers ("Chapter 12", "Chapters 9 and 16", "Chapters 30 and 33", etc.) were not opened. The Exercises were read but not solved, except exercise 5's bound.

Tool results after edits: `check_book.py` OK (59 files, 0 errors); `check_xrefs.py` OK; `check_bench_consistency.py` OK (167 assertions, 0 mismatches). `check_citations.py --require-primary-links --scope book` (run without `--check-urls`) reports new keys "missing from BIBLIOGRAPHY.bib" for several chapters; ch13, ch17, ch18, ch21 and others, and exactly seven lines for ch22 (my seven new `ch22_*` keys, no other ch22 error), because I was told not to run `tools/build_bibliography.py`. That needs one rebuild by the coordinator.

### Chapter 23 (`ch23-sparse-masked-non-euclidean`) (sub-reviewer report)

Files reviewed and edited: `book/chapters/ch23-sparse-masked-non-euclidean.qmd`, `book/chapters/ch23-sparse-masked-non-euclidean.bibtex`. Nothing else was modified. Originals are saved in `/tmp/factcheck-batch05-ch21-26/ch23/orig/`; the edit script is `/tmp/factcheck-batch05-ch21-26/ch23/edit.py`.

Thoroughness:

- Read the whole chapter line by line.
- Ran `code/ch23/hycom_mask_inpaint_demo.py` and `pytest code/ch23/test_ch23.py` (2 passed). Also ran ad hoc variants of the demo (other sentinels, ZFP, SPERR, other iteration counts) to test prose claims.
- Recomputed every benchmark number from `bench/results/` with pandas. Read `bench/corpus/make_domain_datasets.py` (`_gen_14_hycom`), `bench/codecs/scientific_nd.py` (SZ3, BitRound, ZFP adapters), `bench/metrics/domain_metrics.py` (`compute_hycom_metrics`, dispatch) and the relevant parts of `bench/harness/runner.py`. Re-ran SZ3 and BitRound on the cached corpus array and reproduced the two `divergence_rmse` values.
- Recomputed all arithmetic and formulas.
- All six DOIs checked against the Crossref API. Web pages fetched for ZFP FAQ, OpenVDB About, OpenVDB `Compression.h`, NanoVDB FAQ, H3 cell statistics, S2 cell statistics and cell hierarchy, HYCOM GOFS 3.1, Zarr sharding spec, WMO GRIB2 code table 3.1, pcodec source.
- Only skimmed / not independently sourced: the Media/Hardware and Failure/Security sections (general engineering advice, checked for internal consistency only), the rotated-pole paragraph, the ICON/MPAS table row, and the exercises (arithmetic in them was checked).

Tool results reported by the sub-reviewer: - `tools/check_book.py`: OK, 59 files, 0 errors.
- `tools/check_xrefs.py`: OK.
- `tools/check_bench_consistency.py`: OK, 128 assertions, 0 mismatches.
- `pytest code/ch23/test_ch23.py`: 2 passed.
- Not run: `quarto render`, `build_bibliography.py`, `check_citations.py --check-urls`, any git state-changing command.

## 2. Changes made

### Chapter 25 (`book/chapters/ch25-lossless-benchmarks.qmd`)

Line numbers are for the edited file. "pandas" means a query on `bench_results.parquet` restricted to `threads==1` and lossless `mode_cfg`.

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :-- | :-- | :-- | :-- | :-- |
| ch25:12, 196 | CCITT G4 "367:1" | Ratio is against one byte per `bool` element (`raw_bytes = 4,194,304` for 2048x2048), and it is one dataset, not a median | pandas: n=1, `bpp` 0.022 = 8/367 | States the basis (about 46:1 against packed 1-bit) and "on the one bi-level dataset" |
| ch25:13 | Blosc2 LZ4 noshuffle decodes "more than three times faster" than `gtiff_none` "because smaller compressed buffers fit cleanly inside L3 cache" | 3,541/1,187 = 2.98; and the ratio on `float32` is 1.000, so buffers are not smaller. The real cause is the timer boundary | `scientific_nd.py` (timer starts after `read_bytes()`); `tiff_gdal.py` (timer includes `gdal.Open`) | "about three times"; explains the measurement boundary |
| ch25:38 | `png_filter4` = "Paeth adaptive predictor" | Adapter forces the Paeth filter on every row (`PNG.FILTER.PAETH`); nothing adaptive | `image_codecs.py` lines 79–95 | "the Paeth filter forced on every row" |
| ch25:40, 207 | `htj2k` 7.97x and CCSDS 122 6.08x as `int16` medians | Each ran on 2 of 5 `int16` datasets | pandas: n=2, 2; `pcodec` n=5 | n stated; "treat as anecdotes" |
| ch25:43 | `fits_gzip_2` "achieves 2.99x" in the lossless `float32` ladder | Not lossless. The FITS adapter calls `astropy` `CompImageHDU` with defaults, which quantize floats; a `float32` test array came back with max error 0.0126 | `wavelets_rs.py` lines 779–783; scratch `rt.py` | Sentence replaced by a warning; see the new caveat 3 |
| ch25:45 | `complex64` medians 3.56x / 3.50x / 3.35x "across supported structured + synthetic complex tiles" | Two datasets; each "median" is the mean of about 6x and about 1.1x | pandas: per-dataset 5.99/1.13, 5.92/1.08, 5.62/1.08 | Both values given per codec |
| ch25:53 | Harness uses "median and IQR over repeated warmup + timed iterations" | Committed code: 1 warm-up + 3 timed calls only for arrays <= 2 MB; otherwise one cold call. With 3 samples the "IQR" is max minus min. In the data, 2,553 of 3,736 rows have `encode_s_iqr == 0` | `runner.py` lines 399–400; `profiler.py` `measure_callable`; pandas count (marker added) | Rewritten with those facts, the parallel-worker default, and a warning that the published shards do not follow the committed rule exactly |
| ch25:63–66 | GeoTIFF "strict dominance" bullets | (a) Zstd-1 does not dominate PackBits on decode (467 vs 736 MB/s on the 40 shared datasets); (b) Zstd-9 vs DEFLATE ratio gap is a pooled-median effect: paired median ratio gain is 1.003 | paired join over shared datasets | PackBits bullet corrected; DEFLATE bullet gains the paired figures (1.003 ratio, 1.44x enc, 1.31x dec); states that none of these adapters sets `PREDICTOR` and tiles are 256x256 |
| ch25:103, 132, 198, 267 | Zstd-22 costs "72x" encode time "on matched slices/arrays" | 72x divides medians over different dataset sets (47 vs 35). On the 35 shared datasets: 119.42 vs 2.23 MB/s = 54x (paired median 51x). Ratio gain is about 12% (3.546 to 3.981), not "minor/negligible" unquantified | pandas; 5 markers added | 54x everywhere, with the 12% gain |
| ch25:108, 133 | HTJ2K "4.5x faster encode, 6.6x faster decode" than OpenJPEG | Unmatched sets (27 vs 23 datasets). On the 18 shared: 4.4x encode, 5.3x decode, and HTJ2K is the larger file on all 18 (5.57x vs 6.70x) | pandas; 6 markers added | Matched numbers and the ratio cost |
| ch25:115 | Table caption | Did not say rows are medians over different dataset sets, or that `bpp` is bits per array element | `runner.py` (`bpp = comp_bytes*8/arr.size`) | Caption extended |
| ch25:131 | "all 15 corpus domains" | The listed values span 16 categories | table itself | "16 corpus categories" |
| ch25:147 | LZ4 shuffle "3.5x faster enc than Zstd" | 709.17 / 90.82 = 7.8x against `blosc2_zstd_shuffle` | table values | "7.8x faster enc than `blosc2_zstd_shuffle`" |
| ch25:148 | `zarr_v3_sharded` low `float32` ratio caused by "outer shard wrapper overhead" | The adapter uses Zstd level 5 with no shuffle filter; the ratio tracks the unshuffled rows | `containers.py` lines 339–376 | Mechanism cell rewritten |
| ch25:151 | `gtiff_zstd_9` tiles "512x512" | Adapter default is `min(256, ...)` | `tiff_gdal.py` `_build_options` | "256x256" |
| ch25:155, 163 | Byte-shuffle vs bit-shuffle "at practically identical ratio (1.521x vs 1.523x)" | 1.523 includes a 16th array (`example_grid_float32`). On the 15 shared arrays bit-shuffle is 1.504x and byte-shuffle is smaller on 13 of 15; `pcodec` is 1.647x on those 15 | pandas; 4 markers added | Caption and insight 1 rewritten with matched numbers; caption states clevel 5 / pcodec level 8 |
| ch25:214 | Blosc2 decodes in "256 KiB super-chunks" | They are blocks (blocksize 262,144 observed); and the timing-boundary point was missing | scratch run with blosc2 4.17.0 | Reworded |
| ch25:227 | "Encode scales smoothly (1.38x–3.28x)" then lists 0.99x and 1.02x; flat `sperr`/`svt_av1` scaling attributed to OpenMP start-up cost | Range is 0.99x–3.28x; the cause was never diagnosed (`svt_av1` has 2 datasets) | paired T4/T1 recomputation | Range corrected; cause stated as not diagnosed |
| ch25:228 | Decode speedup about 1.00x explained by GDAL reading sequentially and DRAM saturation | The adapters never pass a thread count to any decoder; the T4 and T1 decode rows are the same code path | every `decode()` in `bench/codecs/` ignores `mode_cfg`; `gdal.Open()` without `NUM_THREADS`; `blosc2.unpack_array2()` | Bullet rewritten: the data says nothing about decode scaling |
| ch25:234 | `cpu_ins` NULL "because kernel settings block `perf`" | `measure_callable()` sets `cpu_ins = None` unconditionally | `profiler.py` | Rewritten |
| ch25:236 | `exr_b44` and SAR adapters "intentionally omitted" | Incomplete and partly wrong: CCSDS refs, LZMA, Zstd-22 are size-capped too, the huge grids run only 15 codecs, and the committed caps do not match the rows present | `runner.py` lines 72–112, 427–432; pandas max `raw_bytes` per codec | Rewritten |
| ch25:246 | Validate round-trips with "bytewise `np.array_equal(..., equal_nan=True)` ... (`runner.py`)" | `array_equal` is not bytewise (treats -0.0 == +0.0), and `runner.py` checks only the shape | `runner.py` (shape check after decode); `tests/test_codecs_roundtrip.py` | Recommends `tobytes()` comparison |
| ch25:247 | `PREDICTOR=3` on `uint8` "triggers GDAL fallbacks or size bloat"; `PREDICTOR=2` on floats "degrades compression" | GDAL 3.13.2 raises an error; `PREDICTOR=2` on `float32` was smaller than `PREDICTOR=1` in my test, only worse than 3 | scratch GDAL run | Both corrected |
| ch25:266 | Zstd "strictly dominates PackBits and LZW ... 2.3x–2.7x higher ratios and faster encode/decode on matching datasets" | PackBits decodes faster; the per-dataset median gain over LZW is 1.3x–1.4x (2.3x–2.7x is a ratio of pooled medians) | paired join | Takeaway rewritten |
| ch25:190 | Lossless InSAR above 1.1x "requires" unwrapping | Unmeasured assertion | none | "plausibly requires" |
| ch25:181 (table), caption | HYCOM row "land-mask NaN chunks collapse cleanly"; highest decode speed "because NaN blocks decompress via constant-run loops" | Selection effect: only 16 fast in-memory codecs can store the 4D arrays (other categories pool 30–54 codecs). Data are synthetic | pandas `nunique(codec)` by domain | Caption and cell rewritten |

### Chapter 26 (`book/chapters/ch26-lossy-benchmarks.qmd`)

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :-- | :-- | :-- | :-- | :-- |
| ch26:33 | `jpeg1_420` at 0.298 bpp is "80:1 over RGB24" | The harness `bpp` is bits per array element; the measured median ratio is 26.8:1 | pandas on `bench_results.parquet` (`jpeg1_420`, median ratio 26.84) | "about 27:1", with the unit explained |
| ch26:14 | LERC, ZFP, SZ3, SPERR, BitRound "guarantee pointwise numerical fidelity" | BitRound keeps mantissa bits (no absolute bound); only ZFP's fixed-accuracy mode is bounded | adapters; ch22 | Reworded |
| ch26:6, 43, 129, 264 | Pooled and per-domain SSIM-vs-`domain_metric_val` correlations presented as measurements of how perceptual and scientific error "decouple" | The pooled column mixes units (degrees, pixels, raw `rmse`), and the task metric is picked by substring match on the category name: `13_vector_roads` gets the medical branch ("ve-ct-or"), all three `05` arrays get `phase_coherence_err`, `02` pools 35 `rmse` rows with 15 `sam_deg` rows, and `divergence_rmse` on a 4D array pairs time steps 0 and 1 as u and v | `domain_metrics.py` lines 570–645; pandas `groupby(domain, domain_metric_name)`; overall `ssim` vs `rmse` rho = -0.665 vs `nrmse` -0.906 | New caveat paragraph in the worked example; abstract, bullets, table caption, and takeaway softened to "screening numbers" |
| ch26:66 | Horn slope: Nyquist ripples "double in gradient magnitude (2 delta / dx)" | Horn's operator is a two-cell central difference: response is delta sin(k dx)/dx, zero at Nyquist, maximum delta/dx at a 4-pixel period | derivation from the formula in the chapter | Corrected, with a worked 0.5 m / 10 m example (2.9 degrees) |
| ch26:69 | SAM mechanism "explains" rho = -0.274 | That figure pools `rmse` and `sam_deg` rows | pandas | "consistent with, cannot confirm" |
| ch26:104 | Summary-table caption | Did not say rows pool whole sweeps over different arrays, that `rmse = 0` rows enter the PSNR median as +inf, or that the `htj2k` row is defective | pandas (finite-only medians differ: `avif` 48.16, `sz3` 75.87, `zfp_accuracy` 82.80) | Caption extended |
| ch26:113, 183 | SZ3 beats SPERR, LERC, ZFP "across identical `float32` arrays"; "32% lower than LERC and 60% lower than ZFP at the exact same L_inf bound" | Rows are 37, 24, 37, 24, 30 over different arrays and sweeps. Matched slice (9 finite arrays, `max_z_error` 0.01): SZ3 3.835, LERC 4.856, SPERR 5.100, ZFP 11.684 bpp (LERC and SPERR swap); ZFP's achieved L_inf median is 0.0022 | pandas; 5 markers added | Rewritten with the matched slice (21% and 67%) |
| ch26:114 | `avif` and `jxl_vardct` "ran on disjoint dataset subsets" | They ran on the same 13 `uint8` datasets (`jpeg1_420` on 12 of them) with different quality sweeps | pandas set comparison | Corrected |
| ch26:115 | "350 integer/exact rows ... including 80 `gtiff_lerc_zstd` integer rows" | 332 integer/bool + 18 `float32`; 77 of the 80 are on integer arrays | pandas | Corrected |
| ch26:151, 158 | `14_ocean_flow_hycom` correlations read as "vector velocity derivative decouples"; "lose predictive validity entirely" | n = 6 (two codecs, three synthetic arrays) and the metric is not a physical divergence | pandas; `domain_metrics.py` | "no conclusion" |
| ch26:157 | `09_rendered_cgi` anomaly explained by HDR radiance | Category pools `uint8` and `float32` arrays under raw-unit `rmse`; ranking mostly sorts by dataset. Not separated in the benchmark | pandas (dtypes in the category) | Reworded as plausible, not established |
| ch26:163 | `jpegls` "NEAR=1..3" | Sweep is 1, 3, 5 | `runner.py` line 342; pandas | Corrected |
| ch26:164 | `int16` "terrains ([-9999, +4000])", HTJ2K L_inf "demonstrating why" bounds are mandatory | The six rows are one synthetic DEM and one synthetic CCD frame at 0.012–0.076 bpp; the value range was not sourced; HTJ2K lossy rows carry the wraparound defect | pandas | Rewritten |
| ch26:170 | `zfp_precision` "acting like relative precision" | Not an error bound of either kind (same correction as ch22, from zfp docs) | ch22 sub-review | Reworded |
| ch26:180 | AV1 has "67 directional intra-prediction angles" | 67 is VVC's intra mode count, not AV1's | my recollection of the AV1 and VVC specifications; no source fetched | Number removed ("fine-grained directional intra prediction") |
| ch26:181 | `jxl_vardct` "overtakes AVIF" at 0.8–2.5 bpp because "libaom defaults saturate above about 50 dB" | Not measured here: `avif` ran at quality 75 on most arrays and has three rows at quality 90 | pandas (`avif` quality counts 75:13, 30/50/90: 3 each) | States that the benchmark cannot test it; HTJ2K's 255 removed from the comparison |
| ch26:183 | SZ3 "automatic fallback to Lorenzo whenever smoothness drops" | SZ3 chooses per input from a sample (corrected the same way in ch22 against SZ3 docs) | ch22 sub-review | Reworded |
| ch26:184, 185 | SPERR "1.1 bpp above SZ3"; LERC "about 1.8 bpp" behind | Unmatched medians | matched slice | Ranges from matched and pooled figures |
| ch26:190 | Gibbs "+30 m" overshoot and "-400 m" undershoot | Unmeasured numbers; the figure is a schematic | caveat 4 of the chapter itself | Numbers removed |
| ch26:207 | DICOM "overwhelmingly restricts lossy storage to JPEG-LS NEAR <= 3 or ... > 45–50 dB / < 3 HU" | Unsourced specifics that I could not confirm | none | Replaced by a general statement (see Unverified) |
| ch26:209 | "`SSIM` looks moderately high at -0.560" | -0.560 is a correlation coefficient, not an SSIM value; and only one of the three arrays is wrapped phase | table | Corrected |
| ch26:211 | Blending NLCD 11 and 41 gives "26 (Developed Medium Intensity)" | NLCD has no class 26; Developed, Medium Intensity is 23 | MRLC legend page (fetched) | Corrected: 26 is not a class; 11 and 31 average to 21 (Developed, Open Space). Notes that the categorical NLCD-style raster was not benchmarked |
| ch26:213 | `jxl_vardct` and `avif 4:4:4` "retain legible glyph contrast below 0.2 bpp" | No readability metric in the harness | `bench/metrics/` | Stated as mechanism, not measurement |
| ch26:227 | `bitround_zstd` = BitRound "with ZSTD + shuffle" | Adapter applies Zstandard level 9 to the raw bytes, no shuffle; comparisons with EXR codecs are 30 rows vs 7 | `scientific_nd.py` lines 582–625 | Corrected; unmatched comparison flagged |
| ch26:233 | "`htj2k` rejects lossy `float32` (OpenJPH lossless-only on floats)" | It is an adapter rule; the claim about OpenJPH was not verified | `wavelets_rs.py` line 254 | "The `htj2k` adapter does not attempt lossy `float32` coding" |
| ch26:171 | `zfp_rate` L_inf "946x higher" | Arithmetic is right but the medians are over different sweeps | pandas | "indicative only" added |

### Chapter 24 (`book/chapters/ch24-benchmark-corpus-design.qmd`)

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :-- | :-- | :-- | :-- | :-- |
| ch24:19 | ZSTD/DEFLATE "collapses near 1.04x on raw unshuffled `float64` grids ... unless byte-shuffling (`PREDICTOR=3`)" | 1.044x is the Gaussian-noise panel, where `PREDICTOR=3` only reaches 1.117x. The panel that shows the effect is the polynomial one (2.168x to 5.674x) | `code/ch24/corpus_audit_demo.py` output | Rewritten with the right panel; noise case stated separately |
| ch24:6, 184 | "15 real-world ... domains"; Tier B "optionally loading larger external downloads (Sentinel-2, Copernicus GLO-30, TCIA, HYCOM) through the identical manifest schema" | All 63 domain arrays are synthetic (`provenance.source = synthetic_deterministic`); `bench/corpus/` has no loader for external products | manifest; grep of `bench/corpus/*.py` for network code (only `fetch_open_samples.py`) | States plainly that every array is synthetic and that no loader exists |
| ch24:183 | Tier A "Bundled Real-World ... Samples"; `astro_sample.fits` is a "NASA FITS WCS fixture" | Three of the ten are synthesized by the fetch script; the FITS file is an HUDF luminance crop repackaged with astropy | `data/PROVENANCE.md` | Corrected |
| ch24:224 | Chapters 25–26 "put this exact 71-dataset corpus through the full codec harness"; metrics "SSIM, FLIP, LPIPS" | 50 of 71 ran; `lpips` is NULL in every row | `run_manifest.json` (`datasets_run: 50`); pandas | "50 of these 71"; LPIPS replaced by MS-SSIM |
| ch24:218 | Tile sweep gain is "purely from dictionary horizon length" | The sweep does not separate causes, and DEFLATE's 32 KiB window is full at 128x128 `int16` | arithmetic (128*128*2 B = 32 KiB) | Reworded |
| ch24:101 | "80 of those 83 panels already stress critical codec behaviors" | Unsupported count | none | "most of" |
| ch24:249, 250 | Generator memory "bounded at tens of megabytes"; verification RAM "under 30 MiB" | Not measured | arithmetic for the strip buffer (512 x 6,848 x 8 B = 28 MiB) | Says what is known (strip buffer size) and that peak memory was not measured |

### Chapter 21 (`ch21-lossless-scientific-arrays`) (sub-reviewer report)

Line numbers are for the file after editing.

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| qmd:70 | Pcodec "detects `FloatMult` or smooth `Consecutive` deltas" on the smooth demo array | Not what ran. Auto mode gives 6,498 B; forcing `ModeSpec.classic()` + `DeltaSpec.try_consecutive(2)` gives the identical 6,498 B; other delta orders and modes differ | scratch `q4.py`, pcodec 1.1.0 | States Classic mode with second-order Consecutive deltas, and how to reproduce |
| qmd:71 | "Pcodec recognizes the decimal multiplier `0.01` (`FloatMult` mode!)" for the `169.56×` result | False for this float32 array. Auto = 773 B = Classic + Consecutive order 1; forcing `try_float_mult(0.01)` gives 4,803 B | scratch `q4.py` | Says the win comes from Classic + first-order deltas; adds that the array has 81 distinct values and about 98% zero deltas (computed, `q3.py`) |
| qmd:146 | `FloatMult` is "crushing decimal-origin floats like our `169.56×` result" | Same error | same | Says the float32 demo did not select it; float64 decimals do (auto size equals forced FloatMult size in `q4.py`) |
| qmd:152 | Hand trace ends "explaining why Pcodec hit `0.19 bpv`" | The FloatMult trace does not explain the demo number; also "≈1 bit/value" cannot give 0.19 bpv | same | Trace kept as an illustration; a parenthesis says the demo number came from the Classic path |
| qmd:85 | Inner codecs "`BLOSCLZ`, `LZ4`, `LZ4HC`, `ZLIB`, `ZSTD`, or `NDLZ`" | `NDLZ` is not one of the built-in codec constants in `blosc2.h` (0, 1, 2, 4, 5 are BLOSCLZ, LZ4, LZ4HC, ZLIB, ZSTD) | `blosc2.h` lines 326–330 | "plus plug-in codecs such as `NDLZ`" |
| qmd:87 | Byte shuffle "implemented via AVX2/AVX-512/NEON" | C-Blosc2 has no AVX-512 byte shuffle; kernels are SSE2, AVX2, NEON, AltiVec. AVX-512 exists for bitshuffle only | GitHub listing of `c-blosc2/blosc/` | SSE2, AVX2, NEON, or AltiVec |
| qmd:88 | Blosc2 bitshuffle works "in blocks, typically `8192` bytes" | 8 kB is the standalone Bitshuffle library's target block, not Blosc2's. Blosc2 transposes over its own block (262,144 B observed for the benchmark configuration) | Bitshuffle README line 20; `q3.py` | Separates the two cases |
| qmd:88 | Bitshuffle costs "roughly 2×–3×" more CPU than shuffle | No source found for the figure | `blosc2.h` line 574 says "slower but *may* achieve better compression" | Quotes the header instead of a number |
| qmd:97 | "`BITSHUFFLE + ZSTD` maximizes lossless compression ratio on continuous float32/float64 grids" | Contradicted by the book's own benchmark: under Zstd, bitshuffle beats shuffle on only 2 of the 15 shared float32 arrays (medians 1.504x vs 1.521x) | scratch `q5.py` | "can raise … not a universal winner … test both" |
| qmd:120 | Mapping makes "smooth cross-zero curves (-0.01, 0.00, +0.01) produce tiny unsigned differences" | Wrong. map(-0.01)=0x43DC28F5, map(+0.01)=0xBC23D70A; they are about 2.0e9 apart. The mapping is monotonic, not distance-preserving | arithmetic; fpzip `write.cpp` shows prediction done on float values before mapping | Corrected; adds that fpzip predicts in floating point and that Pcodec uses the same bijection (`format.md`) |
| qmd:128 | FPZIP "encodes the number of leading matching bits (common prefix length) between predicted and actual" | fpzip codes the sign and bit length `k = bsr(d)` of the integer difference `r − p` with the range coder, then `k` raw bits. It is a subtraction, not an XOR prefix | fpzip `pcencoder.inl` | Rewritten to match the source |
| qmd:162 | SPDP "evaluate[s] lightweight candidate pipelines on a small prefix before committing" | Not what SPDP is. It is one fixed four-component algorithm (`LNVs2 \| DIM8 LNVs1 LZa6`) chosen offline from 9,400,320 candidates scored on 26 datasets | SPDP paper abstract and section 5.1 | Rewritten |
| qmd:163 | `hdf5plugin` provides "`SZIP`/`libaec`"; Pcodec "enjoys first-class native support in Zarr v3" | hdf5plugin's filter list has no SZIP. Pcodec is not in the HDF Group registered-filter list; in Zarr it comes through numcodecs (`zarr.codecs.numcodecs.PCodec`, an `ArrayBytesCodec`, confirmed in the venv) | hdf5plugin README line 7; registered-filter list; venv | Reworded |
| qmd:165 | h5dump shows "`COMPRESSION` filter IDs" | Third-party filters print as `USER_DEFINED_FILTER { FILTER_ID n … }` inside `FILTERS` | HDF5 `tools/lib/h5tools_dump.c` lines 3660–3669 | "`FILTER_ID`" in the `FILTERS` block; IDs confirmed |
| qmd:180 | Chimp "maintain[s] a ring buffer of the last 128 values" | That is the Chimp128 variant only. Base Chimp XORs with the previous value | Chimp paper, abstract and section on Chimp128 | Splits Chimp (3-bit leading-zero code up to 24, trailing zeros only when > 6) from Chimp128 |
| qmd:181 | ALP finds "decimal factors $10^e$ and $10^{-s}$" | Notation did not match ALP (exponent `e`, factor `f`) and the formula was incomplete | Parquet `Encodings.md` ALP section | `d = round(x·10^e·10^-f)` |
| qmd:192 | Rice parameter "$k \in \{0..n-2\}$", second extension "(`k = -1`)", "HDF5 defaults often use `pixels_per_block=16` or `32`" | Table 5-1 of the standard gives k up to 5 (n ≤ 8), 13 (n ≤ 16), 29 (n ≤ 32). "k = −1" is not in the standard. The no-compression option was missing. The HDF5 default claim had no source | CCSDS 121.0-B-3, Table 5-1 and section 3.1.3 | Rewritten |
| qmd:203 | Summary table: Blosc2 bitshuffle uses "`8 KiB` blocks" | Same as line 88 | same | "within each Blosc2 block" |
| qmd:216–258 | Benchmark Spotlight: "across `50` corpus datasets"; bitshuffle "`1,492.6 MB/s` dec overall" | There are 16 float32 arrays, not 50. 1,492.6 is the all-dtype (n=50) median mixed into a float32 sentence; the float32 value is 1,378.7. The two existing markers checked `blosc2_zstd_shuffle` values that the prose never quoted. The n behind each median (15 vs 16) was not stated | `q.py`, `q2.py`, `q5.py` | Rewritten with a table, 28 markers, the n per row, the adapter settings, and the like-for-like comparison |
| qmd:267 | SIMD: "`AVX2`/`AVX-512` (`_mm256_unpacklo_epi8` / `vpermb`) or NEON (`vtrn`/`uzp`)" | `vpermb`, `vtrn`, `uzp` not confirmed; AVX-512 is bitshuffle-only in C-Blosc2 | `shuffle-avx2.c` (8 uses of `_mm256_unpacklo_epi8`); file listing | Keeps only what was confirmed |
| qmd:300 | "FPZIP leads among predictive spatial compressors on smooth 2D/3D grids" | Presented beside measured numbers but not measured: `fpzip` is not installed and there is no `fpzip` row in the results | `import fpzip` fails; codec list in parquet | Says it is not measured here |
| bibtex:126 | SPDP pages 337–344 | Crossref gives 335–344 | api.crossref.org for 10.1109/DCC.2018.00042 | 335–344 |
| bibtex:43, 50 | `github.com/mwlon/pcodec` | Repository moved; old URL redirects | curl: final URL `github.com/pcodec/pcodec` | Updated both URLs |

### Chapter 22 (`ch22-lossy-scientific-arrays`) (sub-reviewer report)

Line numbers refer to the file after editing.

| file:line | original claim | what was wrong | evidence | new text (summary) |
| :-- | :-- | :-- | :-- | :-- |
| qmd:49 | ZFP "computes a conservative worst-case bound on its inverse transform amplification factor and retains extra bit-planes" | Incomplete: omits that the tolerance is first rounded down to a power of two, which is half of why the error is below the bound | zfp `docs/source/faq.rst` Q22; `modes.rst` (`minexp = floor(log2(tolerance))`) | Tolerance rounded down to 2^-10 ≈ 9.77e-4, then cutoff lowered once per inverse-transform pass; docs report observed max error 4-8x below tolerance in 3D, in line with the measured 5.4x. Cites `@ch22_zfpfaq` |
| qmd:79 | "one codebase supports four modes" | zfp documents five: expert, fixed-rate, fixed-precision, fixed-accuracy, reversible | zfp `modes.rst` | "four named modes (plus an expert mode that sets minbits, maxbits, maxprec, minexp directly)" |
| qmd:81 | block b begins at bit offset `96 + 64·b·rate` | Stated for a general 4^d block but 64 is the 3D block size only | arithmetic; zfp `modes.rst` (maxbits = rate·4^d) | `96 + 4^d·b·rate` (`96 + 64·b·rate` in 3D) |
| qmd:82 | Fixed-precision mode "bounding *relative* error proportional to 2^(emax−p)" | Not a relative error bound. zfp docs say only that the mode "is preferable when relative rather than absolute errors matter"; FAQ Q20 shows pointwise relative bounds need a different route (expert/reversible truncation) | zfp `modes.rst`, `faq.rst` Q20 | Error scales with the block's largest magnitude; recommended when relative errors matter, but not a guaranteed pointwise relative bound |
| qmd:83 | "older ZFP < 1.0 releases had subtle edge-case rounding drift at extreme exponents or subnormals, carefully hardened in ZFP 1.0+" | No such item in the changelog. The only matching entry is 1.0.0 fix #119 "All-subnormal blocks may cause floating-point overflow" | zfp `CHANGELOG.md` (1.0.0 section); `faq.rst` Q6, Q17; `modes.rst` | Rewritten to the documented caveats: tolerance below machine epsilon relative to block maximum cannot be guaranteed; no fixed-accuracy for integers; 1.0.0 fixed overflow on all-subnormal blocks; lossy modes are finite-only (NaN/Inf is undefined behavior, only reversible mode handles them) |
| qmd:116 | "`SZ3` introduced multi-level cubic spline interpolation", cited only to the SZ3 framework paper | The interpolation predictor is Zhao et al., ICDE 2021; the SZ3 README names that paper as "SZ3's interpolation-based algorithm" | SZ3 `README.md`; Crossref 10.1109/ICDE51399.2021.00145 | "ships the multi-level spline interpolation predictor of Zhao et al. [@ch22_zhao2021interp]" |
| qmd:118 | SZ3 "dynamically falls back to Lorenzo on the finest level or wherever local spline variance is larger" | Not what SZ3 does. Default `ALGO_INTERP_LORENZO` "tunes interpolation and Lorenzo prediction on a sample of the data and keeps whichever is better" (one choice per input) | SZ3 `docs/advanced-guide.md` algorithm table | Replaced with that description plus `ALGO_LORENZO_REG` = SZ2-style path; cites `@ch22_sz3repo` |
| qmd:133 | MGARD works "even on non-uniformly spaced curvilinear or stretched grids" | "Curvilinear" unsupported. MGARD-X lists "Uniform and non-uniform spaced Cartesian grid", with per-dimension coordinate arrays | MGARD `doc/MGARD-X.md` | "non-uniformly spaced (stretched) Cartesian tensor-product grids ... through per-axis coordinate arrays [@ch22_mgardrepo]" |
| qmd:134 | QoI bound presented as "the dual-norm inequality" with a specific sum of level weights | I could not confirm the second inequality's exact form (paper not read) | none found; see section 4 | Marked as "written here schematically (the exact level weights and norms are derived in [@ainsworth2019qoi])" |
| qmd:144 | SPERR is "slightly slower and more memory-intensive than ZFP or SZ3" | "Slightly" contradicts the benchmark: SPERR encodes about 8x slower than SZ3. The memory comparison had no source | `bench_results.parquet`, `threads==1`: median `enc_mb_s` sperr 33.33 (n=24); sz3 on the same 9 datasets 273.57 (n=24); zfp_accuracy 218.64 (n=24) | "slower than ZFP or SZ3" with the three measured medians and three `bench:query` markers (lines 145-147); memory claim dropped |
| qmd:157 | TTHRESH: "Parseval's identity guarantees ‖A−Â‖ = ‖G−Ĝ‖" | Holds only for exactly orthonormal factors; "guarantees" was too strong for a codec that also stores the factors | mathematics | "with exactly orthonormal Tucker factors, Parseval's identity gives ..." |
| qmd:157 | "TTHRESH compresses smooth 3D/4D simulation cubes to 100×–1000×" | Unlabelled number, not from `bench/` (TTHRESH was not benchmarked) and I could not confirm it | no source fetched | Replaced by a qualitative statement citing the paper, and "this book did not benchmark it" |
| qmd:161 | BitRound "typically keeping k = 7–14 of 23 float32 mantissa bits" | Not in the paper. Abstract: "Most variables contain fewer than 7 bits of real information per value"; 99% of real information preserved | Nature page, doi 10.1038/s43588-021-00156-2 | Replaced with the paper's statement (CAMS, fewer than 7 bits, 99% threshold); "thermal/numerical noise floor" replaced by the paper's criterion (mutual information not significantly different from zero) |
| qmd:171 | SZ3 error modes "(`ABS`, `REL`, `PW_REL`)" | SZ3 has no `PW_REL`. Its `EB_MAP` is ABS, REL, PSNR, NORM, ABS_AND_REL, ABS_OR_REL | SZ3 `include/SZ3/utils/Config.hpp` | "`ABS`, range-relative `REL`, `ABS_AND_REL`, `ABS_OR_REL`), `PSNR`, L2 norm (`NORM`)" |
| qmd:170 | ZFP GPU version "Yes (`ZFP-CUDA`)" | Missing the key limitation | zfp `execution.rst` "CUDA Limitations": only fixed-rate mode | "Yes (CUDA, fixed-rate only)" |
| qmd:172 | MGARD "`1D..4D`", GPU "`MGARD-GPU`" | MGARD-X supports 1D-5D; the README says the standalone MGARD-CUDA backend was removed in favour of MGARD-X | MGARD `doc/MGARD-X.md`, `README.md` | "`1D..5D` in `MGARD-X`, non-uniform Cartesian"; "Yes (`MGARD-X`)" |
| qmd:181-189 | Spotlight: "across 48 datasets: SZ3 achieves the tightest overall median bitrate (3.735 ...), SPERR ... 4.850, ZFP fixed-accuracy 9.359 ..., `gtiff_lerc_zstd` leads masked 2D grids (2.452 bpp all ...), BitRound (10.348 bpp, 90.18 dB) preserves 0.0110 deg SAM" | All numbers reproduce, but the description was wrong or missing: (a) the 48 datasets are the whole table; SZ3 and BitRound ran on 17, SPERR and ZFP on 9; (b) each median pools four absolute tolerances (1e-4, 1e-2, 0.1, 1.0; arrays > 8 MB ran 1e-2 only), which was not stated; (c) the 2.452 bpp LERC figure is over 134 rows on 44 datasets of every dtype, 80 of them exact reconstructions, not "masked 2D grids"; (d) the SAM figure is a single row; (e) BitRound ran keepbits 6/10/14, not the 12 of the demo; (f) n and thread count were absent | pandas on `distortion_results.parquet`: per-codec `size`, `dataset_id.nunique()`, `median` of bpp/psnr/linf, `mode_cfg` value counts, `threads` all 1; `runner.py` `_lossy_configs_for_adapter` | Paragraph rewritten with n, dataset counts, tolerance sweep, thread count, and correct description of each figure. Same headline numbers. Six new `bench:query` markers added alongside the two existing ones |
| qmd:201 | Fixed-rate ZFP "effectively multiplying available GPU HBM or DRAM bandwidth by 4×–8×" | Unsupported performance claim | none | Replaced by the arithmetic it rests on: rate 8 is 1/4 of float32, rate 4 is 1/8, so the same memory holds 4x or 8x as many values, at the accuracy cost shown in the demo table |
| qmd:202 | "`ZFP-CUDA`, `MGARD-GPU`" compress in GPU VRAM | Names outdated; ZFP CUDA limits missing | zfp `execution.rst`; MGARD `README.md` | "`ZFP`'s CUDA execution policy"; added: fixed-rate only, no 4D, no header; heading uses `MGARD-X` |
| qmd:203 | Sharding "while still achieving 10×–50× storage and egress savings" | Unsupported number | none | "while keeping whatever ratio the chosen error bound delivers on the data at hand" |
| qmd:210 | A single NaN, Inf or -9999 in a ZFP block "forces block-exponent alignment to infinity or -9999, destroying precision across all 63 neighboring valid ocean pixels" | Two different things were merged. NaN/Inf is undefined behavior in lossy modes (zfp FAQ Q6). A finite sentinel destroys neighbour precision in fixed-rate and fixed-precision modes, but fixed-accuracy mode still meets the tolerance at a higher bit cost | zfp `faq.rst` Q6; `modes.rst`; a zfpy sanity check on one 4x4x4 block (tolerance 1e-3: 32 B clean vs 224 B with sentinel, neighbour error still < 1e-3; rate 8 and precision 12: neighbour errors of tens of units). The sanity-check numbers are not quoted in the chapter | Rewritten to separate the three cases; cites `@ch22_zfpfaq`; notes the benchmark adapters refuse non-finite arrays for ZFP and SPERR (`scientific_nd.py` `supports_array`) |
| qmd:220 | Companion test will "assert strict L∞ ≤ 1e-3 compliance" for ZFP, SZ3, SPERR and BitRound | The test asserts the bound for `zfp_acc`, `sz3_abs`, `sperr_pwe` only, on a 16x16x16 cube | `code/ch22/test_ch22.py` | "... compliance for ZFP fixed-accuracy, SZ3, and SPERR (the test uses a 16×16×16 cube)" |
| bibtex:13-18 (`zfprepo`) | author "Lindstrom, Peter and Diffenderfer, James and Hittinger, Jeffrey", year 2024 | Not the repository's authorship. README: "originally developed by Peter Lindstrom ... see the Contributors Page". Diffenderfer and Hittinger are co-authors of a different work (the SISC 2019 error-analysis paper). Latest release in the changelog is 1.0.1, 2023-12-15 | zfp `README.md`, `CITATION.cff`, `CHANGELOG.md` | author "Lindstrom, Peter and {zfp contributors}", year 2023, note "Version 1.0.1, released 2023-12-15" |
| bibtex:105 (`klower2021bitround`) | no issue number | Crossref gives volume 1, issue 11 | Crossref | added `number = {11}` |

### Chapter 23 (`ch23-sparse-masked-non-euclidean`) (sub-reviewer report)

Line numbers are for the edited file.

| file:line | original claim | what was wrong | evidence | new text |
| :--- | :--- | :--- | :--- | :--- |
| qmd:191 (Benchmark Spotlight) | "evaluate real 4D `HYCOM` ocean reanalysis `(T, Z, Y, X)` fields" | The data is synthetic. | `bench/corpus/make_domain_datasets.py` `_gen_14_hycom`: analytic streamfunction fields, "HYCOM-like"; `bench_results.parquet` shape `16x16x128x128`, float32, 3 datasets (u, v, temp), threads==1 for these codecs. NaN fraction 0.4721 in `bench/cache/full_corpus/domains/14_ocean_flow_hycom/*.npy`. | Paragraph rewritten: states synthetic HYCOM-like, shape, dtype, 47.2% NaN, n = 3, single thread. |
| qmd:191-196 | "`SSIM` rank correlation anti-correlates sharply with downstream scientific fidelity (rho = -0.543)" | Wrong reading of the sign. rho is SSIM vs. `divergence_rmse` (an error), so negative is the expected direction. n = 6 was not stated. | `hvs_science_correlations.csv`: `14_ocean_flow_hycom,ssim,domain_metric_val,6,-0.542857`. | States rho = -0.543 over n = 6, expected direction, moderate, too few pairs to conclude. |
| qmd:191-196 | "unmasked `sz3` at `0.424 bpp` incurs `divergence_rmse = 0.001623` whereas masked/bit-shaved `bitround_zstd` holds `1.0e-5`" | Numbers are right, but `bitround_zstd` was not masked (NaN passed straight through, `keepbits=10`), and it ran at 6.147 bpp vs 0.424 bpp, which was not mentioned. | `distortion_results.parquet` rows for `hycom_u_4d_float32`; `scientific_nd.py` BitRound adapter has no mask handling; reproduced 0.0016230 and 9.65e-6 by re-running. u range is -0.1959..0.1961. | Both rates and settings stated; explicitly "not like-for-like". |
| qmd:191-196 | (implicit) `divergence_rmse` is the flow divergence | The harness calls `compute_domain_metrics(domain, arr, recon)` per array; for a 4D array the dispatch uses `arr[0]` and `arr[1]` (time steps 0 and 1) as "u" and "v". | `bench/metrics/domain_metrics.py` lines ~602-615, `runner.py` line 528. | Added a "Metric caveat" bullet. |
| qmd:191-196 | "masked `cog_lerc_zstd` enforces zero coastline bleed (Chapter 26)" | No `cog_lerc_zstd` (or any LERC) row exists for the HYCOM datasets; not a measured result for this domain. | `bench_results.parquet`: codec list for hycom datasets has 18 codecs, no LERC/COG. | Removed. |
| qmd:191-196 | (no markers for 5.01x, 0.424, 0.001623, 1.0e-5, -0.543) | Only two `bench:query` markers existed. | n/a | Added 8 markers (pcodec max and count, sz3 bpp and metric, bitround bpp and metric, rho, n_pairs). `check_bench_consistency.py` passes. |
| qmd:48 | "On block-transform compressors (`ZFP`, `SPERR`, `MGARD`, `CDF 9/7`) or with `NaN`/`1e20` sentinels, naive encoding ... **explodes completely** across every coastline block" | Not measured by the script, and false for ZFP with -9999 on this field. | Ad hoc run on the demo field, tol 1e-3: ZFP sentinel 3,560 B vs inpainted 3,624 B (no penalty); SPERR 3,850 B vs 1,155 B. With 1e20 / 2^100 / 9.97e36 sentinels ZFP size barely changes but ocean max error is 21.6 and all 127 ocean cells in mixed 4x4 blocks decode to 0; SPERR raises an error; SZ3 keeps the bound (about 1,670 B). | Replaced with a qualitative, cited statement (SZ3 outliers vs. ZFP common block exponent), quoting the ZFP FAQ; points to Exercise 3. No unmeasured numbers added. |
| qmd:50 | "Even `20`-`50` Gauss-Seidel or Jacobi passes ... suffice in practice" | Contradicted by the companion code. | `harmonic_inpaint(iterations=N)` then SZ3 abs=1e-3: N=20 gives 2,137 B, N=50 gives 2,098 B (both worse than the 1,672 B sentinel); N=200 gives 1,151 B; N=2000 gives 978 B. | States the demo uses 200 Jacobi sweeps, that Jacobi converges slowly, and that stopping early leaves a kink; suggests SOR/multigrid. |
| qmd:232 (Try It Yourself) | "observing how much more severely `-9999.0` hurts block-transform and wavelet codecs compared to `SZ3`!" | Not true for zfpy on this field (see above). | Same ad hoc run. | Neutral wording; tells the reader to check ocean error as well as size, cites ZFP FAQ. |
| qmd:35 | mask is "< 100 bytes compressed" | Depends on Zstd level; 115 B at levels 1 and 3. | `imagecodecs.zstd_encode(np.packbits(land))`: 115, 115, 90, 77, 77 B at levels 1, 3, 9, 19, 22. | "on the order of 100 bytes once compressed". |
| qmd:198 | "`13.34x` even when counting the `77 B` Zstd-compressed mask" | 77 B is correct only at level >= 19 and is not printed by the script. | As above; 16384/(1151+77) = 13.34. | Says "77 B after Zstd level 19 ... computed separately and is not printed by the script". |
| qmd:67 | shared mask compresses to "`< 0.05 bpp`" | Unsupported number; the demo mask is 77*8/4096 = 0.15 bpp at best. | Computation above. | "well under 1 bit per cell for smooth coastlines". |
| qmd:85 | compressed 3D mask "less than `~2-4 MB` ... (`0.0002%` of the archive!)" | The 2-4 MB figure is not measured or sourced. | 41,943,040 B / 1.9718e12 B = 0.0021%. | States the uncompressed mask is about 0.002% of the archive and compresses further. |
| qmd:121-122 | InternalNode holds "a `32,768`-bit ... active-tile/child bitmask" (and one 4,096-bit mask) | VDB internal nodes hold two bitmasks each (child mask and value mask). | Museth 2013 (DOI checked); from my knowledge of the paper and source, not re-read in full this session. | "two 32,768-bit (4 KiB each) bitmasks ..."; same for the 4,096-bit level. |
| qmd:123 | leaf values "optionally quantized to `fp16`, `uint8`, or `Zstd`/`Blosc`-compressed on disk" | OpenVDB file I/O offers zlib, active-mask and Blosc compression and half-float output; no Zstd flag, no uint8 quantization. | `openvdb/io/Compression.h`: `COMPRESS_NONE`, `COMPRESS_ZIP`, `COMPRESS_ACTIVE_MASK`, `COMPRESS_BLOSC`; half-float converters. | "optionally written as 16-bit half floats, with inactive values omitted via the active mask, and compressed with Blosc or zlib" + citation. |
| qmd:125 | NanoVDB allows "CUDA, Vulkan, and Metal GPU shaders" | Vulkan and Metal not in the project's own list. | NanoVDB FAQ: "OpenGL, OpenCL, OptiX, CUDA, HLSL, GLSL, DirectX, and even the CPU". | Lists those APIs; adds static-topology limitation; cited. |
| qmd:204 | "`CUDA`/`WGSL` compute kernels" | WGSL not supported per the FAQ. | Same. | "`CUDA`, `HLSL`, or `GLSL` kernels" + citation. |
| qmd:144 | VIIRS bow-tie deletion writes fill "(`65535` or `NaN`) every 16 or 32 scanlines" | The onboard-pixel-trim fill in uint16 SDR arrays is 65533. | Web search summary citing JPSS/NOAA documents (`ONBOARD_PT_UINT16_FILL = 65533`); I did not open the primary JPSS CDFCB itself. 16/32 detectors per scan confirmed by the same summary. | "onboard-pixel-trim fill value ... (`65533` in `uint16` arrays, not the generic `65535`) that repeat with the 16-detector (M-band) or 32-detector (I-band) scan". |
| qmd:145 | lossless Pcodec/Bitshuffle+Zstd "shrinks `float64` coordinates by 10x-30x" | No measurement or source. | Not in `bench/results` or `code/ch23`. | Number removed; says it depends on the product and should be measured. |
| qmd:155 | H3 areas "varies ~1.8x" | Hexagon max/min ratio is 1.21 at res 0 and about 1.99 at res 15. | h3geo.org cell statistics table (res 0: 1.212276; res 15: 1.992805; pentagon/hexagon 0.5046-0.588). | Replaced with those figures + citation. |
| qmd:156 | S2 "Approx. (quadratic tangent warp)" | Muddled name; no area figure. | s2geometry.io cell statistics (e.g. level 7: 3,175 to 6,529 km2, ratio 2.06); `S2_QUADRATIC_PROJECTION` in the developer guide. | "quadratic face projection; max/min cell area about 2x at fine levels" + citation; added "levels 0..30". |
| qmd:215 | linear tie-point interpolation "introduces tens of meters of geolocation error" | Unsourced magnitude. | None found. | "introduces geolocation error that grows toward the swath edge". |

## 3. Additions

### Chapters 24–26

1. **ch25, caveat 3 (line 235): "lossless" rows are labelled, not verified.** `runner.py` checks only the decoded shape. A round-trip audit for this pass (scratch `rt.py`, small test arrays) found every lossless adapter it could run bit-exact except `fits_gzip_1`, `fits_gzip_2`, and `jpegxr` on `float32`. Not covered: `gtiff_lzma`, `gtiff_zstd_22`, `ccsds122_ref`, `ccsds123_ref`, `ffv1`, `motion_jp2k` (skipped), and the `float32` case of `jxl_modular` and `tiff_jxl` (encoder error on the test array). Their 31 `float32` rows are inside the chapter's "1,750 lossless rows" and "470 `float32` rows". Source: adapter code plus the scratch run. This result is not produced by committed code; see the decision items.
2. **ch25, timing caveat (line 53)** with a new marker (`encode_s_iqr == 0` count = 2,553).
3. **ch25, 20 new `bench:query` markers** for the matched Zstd-9/Zstd-22, HTJ2K/OpenJPEG, and 15-array `float32` comparisons.
4. **ch26, caveat 5 (line 236): lossy `htj2k` rows contain a wraparound defect.** 22 of the 40 lossy `htj2k` rows on `uint8` have `linf = 255` (31 have `linf >= 244`), including rows above 8 bpp. Re-running the adapter on a `uint8` test image showed pixels equal to 255 decoding as 0. Source: pandas plus a scratch run of the adapter. Not re-checked for 16-bit data.
5. **ch26, caveat 6 and the caveat paragraph at line 43**: how `domain_metric_val` is chosen and which four categories are affected.
6. **ch26, matched error-bound slice** (line 113) with 5 new markers.
7. **ch26, NLCD legend citation** `ch26_mrlc_nlcd_legend` (MRLC "National Land Cover Database Class Legend and Description", fetched, HTTP 200), supporting the corrected class codes.
8. **ch24, which 21 datasets were never benchmarked** (line 240): the only `float16`, `int64`, and `complex128` arrays, the subnormal and NaN-mask probes, seven of ten noise arrays, the rho = 0.3 and 0.0 sequences, the NLCD-style categorical map, the salinity array, and the pathology patch. Source: manifest vs. `bench_results.parquet`.

### Chapter 21 (`ch21-lossless-scientific-arrays`) (sub-reviewer report)

1. **zfp reversible mode** (new short subsection at qmd:156, a summary-table row at qmd:206, and a benchmark row). Source: zfp docs `modes.rst` (reversible mode, since 0.5.5 per `defs.rst`) and `algorithm.rst` ("Lossless Compression"). New bib keys `ch21_zfp_modes`, `ch21_zfp_algorithm`.
2. **Benchmark table `@tbl-ch21-bench`** (7 codecs, n, median ratio, median decode MB/s) plus a paragraph on what the adapters ran: Blosc2 `clevel=5` via `pack_array2`; Pcodec level 8 on the `ravel()`ed array; zfp via imagecodecs on the native shape, finite-only arrays.
3. **Parquet `BYTE_STREAM_SPLIT`** is the byte shuffle (qmd:87), and **Parquet `ALP = 10`**, marked Preview as of 2026-08-01 (qmd:185). Source: Parquet `Encodings.md`. New key `ch21_parquet_encodings`.
4. **Bitshuffle paper** citation (Masui et al. 2015, Astronomy and Computing 12:181–190), the citation the Bitshuffle README asks for. New key `ch21_masui2015bitshuffle`.
5. **CCSDS 121 mapper** range-limit case ($\theta + |\Delta|$) at qmd:191. Source: CCSDS 121.0-B-3 section 4.
6. Citations for existing claims: HDF5 2.0.0 chunk-cache defaults (`ch21_hdf5_changelog`) and HDF5 filter IDs (`ch21_hdf5_registered_filters`).

### Chapter 22 (`ch22-lossy-scientific-arrays`) (sub-reviewer report)

1. **SPERR tolerance exceedance in the benchmark** (qmd:189, in the Spotlight). SPERR `linf` is above the requested `max_z_error` on 8 of its 24 rows, by at most a factor 1.22 (`linf` 1.2207e-4 against 1e-4 on `astro_optical_poisson_float32`). SZ3 (38 rows) and ZFP fixed-accuracy (24 rows) have none. Source: `distortion_results.parquet`, comparing `linf` with the `max_z_error` parsed from `mode_cfg`. A `bench:query` pins the 1.22e-4 value; the "8 of 24" count cannot be expressed in the marker syntax. The explanation in the text is worded as "consistent with" float32 rounding: I re-ran SPERR on two of the eight cases (astro at 1e-4, gravity at 1e-2) and the excess was under half a float32 spacing of the affected value in both, but I did not check the other six.
2. **SZ3 vs SPERR on matched rows** (qmd:189). On the same 24 dataset-tolerance pairs, SZ3's median is 3.843 bpp against SPERR's 4.850, so the benchmark does not show SPERR as the smallest codec, unlike the demo cube. Source: `distortion_results.parquet`; `bench:query` added.
3. **Measured SPERR/SZ3/ZFP encode throughput** (qmd:144-147), as in the table above.
4. **BitGroom and Granular BitRound** (qmd:161). One passage: netCDF-C 4.9.0 added a `quantize` feature (`nc_def_var_quantize`) with BitGroom and Granular BitRound (significant decimal digits) and BitRound (significant bits); only the writer needs the algorithm. Sources: netcdf-c `docs/quantize.md` (`@ch22_netcdfquantize`), Zender 2016 (`@ch22_zender2016bitgroom`, metadata from Crossref). Also names `BitInformation.jl`, `xbitinfo`, and the `numcodecs` `BitRound` codec that the benchmark calls (numcodecs `bitround.py`, xbitinfo `README.md`, `scientific_nd.py`).
5. **ZFP expert mode** and the documented fixed-accuracy caveats (qmd:79, 83), as in the table.
6. **Seven bibtex entries**: `ch22_zfpmodes`, `ch22_zfpfaq`, `ch22_zhao2021interp`, `ch22_sz3repo`, `ch22_mgardrepo`, `ch22_zender2016bitgroom`, `ch22_netcdfquantize`. Each URL returned HTTP 200 for me or (the two DOIs) has a matching Crossref record. The four documentation/repository entries have no `year` field, only an "Accessed 2026-12-16" note, because the pages carry no publication date.

### Chapter 23 (`ch23-sparse-masked-non-euclidean`) (sub-reviewer report)

- qmd:79: one sentence giving the real GOFS 3.1 HYCOM configuration (41 layers, GLBy0.08 grid 0.08 deg lon x 0.04 deg lat, 80S-90N, Naval Research Laboratory) and stating the `(40, 2048, 4096)` shape is illustrative. Source: https://www.hycom.org/dataserver/gofs-3pt1/analysis (fetched).
- qmd:125: OpenVDB history (Ken Museth at DreamWorks Animation, open-sourced August 2012, governance to ASWF August 2018). Source: https://www.openvdb.org/about/ (fetched).
- qmd:74, 48, 232: citation of the ZFP FAQ (Q6, Q7) for the sentinel and NaN behavior. Source: https://zfp.readthedocs.io/en/latest/faq.html (fetched).
- qmd:154, 174: citation for GRIB2 Grid Definition Template 3.150 (HEALPix). Source: WMO `GRIB2_CodeFlag_3_1_CodeTable_en.csv` on github.com/wmo-im/GRIB2 (fetched; row 150 "Hierarchical Equal Area isoLatitude Pixelization grid (HEALPix)", Operational).
- bibtex: eight new entries, all with fetched URLs (HTTP 200): `ch23_zfpfaq`, `ch23_openvdbabout`, `ch23_openvdbio`, `ch23_nanovdbfaq`, `ch23_hycomgofs31`, `ch23_wmogrib2gdt`, `ch23_h3restable`, `ch23_s2cellstats`.

## 4. Unverified

### Chapters 24–26

- ch26: the AV1 "67 directional angles" figure was removed on my recollection that 67 is VVC's intra-mode count; I did not fetch the AV1 specification, so no replacement number was written.
- ch26: the DICOM/radiology sentence. I replaced unsourced thresholds with "governed by modality-specific clinical guidance", which I believe is true but did not source. Consider citing a professional guideline or deleting the sentence.
- ch26: "CompressAI conflicts with Python 3.13 / numpy>=2" (Decision D9) was taken from the project record, not tested.
- ch26: descriptions of JPEG XL (XYB, 2x2 to 256x256 DCT, ANS), AV1 tools (128x128 superblocks, CDEF, loop restoration), SPERR (CDF 9/7 + SPECK + outlier correction), LERC block quantization, PXR24 (24-bit float) and DWAA/DWAB (32 vs 256 scanlines) match my knowledge; none was re-fetched from a specification.
- ch26: the float32-rounding explanation for LERC and SPERR exceeding `max_z_error` (15 and 8 rows) is arithmetically consistent with the ULP at each array's magnitude (0.015625 = 2^-6, 0.000122 = 2^-13), but I did not trace it in the codecs.
- ch25: Blosc2 SIMD details (`PSHUFB`/`VPSHUFB`), the Zstandard window range "128 KiB–8 MiB", the storage-media figures (1 GbE, NVMe, DDR5), and the "ratio above 1.4x pays back the shuffle" rule of thumb were left as written and not checked.
- ch25: `avif` and `gif` lossless rows were bit-exact on my small test arrays; the corpus arrays themselves were not re-run. `ffv1` and `motion_jp2k` were not re-checked at all.
- ch24: Kodak suite date (1999) and the statement that TID2013 derives from Kodak images; the "SEG F3" naming; hardware cache sizes.
- ch24: the 101 panel descriptions in `@tbl-ch24-grid-rows` and the `register_panel()` guard described in the security callout were not checked line by line.
- All three: the number of parallel workers actually used for the published run is unknown (the default is up to six); the chapters now say "by default".

### Chapter 21 (`ch21-lossless-scientific-arrays`) (sub-reviewer report)

- "Parallel pFPC tiles the stream across threads for multi-GB/s throughput" and FPC's "multi-gigabyte-per-second" speed: not checked against the papers.
- ALP_RD description (dictionary for the high bits, bit-packed low bits) and "multi-GB/s" decode: ALP paper text not fetched.
- "`ALP` leads on … scans" vs "`Pcodec` leads on compression ratio across smooth multidimensional arrays": no measurement in this book for ALP.
- Blosc2 tuning item 1 ("> 2–5 GB/s multi-core decompression") and item 3 ("Zstd strictly Pareto-dominates zlib … across almost all"): the benchmark supports the direction for float32 at 1 thread, but the wording is stronger than what I checked.
- DRAM bandwidth "25–100 GB/s per socket", L1/L2 sizes, "near-linear" multi-core scaling.
- SZIP licensing history and "Rice-coding patents (which have since expired)": I did not check the patent record; chapter 39 and appendix G both mention SZIP, but I did not verify their content.
- "pick a prime `rdcc_nslots` at least 10× the cached chunk count": matches my recollection of the `H5Pset_cache` documentation; not fetched.
- HDF5 `EC` vs `NN` option masks and GRIB2 template 5.42: not fetched.
- Pcodec decode speed "hundreds of megabytes to gigabytes per second": the benchmark median (1,124.3 MB/s on float32) is consistent, but the sentence is general.
- Bib `year` fields for living web documents (zfp docs 2023, HDF5 changelog 2025, registered filters 2025, Parquet 2026) are my best reading, not taken from a dated page. The Blosc2, Bitshuffle, Pcodec and libaec `year` fields that were already there were not checked either.

### Chapter 22 (`ch22-lossy-scientific-arrays`) (sub-reviewer report)

1. **MGARD internals** (qmd:132-135): "tridiagonal mass-matrix step via Thomas algorithm", "Parseval-like stability across Sobolev norms", and the exact form of the QoI inequality. The SISC papers were not read. I only flagged the formula as schematic.
2. **SZ2 details** (qmd:115): 6×6×6 blocks and per-block Lorenzo/regression selection. Not checked against the paper.
3. **SZ outlier mechanics** (qmd:111): escape code `0` and the "unpredictable-data bypass buffer". From general knowledge of SZ, not checked against source in this pass.
4. **SZ3 boundary handling** (qmd:116): "or linear interpolation near boundaries". The cubic weights −1/16, 9/16, 9/16, −1/16 are the standard 4-point midpoint formula; I did not locate them in SZ3 source.
5. **cuSZ** (qmd:119): "neighbors are quantized independently ... across warp threads". The abstract confirms a dual-quantization scheme that removes the data dependency in prediction; the mechanism wording was not checked further.
6. **SPERR internals** (qmd:142-144): CDF 9/7 specifically, and LIS/LSP list names. The README confirms wavelets + SPECK + outlier coding and the three modes, nothing more specific.
7. **TTHRESH** (qmd:157): bit-plane coding of the core and the termination rule. README confirms only the three targets (relative error, RMSE, PSNR).
8. **ISABELA** (qmd:162): sort + B-spline + permutation index description. Metadata only.
9. **"SZ3 ... assume finite numeric arrays"** (qmd:210). True for ZFP (docs) and SPERR (adapter comment says upstream segfaults on NaN/Inf). For SZ3 and MGARD I found no statement either way; the SZ3 adapter does not filter non-finite input.
10. **Illustrative magnitudes in the intro** (qmd:10-17): "lowest 10–15 mantissa bits", "three to ten orders of magnitude", "50× the RMS error". These are rhetorical, not sourced.
11. **ZFP "inspired by BCn/ASTC"** (qmd:62) and the supercomputer names in qmd:202. Not checked.
12. **Klöwer rounding mode**. The chapter says `BitRound` rounds to nearest-even; the paper page says only "round-to-nearest" and I did not find its tie rule. The two implementations the book actually uses are ties-to-even: numcodecs `BitRound.encode` (adds `half - 1` plus the kept LSB, read in full) and the companion `bitround_ieee754`. So the claim is right for the code, unconfirmed for the paper.

### Chapter 23 (`ch23-sparse-masked-non-euclidean`) (sub-reviewer report)

- "≲3% ... or ≈1% with compressed bitmaps" and "bitmaps remain compact down to roughly 0.5%-1% density" (lines 24, 91, 112, takeaway 3). The 3.125% uncompressed break-even is exact; the compressed-bitmap thresholds are heuristics with no measurement or source.
- Delta + bit-packing "shrinks CSR index storage by 5x-10x" (line 114) and connectivity tables "by 4x-8x" (line 171): illustrative, unmeasured.
- OpenVDB represents a 4096^3 surface "in tens of megabytes" (line 118): plausible, not sourced.
- Historical Note: HEALPix adoption by ECMWF IFS / Destination Earth and ICON outputs. I confirmed only that GRIB2 template 3.150 exists; I did not fetch a source for the adopters.
- VIIRS fill value 65533: confirmed only through a search summary, not the primary JPSS document.
- MODIS bow-tie overlap, Sentinel-3/SWOT swath descriptions, COSMO-CLM/CORDEX rotated pole, ICON/MPAS mesh descriptions: consistent with my background knowledge, no source fetched.
- LERC `WriteMask` / run-length mask and GRIB2 Section 6/7 description: not re-read in the upstream source this session.
- "Roughly 29% of Earth's surface is land": standard figure, not fetched.
- ZFP with NaN in lossy mode: the FAQ says undefined behavior. In my ad hoc run it happened to keep the ocean error under tolerance; the prose does not claim otherwise.

## 5. Cross-batch

### From chapters 24–26 (problems outside the files I may edit)

Harness and adapter defects in `bench/` that change what the published numbers mean. Chapters 25 and 26 now describe each one, but the data should be regenerated after fixes:

1. **`bench/codecs/wavelets_rs.py`, FITS adapter**: `CompImageHDU` is called without disabling quantization, so `fits_gzip_1`/`fits_gzip_2` are lossy on floats while recorded as lossless. Any chapter quoting FITS float ratios as lossless is affected (likely the FITS chapter in another batch).
2. **`bench/codecs/image_codecs.py`, `jpegxr`**: `float32` "lossless" is not bit-exact.
3. **`bench/codecs/wavelets_rs.py`, `htj2k` lossy path**: 255 decodes as 0 on `uint8`. Every lossy HTJ2K number in the book is suspect (chapters on JPEG 2000/HTJ2K in other batches may quote them).
4. **`bench/harness/runner.py`**: lossless rows are not verified bit-exact during the run; decode is never run multi-threaded although the thread-scaling figure and prose discuss decode scaling; `cpu_ins` is never collected; the committed size caps and repeat rules do not match the rows in the published Parquet (for example `gtiff_zstd_22` has a 16.7 MB row despite a 12 MB cap, and the CCSDS reference coders have 2 MB rows despite a 512 KiB cap).
5. **`bench/metrics/domain_metrics.py`**: substring dispatch mis-assigns `13_vector_roads` to the medical metric, applies the SAR phase metric to seismic and gravity arrays, and computes a non-physical "divergence" on single 4D arrays.
6. **`bench/codecs/scientific_nd.py`**: `bitround_zstd` has no shuffle stage, so its bitrate overstates BitRound pipelines as usually deployed.
7. **`figures/ch25/thread_scaling.svg`** caption and any other chapter that cites "decode speedups 0.93x–1.03x" as a finding (chapters 28–32 are candidates) should be checked against item 4.
8. **Other chapters quoting `gtiff_zstd_22` "72x"**, HTJ2K "6.6x faster decode", or "Blosc2 decodes 3x faster than uncompressed GeoTIFF" inherit the same matched-set and timer-boundary problems.
9. `BIBLIOGRAPHY.bib` needs regenerating for the new keys in this batch (22 in total, one of them `ch26_mrlc_nlcd_legend`).
10. `tools/check_bench_consistency.py` cannot express paired (per-dataset) comparisons; a few new statements (for example "paired median 51x", "smaller on 13 of 15") therefore have no marker. Their inputs are in `/tmp/factcheck-batch05-ch21-26/c25b.py`.

### Chapter 21 (`ch21-lossless-scientific-arrays`) (sub-reviewer report)

- `BIBLIOGRAPHY.bib` needs regenerating (`tools/build_bibliography.py`) to pick up 6 new `ch21_` keys.
- Three statements in the chapter rest on runs I made in scratch scripts, not on `code/ch21/` output: the Pcodec mode/delta identification (6,498 B and 773 B reproduced by forced settings), and "81 distinct values / about 98% zero deltas". They are deterministic and the prose says how to reproduce them, but `code/ch21/lossless_float_demo.py` does not print them. Suggest adding those prints (and a test) to the demo; otherwise remove the two figures.
- Two win counts in the Benchmark Spotlight ("13 of the 15 shared arrays", used twice) cannot be expressed as a `bench:query` (the tool has no per-dataset comparison). They come from `q5.py`. All other new benchmark numbers carry markers.
- The demo's round-trip asserts skip `blosc2_shuffle_zstd` (only the bitshuffle variant is decompressed and compared). Not a prose error; a gap in `code/ch21/`.
- Chapter 22 (not mine) does not mention zfp's reversible mode as far as a grep shows; it may want a pointer back to `@sec-ch21-theory`.
- Other chapters that quote Blosc2 or Pcodec float32 medians should check the n behind each (15 vs 16 arrays): the n=16 rows include `example_grid_float32` (19232x6848), which shifts `pcodec` from 1.647x to 1.737x.
- An observation, not acted on: for the float64 version of the rounded wave, Pcodec's auto mode picks FloatMult and produces a larger file (3,251 B) than forced Classic (778 B). Scratch result only.

### Chapter 22 (`ch22-lossy-scientific-arrays`) (sub-reviewer report)

1. **`BIBLIOGRAPHY.bib` needs regenerating** (`tools/build_bibliography.py`) to pick up the seven new `ch22_*` keys; `check_citations.py` will report them missing until then.
2. **LERC tolerance exceedance (ch17 owner, and anywhere LERC's `MaxZError` is called a strict guarantee)**: in `distortion_results.parquet`, `gtiff_lerc_zstd` has `linf` above `max_z_error` on 15 of 134 rows. Most are float32-rounding sized (for example 0.010010 at 0.01), but `example_grid_float32` at `max_z_error` 0.01 has `linf` 0.015625, a factor 1.56. I did not investigate the cause.
3. **`code/ch22/test_ch22.py`** does not assert anything about `BitRound`'s error or about `zfp_rate4` exceeding the bound, although the chapter's table relies on both. Not a defect, but a test for them would pin the table.
4. **`bench/codecs/scientific_nd.py`**: the zfpy fallback path hardcodes `lib_ver = "zfpy 1.0.1"`. The recorded benchmark rows used the imagecodecs path (`lib_version` "imagecodecs 2026.11.11 (zfp)"), so no result is affected.
5. Other reviewers' files were modified in the working tree during my run (ch13, ch17, ch18, ch21, app-f, app-g seen in `git status`). The three required check tools passed at the time I ran them.

### Chapter 23 (`ch23-sparse-masked-non-euclidean`) (sub-reviewer report)

- `BIBLIOGRAPHY.bib` must be regenerated (`tools/build_bibliography.py`, coordinator only). Until then `check_citations.py --require-primary-links --scope book` reports my eight new `ch23_*` keys as missing from `BIBLIOGRAPHY.bib` (it also reports `ch17_lerc_patent_us9002126` from another reviewer's file).
- `bench/metrics/domain_metrics.py`: for single 4D HYCOM arrays the `divergence_rmse` proxy pairs time steps 0 and 1 as (u, v). Chapter 26 (lines ~115, 137, 144) describes this as flow divergence of the vector velocity and reads rho = -0.543 (n = 6) as "virtually uncorrelated"/"decouples"; the sign is the expected direction and n = 6 is very small. Chapter 26's owner should review.
- Chapter 25 line ~160/169 calls the same domain "Masked 4D ocean arrays"; fine, but any wording implying real HYCOM data would be wrong (the corpus is synthetic).
- `hycom_salinity_4d_float32` is generated by the corpus but has no rows in `bench_results.parquet` (only u, v, temp).
- `code/ch23/hycom_mask_inpaint_demo.py` does not print the mask fraction (42.6%), value range, or compressed mask size that the chapter quotes; I verified them separately (0.4260; 14.27-21.73; 77 B at Zstd level 19). Extending the script to print them, and to cover ZFP/SPERR and `1e20` sentinels, would let the chapter state those results as measured.
- Duplicate BibTeX keys across chapter files, pre-existing: `lindstrom2014zfp` (ch22 and ch23), `museth2013openvdb` (ch20 and ch23). Not changed.
- Gap not filled: the chapter has no treatment of adaptive mesh refinement (AMR) and gives no cell counts for H3/S2 levels. I did not add a section because the instructions limit additions to short, specific items.

## 6. Checked and correct

### Chapters 24–26

- **ch25 tables**: every cell of `@tbl-ch25-general-1t` (20 codecs), `@tbl-ch25-float32-blosc` (13 rows), and `@tbl-ch25-domains` (16 rows) reproduces from `bench_results.parquet`. Row counts 3,736 total, 1,750 lossless single-thread rows, 62 codecs, 80 codecs overall, 50 datasets; per-dtype row and codec counts (`uint8` 796/56, `int16` 167/41, `float32` 470/37, `complex64` 32/23).
- **ch25 prose numbers**: `webp_lossless`, `png_filter4`, `gtiff_zstd_9` `uint8` medians; the 100 MB encode/decode time arithmetic; `float64`, `int8`, `int32`, `uint32`, `bool` single-dataset values; thread-scaling paired medians for all 14 codecs (encode 0.99x–3.28x, decode 0.93x–1.03x); the unpaired 46.49/9.32 exercise figure.
- **ch25 cross-file numbers**: `complexity_census.csv` LOC for `qoi` (312), `libtiff` (52,998; 14 shared libraries), `libjxl` (89,728); `lang_comparison.parquet` peak RSS ranges for C, Rust, Go.
- **ch25 adapter facts**: `gtiff_zstd_1/9/22` set only `ZSTD_LEVEL` (default `PREDICTOR=1`, confirming the earlier audit); `gtiff_deflate` uses the GDAL default level; Blosc2 `clevel=5`; `pcodec` level 8; `exr_b44` is `float16`-only.
- **ch25 standards**: RFC 1951, RFC 2083, RFC 8878, ITU-T T.6, T.87, T.814, TIFF 6.0, Zstandard TIFF compression tag 50000; all `.bibtex` URLs resolve.
- **ch26 tables**: every cell of `@tbl-ch26-summary` and `@tbl-ch26-correlations` (all 16 rows, five metrics, n) reproduces. Row counts 1,231 / 28 codecs / 48 datasets; dtype splits 660 / 368 / 78 / 59; 340 correlation rows; 881 rows with `rmse > 0`; 350 with `rmse = 0`.
- **ch26 error-bound audit**: `zfp_accuracy` 0 violations in 24 rows (max ratio 0.419); `sz3` max ratio 1.0000; `gtiff_lerc_zstd` 17 rows above the bound (15 by more than 0.001%), max 1.5625; `sperr` 8 of 24, max 1.2207. The adapters pass `max_z_error` as an absolute tolerance to ZFP, SZ3 (`ABS`), and SPERR (`PWE`).
- **ch26 other**: `uint16` and `int16` medians; EXR and BitRound medians; NULL columns (`butteraugli`, `ssimulacra2`, `vmaf`, `lpips`); `webp_lossless` 9 lossy rows (quality 80 x 8, 85 x 1); ULP(10^4) = 9.77e-4; Horn kernel coefficients; all `.bibtex` DOIs resolve to the named works.
- **ch24**: every number printed by `code/ch24/corpus_audit_demo.py` (layout geometry for both profiles, three SHA-256 prefixes, chroma-trap bytes/PSNR/L_inf, float-predictor bytes and ratios, tile-sweep bytes and bpp). Manifest totals: 71 datasets, 6,023,481,344 raw bytes, 1,131,819,894 on disk, 8 grid datasets 5,339.18 MiB / 674.12 MiB (7.92x), 63 domain datasets 424,941,568 B; all 15 per-category counts, sizes, shapes, and dtypes in `@tbl-ch24-15-domains`. `data/PROVENANCE.md`: 10 samples, 2,297,310 bytes, each shape, dtype, and licence as listed. Generator facts: seed 559677208, `SeedSequence([seed, crc32(id)])` into `PCG64`, `uint8` mapping `round((v+1000)*0.125)` clipped to 0–250, per-dtype `PREDICTOR` and NoData values, 512x512 tiles in the full profile, `ZSTD_LEVEL=9`, `BIGTIFF=IF_SAFER`, EPSG:3857, 512-row hashing strips, 64 KiB file-hash chunks, `elapsed_s` 39.673. The Schwehr blog post and `gdal-autotest2` URL exist and describe a 6-column, 14-row grid with the same seed.

### Chapter 21 (`ch21-lossless-scientific-arrays`) (sub-reviewer report)

- `@tbl-ch21-demo`: all bytes, ratios and bpv match the script output. First 12 bit-plane entropies are 0.0; bits 19..0 vary.
- Hex layouts: 14.5 = `0x41680000`, second sample = `0x41680142`, range `0x4161999A`..`0x416E6666`; 100.0 = `0x42C80000`, 100.25 = `0x42C88000`; -2.0, 1.0, 2.0 patterns and their mapped values; ordering chain at line 120.
- The two-branch float mapping is exactly fpzip's `PCmap::forward` at full width, and Pcodec's `to_latent_ordered`.
- Lorenzo predictor: zero residual for total degree ≤ 2 and pairwise sums; residual on `ijk` is the constant coefficient.
- Gorilla trace: 1, 36 and 57 bits; `01100` = 12, `101100` = 44.
- ALP example: `14.52` = `0x402d0a3d70a3d70a`; `1452 × 10⁻²` round-trips bit-exactly; `float32(14.52)` = 14.520000457763672.
- NaN counts: 16,777,214 and 8,388,607.
- Blosc2: filter codes 0–4, `BLOSC2_MAX_FILTERS = 6`, `BLOSC_MAX_TYPESIZE = 255`, DELTA is an XOR (`delta.c`). The `filter=` vs `filters=` pitfall is real in blosc2 4.17.0 (`filter=BITSHUFFLE` and `filter=NOFILTER` both give the default-shuffle size 39,914 B).
- Pcodec format: 5 modes, delta encodings NoOp/Consecutive (order 1–7)/Lookback/Conv1, `ans_size_log ≤ 14`, 4-way interleaved tANS, 256-number batches.
- HDF5: filter IDs 32001/32008/32026; chunk cache 1 MiB/521 raised to 8 MiB/8191 in 2.0.0.
- CCSDS 121.0-B-3 is dated August 2020; J = 8, 16, 32, 64; n up to 32 bits; URL returns the PDF. libaec URL resolves.
- Bibliography (Crossref): fpzip, FPC, Gorilla, Chimp (title confirmed from the PDF), ALP, SPDP (except pages), Masui. RFC 8878: Collet and Kucherawy, February 2021.
- FPC nibble: 1 predictor bit + 3-bit zero-byte code without the value 4 (from knowledge of the paper, not re-read).
- No "lidar" or hydrography/hydrology terminology issues in this chapter.

### Chapter 22 (`ch22-lossy-scientific-arrays`) (sub-reviewer report)

- **`@tbl-ch22-demo`, all five rows** (bytes, ratio, bpv, max error, RMSE) and every derived figure in the prose (5.4×, "over 10×"/14× RMSE, ~2.5×, 131,072 B, ~10.9 peak-to-peak, 2^-13 ≈ 1.22e-4): match `code/ch22/error_bounded_demo.py` output run today.
- **16,400-byte fixed-rate size**: 16,384 payload + 96-bit (12 B) header, padded to a 64-bit word. Matches output and zfp header layout.
- **`fwd_lift` trace** `[100,104,108,112] → [106,−4,0,0]`: recomputed by hand against `src/template/encode.c`; the "non-orthogonal transform" comment, `rev_fwd_lift` in `revencode.c`, and the file names are as stated.
- **Negabinary examples** (+1, −1, +2, −2) and the `(x + mask) ^ mask` conversion with `0xAAAAAAAA`: correct (arithmetic; zfp `algorithm.rst`).
- **ZFP facts**: Peter Lindstrom, LLNL; 1D-4D (4D since 0.5.4); reversible mode since 0.5.5 (2019-05-05); int32/int64 fixed-point: zfp `README.md`, `CHANGELOG.md`.
- **Uniform-error variance ε²/3** in the Trap Alert: correct, and consistent with SZ3's measured RMSE (5.62e-4 vs ε/√3 = 5.77e-4). zfp FAQ Q22 confirms ZFP errors are approximately Gaussian.
- **BitRound bound** 2^-(k+1)·|x| and the 0.000976 max error at keepbits=12 for values in [8,16): correct.
- **MGARD acronym**, L∞ and L2 bounds, linear QoI support: MGARD `README.md`, `doc/MGARD-X.md`.
- **SPERR**: authors and affiliations, three modes (BPP, PSNR, PWE), 2D/3D, SPECK + outlier coding, upstream claim of highest coding efficiency: SPERR `README.md`.
- **GDAL `DISCARD_LSB` applies to floats as well as integers**: `gtiffdataset_write.cpp` has float and double specialisations.
- **Benchmark headline numbers**: 48 datasets; sz3 3.735 / 3.761 (float32) bpp, 77.68 dB, median linf 0.01; sperr 4.850 bpp, 72.03 dB; zfp_accuracy 9.359 bpp, median linf 0.0027, 0 rows over tolerance; zfp_rate 4.000; gtiff_lerc_zstd 2.452 / 5.558 (float32), slope RMSE 0.079 deg; bitround_zstd 10.348 bpp, 90.18 dB, SAM 0.0110 deg. All reproduce from `distortion_results.parquet`. All rows are `threads` = 1. The tolerances are absolute (`max_z_error` passed straight to SZ3 `abs`, SPERR PWE `level`, ZFP accuracy `level`), per `scientific_nd.py`.
- **Bibtex entries verified against Crossref** (authors, title, venue, year, volume/issue/pages, DOI): `lindstrom2014zfp`, `liang2018sz2`, `ch22_liang2023sz3`, `tian2020cusz`, `ainsworth2019mgard`, `ainsworth2019qoi`, `li2023sperr`, `ballester2019tthresh`, `klower2021bitround`, `lakshminarasimhan2011isabela`. All correct apart from the missing issue number noted above.

### Chapter 23 (`ch23-sparse-masked-non-euclidean`) (sub-reviewer report)

- Demo output: 1,672 B / 9.80x / L-inf 0.000999 and 1,151 B / 14.23x / 0.000996; 31.2% reduction; 16,384 B raw; 10,017 degree cliff (ran the script).
- Demo field: 42.6% land, range 14.3-21.7 (computed from `make_masked_ocean_field`).
- `blosc2_zstd_noshuffle` median 3.661 and `pcodec` median 2.397 on `14_ocean_flow_hycom`, threads==1, n = 3 each; pcodec 5.012 on `hycom_temp_4d_float32`; blosc2_zstd_noshuffle is the best lossless median in the domain (pandas).
- Arithmetic: 365 x 161 x 2048 x 4096 x 4 = 1.972e12 B; 3D mask 41.94 MB; about 490 GB per 4D variable; 4096^3 float32 = 274.9 GB; COO 12k, CSR 4(M+1)+8k, bitmap MN/8+4k; break-even 1/32 = 3.125%; 2.5-10 bits per active element and 3.2x-12.8x; cos(89 deg) gives 57x.
- 2^100 = 1.26765e30; NC_FILL_FLOAT 9.96921e36; exponent gaps 97-119. ZFP zeroing of valid neighbors confirmed empirically (127 of 127 ocean cells in mixed blocks) and by the ZFP FAQ.
- OpenVDB 5-4-3: 32^3 = 32,768 bits = 4 KiB; 16^3 = 4,096 bits = 512 B; 8^3 = 512 voxels, 64-byte mask; 4,096 voxels per axis per root child; shift/mask decode; exercise 4 voxels share a leaf.
- HEALPix: 12 base pixels, N_pix = 12 N_side^2, NESTED/RING, pixel size formula, ring length 4 N_side, bit-interleave example indices 0-7.
- H3: resolutions 0-15, 12 pentagons at every resolution, 64-bit index (h3geo.org). S2: 6 faces, Hilbert curve, 64-bit cell id, levels 0-30 (s2geometry.io).
- Zarr sharding: empty inner chunk = offset and nbytes both 2^64 - 1 (zarr-specs).
- pcodec delta encodings `Consecutive` and `Conv1` exist (pco source).
- `example_grid` row 13 panel `nodata_coastline` exists (`bench/corpus/make_synthetic_grid.py`).
- BibTeX via Crossref: Bleck 2002; Museth 2013; Museth 2021; Górski et al. 2005; Liang et al. 2023; Lindstrom 2014: authors, title, venue, volume, issue, pages and year all match. `hycomportal`, `uberh3`, `googles2`, `esrilerc` URLs return HTTP 200 and are the named projects.
- Terminology: "lidar" is lower-case throughout; no "hydrology" misuse; no verify-marker tokens.
