# Fact-check review: batch08-ch37-41 (post-v1.0)

Reviewer run: 2026-12-16 (UTC). Scratch files: `/tmp/factcheck-batch08-ch37-41/`.

## 1. Scope

Files reviewed and edited:

- `book/chapters/ch37-lineage-forensics.qmd` + `.bibtex`
- `book/chapters/ch38-steganography-watermarking.qmd` + `.bibtex`
- `book/chapters/ch39-failures-preservation-patents.qmd` + `.bibtex`
- `book/chapters/ch40-algorithm-selection-guide.qmd` (`.bibtex` checked, not changed)
- `book/chapters/ch41-economics-migration.qmd` + `.bibtex`

How thoroughly:

- **Read in full**: all five chapters and all five `.bibtex` files.
- **Recomputed**: every number in chapter 37 from `bench/results/forensics_summary.json`; every benchmark number in chapter 40 that I could map to `bench_results.parquet`, `distortion_results.parquet`, `random_access.parquet`, `corruption_matrix.parquet`, `complexity_census.csv`, or `hvs_science_correlations.csv`; all arithmetic in chapters 38, 39, and 41.
- **Ran**: the `code/ch37` to `code/ch41` scripts and their tests (15 tests pass); outputs match the quoted text except where noted below.
- **Fetched primary records**: all 11 Google Patents records in chapter 39; Crossref for 16 DOIs; Kriesel's blog; BSI TR-03138 v1.4.1 PDF; C2PA 2.1 specification and Soft Binding API; STAC projection/raster/processing/file extension READMEs; LoC RFS still-image page, sustainability-factors page, and PDF/A-2 page; CCSDS 650.0-M-2 and M-3; lto.org LTO-8 and LTO-9 pages; AWS price list offer files and S3 storage-class documentation; MITRE CVE records; `zstd` `clevels.h`; RFC 1951 text; the archived 1999 burnallgifs.org page; libpng PNG history; IJG README.
- **Only skimmed / not independently verified**: chapter 40's numbers that are quoted from other chapters' companion scripts rather than `bench/results/` (`41.67 GB/s`, `0.265 GB/s`, `0.55` warp efficiency, `1,300–2,600 pJ`, `128,883x`). I confirmed only that they match the text of chapters 33, 34, and 36. Chapter 40's recommendations were compared against chapter 12 (hydrography), 16, 29, 31, 35, and 39; I did not re-read chapters 13 to 26 end to end.
- **Not checked**: URL liveness for every pre-existing `.bibtex` entry (I checked 14 of them by GET, all 200; `--check-urls` was not run, as instructed).

## 2. Changes made

Line numbers are those of the file before this pass (`git diff -U0`).

### Chapter 37

| file:line | Original claim | What was wrong | Evidence | New text |
| :--- | :--- | :--- | :--- | :--- |
| ch37:27 | Demo single-pass control is "`Q=95` low periodicity score" | The script's control is `Q=90`; no scores were given | `code/ch37/forensics_lineage_demo.py` output: `single=90.0 ... periodicity: single=2.73, double=21.30`; threshold `3.2` in `bench/probes/forensics.py:245` | Control `Q=90`, score `2.73`, below the `3.2` threshold; double score `21.30` |
| ch37:49 | STAC tags `proj:epsg`, `raster:bands` | `proj:epsg` was deprecated in projection extension v1.2.0 and removed in v2.0.0; the current raster extension describes bands under `bands` | `https://raw.githubusercontent.com/stac-extensions/projection/main/README.md` ("has been removed in v2.0.0"); raster README has no `raster:bands` | `proj:code` (with the removal note and a new citation), per-band `raster:*` fields in `bands` |
| ch37:63 | JPEG 2000 dead-zone peaks at `±mΔ` | Inconsistent with line 164 of the same chapter, which gives reconstruction points `±(k+0.5)Δ` | Internal consistency; mid-point reconstruction of a dead-zone quantizer | "reconstruction peaks near `±(m + 0.5)Δ`" |
| ch37:82 | `example_grid` arrays carry "subnormal zeros"; the gate `min_tz > 0` is "as in `code/ch37/...`" | The counter counts nonzero subnormals (`bench/probes/forensics.py:404-405`); the chapter 37 script imports the same detector and adds no gate | Source read | "subnormal values"; states that a production gate should require `min_tz > 0` and that the BitRound demo meets it with `min_tz = 13` |
| ch37:121 | Raw noise gives `aligned_fraction ≈ 0.1` within tolerance `0.05` | The probe's tolerance is `0.03`, so uniform remainders give about `0.06` | `bench/probes/forensics.py` (`res < 0.03`); `forensics_summary.json` `noise_gaussian_float32` `aligned_fraction = 0.0593` | `≈ 0.06` within tolerance `0.03`, with the measured `0.059` |
| ch37:139 | C2PA uses `APP11` segments "in JPEG/J2K" | The C2PA 2.1 embeddable-format list has JPEG 1, JPEG XT, JPEG XL and others, not JPEG 2000 | C2PA 2.1 spec, section 3.4 | "in JPEG" |
| ch37:139 (item 2) | Action `c2pa.color_adjustments` | Marked `[DEPRECATED]` in v2.1; replaced by `c2pa.adjustedColor` | C2PA 2.1 spec actions table | `c2pa.adjustedColor`, with a note on the deprecated name |
| ch37:150 | Look for `periodicity_score >> 2.0` | The detector threshold is `3.2` (or `2.3` with a secondary comb); the script's clean control scores `2.73` | `bench/probes/forensics.py:245` | "above the probe's `3.2` threshold" |
| ch37:154 | `trailing_zero_bits_min >= 4` "proves prior bitwise truncation" | The chapter's own table shows integer photon counts stored as `float32` reading `min_tz = 8` with no truncation | `forensics_summary.json` `astro_optical_poisson_float32` | "points to prior bitwise truncation ... or to integer-valued data stored as floats" |
| ch37:166 | Chroma upsampling periodicity "at spatial Nyquist frequency `π/2`" | A period of 2 pixels is `π` rad/sample, which is the Nyquist frequency | Arithmetic | "period of `2` pixels, i.e. at the Nyquist frequency `π` rad/sample" |
| ch37:176 | Audit runs in "`< 5 ms` per 100-megapixel slice" | Not in `bench/results/` or any script output, and false for the shipped detector | Timed here: `detect_mantissa_truncation` on a `10000 x 10000` `float32` array took `1.47 s`; a bare `bitwise_or.reduce` took `16 ms` | Number removed ("in one vectorized pass over the array") |
| ch37:183 | Header parse "takes under `50 microseconds`" | Unsourced timing presented as fact | Timed here: `extract_jpeg_qtables` averaged `64 µs` on a 512 x 512 JPEG | Number removed ("needs only a marker scan") |
| ch37:218 | "A `10 m` Sentinel-2 elevation tile" | Sentinel-2 is an optical imager and does not produce elevation | Domain fact | "A `10 m` elevation tile" |

### Chapter 38

| file:line | Original claim | What was wrong | Evidence | New text |
| :--- | :--- | :--- | :--- | :--- |
| ch38:111 | JSteg pairs `2 <-> 3`, `-2 <-> -3`, excluding `0` and `1`/`-1` | JSteg skips only `0` and `1`; LSB flipping in two's complement pairs `-2` with `-1`, not with `-3` | Provos & Honeyman 2003 (already cited; from memory of its JSteg pseudo-code, DOI confirmed via Crossref but full text not re-read) | "skipping only the values `0` and `1` (two's-complement pairs `2 <-> 3` and `-2 <-> -1`)" |
| ch38:114 | Calibration attack cited to Westfeld 2001 | Westfeld's paper introduces F5; the cropping-by-4-pixels calibration attack is Fridrich, Goljan, Hogea 2002 | Crossref `10.1007/3-540-36415-3_20`: "Steganalysis of JPEG Images: Breaking the F5 Algorithm", pp. 310-323 | Citation changed to new `ch38_fridrich2002f5` |
| ch38:136 | SRM truncation threshold `T ∈ {2, 3}` | SRM uses `T = 2` (`(2T+1)^4 = 625` bins per fourth-order co-occurrence) | Fridrich & Kodovský 2012 (cited; from memory, see Unverified) | `T = 2` |
| ch38:143 | F5 walkthrough maps LSBs by `\|c\| mod 2` with no caveat | F5 inverts the mapping for negative coefficients | Westfeld 2001 (cited; from memory) | Parenthetical added saying the walkthrough is a simplification |
| ch38:151 | QIM embedding MSE `≈ Δ²/12` | With cosets `2ΔZ` and `2ΔZ + Δ` as defined in the same sentence, each quantizer has step `2Δ`, so MSE is `(2Δ)²/12 = Δ²/3` | Arithmetic | `Δ²/3`, with the reason |
| ch38:152 | `/matches/byBinding` attributed to the C2PA 2.1 specification | The string does not occur in the 2.1 specification; it is defined in the separate Soft Binding Resolution API document | `https://spec.c2pa.org/specifications/specifications/2.1/softbinding/Decoupled.html` (OpenAPI path `/matches/byBinding`) | Cites new `ch38_c2pa_softbinding_api` |
| ch38:188 | "multi-ingredient manifest (`c2pa.watermarked`)" | `c2pa.watermarked` is an action, added in v2.1, not a manifest type | C2PA 2.1 spec version history: "Added a new c2pa.watermarked action" | "signs a new manifest ... that records a `c2pa.watermarked` action and references the original signed asset as its parent ingredient" |

### Chapter 39

| file:line | Original claim | What was wrong | Evidence | New text |
| :--- | :--- | :--- | :--- | :--- |
| ch39:92 | Xerox swaps `6 <-> 8`, `5 <-> 3` | Kriesel's page documents `6 -> 8`; I could not find `5 <-> 3` there | `dkriesel.com/en/blog/2013/0802_...` | "`6 <-> 8` and other look-alike digits" |
| ch39:92, 104 | BSI TR-03138 "prohibited lossy symbol matching"; mitigation "require lossless JBIG2 refinement" | TR-03138 v1.4.1 bans "Symbol Coding" outright and says even a correct implementation cannot give the required legal certainty. That covers lossless soft pattern matching too. The claim was also uncited | BSI TR-03138 v1.4.1 (23.04.2020), section 4.2.6 and footnotes 27-28, fetched PDF | States the actual rule, cites new `ch39_bsi_tr03138`; mitigation now lists generic-region or lossless-refinement JBIG2, CCITT4, or PNG |
| ch39:92, 104 | "`PDF/A-2` permits `JBIG2` [@ch39_loc_pdfa2]" | The cited LoC page does not mention JBIG2 | LoC fdd000319 page text (0 occurrences of "JBIG") | Reworded to "does not itself exclude `JBIG2`"; see Unverified |
| ch39:102 | Discovery "In July–August 2013"; Xerox's **default "Normal"** profile enabled lossy PM&S | The factory default was "higher". Xerox first blamed "normal"; Kriesel reproduced the fault at "higher" on 9 August, all three modes were reported affected on 11 August, and Xerox confirmed on 12 August | Kriesel timeline on the cited page | Dated 24 July (found) and 2 August (published); "The scan-to-PDF path used lossy JBIG2 ..." |
| ch39:102 | Substitutions were non-deterministic across scans | True only for one of the two machines Kriesel tested | Kriesel: "WorkCentre 7535 always produced the same errors ... 7556 randomly produced different numbers" | States both; marks the skew explanation as the likely mechanism |
| ch39:104 | Xerox "responded first with a firmware update defaulting 'Normal' scanning away from lossy PM&S" | Wrong sequence and wrong fix | Kriesel timeline: 6-7 Aug statements, 12 Aug confirmation of an eight-year-old bug across all modes, 19-22 Aug patch with "pattern matching completely eliminated" | Sequence rewritten with those dates |
| ch39:138 | "LoC consistently ranks TIFF, PNG, lossless JPEG 2000, JPEG-LS, GeoTIFF/COG, HDF5/NetCDF-4, FITS, and FFV1 ahead of ECW, MrSID" | The RFS still-image list is TIFF, JPEG2000, PNG, JPEG/JFIF, PSD, JPX, DNG, raw, GIF. JPEG-LS is not on it and no such ranking is published | `loc.gov/preservation/resources/rfs/stillimg.html` | RFS list stated as fetched; the ranking is now attributed to this book's application of the seven factors |
| ch39:244 | Takeaway 4: "OAIS, LoC RFS, and NARA favor ... JPEG-LS ..." | Same over-attribution | Same | Reworded to the criteria favouring open multi-decoder formats |
| ch39:162, 177 | "1994–1995 Unisys GIF royalty demand sparked 'Burn All GIFs'"; developers "launched the 'Burn All GIFs' campaign and drafted PNG within months" | Burn All GIFs Day was Friday 5 November 1999, a response to Unisys demanding fees from web sites. The first PNG draft was posted 4 January 1995 after the 28 December 1994 announcement | Archived `burnallgifs.org` (Wayback 1999-10-13); `libpng.org/pub/png/pnghist.html` | Both events dated separately, with two new citations |
| ch39:177 | Unisys demand "backed later by IBM's parallel `US4814746A`" | No record of IBM enforcing it against GIF | PNG history page says only that IBM also received an LZW patent | "IBM held a parallel `LZW` patent" |
| ch39:165, 178, 195, 245 | `US4905297A` filed 1988-11-18, expired **2008-11-18**; "remained active until November 2008" | The patent is a continuation of application 06/907,714 filed **1986-09-15**. Under the chapter's own URAA rule the term is `max(1990-02-27 + 17, 1986-09-15 + 20) = 2007-02-27`. The chapter already applies the parent date to `US4814746A` | Google Patents `US4905297A`: priority date 1986-09-15, "Applications Claiming Priority: US90771486A 1986-09-15" | Table shows *(prio 1986-09-15)* and **2007-02-27**; prose says February 2007; takeaway updated |
| ch39:165 | `US4905297A` "blocked free `libjpeg` arithmetic mode ... until late 2008" | Single-patent attribution with the wrong date | IJG README: "covered by patents owned by IBM, AT&T, and Mitsubishi" | "One of several IBM/Mitsubishi/AT&T arithmetic-coder patents that kept free `libjpeg` builds on Huffman coding through the 2000s", cites new `ch39_ijg_readme` |
| ch39:82 | Step 3 implies the script reproduces every table date | The script's entry for `US4905297A` has no parent application and prints `2008-11-18` | `code/ch39/forensic_recovery_demo.py:141` | New bullet works the date by hand and says the script omits the parent |
| ch39:96, 210 | "`180–400 MB/s` DRM window [@ch39_lto9]" | The cited lto.org page states only `400 MB/s` native and `1,000 MB/s` at 2.5:1; it gives no speed-matching range | `https://www.lto.org/lto-9/` | `400 MB/s` cited to the LTO Program; the `~180 MB/s` floor is labelled a drive-vendor figure that varies by model |
| ch39 bibtex | `US6442298B1` inventors Nixon, Cope, Sheridan | Sole inventor is Stuart William Nixon | Google Patents `US6442298B1` | Author corrected |
| ch39 bibtex | `US6633688B1` inventors "Cope, Mark Andrew; Sheridan, Ian Robert" | Inventors are Simon John Cope and Mark John Sheridan | Google Patents `US6633688B1` | Authors corrected |

### Chapter 40

| file:line | Original claim | What was wrong | Evidence | New text |
| :--- | :--- | :--- | :--- | :--- |
| ch40:6 | "`0.099 bpp` `AVIF`/`JPEG XL`" | `0.099` is the `avif` median; `jxl_vardct` median is `0.343` | `distortion_results.parquet`: `d[d.codec=='avif'].bpp.median() = 0.0994` (n=22); `jxl_vardct` `0.3426` (n=77) | "`0.099 bpp` median `AVIF`" |
| ch40:18 | Candidate set of "`85` codecs" | `bench_results.parquet` has 80 codec ids | `b.codec.nunique() = 80` | "the `80` codec configurations benchmarked in Phase 3" |
| ch40:39, 107, 147, 158, 187 | Balanced `(16, 32, 32)` chunks "prevent"/"eliminate" the `863x` `drill_t` penalty of "2D frame slabs"/"monolithic `(1, H, W)` slab chunks" | The `863x` figure **was measured on `(16, 32, 32)` chunks**. All 15 `drill_t` rows have `chunk_shape == (16, 32, 32)` and `decode_amp = 1024 = 32 x 32`. No slab layout was benchmarked | `random_access.parquet`: `r[r.query_type=='drill_t'][['chunk_shape','read_amp','decode_amp']]`; `zarr_v3_sharded` median `863.5` | Five passages reworded: `863x` is what a one-pixel drill costs on `(16, 32, 32)` chunks; slabs are worse; only chunks long in time and small in space (or a second time-chunked copy) reduce it. New `bench:query` for `863.5` |
| ch40:61 | Striped ZSTD TIFF gives "`read_amp > 12x–40x`" | Measured `gtiff_zstd_striped`: `2.40` on `crop_256`, `12.58` on `overview_4x` (max `14.96`) | `random_access.parquet` group medians | "`gtiff_zstd_striped` reads `12.6x` the requested bytes on `overview_4x`"; new `bench:query` |
| ch40:52 | "Per OAIS, LoC RFS, and Chapter 39, archival custody ... strictly prohibits lossy pattern-matching JBIG2" | Neither OAIS nor the RFS prohibits a codec | CCSDS 650.0-M-2; LoC RFS | Attributed to this book's rule, following those frameworks and chapter 39 |
| ch40:81, 113 | "`PDF/A` mandates lossless mode"; "`PDF/A-2` and national scanning directives forbid pattern-matching substitution" | Contradicts chapter 39; I found no PDF/A rule against lossy JBIG2. BSI TR-03138 is the directive that bans it | BSI TR-03138 v1.4.1; chapter 39 | Both now name `BSI TR-03138` and say PDF/A itself does not. Also dropped the unverified `'o'` for `'e'` example |
| ch40:86 | DEFLATE "`18`-page RFC" | RFC 1951 is 17 pages | `https://www.rfc-editor.org/rfc/rfc1951.txt` last footer "[Page 17]" | "`17`-page `RFC 1951`" |
| ch40:89, 116 | JPEG XL "`~20%`" lossless JPEG transcode, unlabelled | Not a Phase 3 measurement | Not in `bench/results/` | Labelled *Literature-Synthesized* |
| ch40:105 | "`SZ3`: `3.76 bpp` @ `linf=0.01`" | `3.761` is the `float32` median over all four tolerances (n=37); at `max_z_error = 0.01` alone it is `3.505` (n=16) | `distortion_results.parquet` grouped by `max_z_error` | "`3.76 bpp` `float32` median over tolerances `1e-4..1.0`" |
| ch40:223 | "`SZ3` (`8.5x` reduction at `linf<=0.01`)" | `8.57` (`8.51` on `float32`) is the median across all tolerances | `bench_results.parquet` `sz3` ratio median | "`8.5x` median reduction across the benchmark tolerances `1e-4..1.0`" |
| ch40:145 | DEM row: "`14.86x` `jp2k_53`, `4.42x` `gtiff_zstd_9`" | `14.86` is the DEM-domain median but `4.42` is the all-domain median; in the DEM domain `gtiff_zstd_9` is `1.56x` | `bench_results.parquet` by domain | Each number labelled with its slice |
| ch40:146 | Spectral row: "`7.97x` (`htj2k` `i16`)" | That is all `int16` datasets, not spectral; `htj2k` on `02_spectral_cubes` is `1.58x`; `ffv1` is one dataset | `bench_results.parquet` lossless `htj2k` by dtype and domain | Labels added |
| ch40:148 | SAR row: "`~1.0x` on pure Gaussian I/Q (`3.56x` suite med)" | `blosc2_zstd_bitshuffle` gives `1.13x` on `rs_sar_slc_complex64`; `3.56x` is the median of that and the synthetic `example_grid_complex64` | `bench_results.parquet` | Both stated; new `bench:query` for `1.13` |
| ch40:163 | "`$0.0004/1,000 GETs`" | Undated, unsourced cloud price | Instruction: prices need a date and source | Price removed; points to `@sec-ch41-tco` |
| ch40:163 | "disable drive hardware compression on pre-compressed archives to avoid ... shoe-shining" | Reverses the mechanism given in chapters 39 and 41 (drive compression of compressible data from a slow host starves the tape) | Chapters 39, 41 | Reworded to match |
| ch40:177 | `CVE-2019-17545` described as an "XML/sidecar attack" | It is a double free in `OGRExpatRealloc` | MITRE CVE record | "a double free in OGR's Expat allocator in GDAL through `3.0.1`" |

### Chapter 41

| file:line | Original claim | What was wrong | Evidence | New text |
| :--- | :--- | :--- | :--- | :--- |
| ch41:35 | Infrequent Access or Glacier Deep Archive have "90- to 180-day early-deletion penalties" | Standard-IA is 30 days; Glacier Flexible Retrieval 90; Deep Archive 180 | AWS S3 storage-class documentation | The three durations stated and cited |
| ch41:59 | Network energy "`~0.01–0.02 kWh/GiB`" stated as fact | No source | None found | Labelled as an assumption |
| ch41:78 | "official LTO-9 specification" gives a speed-matching floor near `180 MB/s`; LTO-8 is `360 MB/s` native / `900 MB/s` compressed [@ch41_lto8] | The cited LTO-8 page says "up to 750 MB/s" compressed and 12 TB native. The LTO-9 page gives no speed-matching floor | `lto.org/lto-8/`, `lto.org/lto-9/` | LTO Program figures as published; the `180 MB/s` floor is described as a drive-vendor figure and a modelling assumption |
| ch41:149 | "verified LTO-9 cartridge specifications (`18 TB` native, `$110/cartridge`, `180 MB/s` ...) [@ch41_lto9]" | A media price is not a specification and is not on the cited page | `lto.org/lto-9/` | `18 TB` cited; `$110` and `180 MB/s` labelled as assumptions |
| ch41:149 | Cloud prices with no date or source | Required by the task | AWS Price List offer files: S3 `us-east-1` (publication date 2026-12-14): `$0.023/GB-Mo` first 50 TB, `$0.0004/1,000` GET, `$0.005/1,000` PUT; data transfer (2026-12-10): `$0.09/GB` first 10 TB | Source, dates, and tier caveat added; CPU, power, and energy figures labelled as assumptions |
| ch41:202 | PUT price with no date or source | Same | Same S3 offer file | Cited |
| ch41:123 | HTJ2K preserves "exact `JPEG 2000` codestream compatibility" | An HTJ2K codestream needs a Part 15 decoder; what is preserved is lossless transcoding to and from Part 1 | Chapter 16 (citing T.814 and Taubman 2019) | "lossless transcodability to and from Part 1 `JPEG 2000` code-blocks (an `HTJ2K` codestream still needs a Part 15 decoder, Chapter 16)" |
| ch41:203 | `Zstd` ultra levels use "`128+ MiB` window sizes" | Levels 20, 21, 22 use window logs 25, 26, 27 (32, 64, 128 MiB); also inconsistent with line 61 | `facebook/zstd` `lib/compress/clevels.h` | "`32`–`128 MiB`" |

## 3. Additions

| Where | What | Source (fetched) |
| :--- | :--- | :--- |
| ch39 `sec-ch39-patents`, item 1 | CCSDS issued a third OAIS edition, `650.0-M-3`, in December 2024 | `https://ccsds.org/Pubs/650x0m3.pdf` title page; new `ch39_oais_m3` |
| ch39 Step 3 | Hand-worked URAA date for `US4905297A` with its 1986 parent application | Google Patents `US4905297A` |
| ch39 turning point 1 | First PNG draft 4 January 1995; Burn All GIFs Day 5 November 1999 | new `ch39_png_history`, `ch39_burnallgifs1999` |
| ch39 deep dive | Dated Xerox timeline (24 July to 22 August 2013) | `ch39_kriesel2013` |
| ch37 table | `proj:epsg` removal note | new `ch37_stac_projection` |
| ch40 benchmark section | Three `bench:query` markers (`863.5`, `12.58`, `1.13`) | `bench/results/` |
| `.bibtex` | 11 new entries: `ch37_stac_projection`; `ch38_fridrich2002f5`, `ch38_c2pa_softbinding_api`; `ch39_bsi_tr03138`, `ch39_oais_m3`, `ch39_png_history`, `ch39_burnallgifs1999`, `ch39_ijg_readme`; `ch41_aws_storage_classes`, `ch41_aws_price_list_s3`, `ch41_aws_price_list_dt` (the two corrected patent author lists are in section 2) | Each URL returned HTTP 200 during this pass |

No new sections were added.

## 4. Unverified

Claims I could not confirm against a primary source and left in place, or corrected from memory without re-reading the source:

1. **LTO-9 speed-matching floor of about `180 MB/s`** (ch39, ch41, and the `code/ch41` model). The LTO Program pages do not give it. A web search summary of IBM documentation reported `177 MB/s` as the lowest full-height LTO-9 speed, and `100 MB/s` for HPE half-height drives, but `ibm.com/docs` returned HTTP 403 to my requests, so I did not read the page. The text now calls it a vendor figure and a modelling assumption. **Needs a citable drive-vendor source.**
2. **PDF/A-2 and JBIG2** (ch39, ch40). I believe PDF/A-2 inherits `JBIG2Decode` from ISO 32000-1 and bans only `LZWDecode`, but the cited LoC page does not say so and I did not reach ISO 19005-2. Text now says PDF/A-2 "does not itself exclude" JBIG2.
3. **Three corrections in chapter 38 made from memory of the cited papers** (DOIs confirmed, full text not re-read): JSteg skipping only `0` and `1`; SRM `T = 2`; F5's inverted mapping for negative coefficients.
4. **JSteg attributed to "Derek Upham, 1993"** (ch38:111). Author is right; I could not confirm the year.
5. **ACR–AAPM–SIIM standard: "lossless mandatory in mammography"** (ch39:95, 111). The cited URL is a landing page; I did not locate the clause.
6. **Forgent details** (ch39:164, 179): "sued 31 firms in 2004" and "PUBPAT re-examination invalidations". Patent dates are verified; the litigation count and re-examination outcome are not.
7. **NARA "Preferred" tier contents** (ch39:139). The repository URL resolves; I did not check the listed formats against its risk matrix.
8. **`US5710835A` assignee**: Google Patents labels it "University of California, Berkeley"; the assignment record says "Regents of the University of California" (the Los Alamos work). The table's "UC / LizardTech" is left unchanged.
9. **`US4814746A` expiry `2006-03-21`**: follows from the URAA rule with the 1983 parent application, and Google Patents agrees. Some secondary sources give 11 August 2006 (continuation filing date plus 20 years). Left as is.
10. **Chapter 40 numbers from other chapters' scripts** (`41.67 GB/s`, `0.265 GB/s`, `0.55`, `1,300–2,600 pJ`, `128,883x`, `CCN<=12`): matched to chapters 33, 34, 36 and the census, not re-derived.
11. **Chapter 37 hypothetical "shrink staging files by `2.4x`"** (line 174): presented inside a scenario, not as a measurement; left.

## 5. Cross-batch

1. **`code/ch39/forensic_recovery_demo.py:141`**: the `US4905297A` row has no parent-application date and prints `exp=2008-11-18`. It should carry priority `1986-09-15` (expiry `2007-02-27`). `code/ch39/test_ch39.py` does not assert this patent. Chapter 39 now explains the mismatch in prose.
2. **`book/appendices/app-g-standards-patents.qmd`** still gives 2008 for `US4905297A` (matches `2008-11-18` / "late 2008" / "November 2008"). Appendix A may need the same check for the Burn All GIFs date.
3. **Chapter 29 (`ch29-subsets-overviews.qmd`)** attributes the `863x` `drill_t` read amplification to "naive chunking" and "unbalanced spatial-frame chunking" and recommends balanced 3D chunks as the cure. The benchmark measured `863x` on `(16, 32, 32)` chunks (every `drill_t` row). Chapter 40 is corrected; chapter 29 needs the same correction.
4. **`bench/results/complexity_census.csv`** lists `spec_pages = 18` for DEFLATE; RFC 1951 is 17 pages. Chapter 27 may quote it.
5. **Chapter 30 (`ch30-transmission-storage-media.qmd`)** also uses the `180 MB/s` LTO-9 floor; same sourcing gap as Unverified item 1.
6. **Chapter 31 line 199** quotes `$0.0004` per 1,000 GETs and `$0.09/GB` egress without a date. The dated source added to chapter 41 could be reused.
7. **`BIBLIOGRAPHY.bib`** needs regenerating: `tools/check_citations.py --require-primary-links` reports my 11 new keys as "missing from BIBLIOGRAPHY.bib" (expected, since I may not run `build_bibliography.py`).
8. **`LEDGER.md`**: not updated by me (outside my edit scope); the coordinator should record this pass.

## 6. Checked and correct

- **Chapter 37 benchmark numbers**: `86` records = `36` `jpeg1_444` + `50` baseline; `36/36` Q-tables (24 with two tables, 12 with one); qualities `50/75/90` x 12 datasets; `32/36` negatives, median `1.10`, range `1.01–3.05`, pooled `1.13`; four positives `44.03`, `4.68`, `10.86`, `18.79`; `35` `quant_comb` runs, `17` mantissa, `12` overlap, `10` neither; `0/17` continuous (12 `float32`, 4 `int16`, 1 `complex64`), `0/4` wider ints, `10/14` discrete (8/12 `uint8`, 1/1 `int8`, 1/1 `bool`); all ten comb scores and steps; three mantissa flags and their fields; `run_id`; `jpeg1_444` PSNR median `39.064`. Source: `forensics_summary.json`, `distortion_results.parquet`.
- **Chapter 37 facts**: TIFF tags `42112`, `700`, `274`; EXIF 3.0 = CIPA DC-008-2023; OGC 19-008r4; C2PA 2.1 dated September 2024, `caBX`, `APP11`, `c2pa.soft-binding`, `c2pa.hash.data`, COSE_Sign1, RFC 3161, ISO 19566-5; STAC `file:checksum` and `processing:lineage`; DICOM `(0028,2110)`/`(0028,2112)`; double-quantization trace and `1/3` cycles/bin; Popescu & Farid, Farid, Klöwer bibliographic data (Crossref).
- **Chapter 38**: hand trace of 8 pixels; `log2(256!) ≈ 1,684`; PSNR `51.14 dB`; F5 `k=4` arithmetic (`15/16`, `4.27` bits/change) and the `k=3` walkthrough; all script outputs (`51.15`, `0.5008`, `0.4579`, RS rows, `43.07`); all six DOIs (Crossref); RFC 2083 / RFC 1951 metadata; SRM `34,671` features.
- **Chapter 39 patents** (Google Patents): titles, inventors, filing and grant dates for all 11; expiries for `US4122440A`, `US4464650A`, `US4558302A`, `US4814746A`, `US4698672A`, `US5710835A`, `US6201897B1`, `US6633688B1`, `US6778709B1`; HP to Dolby assignment (2014-05-07). URAA arithmetic. TIFF reconstruction byte counts (`4,218`, `4,206`, `102`, offset `4,104`); `61/63 = 96.8%`; script output. OAIS identifiers; LoC seven sustainability factors; magic numbers for zlib and Zstd.
- **Chapter 40 benchmark numbers** (all recomputed, single-thread medians unless stated): `367.18x` / `0.022 bpp` / `1,457 MB/s`; `0.510` `read_amp` and 2 requests; `1.737x` / `1,124 MB/s` / `18.47 bpv`; `1.523x` / `1,379 MB/s`; `1.000x`–`1.146x` unshuffled; `99.90x` (n=9), `379.3x` UI, `871` / `12.6 MB/s`; `40.48x` PNG; `19.95x` / `991 MB/s` QOI; `4.415x`, `160`, `494`; `3.352x`, `73`, `335`; `1.623x`; `329.86`; `0.992x`; `72x`; `1.136x`; `9.08x`; `2.60x`; `5.41x`; `25.03x`; `14.86x`; `7.97x`; `2.702x` / `247.68` / `37.74` / `6.6x`; `19.2x`; `2.56x`; `2.11x`; `2,413.9` / `1.368x`; `1,809.4` / `1.521x`; `+31%`; `+14%`; `3.761`, `4.850`, `9.36`, `10.71`, `5.558`, `2.452`; `~32%`; `171x` / `0.01172` / `2.0087` / `32x`; `8.5x` vs `~3x`; n=22 and n=49; `17` (`13`) of `134`, `1.56x`, `8` of `24`, `1.22x`; `10.14`–`40.56`; `226`; `0.23`–`5.06 ms`; `68.15` / `6.16`; `0/55` PNG; `68.8%`; `ρ = -0.370` and `-0.274`; all census LOC and CCN values.
- **Chapter 40 "Hydrographic Caveat"** (Scenario 1): consistent with `#sec-ch12-hydrography` on all three points (tolerance must fit the S-44 TVU allowance, the uncertainty band travels with the depths, deep-side errors are the unsafe ones). At Special Order and `d = 10 m` chapter 12 gives `0.261 m`, so `0.05 m` would use 19% of the allowance, which supports "usually warrants a tighter bound". Terminology (hydrography, lower-case lidar) is correct in all five chapters.
- **Chapter 41**: both TCO equations and the `N*` derivation; `$1,822.44`, `$936.33`, `$886.12`, `$5.83`, `$9.71`, `$15.53`, `0.018` months, `41.4 kWh`, `1.75`, `2.91`, `4.66`, `0.112` months; `28` / `12` cartridges, `$3,080` / `$1,320`; `15.0` and `1.5 GB/s`; `14,500` and `240` core-hours; `60x`; script output; LTO-9 `18 TB` and `400` / `1,000 MB/s`; S3 `8`–`16 MB` byte-range guidance; five DOIs (Crossref).
- **CVEs** (MITRE): `CVE-2023-4863` (libwebp heap overflow, fixed in 1.3.2), `CVE-2021-30860` (integer overflow, PDF processing), `CVE-2019-17545` (GDAL through 3.0.1).

## Tool results

- `.venv/bin/python tools/check_book.py`: OK, 59 files, 0 errors.
- `.venv/bin/python tools/check_xrefs.py`: OK.
- `.venv/bin/python tools/check_bench_consistency.py`: OK, 215 assertions, 0 mismatches (includes 3 new ones in chapter 40).
- `.venv/bin/python tools/check_citations.py --require-primary-links` (no `--check-urls`): reports new keys missing from `BIBLIOGRAPHY.bib` for my files and for other batches' files; every key cited in my five chapters is defined in its paired `.bibtex`, and no `(verify)` tokens are present.
- `.venv/bin/pytest -q code/ch37 code/ch38 code/ch39 code/ch40 code/ch41`: 15 passed.
- No git state was changed; nothing outside the five chapters, four `.bibtex` files, and this report was written.
