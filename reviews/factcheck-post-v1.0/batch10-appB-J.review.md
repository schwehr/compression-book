# Fact-check review: batch10-appB-J (post-v1.0 pass)

## 1. Scope

Files reviewed (and their paired `.bibtex` files):

| File | How thoroughly |
| :--- | :--- |
| `app-b-codec-matrix.qmd` | Every row read. Licences checked against the GitHub API / upstream LICENSE files for 28 repositories; all DOI entries checked against Crossref; local capability section re-run in `.venv`. Tag numbers, standard numbers, bit depths, and block sizes were checked from memory except where a source is named below, so this file is the least completely source-verified of the batch. |
| `app-c-corpus-catalog.qmd` | Fully recomputed. All 71 manifest rows, the totals table, the 17 grid rows, and the 10 sample rows were compared by script against `bench/cache/full_corpus/corpus_manifest.json`, `bench/corpus/make_synthetic_grid.py`, `data/PROVENANCE.md`, `sha256sum data/samples/*`, and `bench_results.parquet`. |
| `app-d-math-cheatsheet.qmd` | Every formula and constant recomputed by hand. |
| `app-e-decision-trees.qmd` | Every leaf read. Compared with chapter 40's recommendations and with per-dtype medians from `bench_results.parquet`. The appendix quotes no benchmark numbers. Recommendations were not individually re-derived from the benchmark. |
| `app-f-security-cve-catalog.qmd` | All 17 CVE records fetched from `https://cveawg.mitre.org/api/cve/<id>`; five also from the NVD API. Taxonomy arithmetic recomputed. |
| `app-h-glossary.qmd` | All 230 entries read; alphabetical order checked in every letter section. Definitions were checked from memory except for the entries changed below, which were checked against a fetched source. |
| `app-i-cookbook.qmd` | `code/app_i/cookbook_recipes.py` and `code/app_i/test_app_i.py` run; every GDAL option tested locally against GDAL 3.13.2 and the GDAL driver docs. |
| `app-j-bibliography.qmd` | Every entry checked; DOI entries against Crossref; the Silica abstract fetched from Nature. |

## 2. Changes made

Line numbers are post-edit.

### Appendix B

| # | file:line | Original claim | What was wrong | Evidence | New text |
| :-- | :--- | :--- | :--- | :--- | :--- |
| 1 | `app-b-codec-matrix.qmd:18-20` | TIFF 6.0 is "Public Domain" (rows `NONE`, `PACKBITS`, `CCITTRLE`) | TIFF 6.0 is an Adobe-copyrighted specification, not public domain | Copyright page of `tiff6.pdf` (the URL already in `app_b_tiff6`) | "Adobe-published, royalty-free" |
| 2 | `:20` | `CCITTRLE` "Recovers at EOL or strip boundary" | Compression 2 has no EOL codes | `tiff6.pdf` section 10: "New rows always begin on the next available byte boundary. No EOL code words are used." | "No `EOL` codes (rows are byte-aligned); an error can run to the strip end" |
| 3 | `:29` | Brotli / Bzip2 / Snappy licences "RFC 7932 / BSD / Apache-2.0" | Snappy is BSD-3, not Apache-2.0; Brotli is MIT | `google/snappy` `COPYING` (BSD text); GitHub API `google/brotli` = MIT | "RFC 7932 (`brotli`: MIT) / BSD-style (`bzip2`) / BSD-3 (`snappy`)" |
| 4 | `:25` | JBIG support: `imagecodecs` (`jbig`) | `imagecodecs` has no `jbig` codec | `dir(imagecodecs)` in `.venv` (2026.11.11) | "`libtiff` (via `JBIG-KIT`)" |
| 5 | `:50` | JPEG XL "`256x256` LF/HF groups" | Only HF groups are 256x256; LF groups are 2048x2048 | JPEG XL group structure (from memory of ISO/IEC 18181-1; not re-fetched) | "`256x256` HF groups (`2048x2048` LF groups)" |
| 6 | `:53` | `PIXARLOG` "(`DEFLATE` CRC)" | zlib streams carry Adler-32, not a CRC | RFC 1950 | "(`zlib` `Adler-32`)" |
| 7 | `:69` | BC6H/BC7 tools "`astc-encoder` / `bc7enc`" | `astc-encoder` does not encode BC7 | Upstream scope of `ARM-software/astc-encoder` (from memory) | "`bc7enc` / `DirectXTex`" |
| 8 | `:71` | KTX2 "`ETC1S` VQ + `Zstd`" | ETC1S is supercompressed with BasisLZ, not Zstd | `KhronosGroup/KTX-Specification` `ktxspec.adoc`: scheme 1 = BasisLZ / ETC1S | "`ETC1S` + `BasisLZ` or `UASTC` + `Zstd`" |
| 9 | `:72` | FFV1 support: `imagecodecs` (`ffv1` via wrappers) | No such codec in `imagecodecs` | `dir(imagecodecs)` | "`FFmpeg`, `PyAV`" |
| 10 | `:83` | LERC "header bounds checks in v4.2+" | Unsupported; the real integrity feature is a Fletcher-32 checksum | `Esri/lerc` `src/LercLib/Lerc2.cpp` lines 592-599 (`version >= 3`, `ComputeChecksumFletcher32`) | "`Lerc2` blob header carries a `Fletcher-32` checksum from codec version 3" |
| 11 | `:84` | CCSDS 121 support via `hdf5plugin` | `hdf5plugin` registers no AEC/SZIP filter | `hdf5plugin.FILTERS` in `.venv` | "`imagecodecs` (`aec`, `szip`), `HDF5` built-in `SZIP` filter" |
| 12 | `:85` | CCSDS 122: "`16`-block independent segments", "Segment headers prevent cascade beyond 16 blocks", "`u8/u16` (`<= 25b/28b`)", "`IWT` (`9/7M`) or `FPW`" | Segments hold `S` blocks with `16 <= S <= 2^20`; 16 blocks is a gaggle. Terminology did not match the standard | CCSDS 122.0-B-2 (`https://ccsds.org/Pubs/122x0b2e1.pdf`) sections 3.2.1, 4.1: "A segment is defined as a group of S consecutive blocks ... 16 <= S <= 2^20"; "Each gaggle consists of 16 blocks"; bit depth "varies from 25 to 28 bits" | Row rewritten with those facts and cited to new `app_b_ccsds122` |
| 13 | `:88` | "`ICER`: `2D` DWT + reversible color + bitplane" | ICER has no colour transform | Kiely and Klimesh, IPN PR 42-155 (fetched): reversible integer wavelets, context modelling, entropy coder; no colour stage | "`ICER`: reversible integer `2D` DWT + context-modelled bit-plane coding [@app_b_icer]" |
| 14 | `:91` | GRIB2 "`5.0`/`5.2`/`5.3` complex packing + spatial diff" | Template 5.0 is simple packing | NCEP GRIB2 Table 5.0 (from memory; the page fetch returned no usable text) | "`5.0` simple packing; `5.2`/`5.3` complex packing (`5.3` adds spatial differencing)" |
| 15 | `:104` | Pcodec "`256`-value pages" | 256 is the batch size; pages hold many batches | `pcodec/pcodec` `docs/format.md` lines 152-154 | "`256`-number batches inside pages" |
| 16 | `:105` | FPZIP support: `imagecodecs` (`fpzip`) | No such codec in `imagecodecs` | `dir(imagecodecs)` | "`fpzip` (`LLNL/fpzip`)" |
| 17 | `:111` | MGARD licence BSD-3 | Apache-2.0 | GitHub API `CODARcode/MGARD` | "Apache-2.0" |
| 18 | `:112` | SPERR licence BSD-3 | Apache-2.0 | GitHub API `NCAR/SPERR` and its `LICENSE` | "Apache-2.0" |
| 19 | `:113` | TTHRESH licence BSD-3 | LGPL-3.0 | GitHub API `rballester/tthresh` | "LGPL-3.0" |
| 20 | `:128` | OpenVDB licence MPL-2.0 | Relicensed to Apache-2.0 | `AcademySoftwareFoundation/openvdb` `README.md` lines 31-38 | "Apache-2.0 (relicensed from MPL-2.0)" |
| 21 | `:129` | HEALPix "GPL/BSD (`healpy`)" | `healpy` is GPL-2.0; the BSD package is `astropy-healpix` | GitHub API for both | "GPL-2.0 (`healpy`) / BSD-3 (`astropy-healpix`)" |
| 22 | `:142` | "`89` compiled `*_encode` codecs spanning ... `fpzip` ..." | 89 functions exist but only 81 have a backing library; `fpzip` is not among them | `.venv` introspection: 89 `*_encode`, 81 with `.available`, no `fpzip` | "`89` `*_encode` functions (`81` of them with the backing library compiled in) ...; this build has no `fpzip`, `jbig`, or `ffv1` codec." |

### Appendix C

| # | file:line | Original claim | What was wrong | Evidence | New text |
| :-- | :--- | :--- | :--- | :--- | :--- |
| 23 | `app-c-corpus-catalog.qmd:135` | `hubble_deep_field_crop.png` is a "NASA/ESA HUDF center crop" | The scikit-image asset is the Hubble eXtreme Deep Field (release 2012-37) | `skimage.data.hubble_deep_field.__doc__`: "Hubble eXtreme Deep Field ... releases/2012/37" | "NASA/ESA Hubble eXtreme Deep Field (`XDF`) center crop via `skimage.data.hubble_deep_field()`" |
| 24 | `:139` | `astro_sample.fits` is "NASA GSFC FITS HUDF luminance" | The file is generated locally from the crop above; it is not a NASA GSFC sample file | `bench/corpus/fetch_open_samples.py` lines 260-276 | "Luminance of the `XDF` crop above, written locally as FITS with a WCS header via `astropy` (format reference: ...)" |
| 25 | `app-c-corpus-catalog.bibtex:49` | Title "Hubble Ultra Deep Field (STScI-PRC2012-37)" | Release 2012-37 is the XDF | Same docstring | "Hubble eXtreme Deep Field (XDF) (STScI-PRC2012-37)" |

### Appendix D

| # | file:line | Original claim | What was wrong | Evidence | New text |
| :-- | :--- | :--- | :--- | :--- | :--- |
| 26 | `app-d-math-cheatsheet.qmd:38-39` | `D(P = 0) = 2 D_MMSE` | The theorem is an upper bound; equality holds for posterior sampling, not for the optimal perfect-perception estimator | Blau and Michaeli 2018, the work already cited | `D(P = 0) <= 2 D_MMSE`, with the posterior-sampling equality stated separately |
| 27 | `:73` | Column header "Significand ($p$)" with values 10, 7, 23, 52 | Those are fraction-field widths; the significand has one more bit | IEEE-754 layouts | "Fraction bits ($p$)" |

### Appendix E

| # | file:line | Original claim | What was wrong | Evidence | New text |
| :-- | :--- | :--- | :--- | :--- | :--- |
| 28 | `app-e-decision-trees.qmd:18` | "QOI (RGB/RGBA) or LZ4-packed TIFF" | Neither libtiff nor GDAL GTiff has an LZ4 compression | `gdalinfo --format GTiff` `COMPRESS` list (also listed in Appendix B) | "QOI (RGB/RGBA) or LZ4 chunks (Zarr / HDF5)" |
| 29 | `:49` | MGARD-QoI preserves "linear/nonlinear QoIs (energy, flux)" | The cited MGARD work bounds linear quantities; energy is quadratic | Ainsworth et al. 2019 (QoI paper), consistent with Appendix B's "linear `QoI`" | "Preserve derived linear QoIs (averages, fluxes)" |
| 30 | `:58` | QoI guarantees from "`MGARD` / `ZFP` accuracy / `SZ3`" | ZFP accuracy mode and SZ3 bound pointwise error only | Lindstrom 2014; Liang et al. 2023 | "`MGARD` (bounds on linear `QoI`s); `ZFP` accuracy and `SZ3` bound only the pointwise error" |
| 31 | `:74` | "AVIF (... + cICP)" | `cICP` is the PNG chunk; AVIF signals CICP in an `nclx` colour box | AV1-AVIF / ISOBMFF (from memory) | "+ CICP nclx" |
| 32 | `app-e-decision-trees.bibtex:86` | T.88 year 2019 | Current edition is 08/2018 | `https://www.itu.int/rec/T-REC-T.88/en` lists T.88 (02/00) and (08/18) | `year = {2018}` |

### Appendix F

| # | file:line | Original claim | What was wrong | Evidence | New text |
| :-- | :--- | :--- | :--- | :--- | :--- |
| 33 | `app-f-security-cve-catalog.qmd:18` | `cpstriptotile()` (`tiffcp.c`) | Function name case and path | Red Hat bug 2240995 summary: "heap-based buffer overflow in cpStripToTile() in tools/tiffcp.c" | "`cpStripToTile()` (`tools/tiffcp.c`)" |
| 34 | `:21` | CVE-2020-27845 "via crafted JP2K" | The flaw is in the conversion/encoding path | MITRE record: "untrusted input to openjpeg's conversion/encoding functionality" | "via crafted input to the encoder" |
| 35 | `:25` | CVE-2024-11498 "unbounded recursion" | The record describes large stack use, not recursion | MITRE record: "use large amounts of stack space (up to 256mb is possible, maybe 512mb)" | "crafted file drives decoder stack use to `256 MB` or more" |
| 36 | `:27` | CVE-2019-17545 published "2019-10-13 (NVD; MITRE 2019-10-14)" | NVD `published` is 2019-10-14T02:15, MITRE 2019-10-14T01:07 | NVD API and MITRE API | "2019-10-14 (MITRE)" |
| 37 | `:30` | CVE-2021-45830 function only | Source file missing | MITRE record names `/hdf5/src/H5Fint.c` | adds "(`H5Fint.c`)" |
| 38 | `:42` | "Turing-complete virtual computer ... to break pointer authentication" | The Project Zero post says neither | Post text: "over 70,000 segment commands ... a small computer architecture with features such as registers and a full 64-bit adder and comparator"; "bootstrapping operations for the sandbox escape exploit" | Reworded to exactly that |
| 39 | `:73` | "`Wasmtime`/`Lucet`" | Lucet is retired upstream | From memory; removed rather than replaced | "`Wasmtime`" |
| 40 | `app-f-security-cve-catalog.bibtex:22` | Project Zero URL `.../a-deep-dive-into-an-nso-zero-click.html` | Returns 404 | `curl`: 404; `https://projectzero.google/2021/12/a-deep-dive-into-nso-zero-click.html` returns 200 with the post | URL replaced |
| 41 | `app-f-security-cve-catalog.bibtex:43` | Title `cpstriptotile()` | Same as #33 | Same | `{cpStripToTile}()` |

### Appendix H

| # | file:line | Original claim | What was wrong | Evidence | New text |
| :-- | :--- | :--- | :--- | :--- | :--- |
| 42 | `app-h-glossary.qmd:15` | Entry "`AAC` / `AEC`: Adaptive Entropy Coding" | AAC is not an abbreviation of this; entry renamed and moved to keep order | `libaec` naming | "`AEC` (`libaec`)", placed between `ADIOS2` and `AEP` |
| 43 | removed (was `:38`) | "`BCW`: Block-based predictive or bidirectional context weighting used in lossless raster coding" | No such term is used anywhere in the book and I could find no source for it | `grep -rn BCW book/` finds only this line | Entry deleted (glossary now has 229 entries) |
| 44 | `:48` | Blau-Michaeli: perfect realism "doubles MSE distortion" | Upper bound, as in #26 | Same | "costs at most a doubling ... with equality for posterior sampling" |
| 45 | `:138` | HTJ2K "single-pass `FBCOT`" | The HT block coder has a cleanup pass plus optional refinement passes (Appendix B says 1-3) | T.814 structure | "the `FBCOT` block coder (a `MagSgn`/`MEL`/`VLC` cleanup pass plus optional refinement passes)" |
| 46 | `:164` | Landauer limit `2.85e-21 J` at 300 K | `1.380649e-23 * 300 * ln 2 = 2.871e-21` | Recomputed | `2.87e-21 J` |
| 47 | `:177` | MGARD = "Multilevel Grid Adaptive Reduction of Data" | Wrong expansion | `CODARcode/MGARD` README line 5: "MultiGrid Adaptive Reduction of Data" | Corrected |
| 48 | `:212` | Project Silica: "borosilicate ... multi-bit phase voxels ... >10,000-year" | Mixed the two results of the paper | Nature abstract (fetched): 4.8 TB, 301 layers, 120 mm square 2 mm plate; borosilicate is the extension, with the 10,000-year ageing result | Rewritten to the abstract's facts, cited to new `app_h_silica2026` |
| 49 | `:264` | "`Zarr v3` (`ZEP0002`) ... trailing-footer sharding" | ZEP0001 is the v3 core; ZEP0002 is sharding; the index may sit at the start or end | zarr-specs `sharding-indexed/index.rst`: `index_location` is `start` or `end`, default `end` | Entry rewritten |

### Appendix I

| # | file:line | Original claim | What was wrong | Evidence | New text |
| :-- | :--- | :--- | :--- | :--- | :--- |
| 50 | `app-i-cookbook.qmd:81` | COG driver "defaults `MAX_Z_ERROR_OVERVIEW` appropriately" | Vague | GDAL `cog.rst`: "The default is the value of MAX_Z_ERROR" (since 3.8) | "(GDAL 3.8 and later) defaults `MAX_Z_ERROR_OVERVIEW` to the same value" |
| 51 | `:176` | JPEG to JPEG XL saves "roughly `15%-35%`" | No source for the range; Appendix E says about 20%; 33.5% is this appendix's own tiny test file | Recipe output (33.54%) | "roughly `20%` (`33.5%` on the tiny test JPEG in the summary above)" |

### Appendix J

| # | file:line | Original claim | What was wrong | Evidence | New text |
| :-- | :--- | :--- | :--- | :--- | :--- |
| 52 | `app-j-bibliography.qmd:32` | "the `2 D_MMSE` penalty" | As #26 | Same | "perfect realism costs at most `2 D_MMSE` in MSE" |
| 53 | `:33` | "`4.8 TB` multi-layer borosilicate optical glass plates rated for >10,000-year" | As #48 | Nature abstract | Rewritten to the abstract's facts |
| 54 | `app-j-bibliography.bibtex:110` | Klöwer et al. author list ends at Düben | Fifth author missing | Crossref: Klöwer; Razinger; Dominguez; Düben; Palmer | "and Palmer, Tim N." added |
| 55 | `app-j-bibliography.bibtex:172` | OpenJPH author "Taubman, David S." | Repository owner is Aous Naman | GitHub API `aous72` name = "Aous Naman" | "Naman, Aous Thabit and {OpenJPH Contributors}" |

## 3. Additions

- `app-b-codec-matrix.bibtex`: `app_b_ccsds122` (CCSDS 122.0-B-2, September 2017, fetched) and `app_b_icer` (Kiely and Klimesh 2003, IPN Progress Report 42-155, fetched).
- `app-h-glossary.bibtex`: `app_h_silica2026` (same work as `app_j_silica2026`; DOI confirmed on Crossref, abstract fetched).
- `app-c-corpus-catalog.qmd:23`: "(rows x columns)" after `19,232 x 6,848`, because the layout code gives width 6,848 and height 19,232.
- `app-b-codec-matrix.qmd:142`: the note that this build has no `fpzip`, `jbig`, or `ffv1` codec.

No larger additions were made. Nothing a reader would expect in these reference appendices looked missing to me, apart from the items under Cross-batch.

## 4. Unverified

Left in place; I could not confirm these against a fetched primary source.

- Appendix B, FPZIP row: "leading-zero bitplane coder". I believe fpzip range-codes the residuals, but did not fetch the paper.
- Appendix B licence cells for `FPC` (BSD) and `Gorilla` / `Chimp` (Apache-2.0): no repository found to check.
- Appendix B: `GIF89a` "(1989)", LZW patent expiry "2003-2006", CCSDS 123 dtype range "`u8/u16/i16`", JPEG XS "Royalty-bearing", and most tag numbers, maximum dimensions, and bit-depth ranges were checked from memory only. Changes #5, #7, #14, #31, #39 rest on memory too.
- Appendix B: GitHub reports no SPDX licence for `c-blosc2`, `KTX-Software`, `lz4`, `wuffs`, and `zune-image`; I did not open their licence files. (`snappy`, `SZ3`, `bitshuffle` were opened and match the table.)
- Appendix C: "Kurt Schwehr's `83`-panel `gdal-autotest2` test grid". The only support is the docstring of `make_synthetic_grid.py`; rows 0-13 do hold 83 panels.
- Appendix C: licence statements for `moon_pd.png` and `text_corner_pd.png`.
- Appendix E: the recommendations agree with chapter 40 but I did not test each one against the benchmark.
- Appendix F: Huffman-table detail for CVE-2023-4863, "`Xpdf JBIG2`" for CVE-2021-30860, the Wuffs format list, and "`150+`" GDAL drivers are not in the CVE records and were not separately sourced.
- Appendix H: about 220 definitions were checked from memory only. Ones I am least sure of: `JEP 508` / JDK 25, `JPEG AI` numbering (`ISO 6048` / `T.840.1`), `NXU`, `PerCo`, the `CSF` peak range, and `OpenEXR` listing `HTJ2K`.
- Appendix J: Mahoney "(2013)" and the Library of Congress "(2024)" dates.

## 5. Cross-batch

- `book/chapters/ch42-future-info-limits-physics.qmd:55`: Landauer limit `2.85e-21 J/bit` at 300 K should be `2.87e-21` (see #46).
- `book/chapters/ch36-security-vulnerabilities.bibtex:20`: the Project Zero URL returns 404; the working URL is `https://projectzero.google/2021/12/a-deep-dive-into-nso-zero-click.html` (see #40).
- `book/chapters/ch13-bilevel-palette-codecs.qmd:202`: heading "`JBIG2` Turing-Complete VM Exploit". The Project Zero post does not use "Turing-complete" (see #38).
- `data/PROVENANCE.md` and `bench/corpus/fetch_open_samples.py` (lines 94, 276) call the Hubble image "HUDF"; scikit-image documents it as the eXtreme Deep Field. `PROVENANCE.md` also links `astro_sample.fits` to the NASA GSFC FITS samples page although the file is generated locally.
- `BIBLIOGRAPHY.bib` needs regenerating. `tools/check_citations.py --require-primary-links` reports my three new keys (`app_b_ccsds122`, `app_b_icer`, `app_h_silica2026`) as missing from it, together with five keys from other batches (`ch43_jpegai_workplan`, `app_a_ijg_changelog`, `app_a_oais3`, `app_g_oais3`, `app_g_png2`).
- The glossary now has 229 entries, not 230, after the `BCW` deletion. Any text elsewhere that quotes 230 needs updating; I did not find one in my files.

## 6. Checked and correct

- Appendix F: all 17 CVE identifiers exist and match the named library, vulnerability class, affected versions, and MITRE publication date (MITRE CVE API). The two-date HDF5 rows (NVD 2024-05-14, MITRE 2024-05-09) are right (NVD API). `65536 x 65537 x 4 mod 2^32 = 262,144`. Fifield figures: `5,461,307,620 / 42,374 = 128,883`. `MAX_IMAGE_PIXELS = 89,478,485`. GDAL options `GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR`, `GDAL_VRT_ENABLE_PYTHON=NO`, and `allowed_drivers` are real.
- Appendix C: 71 of 71 manifest rows match the manifest on id, domain, shape, dtype, NoData, raw bytes, disk bytes, licence, and hash prefix. Totals: 8 / 63 / 71 datasets; `5,598,539,776`, `424,941,568`, `6,023,481,344` raw bytes; `706,870,262`, `424,949,632`, `1,131,819,894` disk bytes; ratios `8.65x` and `7.92x`. All 101 panel ids match `PANELS` in row and column order. Grid dimensions for both profiles follow from the `Layout` class. `bench_results.parquet` has 3,736 rows, 80 codecs, 50 datasets (8 grid plus at most 3 per domain). All 10 sample sizes and SHA-256 prefixes match the files on disk; total `2,297,310` bytes. `ZSTD_LEVEL=9`, 512-pixel tiles, and the seeding scheme match the generator code.
- Appendix D: all entropy, rate-distortion, DCT, 5/3 and 9/7 lifting, MED, Lorenzo, YCbCr, RCT, CIELAB, OKLab, IEEE-754, SSIM, and FITS-quantization formulas and constants. Gish-Pierce `0.2546` bits and `1.533 dB`; `6.0206 dB` per bit; `1/192 = 0.52%`. Ten DOIs resolve to the cited works (Crossref).
- Appendix I: the seven recipe results in the summary callout reproduce exactly; `pytest code/app_i/test_app_i.py` passes (1 test). ZFP example gives 16,384 to 1,792 bytes with max error 2.46e-5. On GDAL 3.13.2 the COG driver accepts `PREDICTOR=3` as a documented alias of `FLOATING_POINT`, and `LEVEL`, `BLOCKSIZE`, `MAX_Z_ERROR`, `MAX_Z_ERROR_OVERVIEW` exist; `COMPRESS_OVERVIEW` and `PREDICTOR_OVERVIEW` work for internal overviews (GDAL 3.6 and later per `gtiff.rst`). `imagecodecs.htj2k_encode(level=0)` round-trips. Library versions quoted in the intro match `.venv`.
- Appendix B: `GDAL 3.13.2 "Iowa City", released 2026/07/20`; the `hdf5plugin` filter list; 20 DOI entries match Crossref on title, authors, and year; licences for `fpzip`, `zfp`, `pcodec`, `ALP`, `LERC`, `H3`, `S2`, `qoi`, `libdeflate`, `xbitinfo`, `OpenEXR`, `bitshuffle`, `SZ3`.
- Appendix H: alphabetical order holds in every letter section; the four hydrography entries (`BAG`, `Bathymetry` / `Hydrography`, `IHO S-44` / `TVU`, `S-102`) read correctly and use hydrography, not hydrology. `D8` and `DEM` use "hydrological" correctly for drainage.
- Appendix J: Shannon 1948, Cover and Thomas, Salomon, Sayood, Taubman and Marcellin, Calderbank et al., Lindstrom, Ainsworth et al. (QoI), Blau and Michaeli, and the Silica paper all match Crossref.
- No "LiDAR" capitalisation or hydrology/hydrography misuse found in these files.

## Tool results

- `.venv/bin/python tools/check_book.py`: OK, 59 files, 0 errors.
- `.venv/bin/python tools/check_xrefs.py`: OK.
- `.venv/bin/python tools/check_bench_consistency.py`: OK, 187 assertions, 0 mismatches.
- `.venv/bin/python tools/check_citations.py --require-primary-links`: 8 errors, all "missing from BIBLIOGRAPHY.bib" (3 mine, 5 from other batches); cleared by regenerating the bibliography.
- `.venv/bin/pytest code/app_i/test_app_i.py`: 1 passed.
