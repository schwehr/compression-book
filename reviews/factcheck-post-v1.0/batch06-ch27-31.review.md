# Fact-check report: batch06-ch27-31 (post-v1.0 pass)

Reviewer run: 2026-12-16. Scratch files: `/tmp/factcheck-batch06-ch27-31/`.

## 1. Scope

Files reviewed and edited (with their paired `.bibtex`):

- `book/chapters/ch27-code-complexity.qmd`
- `book/chapters/ch28-implementation-languages.qmd`
- `book/chapters/ch29-subsets-overviews.qmd`
- `book/chapters/ch30-transmission-storage-media.qmd`
- `book/chapters/ch31-cloud-object-storage.qmd`

How thoroughly:

- **Benchmark numbers.** Every number quoted from `complexity_census.csv`, `lang_comparison.parquet`, and `random_access.parquet` in these five chapters was recomputed with pandas. The `bench_results.parquet` numbers quoted in ch29, ch30, and ch31 were recomputed too. I read `bench/metrics/complexity.py`, `bench/probes/random_access.py`, `bench/probes/lang_compare.py` (flags only), `bench/codecs/tiff_gdal.py`, `bench/codecs/wavelets_rs.py`, `bench/codecs/base.py`, and the random-access part of `bench/harness/runner.py` to learn what each column means.
- **Companion code.** I ran all five `code/chNN` demo scripts and their tests (8 tests pass). I re-ran `lizard` over `bench/cache/upstream_sources/` to name the function behind each `cyclomatic_max`, and `ldd` over the `imagecodecs` extensions.
- **External facts.** Checked against sources fetched during the task: RFC Editor metadata, GDAL COG / GTiff / config-option docs, PMTiles v3 spec, the Wuffs and klauspost/compress repositories, Esri LERC source, JEP 508, lto.org (LTO-8/9/10 and roadmap), ECMA-319 and ECMA-321, the MRO DESCANSO PDF, Crossref (SHyLoC), and the AWS Price List API.
- **Read less closely.** The exercises, and the long "production tuning" lists in ch31 (retry options, CDN behaviour, async readers), were read for internal consistency and obvious errors; I did not source every latency or throughput rule of thumb there. Those that remain are listed under Unverified. Bibtex entries were checked for author, title, year, and that the URL is the right work; I did not re-resolve every repository URL.

## 2. Changes made

Line numbers are for the files as I left them.

### ch27-code-complexity.qmd

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch27:38, 100, 101 | OpenJPEG's `cyclomatic_max = 244` is in "deeply nested JP2 marker/EBCOT parsing"; OpenJPH is lower because HTJ2K replaces the MQ coder | The 244 function is `opj_t1_ht_decode_cblk` (`ht_dec.c`), OpenJPEG's own HTJ2K block decoder. OpenJPH's 97 is `ojph_decode_codeblock64`. Both peaks are HT decoders, so the comparison says nothing about HTJ2K vs. MQ | `lizard` over `bench/cache/upstream_sources/openjpeg/src/lib/openjp2` → top 3: `opj_t1_ht_decode_cblk` 244, `opj_j2k_setup_encoder` 135, `opj_j2k_is_imf_compliant` 107; openjph top: `ojph_decode_codeblock64` 97 | Names the functions; retitled the item "Same Algorithm, Different Factoring" |
| ch27:50, 94, 100, 113, 180, 225, 244 | `libpng` `cyclomatic_max = 187` is a PNG chunk parser; census excludes tests | 187 is `test_one_file` in `pngtest.c`, a test program. The census selects every top-level `png*.c`. Highest library function is `png_do_compose` (113) | `lizard` on the cached libpng: `(187, test_one_file, pngtest.c)`, `(113, png_do_compose, pngrtran.c)`; `complexity.py` lines 413–419 | Table caption, deep-dive, tooling list, callout, and takeaways now say so |
| ch27:41, 100, 180 | `libtiff` 319 "across TIFF tag/predictor/strip edge cases"; top functions named `TIFFReadDirectory`, `j2k_read_header`, `png_handle_PLTE` | The functions named are not the peaks | `lizard`: `TIFFFetchNormalTag` 319, `TIFFWriteDirectorySec` 269, `_TIFFVSetField` 208 | Correct function names |
| ch27:94, 113, 125 | `libaec` `max CCN = 42`; "small enough to pass formal spacecraft software certification (ECSS-E-ST-40C) cleanly" | 42 is `main()` in `src/graec.c` (a CLI tool); library peak is `aec_encode_init` (29). The certification claim is unsupported | `lizard` on `libaec/src` | States the source of 42; reworded to "a size at which line-by-line review … is practical" |
| ch27:41, 133, 164, 226 | `imagecodecs._tiff` links `libjbig`; "link 14 external codec libraries" | No JBIG library is linked. The 14 are 9 codec/codec-support libraries plus 5 C/C++ runtime libraries | `ldd` on `imagecodecs/_tiff*.so`: libtiff, libz, libdeflate, libjpeg, libLerc, liblzma, libzstd, libwebp, libsharpyuv, libstdc++, libgcc_s, libm, libpthread, libc | Lists corrected; count split 9 + 5 |
| ch27:36, 245 | QOI links 3 libraries | Correct but unexplained: the 3 are `libc`, `libm`, `libpthread`, the floor every extension has | `ldd` on `_qoi` | Added the explanation; noted max `CCN` 32 is `qoi_encode` |
| ch27:49, 113 | LOC measured "via `lizard`" from `SOURCE_LAYOUT`, "deliberately stripping test harnesses…" | No `SOURCE_LAYOUT` exists; LOC comes from `tokei`/`cloc` or the built-in counter (the built-in one produced the CSV); scoping is one directory per library and admits some non-library files | `complexity.py` `count_loc_by_language`, `collect_full_complexity_census`; built-in counter reproduces 312 (qoi) and 2,373 (libaec); `which tokei cloc` empty | Rewritten to match the code |
| ch27:52, 115 | RFC pages at "60 lines/page": RFC 1951 = 18, RFC 8878 = 43, RFC 9649 = 42 | Code counts form feeds, else lines/58. RFC Editor page counts are 17, 45, 46. RFC 1951 is over-counted by one; the newer RFCs are unpaginated text | `count_spec_pages()`; `rfc-editor.org/rfc/rfc{1951,8878,9649}.json` `page_count` = 17, 45, 46; form feeds 17 / 0 / 0 | Method described; both numbers given. CSV values kept where the text quotes `spec_pages` |
| ch27:109, 132, 141, 155–157, 200, 227 | "18-page RFC", "eighteen dense ASCII pages", "43-page RFC", "2.4x as many RFC pages" | Same as above, in prose that describes the RFC itself | same | 17 / 45 / 46 pages; ratio now `2.6x` (45/17) |
| ch27:52, 117 | `clean_room_score` = 1 above 60,000 LOC "or heavy complexity"; thresholds `<60k`; penalizes `cyclomatic_max` and `.so` count | Threshold is 80,000 and the score uses LOC only | `_clean_room_score_from_loc` in `complexity.py` | Corrected |
| ch27:55 | "Every single library scoring 3–5 … sits right around or under ~10,000 lines" | `libavif-muxer` (19,765 LOC) scores 3 | CSV | "Nine of the eleven … the other two are pcodec (11,313) and libavif (19,765)" |
| ch27:43 | "only three independent production encoders (aom, SVT-AV1, rav1e) exist worldwide" | Overstated; hardware and commercial encoders exist | general knowledge; reworded to what is supportable | "only a handful of open-source AV1 encoders … are in wide use" |
| ch27:103, 136 | AV1 has "67 intra prediction angles" / "67 intra modes" | 67 is the VVC intra mode count, not AV1 | AV1 has 8 nominal directions with fine offsets; I did not fetch the AV1 spec, so I removed the number | "dozens of directional intra prediction angles"; "directional and smooth intra modes" |
| ch27:108 | libjxl audit "exceeds 1,800 hours"; aom "> 6,700 hours" | 89,728/50 = 1,795; 334,667/50 = 6,693 | arithmetic | "about 1,800" / "about 6,700" |
| ch27:128 | LERC "version 1..4 wire compatibility, and Zstd/DEFLATE fallback framing" | Lerc2 is at version 6; Zstd/DEFLATE wrapping is a TIFF feature, not part of LERC | `Esri/lerc` `src/LercLib/Lerc2.h`: `CurrentVersion() { return 6; }` | "Lerc1 … and every Lerc2 bitstream version up to the current 6" |
| ch27:141 | Chromium isolates `libaom`, `libjxl` in seccomp/Site-Isolation sandboxes or Rust crates | Too specific about one browser's codec set | reworded to the general, supportable statement | "browsers … run large C/C++ codecs inside sandboxed renderer or utility processes … Rust ports are being written" |
| ch27:156 | A minimal Zstd decoder fits in 1,500–3,000 lines "(`klauspost/compress/zstd`)" | klauspost's package is a full encoder+decoder, not a minimal decoder | `facebook/zstd` `doc/educational_decoder/zstd_decompress.c` is 2,338 lines (fetched) | Cites the educational decoder, "about 2,300 lines" |
| ch27:21, 158 | QOI has a "2-page" spec | The QOI specification is one page | `phoboslab/qoi` | "one-page" |
| ch27:162 | libtiff has "nearly twice as many" deps as standalone codecs | 14 vs. 4–6 is 2.3x–3.5x | CSV | "two to three times" |
| ch27:204 | S3 `$0.023/GB-month`, undated; "easily consumes 40–80 hours (>$10,000–$20,000/yr)"; "all 14 `.so` codecs" | Price needed a date and source; the labour cost was asserted as fact | AWS Price List (S3, us-east-1) published 2026-12-14: `$0.023 per GB - first 50 TB` | Dated and cited; labour cost stated as an assumption at `$250`/hour |
| ch27:253 | TIFF 6.0 "only specifies basic PackBits/LZW/CCITT" | TIFF 6.0 Part II also specifies JPEG | TIFF 6.0 | Added JPEG |
| ch27.bibtex | `ch27_zfp_repo` authors "Lindstrom, Diffenderfer, Hittinger"; `ch27_openjph_repo` authors "Taubman, Naman" | Not the repository authors | repository owners | Lindstrom + LLNL; Naman |

### ch28-implementation-languages.qmd

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch28:36–51, 130, 228, 237, 242 | Worked QOI table: C 611.65/880.88, C++ 565.25/841.72, Go 459.75/392.72, Rust 352.02/790.36, Python 4.03/5.66 MB/s, with four lessons built on them | Not reproducible. Three runs today gave Go decode 684–691 MB/s (not 393) and Rust encode 460–480 (not 352). "Go decode nearly half of Rust and C" does not hold | `code/ch28/lang_microbench_demo.py`, three runs; the one used: C 629.45/881.41, C++ 610.79/858.69, Rust 460.44/807.35, Go 506.29/683.97, Python 4.67/5.81 | Table replaced with one recorded run and a note on run-to-run spread; all derived figures recomputed (134.8x, 151.7x, 0.67 s, 5.0 ms, 8.4%, 6.0%, 73%, 3%); lesson 4 rewritten; the old 392.72 kept as a noted earlier run |
| ch28:182, 184 | Benchmark rows labelled `rustc -O` | `lang_comparison.parquet` `library` = `rustc -C opt-level=3` (`-O` is level 2) | parquet; `lang_compare.py` line 1487 | `rustc -C opt-level=3` |
| ch28:195 | "48x–280x (6.45 MB/s vs. 378–1,357 MB/s)" | Range ends wrong: Rust `qoi_like` is 308.24; Python `rle_delta` is 4.84 | parquet | "(4.84–6.45 MB/s vs. 308–1,357 MB/s)" on encode |
| ch28:196 | Go and Wasm "100x faster than CPython" | Go `qoi_like` is 51.7x/54.6x; range across rows is 52x–138x | parquet | "52x–138x" |
| ch28:197 | Earlier `fork()` probes inherited "> 200 MiB" | Number not in any result file | — | Number removed |
| ch28:14, 201 | Interpreter "100x–200x" slower; CPython "4–6 MB/s", native "400–2,000+" | Benchmark says 48x–58x on `qoi_like`; CPython rows are 4.84–10.12; native 308–2,374 | parquet | Ranges matched to the table |
| ch28:204 | Rust binary is 9.85 MiB "unless built with `--release`, `-C strip=symbols`, or `opt-level = "z"`"; stripping gives 100–400 KiB | `--release` is a Cargo flag; `opt-level=z` does not strip. The size claim was unmeasured | Rebuilt the demo's Rust source: `-O` 9,853.4 KiB; `-O -C strip=symbols` 380.8 KiB; `opt-level=z`+LTO+`panic=abort`+strip 320.7 KiB | Measured sizes stated |
| ch28:103 | Wuffs implements `LZ4` | It does not | `google/wuffs` `std/` listing: no lz4; has bzip2, lzma, xz, webp, qoi, … | List corrected |
| ch28:118; bibtex | `klauspost/compress` implements `LZ4` | It does not (zstd, S2, snappy, flate/gzip/zlib/zip, lzw, huff0, FSE) | repository README | Text and bib title corrected |
| ch28:125; bibtex | JEP 508 by "Paul Sandoz and Sandhya Viswanathan"; presented as a finished API | Owner is Ian Graves; it is the tenth incubator | `openjdk.org/jeps/508` | Author fixed; "tenth incubation … not a finalized API" |
| ch28:126 | `System.IO.Compression` runs vector Paeth filters and predictors | It is a DEFLATE/Brotli wrapper; it has no image filters | .NET docs | Removed from that sentence |
| ch28:153, 231 | SHyLoC processes "one sample every clock cycle … at picojoules per pixel, complete with TMR" on "RTG4, Virtex-5QV" | I could confirm the paper's bibliographic record but none of these specifics; pJ/pixel is implausible for an FPGA | Crossref record for 10.1109/ACCESS.2020.2980767 | Reduced to what the citation supports |
| ch28:211 | `GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR` "bounded sub-processes" as a sandbox | That option only suppresses directory listing | GDAL config docs | Replaced with "memory- and time-limited unprivileged sub-processes" |
| ch28:82, 84, 98 | OpenJPH uses "compile-time dispatch"; libjxl uses Highway for "ANS entropy decoding"; ISA-L/dav1d use `vpconflictd`, `pdep`/`pext` | Unsupported specifics | — | Reworded to runtime CPU detection; transforms/colour/filters; generic instruction families |
| ch28:30, 119, 161 | `-O0` is "10x–20x" slower; cgo costs "hundreds of nanoseconds"; FFI "100–300 ns" | Unsourced figures | — | "several-fold"; "tens to hundreds of nanoseconds, depending on Go release and CPU" |

### ch29-subsets-overviews.qmd

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch29:71, 104, 154, 209, 222 | `jp2k_53_lrcp` `read_amp = 10.14 / 40.56 / 162.24` "because LRCP scatters low-res packets across quality layers"; switching to RLCP/RPCL "cuts read_amp" | The adapter sets `bytes_read = path_size_bytes(src)` and `pixels_decoded = arr.size`. The numbers are file size over requested bytes (hence the exact 4x steps), from one dataset. No RLCP/RPCL file was probed. The files have one quality layer, where LRCP and RLCP order packets identically | `wavelets_rs.py` lines 213–234; `runner.py` probes only `htj2k` and `jp2k_53_lrcp`; `bytes_read` = 1,993,629 on all four rows | Rewritten in five places: the numbers are whole-file accounting; the general guidance on RLCP/RPCL + PLT is kept as literature guidance citing T.800 |
| ch29:29–37 (new), 46, 104 | `crop_256` described as a 256x256 crop straddling a 512x512 tile | In the 40-dataset sweep the window is `min(128, …)` at the origin of 256x256 tiles; only the two-dataset COG comparison uses 256x256 | `runner.py` lines 583–605 and 671–721; `chunk_shape` values | New paragraph on probe accounting; worked example and table caption corrected |
| ch29:29–37 (new), 50 | HDF5/Zarr `read_amp` presented as measured I/O | `bytes_read` is (chunks intersected / total chunks) x stored bytes | `random_access.py` `probe_zarr_subset`, `probe_hdf5_subset` | Stated as a pro-rata estimate |
| ch29:6, 13, 52, 98, 112, 121, 123, 160 | `overview_16x` `decode_amp = 65,536` on "3D cubes" / "chunked 512x512 archive" | Those rows come from three 4-D HYCOM arrays (16x16x128x128) decimated on all four axes (16^4), with the whole array read | `dataset_id` values for `container in ('containers','scientific_nd')`; `pixels_decoded` 4,194,304 vs. 64 requested | Corrected everywhere; a 3D cube would give 4,096 |
| ch29:46, 110 | COG tiles "256x256 / 512x512", "Aligned COG 512x512 tile" | The COG adapter passes `BLOCKSIZE=256` | `tiff_gdal.py` `GDALCOGAdapter.encode`; `chunk_shape` | 256x256; `n = 2` stated |
| ch29:48, 49 | 3D results from `example_grid_cube3d_float32` alone; `read_amp = 13.49` for all five layouts | Medians over three cubes of different shapes; 13.49 holds for the three Zstd layouts, 11.93 for `hdf5_bitshuffle`, 11.61 for `zarr_v2` | groupby medians | Datasets named; per-layout values given |
| ch29:55 | DEFLATE→ZSTD improves `read_amp` "~10–20%"; rechunking cuts `drill_t` by "50x–200x" | Neither is in the results (no DEFLATE HDF5/Zarr run) | — | Replaced with the measured 11.6–13.5 spread and the exact 64x from the chunk algebra |
| ch29:111, 112, 114 | Full-matrix "why" column: "Un-aligned strips/tiles force broad neighborhood decoding"; "Chunk boundaries span 4x4 sub-blocks"; "Orthogonal slices touch 2x more chunks" | Explanations do not match the probe. The 128 median mixes band layouts; the containers rows read whole 4-D arrays; XZ touches fewer chunks, each 32 deep | `decode_amp` value counts; chunk arithmetic for 64x512x512 with (16,32,32) | Three cells rewritten |
| ch29:199 | AVERAGE downsampling makes COG overviews compress "1.5x–3x tighter (cog_lerc_zstd drops to 0.510–0.719)" | The benchmark used `RESAMPLING=NEAREST`, and 0.510 is the full-resolution crop while 0.719 is the 4x overview (worse, not better) | `GDALCOGAdapter.encode` options; parquet | Corrected; states that no AVERAGE run exists |
| ch29:192 | AVERAGE gives "+2x higher overview compressibility" | Unmeasured | — | "usually makes overviews more compressible" |
| ch29:71 | `cog_zstd` `overview_4x` "0.785–5.97 ms (read_amp = 0.844 …)" | Mixed two probes; local read_amp is 0.805 | parquet | Local and `/vsicurl/` values separated |
| ch29:171 | Design B decodes "~100+ MiB" | 40 x 512 x 512 x 10 x 2 B = 200 MiB | arithmetic | "200 MiB" |
| ch29:214 | Diagonal corridor bbox covers "nearly 50%" (~512 tiles); polygon test reads "~45 tiles (11x less)" | A corner-to-corner diagonal has a bbox of the whole raster; a thin diagonal crosses at most 63 of 32x32 tiles | geometry | 1,024 vs. at most 63 tiles, about 16x |
| ch29:215 | `read_amp ~0.003` on `gtiff_ccittfax4` / `cog_lerc_zstd`; "2-byte constant-block headers" | `cog_lerc_zstd` minimum is 0.049; the 2-byte figure is unsourced | parquet | Both values; "compact constant-block encodings" |
| ch29:223 | Zarr v3 `slice_xy` takes 40.02 ms | 40.02 is `zarr_v3_sharded`; `zarr_v3` is 43.22 | parquet | "40.0–43.2 ms" |
| ch29:247 | Demo: "8 shard files vs. 32 or 128 unsharded chunk files" | Demo prints 2 shard files and 128 chunk files for both unsharded layouts | `code/ch29/subset_amplification_demo.py` output | Corrected |
| ch29:252 | "Unbalanced spatial-frame chunking triggers 863x / 1,024x" | Those numbers are from (16,32,32) chunks; spatial-frame chunks give 262,144x | chunk algebra | Corrected |
| ch29:228, 270 | S3 GET price undated | Needs date and source | AWS Price List published 2026-12-14: `$0.004 per 10,000 GET` | Dated and cited |
| ch29:233, 235 | "50–500 sequential GET requests"; "Built-in COG AVERAGE overviews" | Unsourced range; GDAL's COG default is CUBIC for non-paletted rasters | GDAL COG driver docs | Reworded; CUBIC default stated |
| ch29:144, 147 | "identical (256 x 256) queries"; COG offsets "at byte 0" | The queries compared are not identical; the header starts the file but is not at byte 0 | — | Minor wording |
| ch29.bibtex | `ch29_openjph_repo` authors | as ch27 | — | Naman |

### ch30-transmission-storage-media.qmd

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch30:62 | MRO safe-mode telemetry `34.38 bps` | Source says 34.4 bps | MRO DESCANSO article, section 1.3.7: "X-band telemetry bit rate is set to 34.4 bps with (7,1/2) + Reed–Solomon" | `34.4 bps` |
| ch30:70 | At 4x distance (−12.04 dB), step to Turbo 1/6 and cut "symbol rate R_b by 4x (−6.02 dB)" | The numbers do not close: at fixed code and margin a 12.04 dB loss needs a 16x lower bit rate; `R_b` is bit rate, not symbol rate | @eq-ch30-rf-link | Rewritten: 16x at fixed code; a lower-rate code recovers a little; the rest comes from `R_b` |
| ch30:82 | LTO compression is "historically ALDC/LTO-DC" | The standard algorithm is SLDC (ECMA-321), which ECMA-319 requires | ECMA-319 PDF: "shall be used only in conjunction with ECMA-321"; ECMA-321 page: SLDC, 1,024-byte buffer | SLDC with citation |
| ch30:88 | LTO-9 has "> 21,000 tracks per inch" | Not on the cited page and not derivable from it | lto.org | Removed |
| ch30:53, 156 | Local Blosc2: 1.14 GB/s encode, 1.11 GB/s decode | Not reproducible: three reruns gave 1.5–1.7 and 3.1–4.8 GB/s. Ratio 3.41 is exact | `measure_local_blosc2_lz4_throughput(8)` x3 | Recorded run kept, rerun range added, `B_eff` given as a range; conclusion unchanged |
| ch30:95, 96 | `zram` expands RAM "2x–3x"; raw floats compress "~1.2x–1.5x"; L2 feeds "> 500 GB/s" | Unsourced numbers | — | Numbers removed |
| ch30:124 | Since RAMAC (1956) block devices exposed "512-byte sectors" | RAMAC did not use 512-byte sectors | — | "uniform, rewritable fixed-size blocks" |
| ch30:156 | Benchmark medians without `n` | Missing sample sizes | pandas: n = 15; 50 and 24 dataset pairs | Added |
| ch30:168, 175 | Cross-socket traffic "cuts bandwidth roughly in half"; bit decay "over 5–15 years" | Unsourced | — | Softened |

### ch31-cloud-object-storage.qmd

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch31:30, 95 | `gtiff_zstd_9` needs 5 requests instead of 226 because compression "reduces byte distances so `/vsicurl/` coalescing merges adjacent ranges"; cube "written with default INTERLEAVE=BAND" | The two files have different band layouts. `gtiff_none` is band-sequential; every compressed `gtiff_*` file is pixel-interleaved. BAND is not the GTiff default | Re-encoded a 224x256x256 array through the adapters: `gtiff_none` → `PlanarConfiguration=2`, 224 tiles; `gtiff_zstd_9` and `gtiff_packbits` → `PlanarConfiguration=1`, 1 tile. GDAL GTiff docs: source INTERLEAVE reused "unless the COMPRESS creation option is specified" | Cause attributed to interleaving; states that the benchmark does not separate the two factors by measurement |
| ch31:15, 28, 167, 225 | "Band-interleaved" for the 224-band `gtiff_none` layout | The layout is real (see above) but the term is ambiguous; it is band-sequential (BSQ) | same test | "band-sequential" throughout |
| ch31:29, 92, 167 | 226 requests for a "256 x 256 crop" | The window is 128x128 pixels across 224 bands (`pixels_requested` = 3,670,016) | parquet | Corrected; table caption notes single measurements |
| ch31:36, 233 | Scenario B: `B_sent = 242 MiB` → 11.46 s (142x) | Measured `bytes_read` is 54,345,728 B (51.8 MiB) | parquet | 54.3 MB → 9.58 s (119x); exercise updated |
| ch31:65, 123 | `GDAL_HTTP_MULTIRANGE=SINGLE` "avoided multipart response parser bugs"; keep `YES` only for servers supporting `multipart/byteranges` | Documented values are `SINGLE_GET`, `SERIAL`, `YES`. `SINGLE` is not one. `SINGLE_GET` is the multi-range-in-one-GET mode that S3/GCS do not support; `YES` is the default | GDAL configuration options page | Both passages rewritten |
| ch31:38 | Zarr v2 column read scales "to 250+ GETs across 1,000 timesteps" | 1,000/16 = 63 chunks | arithmetic | "63 chunk GETs" |
| ch31:107 | COG open is "HEAD + GET = 2 requests … as seen across our probes" | The probe counts ranged GETs; the 2 are the header read and the tile read | `random_access.py` lines 339–341 | Corrected |
| ch31:138 | Zarr v3 codecs `endianness`, `blosc2` | The codec names are `bytes` (with `endian`) and `blosc` | Zarr v3 spec | Corrected |
| ch31:166 | 100 TB egress costs `$9,000`; `1.74x` Pcodec / `3.76 bpp` SZ3 unlabelled | Tiered list price gives $7,800; the benchmark numbers lacked dtype and mode | AWS Price List (Data Transfer, us-east-1) published 2026-12-10: 0.09 / 0.085 / 0.07 / 0.05 per GB; pandas: pcodec float32 lossless 1T median 1.737 (n = 16), sz3 `max_z_error=0.1` median bpp 3.761 (n = 7) | `$7,800` with tiers; numbers labelled |
| ch31:165, 171, 199 | S3 prices undated | Needs date and source | AWS Price List (S3, us-east-1) published 2026-12-14: storage 0.023 (first 50 TB), 0.022 (next 450 TB); GET 0.0004/1,000; LIST 0.005/1,000 | Dated and cited; flat-rate simplification stated |
| ch31:188 | "Respect ETag Revalidation & `Vary: Range`"; "(Chapter 31.6)" | `Vary: Range` is not a real practice; hand-written section number | — | Removed; replaced with `@sec-ch31-failure-security` |
| ch31:201 | Enable keep-alive via `GDAL_HTTP_MAX_RETRY`, `CPL_VSIL_CURL_CACHE_SIZE` | Neither option controls keep-alive | GDAL config docs | "which libcurl does by default" |
| ch31:220 | Demo: striped TIFF shows "full-strip downloads and scattered reads" vs. COG "2 compact GET calls per crop or 8x overview" | Demo: striped crop 2 GETs / 163,840 B; striped overview 2 GETs / 1,073,684 B; COG crop 2 GETs / 49,152 B; COG overview 1 GET / 16,384 B | `code/ch31/cloud_range_demo.py` output | Corrected |
| ch31:65, 115, 136, 160, 178, 193 | "6+ down to 1–2"; "5–15x"; "5–12 waits (200–600 ms)"; "3x–5x"; "< $50"; "32–128 fetches … 10–25 Gbps" | Unsourced figures | — | Softened to unquantified statements |
| ch31.bibtex | `and et al.` | Not valid BibTeX | — | `and others` |

## 3. Additions

| Where | What | Source (fetched) |
| :--- | :--- | :--- |
| ch29:29–37 | A paragraph stating which `random_access.parquet` columns are measured, which are estimated, which charge whole files, what `crop_256` really requests, and the `n` behind the small groups | `bench/probes/random_access.py`, `bench/codecs/*.py`, `bench/harness/runner.py` |
| ch29:199, 235 | GDAL COG defaults: overview resampling `CUBIC` for non-paletted rasters, `BLOCKSIZE=512`; the benchmark overrides both | `gdal.org/en/stable/drivers/raster/cog.html` (existing key `ch29_gdal_cog`) |
| ch29:178 | Four `bench:query` comments for the decode-speed numbers already quoted there | `bench_results.parquet` |
| ch30:78–80, 88 | `LTO-10` table row: 30 TB and 40 TB cartridges (75 / 100 TB at 2.5:1), 15,104 data tracks, no backward compatibility, no media optimization, up to 1,200 MB/s | `lto.org/lto-10/`, `lto.org/roadmap/` (new keys `ch30_lto10_spec`, `ch30_lto_roadmap`) |
| ch30:82 | SLDC / ECMA-321 as the LTO compression algorithm | new key `ch30_ecma_321` |
| ch31:30, 65 | GTiff interleave-inheritance rule; documented `GDAL_HTTP_MULTIRANGE` values | new keys `ch31_gdal_gtiff`, `ch31_gdal_config` |
| ch27, ch29, ch31 | Dated AWS list-price citations | new keys `ch27_aws_s3_pricing`, `ch29_aws_s3_pricing`, `ch31_aws_s3_pricing`, `ch31_aws_dt_pricing` |
| ch27:225 | `libwebp` has the lowest `cyclomatic_max` of the large libraries (55) and still produced CVE-2023-4863, so the metric orders a review but does not forecast CVEs | CSV; `lizard` |

## 4. Unverified (left in place)

- **ch27**: static-object and build-time figures ("< 50–150 KiB", "< 2 seconds", "< 100 KiB"); "30%–60% perceptual bitrate advantage"; the `0.099 bpp at >43–48 dB` figure imported from ch26 (not my batch); the claim that archival agencies favour low-complexity formats; "hundreds of FPGA slices" for CCSDS 121.0; the 50 LOC/hour audit rate (a stated assumption).
- **ch28**: `imagecodecs` exposes "60+" codecs; `SixLabors.ImageSharp` internals; the `> 1 TB/s` HBM and `> 100 GB/s` GPU figures; `16 KB–150 KB` static binary sizes; the WebAssembly 2.0 and WGSL bib years. The explanation offered for Go's and Rust's bounds-check behaviour is plausible but not isolated by the demo (now said so in the text).
- **ch29**: the object-storage `10–80 ms` TTFB range; `~100 IOPS` for HDDs; the ZSTD-22 remark in the cache section.
- **ch30**: LTO-9 media optimization "20–40 minutes, up to ~2 hours" (not on lto.org; vendor documents say so, not fetched); the `~180 MB/s` speed-matching floor (labelled as a model parameter); LTO-7 Type M details; H100 NVL `94 GB / ~3.9 TB/s`; NVMe "up to 64,000 queues", "8–16 NAND channels"; `128 B` GPU burst; the LTO roadmap page's own figures are inconsistent (1,200 MB/s alongside "3.6 terabytes per hour"), so the table says the compression basis is not stated.
- **ch31**: TLS handshake costs (`80–150 ms`, `60–120 ms`); PMTiles "≤ ~10,000 tiles fits in 16 KiB"; the `fsspec` parameter names; the HDF5 `~10 GETs per open` assumption in the cost case study (a stated scenario).
- **Mechanism not confirmed**: GDAL's docs say source interleaving is reused "unless the COMPRESS creation option is specified", yet with `COMPRESS=NONE` passed explicitly GDAL 3.13.2 still wrote band-sequential output. I reported the observed behaviour and quoted the documentation; I did not read the GDAL source to confirm that `NONE` is treated as "not specified".

## 5. Cross-batch

- **`bench/metrics/complexity.py` / `complexity_census.csv`** (benchmark owner):
  - `libpng` row includes `pngtest.c` (LOC and the 187 `cyclomatic_max`). The library's own peak is 113.
  - `libaec` row includes the `graec.c` CLI (`cyclomatic_max` 42 is its `main`; library peak 29). `pcodec` LOC includes `pco/src/tests/`.
  - `spec_pages` is 18 / 43 / 42; the RFC Editor says 17 / 45 / 46. `count_spec_pages` adds 1 when the text does not end with a form feed (RFC 1951 ends with form feed + newline) and falls back to lines/58 for unpaginated RFCs.
  - Any other chapter or appendix that quotes these values (Appendix B, ch36, ch39, ch41 are likely) should be checked for the same wording.
- **`bench/probes/random_access.py`**: sets `GDAL_HTTP_MULTIRANGE=SINGLE`, which is not a documented value (`SINGLE_GET`, `SERIAL`, `YES`).
- **`bench/codecs/wavelets_rs.py` / `base.py`**: `read_overview` reports whole-file `bytes_read` for JP2K and HTJ2K, and JP2K reports `pixels_decoded = arr.size`. The random-access suite therefore cannot show a progression-order effect, and no `jp2k_53_rpcl` row exists in `random_access.parquet`. Chapter 16 or any other chapter that cites the 10.14 / 40.56 / 162.24 values as an LRCP penalty has the same error.
- **`bench/harness/runner.py`**: the main-loop `crop_256` query uses `min(128, …)` windows while the name says 256. `random_access.parquet` multi-band `gtiff_*` rows show `chunk_shape` such as `(224, 256)` and `(64, 256)` (block height equal to band count), which the current adapter does not produce (it writes 256x256); the committed results appear to predate a change in `_build_options`.
- **`bench/codecs/tiff_gdal.py`**: `gtiff_none` is written band-sequential and all compressed `gtiff_*` variants pixel-interleaved, because no `INTERLEAVE` option is passed. Any chapter comparing `gtiff_none` with compressed GTiff on multi-band data (ch11, ch25, ch26) is comparing two layouts.
- **`figures/ch29/random_access_amp.svg`**: its right panel is fine; if any figure annotates JP2K `read_amp` as an LRCP effect, it needs the same correction.
- **`BIBLIOGRAPHY.bib`**: nine new keys from this batch are not in it yet, so `tools/check_citations.py --require-primary-links` reports them until `tools/build_bibliography.py` is run: `ch27_aws_s3_pricing`, `ch29_aws_s3_pricing`, `ch30_ecma_321`, `ch30_lto10_spec`, `ch30_lto_roadmap`, `ch31_gdal_gtiff`, `ch31_gdal_config`, `ch31_aws_s3_pricing`, `ch31_aws_dt_pricing`.

## 6. Checked and correct

- **ch27**: all 20 rows of @tbl-ch27-census against the CSV (LOC, avg/max `CCN`, deps, score); the ten skewness ratios; 1,000x+ LOC span; 354,432 combined AVIF+AV1 LOC; 142,726 libjxl+libtiff; QOI opcodes, hash, 14-byte header; WebP VP8L transform IDs (RFC 9649); McCabe 1976 citation and DOI; CVE-2023-4863 is libwebp Huffman table building; the demo's `NLOC = 38`, `ccn_max = 12`.
- **ch28**: all 12 rows of @tbl-ch28-lang-bench and the speedup column against `lang_comparison.parquet`; `run_id`; toolchain versions; demo output size 141,295 B and hash prefix; LOC and binary sizes; CVE-2022-3970 is libtiff; Turbo/SIMD register counts; Wuffs name and C transpilation; SHyLoC bib record; JEP 508 is JDK 25.
- **ch29**: every value in @tbl-ch29-summary and @tbl-ch29-full-matrix; 1,589 rows, 43 datasets, 21 codecs; the chunk-count formula, expected-tiles formula, 1/3 and 1/7 pyramid overheads; the 50 GiB case-study arithmetic (except the 200 MiB fix); decode speeds 118.74, 37.73, 494.47, 247.68 (HTJ2K lossless, n = 27), 2,432.40 MB/s; ZEP 2 empty-chunk sentinel and `index_location`; GDAL_CACHEMAX default 5%.
- **ch30**: LTO-8 and LTO-9 capacities and rates, 8,960 tracks; ECMA-319 is Ultrium-1; CCSDS 131.0-B-5 Turbo block lengths and rates; dB arithmetic (3.01, 6.02, 4.77, 12.04); memory-wall formula, 75 GB/s threshold, 66.7 GB/s result; the LTO worked example; `blosc2_lz4_shuffle` 2,413.9 MB/s and ratio 1.368; 2.80x and 2.82x thread scaling; Alted 2010, Lindstrom 2014, Bjørling 2021 bib records; ZBC/ZAC zone states; MRO (7,1/2)+RS safe-mode coding.
- **ch31**: 244 `/vsicurl/` rows; every value in @tbl-ch31-http; 226 x 40 ms = 9.04 s; 45x; the 68-byte shard index; PMTiles 127-byte header, 16,384-byte root-directory rule, Hilbert tile IDs, run-length entries; AWS "8 MB or 16 MB" byte-range guidance; S3 5,500 / 3,500 requests per second per prefix; the 100 TB case-study arithmetic at the stated rates; Azure `x-ms-range-get-content-md5` 4 MiB limit; `RangeCountingHTTPServer` sends `Connection: close`; demo Zarr v2 6 GETs vs. sharded 3.

## Tool results

- `.venv/bin/python tools/check_book.py`: OK, 59 files, 0 errors (chapter word counts 4,975–6,584).
- `.venv/bin/python tools/check_xrefs.py`: OK.
- `.venv/bin/python tools/check_bench_consistency.py`: OK, 228 assertions, 0 mismatches.
- `.venv/bin/pytest -q code/ch27 code/ch28 code/ch29 code/ch30 code/ch31`: 8 passed.
- `tools/check_citations.py --require-primary-links` (run without `--check-urls`): reports the nine new keys above as missing from `BIBLIOGRAPHY.bib`, plus other batches' new keys. Expected until the bibliography is rebuilt.
