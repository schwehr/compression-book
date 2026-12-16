# Fact-check review: batch04-ch17-20 (post-v1.0 pass)

Reviewer: Jetski subagent, conversation `041e6866-1210-42ac-b0ec-918bf3528b3e`.
Date of sources and benchmark files: 2026-12-16.

## 1. Scope

Files reviewed and edited:

- `book/chapters/ch17-lerc-near-lossless.qmd` and `.bibtex`
- `book/chapters/ch18-remote-sensing-spaceborne.qmd` and `.bibtex`
- `book/chapters/ch19-specialized-domains.qmd` and `.bibtex`
- `book/chapters/ch20-multidimensional-containers.qmd` (its `.bibtex` was read, not changed)

Depth, stated plainly:

- **ch17** was checked most thoroughly: every formula and worked number was recomputed, the
  companion script was run, the Esri `Lerc2.h` / `Lerc2.cpp` / `CHANGELOG.md` / `MORE.md`,
  libtiff `tif_lerc.c` / `tiff.h`, and GDAL `gtiff.rst` / `cog.rst` sources were fetched and
  read, GDAL 3.13.2 was exercised locally, and every benchmark number was recomputed.
- **ch18, ch19, ch20**: all benchmark numbers and all companion-script numbers were
  recomputed; all arithmetic was redone; the standards facts were checked against fetched
  primary pages (CCSDS, DICOM PS3.6, FITS 4.0, KTX 2.0, RFC 9043, PMTiles v3, Zarr sharding
  spec, NCEP GRIB2 tables, AWS S3 guide). Paper bibliographic entries (IEEE, PASP, AGU, ACM)
  were checked from memory only, because the DOI landing pages were not fetched. They looked
  right, but they are not independently confirmed in this pass.
- Not checked against a primary source in any chapter: the Khronos Data Format Specification
  details (BC6H mode count, ASTC footprint count, BISE packing), the CCSDS 123.0-B-2
  predictor equations beyond the quantizer, and the HDF5 file-format details. These match
  what I know, and I left them alone.
- Exercises were read but not solved.

Tooling note: `cs --corpus=local` does not work in this plain git checkout (it reports that
the local corpus is only supported in CitC/Cog). I used `git grep` for the few repository
searches needed.

## 2. Changes made

Line numbers are for the files after editing.

### ch17

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch17 qmd:56-58 | `NumBits = ceil(log2(2929)) = 12` under a formula that adds 1 | The formula on the same line gives 2930 (indices 0..2929), not 2929 | Own arithmetic; `MORE.md` writes `ceil(log2(2929))` | `log2(2930)`, plus a sentence noting `MORE.md` writes 2929 and both give 12 |
| ch17 qmd:88 | 16x16 blocks tried "around ~1-1.5 bpp" | Vague; code tests one threshold | `Lerc2.cpp` line 336: `nBytesTiling * 8 < numTotal * nDepth * 1.5` | "below `1.5 bpp`", kept only if no larger |
| ch17 qmd:101 | Mask uses "Run-Length Encoding (`Cnt`)" "whenever RLE shrinks the mask", "0-byte header flag" | `cnt` is the Lerc1 count image that the bit mask replaced; Lerc2 always RLE-codes a partial mask; a 4-byte length of zero is written when all valid or all invalid | `Lerc2.h` v1 notes ("cnt is replaced by bit mask"); `Lerc2.cpp` lines 190-203, 935-947 | Rewritten to match the code |
| ch17 qmd:103 | `nMasks` presented as part of Lerc2 v4; decimal-precision detection tied to `nDepth > 1`; described as widening the step "up to the requested MaxZError" | `nMasks` arrived in library release 3.0 (2021). `TryRaiseMaxZError` applies to any float input and raises MaxZError above the request when the data sit on a coarser decimal lattice | `CHANGELOG.md` 3.0 entry; `Lerc2.cpp` lines 1234-1316 | Rewritten with the lattice candidates the code tests |
| ch17 qmd:106 | Header has "version (`uint32`), optional Fletcher-32 checksum, image height/width/depth/bands" | Version is `int`; checksum is always written from v3; there is no band count field (nDepth from v4; multi-band blobs are concatenated) | `Lerc2.cpp` `WriteHeader`, lines 725-790 | Field list rewritten in file order |
| ch17 qmd:110 | v2 Huffman "boosting lossless 8-bit ratios by 10%-30%" | No source for the figure | `Lerc2.h` says only "better lossless compression of 8 bit data types" | Figure removed |
| ch17 qmd:121 | In lossless float mode "`Lerc2` stores raw `float32` values" | Out of date: codec v6 has a lossless float coder, used when at least 10% smaller. The chapter's own table shows 29.60 bpp, not 32 | `Lerc2.h` `TryHuffmanFlt` (version >= 6); `Lerc2.cpp` lines 311-332; script output | Rewritten |
| ch17 qmd:134 | Default 512 x 512 tile cited to the OGC COG standard | The default is GDAL's `BLOCKSIZE=512` | `cog.rst` lines 62-66 | Cited to the GDAL COG driver |
| ch17 qmd:153 | "two crucial engineering insights" | Three items follow | Count | "three engineering points" |
| ch17 qmd:157 | libtiff 4.x + GDAL 3.x "universally include ZSTD" | Overstated; it is a build option | n/a | "binary distributions normally include" |
| ch17 qmd:204 | Sweeps "across Copernicus/lidar DEMs"; slope RMSE 0.079 deg presented without n or tolerance; `crop_256` read_amp offered as evidence that NoData is isolated | Corpus DEMs are synthetic (`bench/corpus/make_domain_datasets.py`), no Copernicus data; 0.079 is a median over 12 runs at four tolerances and reaches 16.6 deg at 1.0 m; read_amp says nothing about NoData | pandas on `distortion_results.parquet`: median bpp 2.452 (n=134), float32 5.558 (n=37), slope median 0.0789 (n=12), max 16.595, `exr_dwab` 23.607 (n=2); exceedances: 15 with ratio > 1.00001, all float32, max 1.5625; `random_access.parquet` crop_256 0.5104 (n=2) | Rewritten with n and the caveat; all numbers unchanged |
| ch17 qmd:212-215 | "multi-hundred-MB/s decode"; Zstd "`~1 GB/s` tier" | Unlabelled literature figures presented beside measured ones | `bench_results.parquet`, threads==1: `gtiff_lerc` dec_mb_s median 340.72 (n=178), `gtiff_lerc_zstd` 291.20 (n=178) | Replaced with the two measured medians and two `bench:query` comments |
| ch17 qmd:227 | "By 2020-2025, `LERC_ZSTD` ... became the de-facto cloud-native standard ... across AWS Open Data and planetary catalogs" | Unsupported | No source | Replaced by a plain statement that the three LERC variants are ordinary `COMPRESS` choices |
| ch17 qmd:236 | "optional checksum" | Not optional from v3 | `Lerc2.cpp` lines 739-744 | "a checksum" |

### ch18

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch18 qmd:13 | MRO link "across 75-400 million km using roughly 100 W" | 75 million km is not in the cited source (it gives about 100 million km closest during the mission, 400 maximum) | `https://descanso.jpl.nasa.gov/DPSummary/MRO_092106.pdf` text lines 1074-1084, 1834 | "as much as 400 million km using a 100 W X-band amplifier" |
| ch18 qmd:105 | AVIRIS-NG listed with orbital instruments, "200-400 bands", "tens of gigabytes per orbit" | AVIRIS-NG is airborne; the per-orbit figure had no source | General knowledge; no source for the volume | Reworded, figure removed |
| ch18 qmd:139 | BAQ transmits "one `8-bit` scale header per block" | Not confirmed from Kwok and Johnson (paper not fetched) | n/a | "a small per-block scale (threshold) value" |
| ch18 qmd:154 | Voyager used DPCM + Rice coding "at Saturn, Uranus, and Neptune" | Compression software was loaded after the Saturn encounter and used at Uranus and Neptune only | `https://descanso.jpl.nasa.gov/DPSummary/Descanso4--Voyager_new.pdf` section 6.2.1 and the rate paragraph (115,200 bps Jupiter, 44,800 bps Saturn, 60% bit reduction) | Rewritten, cited to the new entry |
| ch18 qmd:157 | "the lowest 6 bits of bright pixels are pure photon noise" | Exact bit count unsupported | n/a | "the lowest bits ... are dominated by photon noise" |
| ch18 qmd:158 | JWST "onboard firmware compresses groups or differences using `CCSDS 121.0`-family lossless Rice coding across the `ISIM`/`SIDECAR` detector readout pipeline" | Could not confirm from a primary source; the cited Rauscher et al. paper is a detector paper | Fetched `https://jwst-docs.stsci.edu/jwst-general-support/jwst-data-volume-and-data-excess` (65 GB recorder, about 8 h/day downlink; no mention of Rice coding) | Bullet now describes up-the-ramp readout, on-board group averaging, and the recorder and downlink limits. See "Unverified" |
| ch18 qmd:175 | `bitround_zstd` "holds" sam_deg and phase error; `gtiff_lerc` "holds 1.64e-9" | Aggregate and n not stated | pandas: sam_deg 0.01100 (n=1), phase_coherence_err median 2.77e-10 (n=7), `gtiff_lerc` median 1.64e-9 (n=9) | "median" and n added; numbers unchanged |

### ch19

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch19 qmd:36 | `fits_dither_photometry_demo()` "produces" whole-file sizes "alongside the actual compressed heap (`PCOUNT`) payload bytes" | The function returns only whole-file sizes | Script output; I read `PCOUNT` back with astropy and got 10,109 / 18,783 / 14,351, so the numbers themselves are right | Sentence now says where the heap sizes come from |
| ch19 qmd:221 | X-ray lossless "led by `tiff_jxl` (2.60x), `jxl_modular` (2.58x), `jpegls` (2.56x)" | `jp2k_53_lrcp`/`rpcl` lead at 2.683x | pandas on `bench_results.parquet`, `med_xray_uint16`, threads==1, lossless | Ranking corrected |
| ch19 qmd:221 | "3D CT/MRI volumes (`n=3`) are led by `jp2k_53_*` (2.40x)" | There are two volumes. They are led by `blosc2_zlib_shuffle` (CT 2.548x) and `blosc2_zlib_bitshuffle` (MRI 2.309x). 2.395 is the `jp2k_53_rpcl` median over all three medical datasets | Same query, per dataset: jp2k 2.395 (CT), 2.237 (MRI), 2.683 (X-ray) | Rewritten per dataset; notes that jpegls, JXL and HTJ2K were not run on the volumes |
| ch19 qmd:221 | "near-lossless `jpegls` (`near=1`) holds 1.72 HU MAE" | 1.72 is `near=3`; `near=1` is 0.667 | `distortion_results.parquet` rows for `jpegls`, `med_xray_uint16` | "`near=3` holds 1.72 (0.67 at `near=1`)" |
| ch19 qmd:221 | "on `OpenEXR` HDR renders, `exr_dwab` delivers 66.76 dB (8.52 bpp)" | Those are medians over all eight `exr_dwab` datasets (noise, DEMs, InSAR and others), not HDR renders | Per-dataset rows: `cgi_raytraced_hdr_float32` 72.903 dB, 6.360 bpp | "on the ray-traced HDR render ... 72.90 dB at 6.36 bpp" |
| ch19 qmd:221 | `cog_lerc_zstd` "preserves 0.0 HU MAE" | It is a median; 0.49 at `max_z_error=1.0` | Same rows | "has a median `hu_mae` of 0.0" |
| ch19 qmd:210-214 | (none) | Changed numbers need assertions | n/a | Five `bench:query` comments added |
| ch19 qmd:231 | "16 MiB AGP graphics cards"; FITS tiled compression "standardized ... in the late 2000s" | Card size unsupported; the registry gives exact dates | `https://fits.gsfc.nasa.gov/registry/tilecompression.html` (registered March 2007; first use about 2001 in CFITSIO); FITS 4.0 section 10 | Reworded with those dates and citations |
| ch19 bibtex:13 | `ch19_ome_tiff_spec` url `https://www.openmicroscopy.org/ome-files/` | That page is the OME Files C++ library, not the OME-TIFF specification | Fetched both; the new page defines the SubIFDs pyramid rule the prose relies on | `https://ome-model.readthedocs.io/en/stable/ome-tiff/specification.html` |

### ch20

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch20 qmd:193 | "unsharded/slab `HDF5`/`Zarr` cubes (`drill_t`: 743x-863x ...) waste gigabytes of I/O unless balanced sub-chunks (`(16, 32, 32)`) or `Zarr v3` shards are deployed" | The 743x-863x results were measured *with* `(16, 32, 32)` chunks, and `zarr_v3_sharded` is one of them (863.5x). The cubes are 16 MB, not gigabytes | `random_access.parquet`, `query_type=='drill_t'`: all five adapters have `chunk_shape` `(16, 32, 32)`, read_amp 742.98-863.50, decode_amp 1024; `bench/codecs/containers.py` lines 357-376 | Rewritten: sharding lowers object count, not the decode unit. Numbers unchanged |
| ch20 qmd:140-141 | `bitround`, `pcodec`, `zfp` listed as Zarr v3 codecs beside the core ones | They are extension codecs, not in the v3 core specification | `https://zarr-specs.readthedocs.io/en/latest/v3/core/index.html` | Marked as extension codecs |
| ch20 qmd:214 | "High TTFB (20-100 ms)" cited to the AWS guide | The guide says tens of milliseconds for small requests and roughly 100-200 ms first-byte-out | `https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance-design-patterns.html` and `.../optimizing-performance.html` | Reworded to the two figures the guide gives |
| ch20 qmd:224 | Provenance stored in "`STAC` zarr extensions" | Could not confirm such an extension | n/a | "STAC metadata" |

## 3. Additions

1. **ch17, Trap Alert on numeric NoData (qmd:137-140).** libtiff fills the Lerc2 mask only from
   NaN samples or a binary 8-bit unassociated alpha sample; a numeric GDAL NoData value is
   coded as an ordinary sample. Source: `tif_lerc.c` (fetched from
   `https://gitlab.com/libtiff/libtiff/-/raw/master/libtiff/tif_lerc.c`, lines 1193-1300),
   cited through the existing `ch17_libtiff_repo` entry. Confirmed locally with GDAL 3.13.2:
   a 512 x 512 float32 raster with `-9999` NoData kept the sentinel exactly at
   `MAX_Z_ERROR` 0, 0.01 and 1.0 and was 0.8% to 1.6% larger than the same raster with NaN
   (scratch script `/tmp/factcheck-batch04-ch17-20/t17.py`). The callout states the
   mechanism only; it quotes no measured number.
2. **ch17, lookup-table block mode (qmd:97-98).** `BEM_BitStuffLUT` in `Lerc2.h`.
3. **ch17, patent (qmd:227).** U.S. Patent 9,002,126 B2, Maurer, Gao and Becker, filed
   4 May 2012, granted 7 April 2015. New entry `ch17_lerc_patent_us9002126`, URL
   `https://patents.google.com/patent/US9002126B2/en` (fetched). I did not state its legal
   status, because the page was ambiguous.
4. **ch18, two new bibliography entries.** `ch18_jpl_voyager_descanso` (Ludwig and Taylor,
   DESCANSO Article 4, March 2002) and `ch18_stsci_jwst_data_volume` (JWST User
   Documentation). Both fetched.

## 4. Unverified

Left in place unless noted.

1. **ch18, JWST Rice compression (removed from the text).** A web search summary says the
   ISIM applies lossless compression on board, but I found no primary page stating the
   algorithm. If the author has a source, a sentence can go back in.
2. **ch18, NISAR `BFPQ` "3-5-bit" mantissas.** The cited Earthdata page returned 403 to
   `curl`, and it is a mission overview that probably does not give bit widths. A search
   summary agrees with the claim. A NISAR L0B product specification would be the right
   citation.
3. **ch18, `ECBAQ`.** Described without a citation.
4. **ch18, Galileo details** (10-160 bps, "RCA 1802 / 2901 processors", ~1000x loss).
   Consistent with what I know; no primary document fetched. The Cheung et al. NTRS record
   was fetched and matches the bibliography entry.
5. **ch18, CCSDS 123.0-B-2 "Cor. 1-3".** The CCSDS page serves `123x0b2e2c3.pdf`, which
   fits, but I did not open the corrigenda.
6. **ch19, "HTJ2K ... at 10x higher CPU throughput than legacy Part 1 EBCOT".** Common
   claim; no source cited in the chapter.
7. **ch19, S3 Graphics 1998-1999 date for DXT1.** Not checked.
8. **ch20, "8-16 MB" byte-range size cited to the AWS guide, and "8-64 MB" shard size.**
   The AWS pages as fetched today do not contain the 8 MB / 16 MB sentence I remember.
   The page may have changed.
9. **ch17, "LERC_ZSTD ... `>= 0.1` on meter-scale elevation" guidance** rests on one
   synthetic surface.

## 5. Cross-batch

1. `BIBLIOGRAPHY.bib` needs regenerating. `tools/check_citations.py
   --require-primary-links` reports my three new keys as missing from it
   (`ch17_lerc_patent_us9002126`, `ch18_jpl_voyager_descanso`,
   `ch18_stsci_jwst_data_volume`), along with new keys from other batches. I did not run
   `tools/build_bibliography.py`, as instructed.
2. `code/ch19/specialized_domains_demo.py`: `fits_dither_photometry_demo()` should also
   return the `PCOUNT` heap sizes that chapter 19 quotes (10,109 / 14,351 / 18,783), and
   `code/ch19/test_ch19.py` should assert them. At present nothing in `code/` produces them.
3. `code/ch17/lerc_worked_example.py` computes `num_bits` with `floor(n_steps) + 1`, while
   the chapter's formula uses `floor(n_steps + 0.5) + 1`. They agree on the two worked cases
   but differ when the fractional part is 0.5 or more and the count crosses a power of two.
4. `ch20-multidimensional-containers.bibtex` keys have no `ch20_` prefix (`ogc2023cog`,
   `gdal2025cog`, and so on). If another file defines the same key, the merged bibliography
   will collide. I did not rename them, because that would touch every citation in the
   chapter.
5. Chapter 12 or the corpus appendix may repeat the "Copernicus DEM" wording that I removed
   from chapter 17. The benchmark DEMs are synthetic.
6. Any chapter that quotes the `zarr_v3_sharded` `drill_t` figure (chapters 29 and 31 are
   named in ch20) should check that it does not present sharding as lowering drill
   amplification. In the benchmark the sharded store uses the same `(16, 32, 32)` inner chunk.
7. Gaps I did not fill, for the author to decide:
   - ch18 has no Earth-observation flight examples (Landsat 8/9 OLI, Sentinel-2 MSI on-board
     compression), which a remote-sensing reader would expect.
   - ch20 does not mention Icechunk, NCZarr, or cloud-optimized HDF5 (paged aggregation).
   - ch20 says each GRIB2 message is one 2D field; a message may repeat sections 2-7 to
     carry several fields.

## 6. Checked and correct

- **ch17**: MaxZError worked example (58.5782 / 0.02 = 2928.91; n = 310; 5 bits at 1.0 m;
  observed L-infinity 0.005737 and 0.894287) against `MORE.md` and the script; every row of
  the sweep table against a fresh run with LERC 4.3.0 / imagecodecs 2026.11.11; the 16.7%
  and 29.4% figures; block-mode thresholds (2^30 and 2^15) against `GetMaxValToQuantize`;
  the constant-block condition; `DataType` enum values; TIFF values 34887, 50674, 65565,
  65566, 65567 and the additional-compression codes against `tiff.h`; `MAX_Z_ERROR` and
  `MAX_Z_ERROR_OVERVIEW` (GDAL 3.8) against `gtiff.rst` and `cog.rst`; `DISCARD_LSB` on
  float32 in GDAL 3.13.2 (max relative error 1.2155e-4 against the 2^-13 bound, 50.1%
  rounded up, low 11 bits zero); the 2 GB / 2 GB / 4 GB limits against the 4.2.0 changelog;
  the 2010 and 2014 dates against `MORE.md`; float32 ULP values; JPEG-LS MED and NEAR
  equations and the traced example; the DICOM UID for JPEG-LS near-lossless.
- **ch18**: CCSDS 121.0-B-3 (August 2020), 122.0-B-2 and 122.1-B-1 (September 2017),
  123.0-B-2 (February 2019), 131.0-B-5 (September 2023) against the CCSDS pages; the
  `k <= 2^id_len - 3` limits (5, 13, 29); the in-loop quantizer arithmetic; script output
  (6,227 B, 4,041 B, 35.1%; BAQ 14.50 / 14.49 dB; FDBAQ 2.75 bits, 18.75 / 19.81 dB, phase
  errors 0.147 / 0.187 rad); MRO 34.38 bps safe-mode rate and 100 W amplifier; the
  Sentinel-2 lossless ranking (ffv1 2.112, jp2k_53 2.085, pcodec 2.064); HTTP GET counts
  226 / 5 / 6 / 2; the libaec repository URL.
- **ch19**: all fifteen DICOM transfer syntax UIDs and names against PS3.6 Annex A;
  KTX 2.0 supercompression schemes 1 (BasisLZ) and 2 (Zstandard) against `ktxspec.adoc`;
  FITS keywords, `RICE_1` parameters, `NOCOMPRESS`, `ZDITHER0` and default row tiling
  against FITS 4.0; RFC 9043 authors, date, `coder_type` and slice CRC; the 0.26% noise
  figure; the temporal-crossover table and the BC1 RMSE values against the script; the
  HTJ2K 0.20 bpp / 54.7 dB / 71.46 / 1058 row; the aperture-flux medians.
- **ch20**: all chunk arithmetic (60,549,120,000 B; 56.39 GiB; 1,036,800x; Part A table;
  132-byte index; 1.6e7 objects); script output with zarr 3.4.1 (9,619 B shard, first entry
  offset 0, length 1,207); sharding index layout and `index_location` default against the
  Zarr sharding specification; PMTiles 127-byte header and 16,384-byte rule; GRIB2
  templates 5.0, 5.2, 5.3, 5.40, 5.41, 5.42 and grid template 3.150; the Durbin et al. NTRS
  record; benchmark figures 0.510, 0.844, 12.58, 743-863, 1,024.

## Tool results

- `.venv/bin/python tools/check_book.py`: OK, 59 files, 0 errors.
- `.venv/bin/python tools/check_xrefs.py`: OK.
- `.venv/bin/python tools/check_bench_consistency.py`: OK, 191 assertions, 0 mismatches
  (7 of them new in this batch).
- `.venv/bin/pytest -q code/ch17 code/ch18 code/ch19 code/ch20`: 9 passed.
- No git state was changed, `quarto render` and `tools/build_bibliography.py` were not run,
  and `--check-urls` was not used.
