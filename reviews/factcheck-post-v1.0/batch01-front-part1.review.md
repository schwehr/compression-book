# Fact-check report: batch01-front-part1 (post-v1.0)

## 1. Scope

Files reviewed, all read in full:

- `index.qmd`
- `book/front-matter/fm01-how-to-use.qmd`, `fm02-notation.qmd`, `fm03-quick-tour.qmd`
- `book/chapters/ch01-why-compression-works.qmd` + `.bibtex`
- `book/chapters/ch02-information-theory.qmd` + `.bibtex`
- `book/chapters/ch03-analog-compression.qmd` + `.bibtex`
- `book/chapters/ch04-digital-representation.qmd` + `.bibtex`
- `book/chapters/ch05-unified-pipeline.qmd` + `.bibtex`

How thoroughly:

- **Benchmark numbers**: every number in the five Benchmark Spotlight sections, in
  `fm03`, and in `index.qmd` was recomputed with pandas from `bench/results/`.
  Adapter behaviour was checked in `bench/codecs/tiff_gdal.py`,
  `bench/codecs/video_gpu_neural.py`, `bench/probes/random_access.py`, and
  `bench/harness/runner.py`.
- **Arithmetic and formulas**: every worked example in ch01 to ch05 and `fm02` was
  recomputed (entropy, KL, Markov conditional entropy, Gish-Pierce constant, NTSC
  matrix and subcarrier, Morse timings, chirp numbers, IEEE-754 hex, RCT round trip,
  ULP, Morton index, the ch05 LERC and `PREDICTOR=3` patch).
- **Companion code**: ran `code/ch01` to `code/ch05` demo scripts and their tests
  (10 passed), plus `code/ch08/predictors_demo.py` for the 31.5% figure quoted in ch04.
- **Bibliography**: all 38 DOIs in the five `.bibtex` files were resolved through the
  Crossref API and compared with author, title, venue, year, volume, and pages. URL
  entries were fetched where the server allowed it.
- **History and standards**: checked against fetched primary sources where reachable
  (RFC 1951, RFC 8878, RFC 9043, Google Patents records, Dagron's 1871 text on Project
  Gutenberg, the GDAL GTiff driver page, ITU record pages, Fifield's zip bomb page).

Not done or only partly done:

- The text of ITU-T T.2, T.3, G.711, T.81, T.800, ITU-R BT.470/BT.1700/BT.2100, IEC
  61966-2-1, IEEE 754-2019, and CIE 015 was not read. The ITU download endpoint
  returned HTTP 500 and the others are paywalled. Their record pages (title, edition,
  date) were checked. Constants taken from them were checked from my own knowledge only
  and are listed in section 6 as such.
- `hdl.handle.net/1721.1/12390` (Kraft thesis) and the AES e-library page (Dolby 1967)
  answered with anti-bot pages, so those two URLs are unconfirmed.
- I did not look for missing material systematically beyond what is listed in
  section 3 and at the end of section 4.

## 2. Changes made

Line numbers are those of the edited files.

| file:line | Original claim | What was wrong | Evidence | New text |
| :--- | :--- | :--- | :--- | :--- |
| `index.qmd:38` | "evaluates **85 live codec adapters** (out of 93 registered wrappers)" | 85 adapters are available, but only 80 have rows in the published results; ch01 says 80. | `bench.codecs.get_all_adapters()` = 93, `get_available_adapters()` = 85; `bench_results.parquet` `codec.nunique()` = 80. Available but absent: `exr_b44`, `grib2`, `sar_baq`, `sar_fdbaq`, `tiff_pixarlog`. | "registers **85 live codec adapters** (out of 93 registered wrappers; 80 of them contribute timing rows to the published `bench/results/bench_results.parquet`)" |
| `fm02-notation.qmd:32` | "`CCITT`/`DEFLATE` pack bits LSB-first within bytes" | DEFLATE is LSB-first (RFC 1951 section 3.1.1). CCITT T.4/T.6 data in TIFF is MSB-first under the default `FillOrder=1`, so CCITT does not belong in the LSB-first list. | RFC 1951 fetched from rfc-editor.org. The CCITT half is from my knowledge of TIFF 6.0; I removed the claim rather than add a replacement. | "`DEFLATE` packs bits LSB-first within bytes" |
| `fm03-quick-tour.qmd:22` | "`webp_lossless` reach **`379.33x`** on screenshots" | 379.33 is the median of only two datasets with very different ratios. | `codec=='webp_lossless' and domain=='08_ui_screenshots'`, lossless, threads 1: ratios 733.93 and 24.74, median 379.33. | "reach a **`379.33x`** median on screenshots (only two UI datasets: `733.93x` and `24.74x`; ..." |
| `fm03-quick-tour.qmd:39` | "cutting scientific archives `6x`–`10x` while preserving strict pointwise bounds" | 32 bits over the quoted 5.56 and 3.76 bpp gives 5.8x and 8.5x, not up to 10x. LERC exceeds the nominal bound in 15 of 134 runs (see ch03 row). | `distortion_results.parquet`: `sz3` float32 median bpp 3.761 (n=37), `gtiff_lerc_zstd` float32 5.558 (n=37). | "cutting `float32` scientific archives roughly `6x`–`8.5x` (`32 / 5.56` to `32 / 3.76`, medians pooled over the four benchmarked tolerances) while holding pointwise bounds (to within `float32` rounding for `LERC`, `Chapter 17`)" |
| `ch01:94` | "*Inter-frame* codecs (`FFV1` lossless, `H.264`/`HEVC`/`AV1` lossy, ...) predict frame $t$ from frame $t-1$" | FFV1 is an intra-frame codec. H.264, HEVC, and AV1 also have lossless modes, so "lossy" was dropped. | RFC 9043 abstract: "FFV1, a lossless, intra-frame video encoding format". | FFV1 moved to the intra-frame list with a citation: "(*intra-frame*, e.g., Motion `JPEG 2000`, lossless `FFV1` [@ch01_rfc9043], per-timestep `ZSTD`) ... *Inter-frame* codecs (`H.264`/`HEVC`/`AV1`, or 3D/4D `ZFP`/`SZ3`/`SPERR`)" |
| `ch01:174` | "`webp_lossless` `379.33x` on UI" | Same n=2 median as above. | Same query. | "`webp_lossless` `379.33x` median of the two UI datasets, `733.93x` and `24.74x`" |
| `ch01:176` | "Spectral-spatial 3D/multiband coding leads (`ffv1` `2.11x`, `jp2k_53` `2.09x`, `pcodec` `2.06x`)" | The ratios are right, the explanation is not. The `ffv1` adapter pipes each band to ffmpeg as a separate `gray16le` frame, and FFV1 is intra-frame, so the leader does no inter-band prediction. | `bench/codecs/video_gpu_neural.py` lines 95-135 and 339; RFC 9043; ratios 2.112, 2.085, 2.064 on `spectral_sentinel2_13band_uint16`. | "Top lossless ratios are only about `2.1x` (...); `ffv1` is intra-frame and codes each band as a separate frame, so this lead comes from per-band spatial context modeling, not inter-band prediction" |
| `ch01:177` | "`uint8` stalls at `0.9997x`" | 0.9997 is the best codec on `noise_uniform_uint8`, not a typical value (median 0.994). | `noise_uniform_uint8`, lossless, threads 1: max ratio 0.999714 (Blosc2 variants), n=50 codecs. | "Uniform `uint8` noise never beats `0.9997x` (best of `50` lossless codecs; ..." |
| `ch01:195` | "modern `46 KB` non-recursive zip bombs expanding to `4.5 PB`" | Wrong by a factor of 1000. The 4.5 PB file is 46 MB and needs Zip64. | https://www.bamsoftware.com/hacks/zipbomb/ : "zbsm.zip 42 kB → 5.5 GB", "zblg.zip 10 MB → 281 TB", "zbxl.zip 46 MB → 4.5 PB (Zip64, less compatible)". | "modern non-recursive zip bombs (`42 kB` expanding to `5.5 GB`, `10 MB` to `281 TB`, and with Zip64 `46 MB` to `4.5 PB` [@fifield2019])" |
| `ch02:213` | Benchmarks "directly confirm Shannon's theoretical predictions" | Overclaim. The table quotes pooled medians, not a controlled test of a bound. | See the next three rows. | "are consistent with Shannon's theoretical predictions ... (the table quotes medians; it is not a controlled test of any single bound)" |
| `ch02:217` | "All lossless byte codecs stall at **`0.9997x`** (`Blosc2`/`Zstd`/`LZ4` never beat $H_0$ ...)" | 0.9997 is the best case; others are lower (`gtiff_zstd_9` 0.9995, `gtiff_lzw` 0.731). | Same query as ch01:177. | "No lossless codec exceeds **`0.9997x`** (best case, the `Blosc2` variants; `gtiff_zstd_9` `0.9995x`; ..." |
| `ch02:219` | Row "Transform vs. Scalar Gap (`ECSQ` $+0.255$ bpp)" with 5.558, 3.761, 4.850 bpp | Numbers are right, but they pool four tolerances and different run counts, and the 1.1 to 1.8 bpp spread is not the 0.255 bpp Gish-Pierce gap the label implies. | float32 medians: `gtiff_lerc_zstd` 5.558 (n=37), `sz3` 3.761 (n=37), `sperr` 4.850 (n=24). | Row renamed "Decorrelation Before Scalar Quantization (cf. `ECSQ` ...)" and a clause added giving the n values and stating the spread reflects decorrelation gain, not the space-filling gap. |
| `ch02:220` | "from `12.35x` (`gtiff_none`)" | 12.35 is `gtiff_zstd_9` (tiled, no overviews) on `overview_4x`. `gtiff_none` has no `overview_4x` row in the `/vsicurl/` cohort. | `random_access.parquet`, `container=='COG/GeoTIFF' and query_type=='overview_4x'`: `gtiff_zstd_9` 12.346, `gtiff_zstd_striped` 12.580, `cog_zstd` 0.844, `cog_lerc_zstd` 0.719. | "from `12.35x` (tiled `gtiff_zstd_9` without overviews, `overview_4x`)" |
| `ch03:86` | Group 2 (`T.3`) "introduced **analog white-line skipping**" | I could not confirm that T.3 standardised white-line skipping, and I believe it was a proprietary feature. The claim was narrowed so it no longer attributes the feature to T.3. See section 4. | ITU T.3 record page fetched (title and dates only); the PDF endpoint returned HTTP 500. | "Some machines of this analog era also offered proprietary **white-line skipping** (...) before Group 3 `T.4` and Group 4 `T.6` replaced analog modulation ..." |
| `ch03:93` | MUSE: "falling back to $2\times$ spatial resolution plus motion vectors on moving regions, while multiplexing compressed chroma in the blanking interval (Time-Compressed Integration)" | Moving areas use single-field interpolation at reduced resolution, not "2x" resolution. TCI time-compresses line-sequential chroma and multiplexes it with luminance on each line; it is audio and control data that sit in the blanking interval. | My knowledge of the MUSE system, consistent with web search summaries. The Ninomiya 1987 paper itself was not read (DOI confirmed by Crossref). See section 4. | "falling back to single-field spatial interpolation at reduced resolution (aided by a transmitted motion vector for camera pans) on moving regions, while time-compressing line-sequential chroma and multiplexing it with luminance on each scan line (Time-Compressed Integration)" |
| `ch03:112` | "Ray Dolby's 1967 noise-reduction system" | 1967 is the year of the cited JAES paper, not of the system, which was in use earlier. | Citation `dolby1967` itself (JAES 15(4), 1967). | "Ray Dolby's noise-reduction system, described in 1967 [...]" |
| `ch03:116` | SAR "relies on ... pulse compression to form imagery before raw I/Q quantization (`BAQ`/`FDBAQ`) compresses the telemetry downlink" | Order reversed. BAQ and FDBAQ quantize raw echoes on board; image formation happens on the ground afterwards. | Domain knowledge; consistent with the book's own Chapter 18 framing of BAQ as raw-data compression. | "to form imagery on the ground, after the raw I/Q echoes have been quantized on board (`BAQ`/`FDBAQ`) to compress the telemetry downlink" |
| `ch03:153` | "`gtiff_lerc_zstd` preserves strict bounded linear tolerance (..., `15` non-trivial `1-ULP` rounding cases out of `134` runs)"; "`slope_rmse_deg = 23.61 deg` on `exr_dwab` despite `SSIM = 0.9976`" | "Strict" contradicts the 15 exceedances, whose worst case is 56% over the bound. 23.61 and 0.9976 are medians of two DEMs (8.70 and 38.52 deg). | `linf > max_z_error`: 17 of 134 rows; 15 exceed by more than a relative 1e-6; worst `example_grid_float32` 0.015625 vs 0.01. `exr_dwab` slope rows: 8.697 (SSIM 0.9991) and 38.518 (SSIM 0.9962). | "holds a linear tolerance up to `float32` rounding (...; `15` of `134` runs exceed `MAX_Z_ERROR` by more than a relative `1e-6`, the worst reaching `1.56x` the tolerance on `example_grid_float32`, see Chapter 17) ... (median `slope_rmse_deg = 23.61 deg` over the two `float32` DEMs on `exr_dwab` despite median `SSIM = 0.9976`)" |
| `ch03-analog-compression.bibtex:81` | `haghiri1990` authors "Haghiri, Vreeswijk, and Carey-Smith, C. M." | The third author is not on the paper. | Crossref record for DOI 10.1109/11.64479 lists two authors: M.R. Haghiri and F.W.P. Vreeswijk. | Third author removed. |
| `ch04:135` | "follows roughly a power-law response (Weber-Fechner / Stevens' law)" | Weber-Fechner is logarithmic; only Stevens' law is a power law. | Definitions of the two laws. | "human brightness perception is compressive (logarithmic in the Weber-Fechner model, a power law in Stevens' model)" |
| `ch04:150` | "`RCT` (Reversible Component Transform)" | Inconsistent with "Reversible Color Transform (`RCT`)" at line 49 of the same file. | Internal consistency. | "`RCT` (Reversible Color Transform)" |
| `ch04:191` | Hyperspectral file "stored in `BSQ` band order"; 226 vs 5 GETs attributed to "coalesced compressed `COG` tiles"; `INTERLEAVE=PIXEL` described as an analytical rule only | The two cases differ in interleave, not only compression. With no `INTERLEAVE` option, the adapter's `CreateCopy` from a MEM dataset writes `INTERLEAVE=BAND` when uncompressed and `INTERLEAVE=PIXEL` when compressed. So the compressed rows are already BIP. | Re-encoded the real corpus array (224x256x256 float32) with the adapters under GDAL 3.13.2 (the real array for `gtiff_none` and `gtiff_zstd_9`, a random array of the same shape for the other four): `gtiff_none` gives `INTERLEAVE=BAND`; `gtiff_packbits`, `lzw`, `deflate`, `zstd_1`, `zstd_9` give `INTERLEAVE=PIXEL`. GDAL GTiff docs: source INTERLEAVE is kept "unless the COMPRESS creation option is specified". GET counts 226, 6, 6, 5, 5, 5 confirmed. | Paragraph rewritten to state both interleaves, cite `[@gdal_gtiff_docs]`, and say the gap "confounds interleave with compression: `226` is consistent with one tile request per band (`224`) plus header reads". |
| `ch04:196` | Table row "Uncompressed `gtiff_none` vs. compressed `BSQ` `COG` vs. 2D `COG`" | Same error: the compressed files are pixel-interleaved, not BSQ. | Same evidence. | "Uncompressed `BSQ` `gtiff_none` vs. compressed `BIP` GeoTIFF vs. 2D GeoTIFF ... Band-sequential (`INTERLEAVE=BAND`) `gtiff_none` triggers **`226`** ... vs. **`5`** for pixel-interleaved (`INTERLEAVE=PIXEL`) `gtiff_zstd_9`/`deflate` and a median of **`2`** on 2D files" |
| `ch04:197` | "`linf=0` on clean ints, `0.079 deg` slope RMSE" | Aggregates were unstated. `linf` is 1.0 on integer inputs at `MAX_Z_ERROR=1`; 0.079 is a median over 12 runs pooling four tolerances (range 0 to 16.6 deg). | `cog_lerc_zstd` integer dtypes: max `linf` 0 for tolerances below 1, 1.0 at tolerance 1. Slope rows n=12, median 0.0789. | "`linf=0` on integer inputs below `MAX_Z_ERROR = 1`, `0.079 deg` median slope RMSE over `12` DEM runs pooling four tolerances" |
| `ch05:58` | "maximum reconstruction error at every single pixel is strictly $0.00\text{ m}$" | Not exactly zero: the `float32` inputs are not exact multiples of 0.1. | Recomputed: max error 3.8e-7 m. | "is below $10^{-6}\text{ m}$ (only `float32` representation rounding), far inside the $0.05\text{ m}$ bound" |
| `ch05:138` | JPEG 2000 lost the web partly from "fear of Part 2 patent pools" | I could not support the specific "Part 2 patent pools" claim. | None found; reworded to the weaker statement. | "and patent-licensing uncertainty" |
| `ch05:188` | "Lossless ratio (`4.415x` `gtiff_zstd_9`)" in the row "`ZSTD` + `PREDICTOR=2/3`"; "`0.635x` `crop_256` `read_amp` vs. `12.58x` striped" | `gtiff_zstd_9` ran with no predictor option, so 4.415x is a `PREDICTOR=1` number. 0.635 (`cog_zstd`, `crop_256`) and 12.58 (striped, `overview_4x`) are different query types; striped `crop_256` is 2.40. | `tiff_gdal.py:889` `default_options={"zstd_level": 9}`; `random_access.parquet` values above. | "(`4.415x` `gtiff_zstd_9`, measured at GDAL's default `PREDICTOR=1`)" and "(`0.635x` `crop_256` `read_amp` for `cog_zstd` vs. `12.58x` `overview_4x` for striped `gtiff_zstd_striped`, `Ch 29`)" |
| `ch05:191` | ZFP: "`0` `NaN`-free violations (`linf=0.0027` `acc`)"; "Lower `accuracy` density (`9.36 bpp`) vs. `SZ3` (`3.735 bpp`) / `SPERR` (`4.850 bpp`)" | The first phrase is not interpretable. The bpp comparison is not at equal error: ZFP's achieved `linf` is at most 0.42x the requested tolerance. | `zfp_accuracy`: 24 runs, 0 with `linf > max_z_error`, max `linf/tol` 0.419, median `linf` 0.0027, median bpp 9.359. `sz3` n=38 median 3.735; `sperr` n=24 median 4.850. | "`0` tolerance violations in `24` `accuracy` runs (median `linf=0.0027`, at most `0.42x` the requested tolerance)" and "... at the same nominal tolerance settings (`n = 24`, `38`, `24` runs); not an equal-error comparison, because `ZFP` delivers a smaller error than requested" |

Totals: 28 rows (27 in `.qmd` prose or tables, 1 bibliography author fix). The new
bibliography entry is listed in section 3.

## 3. Additions

- `ch01-why-compression-works.bibtex`: new entry `ch01_rfc9043` (Niedermayer, Rice,
  Martinez, *RFC 9043: FFV1 Video Coding Format Versions 0, 1, and 3*, IETF, 2021,
  https://www.rfc-editor.org/info/rfc9043/). Source fetched:
  https://www.rfc-editor.org/rfc/rfc9043.txt. Cited at `ch01:94`.
- `ch04:191`: one sentence explaining GDAL's interleave behaviour under `CreateCopy`,
  cited to the existing `gdal_gtiff_docs` entry. Source fetched:
  https://gdal.org/en/stable/drivers/raster/gtiff.html ("Starting with GDAL 3.5, when
  copying from a source dataset with multiple bands which advertises a INTERLEAVE
  metadata item ... the source dataset INTERLEAVE will be automatically taken into
  account, unless the COMPRESS creation option is specified").

No other material was added. `BIBLIOGRAPHY.bib` needs regenerating for `ch01_rfc9043`
(see section 5).

## 4. Unverified

Claims I changed without a primary source in hand (please confirm or revert):

- `ch03:86` white-line skipping. I removed the attribution to T.3 and now say it was a
  proprietary feature of some machines. That is my recollection, supported only by a
  web search summary. If T.3 does specify it, the original was right.
- `ch03:93` MUSE moving-area processing and TCI. Rewritten from my knowledge of the
  system; the Ninomiya 1987 paper was not read.
- `ch03:116` BAQ before image formation. Standard SAR practice; no source fetched.
- `fm02:32` CCITT bit order. I only removed the claim.

Doubtful claims left in place:

- `index.qmd:40` "Kurt Schwehr's 83-panel `gdal-autotest2` test grid". The cited blog
  post says "a 6x14 grid for a total of 84 of chips". `bench/corpus/make_synthetic_grid.py`
  says 83 panels (row 12 has 5). The author can settle which is right.
- `ch03:85` Group 1 parameters (1300 Hz white, 2100 Hz black, 3.85 lines/mm, 6 minutes)
  and the years 1968 and 1976. The T.2 and T.3 texts were not retrievable. The values
  match my recollection.
- `ch03:76` French patent No. 23,115 for Dagron (1859). Confirmed only by a web search
  summary citing Wikipedia, not by a patent record.
- `ch03:82` Bain's British Patent No. 9,745 of 1843. The US patent (5,957, 5 Dec 1848)
  is confirmed; the British number is not.
- `ch03:93` MUSE "$\sim 30$ MHz uncompressed baseband" and the "$\approx 3.7\times$"
  derived from it; HD-MAC "$\sim 4\times$".
- `ch03:108` "8-segment piecewise-linear tables" for G.711. True per polarity; the
  standard descriptions are 15-segment (mu-law) and 13-segment (A-law).
- `ch04:141` 12-bit PQ "strictly below the Barten visibility threshold" cited to
  BT.2390, which I did not read.
- `ch05:138` QOI "rapidly captured game engines and embedded pipelines" and "an order of
  magnitude faster". The QOI page was fetched but I did not check these claims.
- `fm01:85` smoke profile "< 2 min, < 500 MB". Not run.
- `ch05:59` the "8-byte `float64` block minimum anchor" in the LERC walk-through. Real
  Lerc2 block headers store the offset in a reduced type; the text is illustrative and
  says headers amortise, so I left it.

Possible gaps, not filled because I had no fetched primary source:

- ch02 credits the sampling theorem to Nyquist and Shannon only. Shannon's 1949 paper
  itself credits earlier work (Whittaker; Kotelnikov is the usual additional credit).
- ch02 has no measured comparison at matched tolerance for the SZ3/SPERR/LERC/ZFP row.
  On the 24 matched float32 (dataset, tolerance) pairs the medians are `sz3` 3.843,
  `sperr` 4.850, `gtiff_lerc_zstd` 5.207, `zfp_accuracy` 9.359 bpp. That would be a
  cleaner number to quote, but it needs a new `bench:query` form the checker does not
  support (a join), so I did not add it.

## 5. Cross-batch

- **`BIBLIOGRAPHY.bib`** must be regenerated: `tools/check_citations.py
  --require-primary-links --scope book` reports `[@ch01_rfc9043]` missing (one of 42
  such errors across all batches at the time I ran it).
- **BSQ vs BIP in the random-access benchmark (ch29, ch31, and any chapter quoting the
  226-GET result)**: the `gtiff_none` hyperspectral file is `INTERLEAVE=BAND` and every
  compressed `gtiff_*` file is `INTERLEAVE=PIXEL`, because the adapter passes no
  `INTERLEAVE` option. Any text that calls the compressed files BSQ, or attributes the
  226-vs-5 difference to compression or range coalescing alone, has the same error I
  fixed in ch04. A clean fix in `bench/` would pass `INTERLEAVE` explicitly.
- **`bench/probes/random_access.py:345`** labels every `/vsicurl/` row
  `container="COG/GeoTIFF"`, including plain tiled and striped GeoTIFFs. GDAL does
  report `LAYOUT=COG` for these small files, but prose calling `gtiff_*` rows "COG"
  should be checked in ch29 and ch31.
- **Stale block size in recorded rows**: for `spectral_hyperspectral_224band_float32`
  the recorded `chunk_shape` is `(224, 256)` on a 256x256 raster. The Phase 2 adapter
  took `BLOCKYSIZE` from `array.shape[0]` (the band axis); commit `c9fd74e` fixed this,
  and re-encoding the same array now gives 256x256 blocks. The published rows for this
  dataset come from the 2026-12-13 shards and predate the fix, so the read and decode
  amplification figures for multi-band datasets would change on a rerun. The interleave
  behaviour above did not change between the two commits.
- **`ch10-math-error-metrics.qmd:177`** repeats "`15` non-trivial `~1-ULP` rounding
  exceedances (`<=1.56x` of `134` runs)" beside "Strictly $\le \epsilon$ pointwise".
  The count is reproducible only with a relative threshold of 1e-6 (17 rows exceed at
  all), and "strictly" contradicts it.
- **FITS and JPEG XR rows labelled lossless on float data**: on `noise_gaussian_float32`
  `fits_gzip_2` reaches 4.49x, `fits_gzip_1` 3.11x, and `jpegxr` 1.86x with
  `"lossless": true`, while every other codec is at or below 1.20x. Gaussian float noise
  cannot compress 4.5x losslessly, so these adapters are probably quantizing. Chapters
  19, 25, and the corpus medians that include these rows should be checked.
- **`webp_lossless` unfiltered medians** mix lossless and lossy rows (18 rows, 9 of
  each). `fm03` already says so; other chapters quoting 109.65x should too.
- **Other reviewers' files** were mid-edit while I worked (`git status` showed ch06 to
  ch09, ch17, ch18, ch23, app-j modified). `check_book.py`, `check_xrefs.py`, and
  `check_bench_consistency.py` all passed on the whole tree at my last run.

## 6. Checked and correct

Benchmark (recomputed from `bench/results/`, threads 1 unless noted):

- 80 codecs, 176 configurations, 3,736 rows, 16 domains including `00_synthetic_grid`;
  run id and seed 559677208 match `run_manifest.json`.
- Domain lossless medians in `fm03`: CAD 147.07, UI 15.83, ortho/SAR 1.19, DEM 1.75,
  HYCOM 2.38, InSAR 1.11, noise 1.08 (1.075).
- `gtiff_ccittfax4` 367.18x, 0.022 bpp, 1,457 MB/s (n=1 dataset); `png_filter4` uint8
  40.48 (n=14); `pcodec` float32 1.737 (n=16), 1,124 MB/s, 976.5 MB/s overall;
  `gtiff_zstd_9` 4.415 overall (n=47), 1.136 float32, 25.03 uint8, 494.5 MB/s;
  `gtiff_lzw` 1.623 overall and 31.52 on UI; `gtiff_packbits` 0.992; `gtiff_zstd_22`
  729.52 on CAD (n=2); `tiff_jxl` 5.41 on optical RGB (n=2); `webp_lossless` 99.90
  (9 lossless rows) and 109.65 (18 rows).
- Blosc2: `lz4_noshuffle` 1.000, `zstd_noshuffle` 1.146, `zstd_bitshuffle` 1.523 on
  float32; `lz4_shuffle` 2,432 MB/s and 2.321x overall, 2,414 MB/s and 1.368x float32.
- HTJ2K lossless decode 247.7 MB/s vs `jp2k_53_lrcp` 37.7 MB/s (6.6x); cyclomatic max
  97 vs 244 in `complexity_census.csv`.
- Distortion: `sz3` 3.761 (float32) and 3.735 (all); `sperr` 4.850; `gtiff_lerc_zstd`
  5.558 float32; `zfp_accuracy` 9.36 bpp and `linf` 0.0027; `zfp_rate` 4.00 bpp; AVIF
  0.099 bpp at 48.2 dB and `jxl_vardct` uint8 0.099 bpp at 43.3 dB; `jpeg1_420` and
  `jpeg1_444` on `map_topo_rgb_uint8` (`linf` 101 and 72, DeltaE 3.70 and 3.15, FLIP
  0.163, 0.699 bpp); `gtiff_lerc_zstd` 0.297 bpp with `linf` 0 there.
- Random access: `cog_lerc_zstd` 0.510 and `cog_zstd` 0.635 on `crop_256`; 0.72 to 0.84
  vs 12.35 to 12.58 on `overview_4x`; local `tiff_gdal` `gtiff_zstd_9` 9.97;
  `zarr_v3_sharded` `drill_t` read amplification 863.5 and decode amplification 1,024.
- Sentinel-2 top three ratios; noise `pcodec` 1.20 on Gaussian float32.

Companion code (ran the scripts): ch01 ramp 275 B to 241 B and noise 4,107 B; ch02
H = 1.75, KL = 0.25, cross-entropy 2.00 with squared-error Blahut-Arimoto; ch03 TB = 256,
k = 6, n = 128, m = 40; ch04 hex dissections and RCT round trip; ch05 six frontier
points 1.469 to 7.600 bpp vs 1.750 to 10.927; ch08 7,446 to 5,104 bytes (31.5%).

Arithmetic (recomputed): ch01 sizes (117,440,512 B, 1.34 GB), checkerboard ratios
(5.33x, 16x, 174,763x), H(0.05) = 0.286, pigeonhole bounds, exercise 7 values 0.05125
and 0.0095. ch02 entropy 1.75, KL 0.25, conditional entropy 0.6275 and 3.19x,
0.2546 bit and 1.533 dB, 6.0206 dB per bit, source-coding identity. ch03 YIQ row sums,
4.2 + 1.3 + 0.5 = 6.0 MHz, 455/2 x 15,734.26 Hz = 3.579545 MHz, Morse durations, 15 km
and 15 m range resolution, PCR 1000, microform area factors. ch04 `0x40490fd0`,
mantissa 4,788,176, `0x000116c2` = 71,362, NaN count 16,777,214, RCT example, -2490.75 m,
type table limits, ULP at 1e6 = 0.0625, Morton (1,1) to 3 and 4 to (2,0), `0xc2c80000`
= -100. ch05 LERC quantized integers, 10 bytes, 6.4x and 3.6x, and the `PREDICTOR=3`
byte planes (`0x41,0,0,0`, deltas `0x06`/`0x07`, `0x66`/`0x67`).

Sources fetched and matched:

- Crossref for all 38 DOIs: Shannon 1948 and 1949, Hartley 1928, Nyquist 1928, McMillan
  1956, Solomonoff 1964, Kolmogorov (1968 translation), Chaitin 1966 and 1975, Gish and
  Pierce 1968, Blahut 1972, Arimoto 1972, Slepian and Wolf 1973, Wyner and Ziv 1976,
  Rissanen 1978, Cover and Thomas, Li and Vitanyi 2019, Ninomiya 1987, Smith 1957, Abbe
  1873, Klauder 1960, VanderLugt 1964, Candes-Romberg-Tao 2006, Donoho 2006, Candes
  2008, Duarte 2008, Max 1960, Lloyd 1982, Ulichney 1987, IEEE 754-2019, CIE 015:2018,
  Porter and Duff 1984, Hilbert 1891, Lindstrom 2014, Ortega and Ramchandran 1998,
  Taubman 2000. All match except the `haghiri1990` author list (fixed).
- RFC 8878: maximum FSE accuracy log 9 for literal and match lengths, 8 for offsets, 6
  for Huffman weights; `Raw_Block`. RFC 1951: stored blocks and LSB-first packing.
- Google Patents: US 1,647 (Morse, 20 Jun 1840), US 5,957 (Bain, 5 Dec 1848,
  "Improvement in copying surfaces by electricity"), US 237,664 and 245,501 (Ives, 8 Feb
  and 9 Aug 1881, gelatine relief process as described), US 3,631,365 (Dolby, 28 Dec
  1971).
- Dagron 1871 (Project Gutenberg 19588): "plus de cinquante mille dépêches pesant
  ensemble moins d'un gramme", supporting "50,000+ messages ... per bird".
- GDAL GTiff docs: tag 42113 `GDAL_NODATA`, `PREDICTOR` default 1, interleave rules.
- ITU record pages: BT.470-6 (11/98), BT.2100-2 (07/2018), M.1677-1 (10/2009), G.711
  (11/88), T.800 (08/02), T.2 and T.3 titles and withdrawal.
- arXiv 1905.12322 (Kalamkar), Ottosson's OKLab post, qoiformat.org, the USENIX WOOT 19
  page, and the author's `example_grid` blog post all resolve to the cited works.

Checked from my own knowledge only (standards text not read): sRGB constants, BT.601,
BT.709, and BT.2020 luma coefficients, HLG constant 0.17883277, PQ 10,000 cd/m2, XYB
bias 0.00379307, mu = 255 and A = 87.6, PAL and SECAM parameters, NTSC I and Q
bandwidths, Floyd-Steinberg weights, the hexagonal 13.4% figure, the RIP constant
sqrt(2) - 1, Kraft 1949 and McMillan 1956 attributions, Tukey and "bit".

Structure: 11 parts, 44 chapters, 10 appendices in `_quarto.yml`; reading tracks agree
between `index.qmd` and `fm01`; runner flags `--profile` and `--output_dir` exist;
languages in `lang_comparison.parquet` match `fm01`. No "LiDAR" capitalisation and no
hydrology/hydrography misuse in these files.
