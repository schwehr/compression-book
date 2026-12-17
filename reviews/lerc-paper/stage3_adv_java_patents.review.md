# Stage 3 Independent Adversarial Review (Axis 3: Patents, Licensing, Java/GeoTools Architecture, Citations, & Prompt Completeness)

- **Reviewer**: Independent Stage 3 Adversarial Reviewer (Axis 3)
- **Date**: 2026-12-16
- **Scope**:
  - Manuscript: `papers/lerc/lerc-compression-paper.qmd` (focus on Abstract, Sec. 1, Sec. 2, Sec. 3, Sec. 7.4, Sec. 9, and References; numbered per `_quarto.yml` `number-sections: true`)
  - Bibliography: `papers/lerc/lerc-compression-paper.bibtex` (all 54 entries)
- **Live Primary Sources Checked**:
  - Patents: Google Patents records for `US9002126B2`, `US9473785B2`, `US5448642A`, `US5687255A`, `US5822457A`
  - Code & Specs: `Esri/lerc` (`CHANGELOG.md`, `LICENSE`/`NOTICE` at `v1.0`/`v2.0`/`v2.1`, `Lerc2.h`, `Lerc2.cpp`, `RLE.h`, `RLE.cpp`, `Huffman.h`, `fpl_Lerc2Ext.h`, `fpl_Lerc2Ext.cpp`, `fpl_Predictor.h`, `Lerc_c_api.h`, `doc/Lerc_ByteStream_Specification.pdf`, `doc/MORE.md`, PRs `#342`, `#348`, `#349`), `dkrz-sw/libaec` (`README.md`, `LICENSE.txt`, `AUTHORS`, `CHANGELOG.md`), `libtiff` (`tif_lerc.c`, `tiff.h`), `OSGeo/gdal` (`geotiff.cpp`, `gtiffdataset_write.cpp`, `gtiff.html`), `schwehr/lerc-spork` (`lib.rs`, `codec.rs`, `ffi.rs`, `Cargo.toml`, `CLANG_TIDY_ISSUES.md`), `HDFGroup/hdf5_plugins` (`RegisteredFilterPlugins.md`), `zarr-developers/numcodecs`, `cgohlke/imagecodecs` (`numcodecs.py`), `pcodec/pcodec` (`pco/Cargo.toml`, author site)
  - Java & OpenJDK: `geosolutions-it/imageio-ext` (`TIFFImageReader.java`, `TIFFDecompressor.java`, `PrivateTIFFTagSet.java`, `TIFFZSTDDecompressor.java`, `plugin/tiff/pom.xml`), `geotools/geotools` (`GeoTiffReader.java`, `GeoTiffWriteParams.java`, `GeoTiffWriter.java`), `haraldk/TwelveMonkeys` (`TIFFExtension.java`, `TIFFCustom.java`, `TIFFImageReader.java`), `apache/sis` (`sis.apache.org/formats.html`, `CompressionMethod.java`, `Compression.java`, `org.apache.sis.storage.gdal`), `openjdk.org/jeps/454`, `openjdk.org/jeps/489`, `openjdk.org/jeps/508`
  - Bibliography: Crossref REST API (`api.crossref.org/works/<doi>`) + direct HTTP checks on all 54 BibTeX entries

---

## Executive Verdict

**CONDITIONAL REJECT / HOLD FOR REVISION (`3 P0 Blocking`, `5 P1 Important`, `3 P2 Minor`).**

While the paper thoroughly covers every topic requested by the user prompt (historical background, algorithm, 8-dataset real-world multi-sensor corpus, LERC+ZSTD/`MAX_Z_ERROR` sweeps, version evolution, ecosystem matrix, `libtiff`/GDAL recommendations vs. `libaec`/scientific baselines, and future directions including Java/GeoTools), live primary-source verification uncovered **three `P0 Blocking` factual errors** (a wrong author surname in `pcodec_repo`, nonexistent `numcodecs.Lerc` + wrong `~619` HDF5 plugin count in `@tbl-ecosystem`, and an incorrect `76-Byte` `Lerc2 v6` header byte count / field types / checksum location / `v3`-vs-`v4` attribution in Sec. 2) plus **five `P1 Important` legal, Java/GeoTools, and BibTeX accuracy defects** (`JEP 508` title, Apache SIS Panama policy, Esri `NOTICE` Clause 3 vs. Section 1, NASA patent early fee lapses & `libaec` 2013 release timeline, and `TIFFLercDecompressor`/`GeoTiffReader` API seams).

---

## Findings

### P0 Blocking

#### [P0-1] Wrong author surname (`Martin Lonberg` vs. `Martin Loncaric`) in `pcodec_repo`
- **Location**: `papers/lerc/lerc-compression-paper.bibtex:277`
- **Evidence**: `pcodec_repo` lists `author = {Lonberg, Martin}`. Live upstream metadata in `pcodec/pcodec` (`pco/Cargo.toml`: `authors = ["mwlon <m.w.loncaric@gmail.com>"]`) and `https://graphallthethings.com/` (`a math blog by Martin Loncaric`) confirm the author's name is **Martin Loncaric**.
- **Concrete Fix**: Change `author = {Lonberg, Martin}` to `author = {Loncaric, Martin}`.

#### [P0-2] Nonexistent `numcodecs.Lerc` attribution and fabricated `~619` HDF5 plugin count in `@tbl-ecosystem`
- **Location**: `papers/lerc/lerc-compression-paper.qmd:109, 112, 280`
- **Evidence**:
  1. Line 109 (`@tbl-ecosystem`) cites `@numcodecs_repo` (`zarr-developers/numcodecs`) for `Partial (numcodecs.Lerc)` and claims *"no stacked `LERC_ZSTD` unless composed in Zarr v3 codec pipelines"*. Across all 1,843 paths in `zarr-developers/numcodecs`, there is **no** `Lerc` codec (`lerc matches: []`). LERC's `numcodecs`-compatible Zarr codec lives in **`imagecodecs.numcodecs.Lerc`** (`codec_id = 'imagecodecs_lerc'` in `cgohlke/imagecodecs/imagecodecs/numcodecs.py:2092-2107`), which **does** natively support stacked `compression='zstd'` or `'deflate'` (`compressionargs`, `version`, `level`).
  2. Line 112 (`@tbl-ecosystem`) states *"Not present in the ~619 documented plugin entries in `RegisteredFilterPlugins.md`"*. Live `HDFGroup/hdf5_plugins/docs/RegisteredFilterPlugins.md` (`1,098` lines) contains **`38` registered filter entries** (`### ` sections, IDs `257` through `32035`), nowhere near `~619`.
- **Concrete Fix**:
  - Update the Zarr row (line 109) to `Via imagecodecs.numcodecs.Lerc (codec_id='imagecodecs_lerc')`, cite `@imagecodecs_repo` alongside `@numcodecs_repo`, note that `zarr-developers/numcodecs` ships no built-in LERC codec, and state accurately that `imagecodecs.numcodecs.Lerc` supports `compression='zstd'`/`'deflate'` (while Zarr v3 native codec pipelines require registering a standalone `lerc` codec ID).
  - Replace `~619 documented plugin entries` (line 112) with **`38` documented filter plugin entries** (IDs `257`–`32035`).

#### [P0-3] `Lerc2 v6` bitstream header size (`76` vs. `90` bytes), field types, checksum placement, and `v3`/`v4` version swap
- **Location**: `papers/lerc/lerc-compression-paper.qmd:64-72, 79-82` (`#sec-bitstream`, `@tbl-versions`)
- **Evidence**:
  1. **Header size and types (line 66)**: Paper describes a *"76-Byte Fixed Binary Header (`HeaderInfo`)"* with `nRemainingBlobs, bUseNoData, bAllInt (int32), plus two reserved header padding bytes`. In `Esri/lerc` `Lerc2.cpp:710-720` (`ComputeNumBytesHeaderToWrite`) and `doc/Lerc_ByteStream_Specification.pdf`, the **`Lerc2 v6` header is `90` bytes** (`6` B `"Lerc2 "` + `4` B `int` `version` + `4` B `uint` `checksum` + `8 * 4` B `int`s `[nRows, nCols, nDepth, numValidPixel, microBlockSize, blobSize, dt, nBlobsMore]` + `4 * 1` B `Byte`s `[bPassNoDataValues, bIsInt, bReserved3, bReserved4]` + `5 * 8` B `double`s = `90` bytes; `v4`/`v5` was `66` bytes; `76` omits the first `14` bytes). Moreover, `bPassNoDataValues` and `bIsInt` are **1-byte `Byte` (`uint8`)** fields, not `int32`. Also note the 5th blob section (**`Data Ranges`**, storing `nDepth * 2 * sizeof(T)` min/max bounds in `v4+` when non-constant) sits between the RLE mask and pixel values.
  2. **Checksum placement (line 72)**: Paper calls item 4 *"Control Signature & Integrity Checksum: End-of-blob `Fletcher-32` digest validation"*. In `Lerc2.cpp:592-601, 739-744, 1017-1027`, the `uint32` Fletcher-32 checksum is stored in the **header at byte offset `10..13`** (covering bytes `[14 .. blobSize)`), not at the end of the blob, and there is no trailing control signature.
  3. **`Lerc2 v3` vs. `v4` (`@tbl-versions`, lines 79-82)**: Per `Lerc2.h:38-67`, `Lerc2 v2` added 8-bit delta-Huffman coding; **`Lerc2 v3` added the whole-blob Fletcher-32 checksum and aligned `uint32` `BitStuffer2` buffers**; and **`Lerc2 v4` added `nDepth > 1`, noisy integer bit-plane dropping, AND extended 8-bit Huffman coding from delta-only to trying both `delta` and `orig`**. `@tbl-versions` wrongly credits `trying raw + delta` to `v3` and omits `v3`'s signature Fletcher-32 checksum.
- **Concrete Fix**:
  - Correct line 66 to **90-Byte Fixed Binary Header (`Lerc2 v6`)** with exact C++/`Lerc_ByteStream_Specification.pdf` field names and sizes (`8` `int32`s including `nBlobsMore`, `4` `uint8`/`Byte` flags `bPassNoDataValues, bIsInt, bReserved3, bReserved4`, and `5` `double`s), add the `Data Ranges` region for `v4+`, and move the Fletcher-32 checksum note to the header (offset `10..13`, covering bytes `14..blobSize`).
  - Move `Fletcher-32 checksum + aligned BitStuffer2 buffer` into the `Lerc2 v3` row of `@tbl-versions` and move `extending 8-bit Huffman to both orig and delta` into `Lerc2 v4`.

---

### P1 Important

#### [P1-1] Misstated Esri license notice clause and restriction scope (`Section 1` vs. `Clause 3`)
- **Location**: `papers/lerc/lerc-compression-paper.qmd:26`
- **Evidence**: Paper states *"early Apache-licensed releases carried a field-of-use restriction (`Section 1` of the earlier Esri license notice) restricting certain competing implementations"*. Live `Esri/lerc` `v1.0/NOTICE.TXT` and `v2.0/NOTICE` show the restriction was in **`NOTICE` referencing Apache 2.0 `Clause 3 - Grant of Patent License`**, limiting the patent grant *"for the following fields of use: GIS, terrestrial and extra-terrestrial mapping, and other related earth sciences applications"* (removed in `v2.1` on `2019-12-26`), not `Section 1` and not an anti-competitor clause.
- **Concrete Fix**: Replace `Section 1 of the earlier Esri license notice` and `restricting certain competing implementations` with `the Clause 3 patent grant in NOTICE` limiting patent rights to *"GIS, terrestrial and extra-terrestrial mapping, and other related earth sciences applications"*.

#### [P1-2] Inaccurate NASA SZIP patent expiration timeline and `libaec` release chronology
- **Location**: `papers/lerc/lerc-compression-paper.qmd:35, 39` (`@tbl-patents`) and `lerc-compression-paper.bibtex:104, 112, 120`
- **Evidence**:
  - Paper claims `libaec` was authored *"after patents expired (pre-1995 patents expired by 2015)"*. Live Google Patents legal-status records show `US5448642A` (priority `1992-05-12`, filed `1994-02-14`, granted `1995-09-05`) expired at statutory lifetime in **2012**, whereas `US5687255A` (filed `1995-01-03`, granted `1997-11-11`) and continuation `US5822457A` (filed `1997-11-10`, priority `1995-01-03`, granted `1998-10-13`) both **lapsed early for nonpayment of maintenance fees** on **`2009-11-11`** and **`2010-10-13`**, respectively (`Expired - Fee Related`).
  - Matching that chronology, DKRZ released `libaec v0.1` on **`2013-05-21`** (`dkrz-sw/libaec` `CHANGELOG.md`), two years before 2015, and `libaec/README.md` cites CCSDS 121.0-B-3 Section A3 stating the standard is not known to be subject to patent rights.
- **Concrete Fix**: Update `@tbl-patents` and Sec. 1.1 prose to state accurately that `US5448642A` expired in 2012 and `US5687255A`/`US5822457A` lapsed in 2009–2010 (`Expired - Fee Related`), enabling DKRZ's initial `libaec v0.1` release in May 2013 (`BSD-2-Clause`). Also clarify filing vs. priority dates (`1994/1995` for `US5448642A`; `1997/1998` cont. of `1995` for `US5822457A`).

#### [P1-3] `JEP 508` title error (`Ninth` vs. `Tenth Incubator`) and Apache SIS Panama FFM misrepresentation
- **Location**: `papers/lerc/lerc-compression-paper.qmd:307` (`@tbl-java`) and `lerc-compression-paper.bibtex:360-365`
- **Evidence**:
  1. Live `https://openjdk.org/jeps/508` is **`JEP 508: Vector API (Tenth Incubator)`** (delivered in **JDK 25**, owner Ian Graves), whereas `Ninth Incubator` was **`JEP 489`** (JDK 24).
  2. `@tbl-java` (line 307) claims Option B is required for `Apache SIS (strict pure-Java policy @apache_sis_site)`. Live `https://sis.apache.org/formats.html` and the `apache/sis` repository explicitly document **Project Panama FFM** bindings in `optional/src/org.apache.sis.storage.gdal` (`GDALStore`) and `incubator/src/org.apache.sis.storage.gsf/.../panama/`. Only SIS's `endorsed/` core format modules (`org.apache.sis.storage.geotiff`) avoid mandatory native dependencies.
- **Concrete Fix**: Fix `openjdk_jep508` title to `JEP 508: Vector API (Tenth Incubator)` (or cite `JEP 489` if `Ninth` is intended), and rephrase the Apache SIS note in `@tbl-java` to distinguish SIS's pure-Java `endorsed` GeoTIFF module (`org.apache.sis.storage.geotiff`) from its `optional` Panama FFM GDAL module (`org.apache.sis.storage.gdal`).

#### [P1-4] Architectural inaccuracies in Java `ImageIO-Ext` / `GeoTools` integration design (Sec. 7.4)
- **Location**: `papers/lerc/lerc-compression-paper.qmd:296-302`
- **Evidence from live `imageio-ext` and `geotools` sources**:
  1. **`PrivateTIFFTagSet.java` already defines `TAG_GDAL_NODATA = 42113`** (lines 38–50, alongside `TAG_GDAL_METADATA = 42112` and `COMPRESSION_ZSTD = 50000`). Line 296 instructs implementers to *"recognize `TAG_GDAL_NODATA = 42113`"* as if missing; only `COMPRESSION_LERC = 34887` and `TAG_LERC_PARAMETERS = 50674` (`LercParameters` `TIFFTag`) are missing.
  2. **`aircompressor` dependency scope (line 299)**: `io.airlift:aircompressor:2.0.3` is a **direct** dependency in `imageio-ext/plugin/tiff/pom.xml`, not a "transitive dependency of `imageio-ext-tiff`" (it is transitive for `gt-geotiff`).
  3. **Zstd decompressed buffer size for `LERC_ZSTD`**: `TIFFZSTDDecompressor` passes fixed `bytesPerRow * srcHeight` to `ZstdDecompressor.decompress(...)`. For `LERC_ZSTD`, Zstd decompresses to a **variable-length LERC blob** (not raw pixels), so `TIFFLercDecompressor` must query `ZstdDecompressor.getDecompressedSize(...)` (with a streaming `ZstdInputStream` fallback if content size is absent in the frame header).
  4. **Mask & `NoData` propagation seam**: `TIFFDecompressor.decodeRaw(byte[] b, int dstOffset, int bitsPerPixel, int scanlineStride)` returns pixels only in `byte[] b` and has no mask output parameter (though `TIFFImageReader:1700` already passes `setNoData(noData)` and `protected IIOMetadata metadata`). Meanwhile, `GeoTiffReader.java:411-419` only sets `noData` and emits `NoDataContainer.GC_NODATA` when `metadata.hasNoData()` (`TAG_GDAL_NODATA`) is present. Thus, LERC GeoTIFFs lacking `TAG_GDAL_NODATA` that rely solely on LERC's RLE mask will silently lose `NoData` semantics in `GeoTools` unless `GeoTiffReader` detects LERC masks or propagates an Eclipse ImageN (`org.eclipse.imagen`) `ROI` / `NoDataContainer(Double.NaN)`.
- **Concrete Fix**: Refine items 1–3 in Sec. 7.4 to reflect `PrivateTIFFTagSet`'s existing `TAG_GDAL_NODATA`, `aircompressor`'s direct `imageio-ext-tiff` dependency, `ZstdDecompressor.getDecompressedSize` / `ZstdInputStream` sizing, and the `TIFFDecompressor` / `GeoTiffReader` mask-to-`NoDataContainer`/`ROI` contract.

#### [P1-5] GDAL creation options vs. `libtiff` pseudo-tags in `@tbl-ecosystem` and `lerc-rs` `unsafe` boundary wording
- **Location**: `papers/lerc/lerc-compression-paper.qmd:94, 106`
- **Evidence**:
  1. Line 106 (`@tbl-ecosystem`, GDAL row) states *"Pseudo-tags `MAX_Z_ERROR`, `LERC_VERSION`, `ADD_COMPRESSION`"*. Verified against `OSGeo/gdal` (`frmts/gtiff/geotiff.cpp`, `gtiffdataset_write.cpp`, `gtiff.html`): `MAX_Z_ERROR` is a GDAL `GTiff`/`COG` creation option (`TIFFTAG_LERC_MAXZERROR` in `libtiff`), whereas `LERC_VERSION` (`TIFFTAG_LERC_VERSION`) and `ADD_COMPRESSION` (`TIFFTAG_LERC_ADD_COMPRESSION`) are **`libtiff` pseudo-tags NOT exposed as GDAL creation options** (GDAL selects additional compression via `COMPRESS=LERC_DEFLATE`/`LERC_ZSTD` and never sets `TIFFTAG_LERC_VERSION`).
  2. Line 94 claims *"Every compression and decompression core module enforces `#![forbid(unsafe_code)]` over `core` and `alloc`... isolating minimal pointer conversion inside `src/ffi.rs` (... `std::panic::catch_unwind`...)"*. Note that `schwehr/lerc-spork/rust/src/lib.rs` sets `#![deny(unsafe_code)]` at the crate root (with `#![forbid(unsafe_code)]` on individual core modules like `codec.rs`), and `src/ffi.rs` uses `std::panic::catch_unwind` (requiring `std` at the FFI boundary rather than pure `core`+`alloc`).
- **Concrete Fix**: Move `TIFFTAG_LERC_VERSION` / `TIFFTAG_LERC_ADD_COMPRESSION` into the `libtiff` row (and clarify `MAX_Z_ERROR` / `MAX_Z_ERROR_OVERVIEW` are the GDAL options, also noting in Sec. 7.2 that unlocking `v2.6` in GDAL requires **both** `tif_lerc.c` and exposing `LERC_VERSION` in GDAL `GTiff`). Clarify `#![deny(unsafe_code)]` at crate root vs. `#![forbid(unsafe_code)]` on core modules in `lerc-rs`.

---

### P2 Minor

#### [P2-1] Minor BibTeX field inaccuracies (`imageio_ext_tiff_reader`, `li2023_sperr`, `US5687255A`/`US5822457A`)
- **Location**: `papers/lerc/lerc-compression-paper.bibtex:111, 119, 257, 313`
- **Evidence**:
  - `imageio_ext_tiff_reader` (`line 313`): Title includes `PrivateTIFFTagSet`, but `url` links only to `TIFFImageReader.java`. Split into two entries or link `PrivateTIFFTagSet.java` explicitly.
  - `li2023_sperr` (`line 257`): Crossref `container-title` is `2023 IEEE International Parallel and Distributed Processing Symposium (IPDPS)` (BibTeX omits `2023`).
  - `patent_us5687255a` / `patent_us5822457a` (`lines 111, 119`): Full USPTO title is `Pre-coding method and apparatus for multiple source or time-shifted single source data and corresponding inverse post-decoding method and apparatus`.
  - Note: All 54 BibTeX entries resolve cleanly via Crossref or live HTTP (`ainsworth2019_mgard` and `ryan2009_gmrt` return HTTP 403 on raw bot-filtered publisher redirects, but both DOIs verify `200 OK` via `api.crossref.org` with exact matching authors, titles, journals, volumes, and pages).

#### [P2-2] `MAX_Z_ERROR_OVERVIEW` omission in GDAL practitioner checklist
- **Location**: `papers/lerc/lerc-compression-paper.qmd:254-259`
- **Evidence**: In `OSGeo/gdal/frmts/gtiff/geotiff.cpp:1301` and `gtiffdataset_write.cpp:107`, GDAL exposes `MAX_Z_ERROR_OVERVIEW` (defaulting to `MAX_Z_ERROR`), which practitioners building COGs frequently need when overviews can tolerate looser `MaxZError` than the full-resolution base layer. Adding one bullet note strengthens Sec. 6.

#### [P2-3] `US9002126B2` expiration and `US9473785B2` claim scope in `@tbl-patents`
- **Location**: `papers/lerc/lerc-compression-paper.qmd:34`
- **Evidence**: Google Patents lists `US9002126B2` expiration as `2032-11-06` (reflecting 20 years from `2012-05-04` plus 186 days patent term adjustment) and `US9473785B2` (filed `2015-03-02`, continuation) expanding apparatus/system claims. Noting the 2032 patent horizon alongside the unconditional 2019 Apache 2.0 `Clause 3` grant reinforces why LERC is safe for long-term open deployment.

---

## Prompt Completeness Verification

All user-prompt requirements are substantively covered across the manuscript:
1. **Background, patents, licensing**: Sec. 1 (`#sec-intro`, `#sec-patents`)
2. **In-depth algorithm & all versions (`Lerc1`, `Lerc2 v1`–`v6`)**: Sec. 2 (`#sec-quant-math`, `#sec-bitstream`, `#sec-versions`, `#sec-spork-rust`) — *fix P0-3*
3. **Real-world corpus (topo & bathy lidar, `GEM-15` satellite stereo, sonar, land & underwater)**: Sec. 4.2 (`#sec-corpus`, `@tbl-corpus`, `@fig-corpus`)
4. **`LERC`+`ZSTD`/`DEFLATE` levels, `MAX_Z_ERROR`, predictors, `libaec`/SZIP & baselines**: Sec. 5 (`#sec-lossless`, `#sec-lossy`, `#sec-sweeps`, `@tbl-lossless`, `@tbl-lossy`, `@fig-rd`–`@fig-threads`)
5. **Ecosystem support matrix (`Esri`, `GDAL`, `libtiff`, etc.)**: Sec. 3 (`#sec-ecosystem`, `@tbl-ecosystem`) — *fix P0-2, P1-5*
6. **C++ `libtiff` / GDAL practitioner recommendations**: Sec. 6 (`#sec-recommendations`, `@tbl-recommendations`)
7. **Future directions (intra-tile parallelism, `HDF5`/containers, algorithmic improvements, `GeoTools` & general Java TIFF systems)**: Sec. 7 (`#sec-future-parallel`, `#sec-future-containers`, `#sec-future-algo`, `#sec-future-java`, `@tbl-java`) — *fix P1-3, P1-4*
