# Fact-check report: batch02-parts2-3 (chapters 6–12)

Reviewer: Jetski subagent (conversation `bd65c59a-5928-4897-9cc5-660a67701b1a`), 2026-12-16.

## 1. Scope

Files reviewed, each read in full together with its paired `.bibtex`:

- `book/chapters/ch06-entropy-coding.qmd`
- `book/chapters/ch07-dictionary-context.qmd`
- `book/chapters/ch08-predictors-preconditioners.qmd`
- `book/chapters/ch09-transforms.qmd`
- `book/chapters/ch10-math-error-metrics.qmd`
- `book/chapters/ch11-perceptual-metrics.qmd`
- `book/chapters/ch12-scientific-metrics.qmd`

How thoroughly:

- **Worked arithmetic and formulas:** all recomputed by hand or in Python (Huffman/Rice/arithmetic/rANS traces, LZW/BWT/MTF traces, PREDICTOR=3 byte trace, Lorenzo patch, CDF 5/3 lifting, 4-point DCT energy figures, ULP examples, SSIM patch, ppd examples, NDVI/SAM, S-44 TVU table, FITS noise law).
- **Companion code:** all seven `code/chNN/*_demo.py` scripts were run and their output compared with the prose; `pytest code/ch06 … code/ch12` passes (15 tests). Two claims not printed by the scripts were recomputed from the script functions (ch08 interior-column MED/GAP means; ch12 D8 sink fractions at `MAX_Z_ERROR` 0.01 and 0.05).
- **Benchmark numbers:** every number quoted from `bench/results/` in these chapters was recomputed with pandas, including the `n` behind each median.
- **GDAL behaviour:** `PREDICTOR=2` on `float32` and `DISCARD_LSB` on `uint8` and `float32` were tested against the local GDAL 3.13.2.
- **Primary sources fetched this pass:** IHO S-44 6.1.0 PDF, GDAL BAG / S102 / gdaldem / GTiff pages, RFC 8878, RFC 9649, RFC 1951, CCSDS 121.0-B-3 PDF, zstd `clevels.h`, OpenJPEG `mqc_inl.h` and `dwt.c`, libjxl `dec_ans.h` and `ac_strategy.h`, cfitsio `ricecomp.c`, `ryg_rans` README, Draco `ans.h`, Pcodec `format.md`, SZ3 `Config.hpp`, SSIMULACRA2 README, Netflix/vmaf README, AV1 specification PDF, Zhou Wang's SSIM page, Crossref record for Sullivan et al. 2012.
- **Not re-fetched:** the bibliographic details of the classic journal papers (authors, venue, volume, pages, DOI) and the patent and date claims in the historical callouts were checked against my own knowledge only. I found no discrepancy, but they were not confirmed against a publisher or patent record in this pass. ITU-T T.4/T.6/T.82/T.87/T.88/T.800 texts and CCSDS 123.0-B-2 were not opened.

No file was skimmed. The Exercises sections were read for correctness of the stated facts but the exercises were not solved.

## 2. Changes made

Line numbers are those of the edited files.

| # | file:line | Original claim | What was wrong | Evidence | New text (summary) |
|---|---|---|---|---|---|
| 1 | ch06:107 | Weight formula cited to RFC 8878 §4.2.1.2 | The weight definition is in §4.2.1; §4.2.1.2 is the FSE compression of the weights | `rfc-editor.org/rfc/rfc8878.txt` section headers | Formula cited to §4.2.1, the `Accuracy_Log <= 6` limit to §4.2.1.2 |
| 2 | ch06:122 | CCSDS 121.0 tests "every candidate k ∈ {0,…,n−2}" | Table 5-1 gives FS (k=0) plus k up to 5, 13, 29 for n ≤ 8, ≤ 16, ≤ 32, i.e. at most n−3 | `ccsds.org/Pubs/121x0b3.pdf`, Table 5-1 | k from 0 up to 5, 13, or 29 by resolution; 3-, 4-, or 5-bit option id |
| 3 | ch06:156 | After `0xFF` the MQ coder's next byte has "MSB fixed to 0, restricting it to 0x00..0x7F" | The stuffed bit absorbs a carry, so the byte after `0xFF` can reach `0x8F`; the guarantee is that `0xFF90..0xFFFF` never appears | OpenJPEG `mqc_inl.h`: `if (l_c > 0x8f)` marks a marker | Reworded to the `0x8F` bound, cited to new `ch06_openjpeg` |
| 4 | ch06:188 | Interleaved rANS "(`ryg_rans`, used in `JPEG XL`, `nvCOMP`, and `Draco`)" | `ryg_rans` is not used by those projects, and libjxl does not interleave: one `state_` per ANS reader | libjxl `lib/jxl/dec_ans.h`; `ryg_rans` README | Interleaving attributed to `ryg_rans`; note that libjxl keeps one state per stream |
| 5 | ch06:216 | Table: "`JPEG XL` (interleaved)" | Same as #4 | Same | "`JPEG XL`, `nvCOMP`, `Draco`; interleaved in `ryg_rans`" |
| 6 | ch06:224–227 | "vectorized C/Rust entropy/RLE decoders hit 1.20–2.37 GB/s"; HTJ2K vs OpenJPEG with no n | `lang_comparison.parquet` holds a toy `rle_delta` codec, mostly scalar builds, not an entropy coder; the two JPEG 2000 medians come from different dataset subsets | pandas: `htj2k` n=27 dec 247.7; `jp2k_53_lrcp` n=23 dec 37.7; `pcodec` n=28 976.5, float32 n=16 1124.3; `rle_delta` decode C 1858, C+SIMD 1760, C++ 2374, Rust 1198, Python 10.1 MB/s | Labelled *Measured*, n stated, `rle_delta` described accurately; three `bench:query` markers added |
| 7 | ch06:235 | "`JPEG XL` / `HTJ2K` adopt interleaved `rANS` or block-parallel FBCOT" | Same as #4 | Same | JPEG XL codes independent groups; HTJ2K uses block-parallel FBCOT |
| 8 | ch07:19 | "65,536 bytes on a 16K satellite image" | Only true for 4-byte samples | 16,384 × 4 B | "on a 16,384-pixel-wide `float32` satellite image" |
| 9 | ch07:105 | Optimal parsing in "`Zstd --ultra`" | `btopt` starts at level 16; `--ultra` only unlocks 20–22 | zstd `lib/compress/clevels.h` | "`Zstd` levels `16+`" |
| 10 | ch07:108 | "285 raw length symbols" | DEFLATE lengths 3..258 are 256 values; 285 is the highest literal/length code | RFC 1951 §3.2.5 | "`256` separate length symbols (lengths `3..258`)" |
| 11 | ch07:194–200 | Medians "across `50` datasets" | No codec in the sentence ran on 50: packbits n=40, lzw/deflate/zstd_1/zstd_9 n=47, zstd_22 n=35, ccittfax4 n=1 | pandas, `threads==1` lossless rows | n given per codec; zstd_22 subset caveat (its median ratio is 3.981x on n=35); six `bench:query` markers added |
| 12 | ch08:153 | WebP lossless blocks "typically 16×16 or 32×32", "14 directional spatial predictors" | Block side is `1 << (ReadBits(3)+2)`, i.e. 4 to 512; the RFC calls them 14 prediction modes | RFC 9649 §4.1 | Block side a power of two from 4 to 512; "14 prediction modes" |
| 13 | ch08:195 | `PREDICTOR=2` supports `uint8`/`uint16`/`uint32` | GDAL documents 8, 16, 32 and 64 bit samples | `gdal.org/en/stable/drivers/raster/gtiff.html` | "`8`/`16`/`32`/`64`-bit samples" |
| 14 | ch08:241–246 | "on `uint8`, Paeth 40.48x vs. 33.56x (Filter 0 across n=16)"; "on `int16`/`float32`, JPEG-LS reaches 19.23x" | Compared a `uint8`-only median with an all-dtype median; JPEG-LS ran only on `uint8` (13) and `uint16` (2) | pandas: `png_filter4` uint8 40.48 / all 36.04; `png_filter0` uint8 38.28 / all 33.56; `jpegls` n=15 | Like-for-like pairs with n; JPEG-LS dtypes corrected; five `bench:query` markers added |
| 15 | ch08.bibtex `ch08_rfc9649` | Title "WebP Container Specification and VP8L Lossless Format" | RFC 9649 is titled "WebP Image Format" | RFC 9649 header | Title corrected |
| 16 | ch09:91 | DCT "4×4 up to 64×64 … in HEVC/AV1/JPEG XL" | HEVC stops at 32×32; JPEG XL goes to 256×256 | Sullivan et al. 2012 (Crossref record); AV1 spec `TX_64X64`; libjxl `ac_strategy.h` `DCT256X256` | 32×32 HEVC, 64×64 AV1, 256×256 JPEG XL, each cited |
| 17 | ch09:97 | HEVC 4-point DCT "matrix row `[64, 83, 36]`" | Those are the three distinct coefficients, not a row (rows have four entries) | HEVC core transform matrix (Sullivan et al. 2012) | "built from the three coefficients 64, 83, and 36" |
| 18 | ch09:201 | AVIF/JXL "compress smooth imagery to 0.099–0.343 bpp"; SZ3/SPERR/ZFP "dominate" | Figures are medians pooled over all quality settings and datasets, not a matched comparison; no n given | pandas: avif n=22 0.099 bpp 48.72 dB; jxl_vardct n=77 0.343 bpp 49.51 dB; sz3 n=38; sperr n=24; zfp_rate n=19; zfp_accuracy n=24 | Labelled *Measured*, n stated, pooled-median caveat |
| 19 | ch09:223 | "Early MPEG-1/2 and JPEG encoders suffered … drift" | IDCT-mismatch drift needs inter-frame prediction; still JPEG has no accumulation loop | Definition of drift | JPEG removed, with the reason |
| 20 | ch10:116 | SZ3 supports pointwise relative `PW_REL` | SZ3's `EB` enum is ABS, REL, PSNR, L2NORM, ABS_AND_REL, ABS_OR_REL | SZ3 `include/SZ3/utils/Config.hpp` | Modes listed as in the source; new `ch10_sz3_repo` entry |
| 21 | ch10:173 | Parquet records `Bias` and `mean_ulp` | `distortion_results.parquet` has no such columns | `pd.read_parquet(...).columns`; `bench/metrics/math_metrics.py` computes them | Column list corrected, with a note that the function returns the two extra values |
| 22 | ch10:191 | "Hardware video/image encoders (`x264`, `SVT-AV1`, `NVENC`)" | x264 and SVT-AV1 are software encoders | Project descriptions | "both software (`x264`, `SVT-AV1`) and hardware (`NVENC`)" |
| 23 | ch11:92 | "many SSIM libraries automatically downsample … by max(1, round(min(H,W)/256))" | This is a usage suggestion on Wang's SSIM page, with N the image height (or width), not common library behaviour | `ece.uwaterloo.ca/~z70wang/research/ssim/` | Attributed to Wang's notes; new `ch11_wang_ssim_site` entry |
| 24 | ch11:100, 111 | VMAF cited to Rassool 2017 | Rassool's paper is an independent reproducibility study, not the source of VMAF | Netflix/vmaf README | Cited to new `ch11_netflix_vmaf`; Rassool kept as validation |
| 25 | ch11:122 | FLIP "evaluates alternating-frame flicker … and temporal shimmer across frames" | FLIP models flipping between two still images; it is not a temporal metric | Andersson et al. 2020 title and method | Reworded as a still-image metric |
| 26 | ch11:154 | AVIF and JXL "dramatically outperform" JPEG 4:2:0 on `rs_ortho` | AVIF at 0.449 bpp (FLIP 0.140) sits between JPEG 4:2:0 Q75 (0.267 bpp, 0.181) and Q90 (0.624 bpp, 0.128) | pandas on `rs_ortho_rgb_uint8` | States the three points and calls the advantage modest; three `bench:query` markers added |
| 27 | ch11:156 | Caption: only Butteraugli/SSIMULACRA2 unavailable | `vmaf` and `lpips` columns are also entirely null | `d[c].notna().sum() == 0` for all four | Caption names all four |
| 28 | ch11.bibtex `ch11_sneyers_ssimulacra2` | "…Unveiling Local And Compression Artifacts v2" | The name is "…Local And Compression Related Artifacts" | cloudinary/ssimulacra2 README | Title corrected |
| 29 | ch12:17 | Interpolating 41 and 43 "invents class 42 where none exists in reality" | Class 42 (evergreen forest) is a real NLCD class; the error is placing it where none exists | NLCD legend | "invents class 42 (evergreen forest) at a pixel where no evergreen stand exists" |
| 30 | ch12:64 | TRI is the "root-mean-square elevation difference" | Riley TRI is the square root of the *sum* of squared differences; it is the gdaldem default since GDAL 3.3 | `gdal.org/en/stable/programs/gdaldem.html` | Reworded and cited |
| 31 | ch12:157–159 | Correlations computed in `bench/metrics/domain_metrics.py` "across codecs at matched bitrates", example metric `SSIMULACRA2` | The function is in `bench/metrics/hvs_metrics.py`, called from `bench/harness/runner.py`; rows are pooled, not bitrate-matched; SSIMULACRA2 was never computed | Source of `_compute_hvs_science_correlations` | Corrected location, no bitrate-matching claim, example changed to `SSIM`, sign convention stated |
| 32 | ch12:179 | "all 15 corpus domains" | There are 16 categories, `00`–`15` | `b.domain.unique()` | "all 16 corpus categories (`00`–`15`)" |
| 33 | ch12:183 | DEM row with no n | Medians are over n=2 (`exr_dwab`) and n=12 (`cog_lerc_zstd`) | pandas | n added |
| 34 | ch12:184 | "`12`-domain rank checks show `SSIM` diverges … (rho = −0.274 / −0.370)" | No 12-domain check exists; a negative ρ between `SSIM` and an error is agreement, here weak | `hvs_science_correlations.csv` | "tracks task error only weakly", sign explained, n added |
| 35 | ch12:185 | Radar row lists `ENL` as measured | The harness computes only `phase_coherence_err`, on the three `05_geophysical_insar` datasets | `d.domain_metric_name.value_counts()` | `ENL` marked as not computed; n added |
| 36 | ch12:186 | "`SSIM` anti-correlates with science error (rho = −0.543)"; "`sz3` unmasked" vs `bitround_zstd` as a mask comparison | Negative ρ is agreement, n=6; the two codecs differ in error setting (`keepbits=10` vs absolute bound 0.01), the data say nothing about masking | pandas: 6 rows; medians 9.65e-6 and 1.62e-3, n=3 each | Reworded to what was measured |

## 3. Additions

1. **ch12:165–168, new paragraph "What our benchmark does and does not show (*Measured*)."** States that `SSIM` versus the task metric is negative in all 16 categories (−0.979 on DEMs, n=65, to −0.274 on spectral cubes, n=33), so the benchmark shows tight-to-weak coupling and no rank reversal; the "antagonistic" regime rests on mechanism, not on these statistics; the DEM failure that was measured is one of absolute thresholds. Source: `hvs_science_correlations.csv`; two `bench:query` markers.
2. **ch12:87, S-44 confidence level.** Added that S-44 §2.7 takes the 95% level for a depth as 1.96 standard deviations. Source: S-44 6.1.0 PDF, §2.7.
3. **ch12:89, Order 1a feature detection.** Added "cubic features larger than 2 m in depths to 40 m and 10% of depth beyond" beside the Special and Exclusive Order values. Source: S-44 6.1.0 Table 1.
4. **New `.bibtex` entries (8),** each with a URL or DOI fetched in this pass: `ch06_openjpeg`, `ch06_libjxl`, `ch09_sullivan2012hevc`, `ch09_av1_spec`, `ch09_libjxl`, `ch10_sz3_repo`, `ch11_netflix_vmaf`, `ch11_wang_ssim_site`.
5. **New `bench:query` markers (19)** next to the benchmark sentences changed in ch06, ch07, ch08, ch11 and ch12.

## 4. Unverified

Left in place; I could not confirm these against a primary source in this pass.

- **ch06:** `nvCOMP` listed as an rANS deployment (its ANS codec is proprietary and I found no statement of the variant). JPEG-LS `LIMIT` escape details attributed to T.87 §A.5.3. Patent issue years and the libjpeg 7 date in the historical callout.
- **ch07:** Unlabelled throughput figures in "Media, Hardware & Access" (`LZ4` > 2 GB/s/core, `Zstd` levels 1–3 > 1 GB/s/core, `LZMA`/`bzip2` 20–100 MB/s). They are not from `bench/results/` (our GeoTIFF-wrapped `zstd_1` median is 518 MB/s) and carry no citation; they need a *Literature-Synthesized* label and a source, or removal. Also the December 1994 Unisys date and the `zbsm.zip` reference.
- **ch08:** "`3–5 bpv`" lossless for CCSDS 123.0 on hyperspectral cubes (no source, not a benchmark number). CCSDS 123.0-B-2 details were checked from memory only.
- **ch09:** Sign and placement of the 9/7 scaling factor `K` relative to T.800 Annex F (constants match OpenJPEG `dwt.c`; the standard's sign convention on the high-pass branch was not checked). "`IEEE 1180` / `23002-2`" as the IDCT accuracy references.
- **ch10:** "> 20 GB/s" pointwise-norm throughput (no source).
- **ch11:** Butteraugli and ΔE00 threshold values ("< 1.0", "> 2.0", "< 2.0 acceptable for graphic arts", "> 5.0"); "10–100× slower" metric cost; BT.500 viewing-distance range.
- **ch12:** Lossy ratios "`8:1`–`15:1` for CT/radiography" cited to Erickson 2002. These figures match the Canadian Association of Radiologists standard (2008/2011) as described in secondary sources, which Erickson 2002 predates; I did not obtain the CAR document, so I left the sentence. "0.01–0.02 rad" as an operational SAM requirement (no source).

## 5. Cross-batch

- **`BIBLIOGRAPHY.bib` needs a rebuild.** The eight new keys above are not in it, so `tools/check_citations.py --require-primary-links` reports them as missing (alongside new keys from other batches, e.g. `ch43_jpegai_workplan`, `app_a_oais3`, `app_b_icer`). Run `tools/build_bibliography.py` once all batches land.
- **ch26 (lossy benchmarks), lines 61, 115, 248:** reads `hvs_science_correlations.csv` by magnitude, which is the right sign convention, but calls ρ = −0.274 "near-zero" and ρ = −0.54 (n=6) "virtually uncorrelated". Both overstate; −0.54 on six points is moderate and statistically weak. Worth aligning with the wording now in ch12.
- **`bench/harness/runner.py`:** for most categories `domain_metric_name` is plain `rmse` (621 of 1,231 rows), so "HVS vs. science" correlation there is HVS vs. RMSE. Any chapter that presents those categories as task-metric evidence should say so.
- **Other chapters quoting "HTJ2K 6.6x faster than OpenJPEG":** the two medians are over different dataset subsets (n=27 vs n=23). ch06 and ch09 now say so; the same sentence probably appears in ch16, ch25 and ch40.
- **Orphan `bench:query` markers in my files, left untouched:** ch06:223 (`gtiff_zstd_9` 494.5), ch07:193 (`blosc2_lz4_shuffle` 2413.9), ch10:172 (`exr_pxr24` 119.48) assert numbers that the adjacent prose does not quote. They pass, so I did not remove them.

## 6. Checked and correct

- **ch06:** entropy values (1.75, 0.0808, 12.4×); Huffman, Rice (`0000010100111010`), arithmetic `[304, 320)` and rANS (16,422; 6.003 bits) traces, also against the script; Zstd Huffman 11-bit cap, weight formula, FSE accuracy-log limits 9/9/8/6 (RFC 8878); FSE spread step; CCSDS 121.0 J ∈ {8,16,32,64} and second-extension formula (121.0-B-3); cfitsio `fsbits`/`fsmax` = 3/4/5 and 6/14/25 (`ricecomp.c`); Pcodec 4-way interleaved tANS (`format.md`); Try-It figure 0.54 bits/symbol.
- **ch07:** LZ77, LZW (9 codes, KwKwK), BWT+MTF (12 zeros) and BANANA traces; PackBits rules; DEFLATE length/distance code examples and stored-block overhead (RFC 1951); Zstd level-to-strategy table (`clevels.h`); magic number, window formula, `Block_Maximum_Size`, repeat-offset rule and section numbers (RFC 8878); demo `232 B → 23 B`.
- **ch08:** Laplacian entropy constant 2.44; Paeth/MED/GAP edge example; PREDICTOR=3 byte trace; Lorenzo patch and polynomial claims; demo table (7.47 → 2.42 bpp, 0.78 / 3.16, 7,446 → 5,104 B) and interior means 0.75 / 1.26; `PREDICTOR=2` round-trips `float32` and `DISCARD_LSB` rounds to nearest on integers and acts on mantissa bits of floats (GDAL 3.13.2 test); 14 WebP prediction modes (RFC 9649); Exercise 5 statements.
- **ch09:** CDF 5/3 trace (`s = [10, 4, 90, 105]`, `d = [0, −41, 0, 2]`); 8-point DCT vector; 4-point DCT energies (99.986%, 5.87%, 14.6%, ±9.3, ±22.5); 9/7 constants (OpenJPEG `dwt.c`); KLT 99.74% vs DCT 56.19% (script); 2-band eigenvalue example; lossless ratios for `tiff_jxl`, `ffv1`, `jp2k_53` on Sentinel-2.
- **ch10:** all three identical-MSE perturbations; ULP distances 839 and 1,638; +24.08 dB PSNR trap; subnormal counts; `tbl-ch10-codec-signatures` values, including the LERC "15 of 134" exceedance count (15 rows exceed by > 0.001%, maximum 1.5625×).
- **ch11:** PSNR figures in the introduction; Mannos–Sakrison formula; SSIM patch (0.9641, −0.9524); MS-SSIM weights; ppd examples (45, 95); JPEG 4:4:4 vs 4:2:0 demo (5 / 234 / 188 / 124; stroke is 48 px); SSIMULACRA2 scale (README); remaining `tbl-ch11-benchmark-spotlight` values.
- **ch12, hydrography section:** S-44 6.1.0 a and b for all orders, the TVU formula, the 95% level, Special and Exclusive Order feature sizes (S-44 PDF, Table 1 and §§2.7, 3.2, 3.3); all eight computed TVU cells; 38% and under 4% budget shares; BAG and S-102 as HDF5 profiles with an uncertainty band, and S-102 depth positive-down vs BAG elevation positive-up (GDAL BAG and S102 pages); bathymetry benchmark figures (0.1001 m at 6.65 bpp, 0.0100 m at 9.25 bpp, `exr_dwab` 51.0 m at 1.27 bpp) and the 2,200 m crossover.
- **ch12, rest:** D8 demo (90.8%, RMSE 0.288 m) and the 0% / ~15% sink claims at `MAX_Z_ERROR` 0.01 / 0.05; NDVI/SAM example; Horn, aspect and TPI formulas (gdaldem); FITS q=4 variance 0.52%; every value in `tbl-ch12-benchmark-spotlight`.

## Tool results

- `.venv/bin/python tools/check_book.py`: OK, 59 files, 0 errors.
- `.venv/bin/python tools/check_xrefs.py`: OK.
- `.venv/bin/python tools/check_bench_consistency.py`: OK, 196 assertions, 0 mismatches.
- `.venv/bin/pytest -q code/ch06 … code/ch12`: 15 passed.
- `tools/check_citations.py --require-primary-links` (no `--check-urls`): fails only on keys missing from the not-yet-rebuilt `BIBLIOGRAPHY.bib`.
