# Fact-check review: batch03-ch13-16 (post-v1.0 pass)

Reviewer scratch directory: `/tmp/factcheck-batch03-ch13-16/` (fetched sources, not in the repo).
Local toolchain used for measurements: GDAL 3.13.2 (`osgeo`), `.venv/bin/python`, pandas.

## 1. Scope

Files reviewed and edited:

- `book/chapters/ch13-bilevel-palette-codecs.qmd` / `.bibtex`
- `book/chapters/ch14-libtiff-gdal-codecs.qmd` (`.bibtex` read, not changed)
- `book/chapters/ch15-block-transform-codecs.qmd` / `.bibtex`
- `book/chapters/ch16-wavelet-codecs.qmd` / `.bibtex`

How thoroughly:

- **Every benchmark number** in the four Benchmark Spotlight sections was recomputed from
  `bench/results/` with pandas. All quoted values reproduce; several were mislabelled
  (wrong aggregate scope, "matched" comparisons that are not matched, codecs listed that
  have no rows). Those labels were fixed.
- **All four companion scripts** were run and `pytest code/ch13..ch16` passes (10 tests).
  Every quoted script output matches (QOI 15-byte payload, PREDICTOR=3 trace and
  49,788/30,421/32,435 B, DCT trace and 4,151 to 3,384 B, PIZ/PXR24, 5/3 lifting,
  3,451/6,331 B).
- **Worked arithmetic** (QOI opcodes and hash, T.6 trace, Adam7, Paeth, 5/3 lifting, RCT,
  zig-zag, IJG scaling, B44 bit budget, carry example) was recomputed by hand.
- **GDAL options** were checked against the fetched `gtiff.html`, `cog.html`, and
  `jp2openjpeg.html` and against the local driver metadata
  (`DMD_CREATIONOPTIONLIST`); `DISCARD_LSB`, `PREDICTOR=2` on float, `NBITS=16`, and
  `PREDICTOR` with `LZMA` were tested by writing files with GDAL 3.13.2.
- **Primary sources fetched**: libtiff `tiff.h`, `tif_pixarlog.c`, `tif_luv.c`,
  `tif_predict.c`; zstd `clevels.h`; OpenJPEG `j2k.h`, README, CHANGELOG; libjxl
  `cjxl_main.cc`; OpenEXR technical introduction and news; RFC 6386; W3C PNG 3; GIF89a;
  WebP lossless spec and overview; qoiformat.org and its benchmark page; NVD records for
  all nine CVEs; Google Patents for the three patents; ITU-T landing pages for eleven
  Recommendations; Library of Congress format pages; the HTJ2K white paper; the
  LizardTech MG4 white paper.
- **Only skimmed, not verified line by line**: the codec-internals prose that has no
  number attached (JBIG2 region types, VP8L transform details beyond the spec constants,
  AV1 tool list, JPEG XL VarDCT/Modular internals, JPEG XR transform description, FBCOT
  stream layout beyond what the HTJ2K white paper states). These read as correct to me
  but I did not open the normative text for each sentence. The ITU/ISO standards
  themselves are paywalled or bot-gated, so facts about them rest on the landing pages
  and on upstream implementations.

## 2. Changes made

Line numbers are for the files as they stand after editing.

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch13:17, 172, 225 | QOI costs "roughly ~5%–15%" in file size vs. PNG | Not supported by the cited spec PDF; the author's own benchmark shows a larger average gap | `https://qoiformat.org/benchmark/` grand total: libpng 398 kB, qoi 463 kB (+16%); per-category ratio 0.94 to 1.67 | "about 16% larger than libpng averaged over the author's 2,879-image benchmark, from 6% smaller to 67% larger by category", labelled Literature-Synthesized, new cite `ch13_qoi_benchmark` |
| ch13:43 | "three key steps" | The list has four items | Count | "four key steps" |
| ch13:80 | JBIG template "covering 2 pixels to the left on the current line and 8 pixels across the two lines above" | Describes only the three-line template; the two-line template (4 + 6) is the other standard choice | JBIG-KIT `libjbig/jbig.c` (fetched from the `ImageMagick/jbig` mirror): two-line context masks `0x3f0` (6 pixels above) + `0x00f` (4 on the current line); three-line masks `0x380` + `0x07c` (3 + 5 above) + `0x003` (2 current). The T.82 text itself was not accessible | Names both templates |
| ch13:151 | WebP lossless "routinely achieves 20%–35% smaller files than PNG"; `TIFFTAG_WEBP_LOSSLESS_EXACT` "warns callers" | Range was uncited; the tag does not warn, it controls preservation and defaults to preserve | `https://developers.google.com/speed/webp` ("26% smaller in size compared to PNGs"); libtiff `tiff.h` comment on tag 65571 | "Google reports 26% smaller"; pseudo-tag defaults to 1 (preserve RGB under alpha=0), 0 lets the encoder change them; new cite `ch13_webp_overview` |
| ch13:182 | Phase 3 "evaluates PackBits, CCITT3/CCITT4, JBIG2, GIF, PNG (filters 0..4 & adaptive)" | No `jbig`/`jbig2` rows and no adaptive-filter or palette PNG rows exist in `bench_results.parquet` | `sorted(b.codec.unique())`; adapters exist in `bench/codecs/image_codecs.py` but produced no rows | Lists what ran; states JBIG/JBIG2, adaptive PNG and indexed PNG were not benchmarked; notes n per domain and that CCITT4 ran on one dataset |
| ch13:184–188 | Column "Key Failure / Trap Observed"; maps cell "PNG Paeth expanding palette indices; GIF LZW penalty" | Presented as observed, but the benchmark has no palette PNG, and on these RGB maps Paeth wins on two of three datasets | `png_filter4` vs `png_filter0`: nautical 369.30 vs 132.93; topo 43.33 vs 45.77; weather 103.93 vs 80.82 | Header now says measured only where a number is given; maps cell replaced by the measured filter comparison with four new `bench:query` comments; JBIG2 cell marked not benchmarked |
| ch14:98 | LZW "Historically the GDAL COG default" | Imprecise: it is the current default, and only since 3.4 | `cog.html`: "Defaults to LZW starting with GDAL 3.4 (default in previous version is NONE)" | States that |
| ch14:100 | zstd "implemented in `meta/zstd`" | Repository is `facebook/zstd` (as the bibtex URL already says) | `https://github.com/facebook/zstd` | `facebook/zstd` |
| ch14:125 | PIXARLOG maps "1.0 to code 2048", "~0.5% relative step" | 2048 is the 12BITPICIO output scale, not the 11-bit token; the token for 1.0 is 1250 and the nominal ratio is 1.004 | libtiff `tif_pixarlog.c`: `#define ONE 1250`, `#define RATIO 1.004`, `SCALE12 2048.0f`, header comment "lossless for 8-bit values, slightly lossy for the other bit depths" | Corrected constants; adds that it is lossless only for 8-bit input |
| ch14:126 | `SGILOGENCODE_RANDITHER=1` "adds optional random dithering" | Dithering is the default for SGILOG24 | `tif_luv.c` header: default NODITHER for SGILOG, RANDITHER for SGILOG24 | States both defaults |
| ch14:133 | In GDAL, PREDICTOR=3 handles "16/24/32/64-bit" floats | GDAL documents 16, 32, 64 only; 24-bit is a libtiff-only case | `gtiff.html`: "PREDICTOR=3 is only supported for 16, 32 and 64 bit floating-point data"; `tif_predict.c` accepts 16/24/32/64 | "16/32/64-bit (libtiff itself also accepts 24-bit)" |
| ch14:135 | DISCARD_LSB error is always within `[-7, +8]` for k=4 on uint16 | Not true near the top of the integer range | Local GDAL 3.13.2 test over all uint16 values: error range −15..+8; 65535 becomes 65520. float32 k=8 confirmed −127..+128 | Adds the overflow exception; adds that GDAL ignores `PREDICTOR` with `COMPRESS=LZMA` (tested: no PREDICTOR in IMAGE_STRUCTURE; doc lists LZW/DEFLATE/ZSTD only) |
| ch14:184 | Phase 3 "benchmarks every libtiff and GDAL GTiff/COG configuration (... zlib vs libdeflate ... PIXARLOG, SGILOG, PREDICTOR=1/2/3, DISCARD_LSB ...)" | No rows for PIXARLOG, SGILOG, any predictor variant, DISCARD_LSB, or a zlib/libdeflate split; 4-thread rows exist for 14 codecs only | `b.codec.unique()`, `b.mode_cfg.unique()` for `gtiff_*`, `b[b.threads==4].codec.unique()` | Lists what ran; says all lossless GTiff rows use PREDICTOR=1 and that predictor gains in the chapter are from the companion script and literature; notes the round-trip test does cover predictors, DISCARD_LSB and PIXARLOG |
| ch14:189 | "`JPEG-LS` reaches 19.23x overall" | 19.23 is the lossless-only median over 15 uint8/uint16 datasets, a different set from the int16 row it sits in; all `jpegls` rows give 14.46 | `b1[(codec=='jpegls') & lossless].ratio.median()` = 19.229, n=15 | Relabelled; new `bench:query` |
| ch15:6, 46, 132, 172, 196 | PXR24 "truncates" float32 to 24 bits | Upstream says rounding, and the measured error agrees (max_ulp = 128, half of 256) | OpenEXR Technical Introduction: "reducing 32-bit floating-point data to 24 bits by rounding ... relative error ... about 3×10⁻⁵"; `distortion_results.parquet` max_ulp 128 | "rounds"; adds the 3×10⁻⁵ figure |
| ch15:89 | WebP lossy "cuts file sizes ~25%–35%" | Uncited; Google's figure is 25–34% at equal SSIM | `https://developers.google.com/speed/webp` | "25%–34% smaller at equivalent SSIM", new cite `ch15_webp_overview` |
| ch15:121 | `effort` "(1..9, default 7 ... 8–9 run exhaustive ...)" | Current `cjxl` range is 1..10 | libjxl `tools/cjxl_main.cc`: "Encoder effort, range: 1 .. 10, default = 7" | "1..10 in current cjxl"; adds GDAL `JXL_EFFORT` 1–9 default 5 |
| ch15:125 | OpenEXR "offers twelve built-in compression strategies" | Current OpenEXR documents fourteen | OpenEXR Technical Introduction lists PIZ, ZIPS, ZIP, RLE, PXR24, B44, B44A, DWAA, DWAB, HTJ2K256, HTJ2K32, LJ2K, ZSTD (+ none); news page: HTJ2K in 3.4.0 (5 Sep 2025), ZSTD and LJ2K in 3.5.0 (21 Sep 2026) | Count and version history corrected; two table rows added |
| ch15:151 | Benchmark covers "radiosity, game framebuffers" | Only three CGI datasets exist | `b1[b1.domain=='09_rendered_cgi'].dataset_id.unique()` | "Gouraud, Phong, and ray-traced HDR"; adds that headline figures are per-codec medians, not rate-matched |
| ch15:155 | "AVIF (0.099 bpp, 48.72 dB, n=22) & JPEG XL VarDCT (0.343 bpp, 49.51 dB) ≫ JPEG-1" under "Natural Ortho / Photos"; "FLIP = 0.181 vs. AVIF 0.140 at matched visual targets" | The first are corpus-wide medians over different datasets and settings; the second compares the same nominal quality=75 at 0.267 vs 0.449 bpp, so it is not matched | pandas on `distortion_results.parquet` (avif n=22 over 13 datasets, jxl_vardct n=77 over 20, jpeg1_420 n=36 median 0.298 bpp / 38.01 dB) | Relabelled, adds jpeg1_420 medians and both bitrates; three new `bench:query` comments |
| ch15:157 | "`exr_piz` (1.107x), `jxl_modular` (9.08x)" under "Rendered CGI / HDR Floats"; "breaks DEM slopes (23.61 deg)" | 9.08x is the all-dtype median (uint8-dominated); on float32 it is 1.369x. 23.61 is the mean of two DEM datasets (8.70, 38.52) | pandas: `jxl_modular` float32 median 1.3688 (n=6); `exr_piz` n=8 | Scope stated for each number; new `bench:query` |
| ch15 bibtex | RFC 6386 authors "Bankoski, Wilkins, Xu" | Three of six authors missing | `https://www.rfc-editor.org/rfc/rfc6386.txt` header and Authors' Addresses | Bankoski, Koleszar, Quillio, Salonen, Wilkins, Xu |
| ch16:161 | FBCOT = "Fast Block Coder with Optimized Truncation" | Expansion is "Fast Block Coding ..." | HTJ2K white paper section 1 | Corrected |
| ch16:175, 222 | HTJ2K is "roughly 5%–7%" larger than Part 1 | The standard's authors say 6%–10% | `https://htj2k.com/wp-content/uploads/white-paper.pdf`: "modest reduction in compression efficiency (typically 6% to 10%)" | "typically 6%–10%", new cite `ch16_htj2k_whitepaper` |
| ch16:189 | OpenJPEG "Full Part 1/2 (C)" | Overstates Part 2 coverage | OpenJPEG `j2k.h` defines only the MCT/MCC/MCO/CBD Part 2 markers | "Part 1 plus selected Part 2 features such as MCT" |
| ch16:191 | Grok "AGPLv3 / commercial", "Multi-threaded SIMD + optional GPU acceleration" | README mentions neither a commercial licence nor GPU acceleration | Grok `README.md` fetched from the repository | "AGPLv3"; multi-threaded, TLM+PLT random access, GDAL integration per README |
| ch16:200 | ECW "(1998/1999)"; "ECW v3 (2013) added 16-bit radiometry, multispectral support, and alpha channels" | v2 already had multiband and opacity; v3 added 16-bit, statistics, RPC/metadata boxes, NULL blocks | LOC `fdd000648` | Corrected feature split; v1 late 1998, v2 1999, v3 by Intergraph 2013; licence sentence aligned with LOC wording |
| ch16:201 | MrSID "MG2 (1998) carried a 2 GB file limit ...; MG3 lifted the 2 GB ceiling and improved AOI cropping" | No 2 GB limit found in any fetched source | LizardTech 2010 white paper (archived) "Differences among the MG2, MG3, and MG4 Formats"; LOC `fdd000031`, `fdd000184` | MG2 (1998) lossy-only; MG3 (2002) added lossless, composite files, optimization; MG4 as before; LANL prototype dated 1992 |
| ch16:224 | "switching LRCP to RLCP/RPCL eliminates 10.14x–40.56x overview read amplification" | `random_access.parquet` has no RPCL/RLCP JPEG 2000 rows; only `jp2k_53_lrcp` on one dataset, and it reads the whole file | `r[r.codec=='jp2k_53_lrcp']`: bytes_read constant 1,993,629 for all overview levels | Says exactly that; also gives n for the 247.7 vs 37.7 MB/s comparison (27 vs 23 datasets) |
| ch16 bibtex | `ch16_loc_ecw` url `fdd000284`; `ch16_loc_mrsid` url `fdd000178` | Both URLs point at other formats | `fdd000284` title is "ESRI ArcInfo Coverage"; `fdd000178` is "Digital Moving-Picture Exchange (DPX), Version 2.0" | `fdd000648` (ECW) and `fdd000184` (MrSID Generation 3), titles and years updated |
| ch16 bibtex | `ch16_itu_t810` year 2007 | ITU-T T.810 was approved 05/2006 (2007 is the ISO/IEC edition) | `https://www.itu.int/rec/T-REC-T.810/en` | 2006 |

## 3. Additions

- **ch14:198**: the COG driver's default overview resampling is `CUBIC` for everything
  except paletted rasters, so an unpaletted categorical grid gets cubic overviews unless
  overridden. Source: `https://gdal.org/en/stable/drivers/raster/cog.html`
  (`OVERVIEW_RESAMPLING`).
- **ch14:135**: `PREDICTOR` is ignored with `COMPRESS=LZMA` (GDAL doc plus local test).
- **ch15:121**: GDAL `JXL_EFFORT` range and default. Source: `gtiff.html`; new bibtex
  `ch15_gdal_gtiff`.
- **ch15:135–137**: OpenEXR `LJ2K` and `ZSTD` table rows. Sources: OpenEXR Technical
  Introduction and news page; new bibtex `ch15_openexr_news`.
- **ch16:189**: the OpenJPEG README, as fetched from `uclouvain/openjpeg` master during
  this review, opens with "This repository should be considered unmaintained." I added
  one clause saying so, dated December 2026. **Please confirm you want this in the
  book**; see "needs a decision" below.
- **ch16:232**: minimum versions for the JP2OpenJPEG marker options (`PLT`: GDAL 3.1.1
  and OpenJPEG 2.4.0; `TLM`: GDAL 3.4.0 and OpenJPEG 2.5.0). Source:
  `jp2openjpeg.html`.
- New bibtex entries: `ch13_qoi_benchmark`, `ch13_webp_overview`, `ch15_webp_overview`,
  `ch15_gdal_gtiff`, `ch15_openexr_news`, `ch16_htj2k_whitepaper`, `ch16_lizardtech_mg4`.
  Each URL was fetched with HTTP 200 during this task.

## 4. Unverified

Left in place; I could not confirm these from a primary source.

- **ch13:80** JBIG "deterministic `3×3` downsampling rules" and "`PRES` layers". T.82's
  resolution reduction uses a table over a larger neighbourhood as far as I recall; the
  Recommendation text was not accessible.
- **ch13:15, 81, 87** JBIG2 "2×–5×" smaller than Group 4, cited to T.88 itself, which is
  a format specification and unlikely to make that claim. Also ch13:80 "JBIG beats T.6
  by 20%–50%" and ch13:74 Group 4 "15×–40×". No source given for any of them.
- **ch13:131** Adam7 "typically costs 10%–25% worse compression".
- **ch13:167** PNG designed "in weeks". The first draft to frozen spec took about two
  months by my recollection of the PNG history; not fetched.
- **ch14:99** libdeflate "2×–4×" faster for both compression and decompression.
- **ch14:147** "Originally implemented by Pen-Shu Yeh and the University of New Mexico as
  SZIP". A web search summary attributes the algorithm to Rice (JPL) and Yeh and Miller
  (NASA GSFC) and the SZIP implementation to UNM; I did not reach a primary source, so I
  did not reword it. The "> 500 MB/s per core" figure for libaec is also unsourced, and
  the bench has `ccsds121_aec`/`szip_aec` rows that could replace it.
- **ch14:104** Adobe Photoshop TIFF Technical Notes (2002) and Technical Note 3 (2005):
  dates agree with a search summary (22 March 2002, 8 April 2005) but the documents were
  not fetched.
- **ch15:71–73** mozjpeg/jpegli "10%–18%", "3%–6%", "5%–10%" savings; **ch15:64**
  progressive "3%–8%" smaller.
- **ch15:40, 97, 117** JPEG XL lossless JPEG recompression "~16%–22%": matches the JPEG
  XL white paper per a search summary; the PDF download failed.
- **ch15:116** JPEG XL Modular "beating PNG by 30%–45%".
- **ch15 bibtex `ch15_iso_18181_1`**: `https://www.iso.org/standard/85424.html` returns a
  bot challenge (HTTP 403, "Just a moment..."), so I could not confirm that this ID is
  ISO/IEC 18181-1:2024. I did not try to get past it.
- **ch16:200** ECW's transform "designed to stay inside L1/L2 CPU caches".
- **ch16:219–220** the representative timing ranges (my single run gave 10.6/1.9 ms and
  4.4/0.6 ms, inside the quoted ranges; they are machine-dependent by nature).
- **ch16:189** OpenJPEG "shipped inside ... browsers".

## 5. Cross-batch

- `BIBLIOGRAPHY.bib` needs regenerating (`tools/build_bibliography.py`, which I was told
  not to run). Until then `tools/check_citations.py --require-primary-links` reports my
  seven new keys as missing, alongside about fifty from other batches.
- Chapter 39 (Xerox/JBIG2) and Appendix A/G are referenced from these chapters for the
  patent dates. The three dates used here are confirmed on Google Patents: US4558302A
  filed 1983-06-20, expired 2003-06-20; US4905297A filed 1988-11-18, expired 2008-11-18;
  US6778709B1 filed 1999-03-12, expired 2019-03-12. Worth checking the appendices carry
  the same dates.
- If other chapters cite the Library of Congress ECW or MrSID pages, they may carry the
  same wrong `fdd000284` / `fdd000178` URLs.
- `bench/`: `random_access.parquet` has no `jp2k_53_rpcl` or `jp2k_97_rlcp` rows, and the
  JPEG 2000 adapter reads the whole file for overview queries. Chapters 29 and 31 may
  make the same "RPCL eliminates read amplification" claim as a measurement.
- `bench/`: JBIG, JBIG2, PIXARLOG, SGILOG, predictor variants and DISCARD_LSB have
  adapters or options but no rows in the Phase 3 results. Any other chapter that says
  they were benchmarked has the same problem.

## 6. Checked and correct

- **QOI trace** (ch13): all 15 payload bytes, hash 4685 mod 64 = 13, run cap 62, 200-pixel
  run = 3×`0xFD` + `0xCD`, 37-byte total. Script output and hand calculation.
- **CCITT codes** (ch13): pass `0001`, horizontal `001`, V0 `1`, VR1–3 / VL1–3 codewords,
  EOL, EOFB; the T.6 hand trace. From T.4/T.6 tables as implemented in libtiff.
- **PackBits** semantics and TIFF code 32773; **GIF89a** LZW parameters and dates (spec
  dated 31 July 1990; "87a" May 1987, "89a" July 1989).
- **PNG**: signature, filter definitions, Paeth tie order, Adam7 pass table and fractions,
  Third Edition is a W3C Recommendation of 24 June 2025 with APNG/cICP/mDCV/cLLI.
- **WebP lossless**: signature `0x2F`, four transforms, 14 predictors, 120-entry distance
  map, colour-cache hash constant `0x1e35a7bd`, five prefix codes, 14-bit dimensions.
- **LZW patent** US4558302A: expiry 20 June 2003.
- **CVEs** (NVD API): CVE-2021-30860, CVE-2023-4863, CVE-2022-3970, CVE-2023-40745,
  CVE-2023-6228, CVE-2024-11403, CVE-2024-11498, CVE-2021-3575, CVE-2020-27845. Each
  description matches the prose.
- **TIFF/BigTIFF layout** (ch14): header and IFD entry sizes, types 16/17/18.
- **Compression code table** (ch14, @tbl-ch14-tiff-tags): every value against `tiff.h`,
  including 50000/50001/50002/52546, tag 347, 50674, pseudo-tags 65565–65567, 65549,
  65558, `LERC_VERSION_2_4 = 4`.
- **GDAL GTiff/COG options** (ch14): `BIGTIFF=IF_NEEDED` default and its "no effect when
  using a compression" behaviour, `IF_SAFER`; `PREDICTOR` default 1; `ZLEVEL` 1–9/12
  default 6; `ZSTD_LEVEL` 1–22 default 9; `LZMA_PRESET` 0–9 default 6; `TILED`,
  `BLOCKXSIZE=256`; strip height "8K or less"; `SPARSE_OK`; `NBITS` ranges and
  `NBITS=16` half float (tested); `JPEGTABLESMODE` default 1; COG `BLOCKSIZE=512` with
  `min='128'` in the driver metadata; COG `LEVEL`, `OVERVIEW_COMPRESS`,
  `PREDICTOR=YES/NO/STANDARD/FLOATING_POINT`; `MAX_Z_ERROR_OVERVIEW` (3.8);
  `INTERLEAVE=TILE` COG-only since 3.11; COG file layout; `ENDIANNESS`.
  `PREDICTOR=2` on float32 is accepted and lossless (tested).
- **zstd strategy-by-level table** (ch14): matches `clevels.h` for inputs over 256 KB.
- **LogLuv**: formula, 38 orders of magnitude, 10+14-bit 24-bit layout (`tif_luv.c`).
- **JPEG-LS**: MED predictor, gradients, default thresholds, 365 contexts, DICOM UIDs;
  T.87 is 06/1998.
- **JPEG** (ch15): marker codes, SOF modes, seven lossless predictors, IJG quality
  scaling, JFIF colour matrix, zig-zag order and the worked block.
- **OpenEXR**: chunk sizes per method, B44 14-byte block, DWA default level 45.
- **JPEG 2000** (ch16): all marker codes against OpenJPEG `j2k.h`; 9/7 lifting constants;
  RCT/ICT; 19 MQ contexts; code-block size bound; OpenJPEG 2.5.0 release date
  (2022-05-13); T.800/T.801/T.814/T.810 pairings and T.814 (06/2019).
- **Patents** in the ch16 historical note: both expiry years confirmed.
- **JP2OpenJPEG recipes**: `REVERSIBLE`, `QUALITY` (comma list allowed), `PROGRESSION`
  values, 1024 default tiles.
- **NITF**: `IC` codes NC/C3/M3/C4/C8, NPJE/EPJE profiles, J2KLRA (GDAL NITF doc).
- Terminology: "lidar" is lower case throughout; no hydrology/hydrography misuse in
  these four chapters.

## Tool results

- `.venv/bin/python tools/check_book.py`: OK, 59 files, 0 errors. Prose words: ch13
  4,418; ch14 4,505; ch15 4,350; ch16 4,417.
- `.venv/bin/python tools/check_xrefs.py`: OK.
- `.venv/bin/python tools/check_bench_consistency.py`: OK, 215 assertions, 0 mismatches
  (nine of them new in this batch).
- `.venv/bin/pytest code/ch13 code/ch14 code/ch15 code/ch16`: 10 passed.
- `tools/check_citations.py --require-primary-links` (without `--check-urls`): fails only
  on keys missing from the not-yet-regenerated `BIBLIOGRAPHY.bib`.
- No `(verify)` tokens in the four chapters. No git state was changed.
