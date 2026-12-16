# Research Dossier 1.7: LibTIFF, GDAL, LERC, and libaec / SZIP

*   **Dossier ID:** `1.7`
*   **Status:** Phase 1 Draft
*   **Last Verified:** 2026-12-13

---

## 1. Scope & Chapters Fed

This dossier catalogs the primary specifications, tag registries, library source files, creation options, and exact byte/constant definitions for the `libtiff` / GDAL raster ecosystem, general-purpose lossless codecs (`DEFLATE`/`libdeflate`, `ZSTD`, `LZMA`, `LZW`), HDR log-domain TIFF codecs (`PIXARLOG`, `SGILOG`/`SGILOG24`), `szip`/`libaec` (CCSDS 121.0 Extended-Rice), Esri `LERC` (v1–v4 / Lerc2 v1–v6, plus `LERC_DEFLATE` and `LERC_ZSTD`), and `JPEG-LS` (`LOCO-I`).

*   **Feeds Chapters & Appendices:**
    *   **Ch 14** (*The LibTIFF and GDAL Ecosystem — Lossless & General-Purpose Codecs*, `ch14-libtiff-gdal-codecs.qmd`)
    *   **Ch 17** (*Error-Bounded Raster Compression — LERC and Near-Lossless Schemes*, `ch17-lerc-near-lossless.qmd`)
    *   **Ch 21** (*Lossless Scientific Array and Floating-Point Compressors*, `ch21-lossless-scientific-arrays.qmd` — `libaec`/`SZIP`)
    *   **Ch 8** (*Decorrelating Predictors and Bit-Level Preconditioners* — `PREDICTOR=2/3`, `DISCARD_LSB`)
    *   **Ch 31** (*Object Storage and Cloud-Optimized Architectures* — `COG` compression/overview interactions)
    *   **Appendix B** (*Complete Codec & Container Quick-Reference Matrix*, `app-b-codec-matrix.qmd`)
    *   **Appendix I** (*Command-Line and Python Engineering Cookbook*, `app-i-cookbook.qmd`)

---

## 2. Key Questions

1.  What are the exact TIFF `Compression` tag (`259`) and `Predictor` tag (`317`) constants, and which are Adobe-registered vs. `libtiff`-private (`50000+`)?
2.  How does `PREDICTOR=3` (`PREDICTOR_FLOATINGPOINT`) in `libtiff` (`tif_predict.c`) combine IEEE-754 byte-plane shuffling with horizontal byte differencing, and why does it interact strongly with `DEFLATE`/`ZSTD`?
3.  How do `GTiff` and `COG` drivers in GDAL map `ZLEVEL` (extending to `1..12` under `libdeflate`), `ZSTD_LEVEL` (`1..22`), `LZMA_PRESET` (`0..9`), `DISCARD_LSB`, `NBITS`, and `MAX_Z_ERROR` / `MAX_Z_ERROR_OVERVIEW`?
4.  How did Esri `LERC` evolve from `Lerc1` (32-bit float only) to `Lerc2` (v1–v6, C API v4.x), how do its quantization and validity-mask rules work, and what security size bounds were added in v4.2?
5.  How does `libaec` (`CCSDS 121.0-B`) replace proprietary `SZIP` (`libsz`) across HDF5, GRIB2, and scientific workflows?
6.  How does `JPEG-LS` (`ISO/IEC 14495-1` / `ITU-T T.87` / `LOCO-I`) achieve near-lossless bounded error (`NEAR`) and how does that compare to `LERC`?

---

## 3. Primary Sources Catalog

### Normative Specifications & Standards
*   [Adobe TIFF Revision 6.0 Specification (ITU-T Mirror PDF)](https://www.itu.int/itudoc/itu-t/com16/tiff-fx/docs/tiff6.pdf) — Base TIFF structure, IFDs, `Compression` tag `259`, `Predictor` tag `317`, `LZW`, `PackBits`, `CCITT`.
*   [LibTIFF BigTIFF Design Specification](https://libtiff.gitlab.io/libtiff/specification/bigtiff.html) & [LibTIFF Coverage of the BigTIFF Specification](https://libtiff.gitlab.io/libtiff/specification/coverage-bigtiff.html) — 64-bit offsets (`version = 43`, `TIFF_LONG8`/`SLONG8`/`IFD8`) breaking the 4 GiB Classic TIFF barrier.
*   [OGC GeoTIFF Standard v1.1 (OGC 19-008r4)](https://docs.ogc.org/is/19-008r4/19-008r4.html) — Normative georeferencing keys inside TIFF/BigTIFF containers.
*   [OGC Cloud Optimized GeoTIFF (COG) Standard v1.0 (OGC 21-026)](https://docs.ogc.org/is/21-026/21-026.html) — IFD ordering, tiling, overview layout, and HTTP range-read compliance.
*   [IETF RFC 1951: DEFLATE Compressed Data Format Specification v1.3](https://datatracker.ietf.org/doc/html/rfc1951) — LZ77 + Huffman specification underlying TIFF `ADOBE_DEFLATE` (`8`) and `DEFLATE` (`32946`).
*   [IETF RFC 8878: Zstandard Compression and the `application/zstd` Media Type](https://datatracker.ietf.org/doc/html/rfc8878) — LZ77 + FSE/Huffman specification underlying TIFF `COMPRESSION_ZSTD` (`50000`).
*   [ITU-T Recommendation T.87 / ISO/IEC 14495-1: JPEG-LS Baseline](https://www.itu.int/rec/T-REC-T.87/en) — Normative lossless and near-lossless (`NEAR`) `LOCO-I` specification.
*   [CCSDS 121.0-B-3: Lossless Data Compression (Blue Book, Issue 3, Aug 2020)](https://ccsds.org/publications/bluebooks/entry/3215/) ([PDF](https://ccsds.org/wp-content/uploads/gravity_forms/5-448e85c647331d9cbaf66c096458bdd5/2025/01//121x0b3.pdf)) — Normative Adaptive Entropy Coder (Extended-Rice) implemented by `libaec`/`SZIP`.

### Seminal Papers
*   Greg Ward Larson, *"LogLuv Encoding for Full-Gamut, High-Dynamic Range Images,"* Journal of Graphics Tools, vol. 3, no. 1, pp. 15–31, 1998 — [DOI: 10.1080/10867651.1998.10487485](https://doi.org/10.1080/10867651.1998.10487485).
*   Marcelo J. Weinberger, Gadiel Seroussi, and Guillermo Sapiro, *"The LOCO-I Lossless Image Compression Algorithm: Principles and Standardization into JPEG-LS,"* IEEE Transactions on Image Processing, vol. 9, no. 8, pp. 1309–1324, Aug. 2000 — [DOI: 10.1109/83.855427](https://doi.org/10.1109/83.855427).

### Upstream Reference Repositories & Driver Documentation
*   [LibTIFF Official Documentation](https://libtiff.gitlab.io/libtiff/) & [LibTIFF GitLab Repository](https://gitlab.com/libtiff/libtiff) — Including [`tif_predict.c`](https://gitlab.com/libtiff/libtiff/-/blob/master/libtiff/tif_predict.c), [`tif_pixarlog.c`](https://gitlab.com/libtiff/libtiff/-/blob/master/libtiff/tif_pixarlog.c), [`tif_luv.c`](https://gitlab.com/libtiff/libtiff/-/blob/master/libtiff/tif_luv.c), and [`tif_lerc.c`](https://gitlab.com/libtiff/libtiff/-/blob/master/libtiff/tif_lerc.c).
*   [GDAL GTiff Driver Documentation](https://gdal.org/en/stable/drivers/raster/gtiff.html) & [GDAL COG Driver Documentation](https://gdal.org/en/stable/drivers/raster/cog.html).
*   [Esri LERC GitHub Repository](https://github.com/Esri/lerc), [`doc/MORE.md`](https://github.com/Esri/lerc/blob/master/doc/MORE.md), [`src/LercLib/include/Lerc_c_api.h`](https://github.com/Esri/lerc/blob/master/src/LercLib/include/Lerc_c_api.h), and [`src/LercLib/Lerc2.h`](https://github.com/Esri/lerc/blob/master/src/LercLib/Lerc2.h).
*   [DKRZ libaec (Adaptive Entropy Coding / SZIP replacement)](https://github.com/Deutsches-Klimarechenzentrum/libaec).
*   [libdeflate (`ebiggers/libdeflate`)](https://github.com/ebiggers/libdeflate).
*   [Zstandard (`meta/zstd`)](https://github.com/meta/zstd).
*   [XZ Utils / LZMA2 (`tukaani.org/xz`)](https://tukaani.org/xz/).
*   [CharLS JPEG-LS C++ Library (`team-charls/charls`)](https://github.com/team-charls/charls).

---

## 4. Exact Specifications, Tags, Options & Constants

### 4.1 `libtiff` Compression Tag (`259`) & Predictor Tag (`317`) Registry
Verified directly from local system `/usr/include/x86_64-linux-gnu/tiff.h`:

| Constant Name | Tag Value | Meaning / Notes |
| :--- | :---: | :--- |
| `COMPRESSION_NONE` | `1` | Uncompressed dump mode |
| `COMPRESSION_CCITTRLE` | `2` | CCITT Modified Huffman RLE (1-bit) |
| `COMPRESSION_CCITTFAX3` / `CCITT_T4` | `3` | CCITT Group 3 fax (T.4 1D MH / 2D MR) |
| `COMPRESSION_CCITTFAX4` / `CCITT_T6` | `4` | CCITT Group 4 fax (T.6 2D MMR) |
| `COMPRESSION_LZW` | `5` | Lempel-Ziv-Welch |
| `COMPRESSION_OJPEG` | `6` | Legacy TIFF 6.0 JPEG (deprecated; read-only) |
| `COMPRESSION_JPEG` | `7` | Revised JPEG DCT (TIFF Tech Note #2) |
| `COMPRESSION_ADOBE_DEFLATE` | `8` | Adobe-recognized DEFLATE (`zlib`/`libdeflate`) |
| `COMPRESSION_DEFLATE` | `32946` | Legacy PKZIP-style DEFLATE tag (deprecated in favor of `8`) |
| `COMPRESSION_PIXARLOG` | `32909` | Pixar companded 11-bit log + zlib (`tif_pixarlog.c`) |
| `COMPRESSION_PACKBITS` | `32773` | Macintosh byte-oriented RLE |
| `COMPRESSION_JBIG` | `34661` | ISO/IEC 11544 (ITU-T T.82) bi-level JBIG |
| `COMPRESSION_SGILOG` | `34676` | SGI 32-bit LogLuv HDR + RLE (`tif_luv.c`) |
| `COMPRESSION_SGILOG24` | `34677` | SGI 24-bit packed LogLuv (`tif_luv.c`) |
| `COMPRESSION_JP2000` | `34712` | Leadtools JPEG 2000 |
| `COMPRESSION_LERC` | `34887` | Esri LERC (plus `TIFFTAG_LERC_PARAMETERS` `50674`) |
| `COMPRESSION_LZMA` | `34925` | LZMA2 (`liblzma`) |
| `COMPRESSION_ZSTD` | `50000` | Zstandard (not in Adobe registry; private range) |
| `COMPRESSION_WEBP` | `50001` | WebP (not in Adobe registry; private range) |
| `COMPRESSION_JXL` | `50002` | JPEG XL (not in Adobe registry; private range) |
| `COMPRESSION_JXL_DNG_1_7` | `52546` | JPEG XL per Adobe DNG 1.7 specification |

*   **Predictor Tag (`TIFFTAG_PREDICTOR = 317`):**
    *   `PREDICTOR_NONE = 1`: No prediction.
    *   `PREDICTOR_HORIZONTAL = 2`: Integer horizontal spatial differencing modulo $2^b$ per sample (`8/16/32/64`-bit).
    *   `PREDICTOR_FLOATINGPOINT = 3`: Validated in `tif_predict.c` for `16/24/32/64`-bit floating-point samples. Separates each float's bytes into byte-planes (all MSBs together, down to LSBs) and applies horizontal byte differencing across each plane—dramatically lowering entropy of sign/exponent bytes before DEFLATE/ZSTD.
*   **Codec-Specific `libtiff` Pseudo/Extension Tags (`tiff.h`):**
    *   `TIFFTAG_JPEGTABLES = 347`, `TIFFTAG_JPEGQUALITY = 65537`, `TIFFTAG_JPEGCOLORMODE = 65538` (`RAW=0`, `RGB=1`), `TIFFTAG_JPEGTABLESMODE = 65539` (`QUANT=1`, `HUFF=2`, default `QUANT|HUFF=3`).
    *   `TIFFTAG_PIXARLOGDATAFMT = 65549` (`8BIT=0`, `8BITABGR=1`, `11BITLOG=2`, `12BITPICIO=3`, `16BIT=4`, `FLOAT=5`), `TIFFTAG_PIXARLOGQUALITY = 65558`.
    *   `TIFFTAG_SGILOGDATAFMT = 65560` (`FLOAT=0`, `16BIT=1`, `RAW=2`, `8BIT=3`), `TIFFTAG_SGILOGENCODE = 65561` (`NODITHER=0`, `RANDITHER=1`).
    *   `TIFFTAG_ZSTD_LEVEL = 65564`.
    *   `TIFFTAG_LERC_VERSION = 65565` (`LERC_VERSION_2_4 = 4`), `TIFFTAG_LERC_ADD_COMPRESSION = 65566` (`NONE=0`, `DEFLATE=1`, `ZSTD=2`), `TIFFTAG_LERC_MAXZERROR = 65567`.
    *   `TIFFTAG_WEBP_LEVEL = 65568`, `TIFFTAG_WEBP_LOSSLESS = 65569`, `TIFFTAG_WEBP_LOSSLESS_EXACT = 65571` (default `1`; `0` discards RGB under `alpha=0`).

### 4.2 GDAL `GTiff` and `COG` Compression Options (Verified via Local `gdalinfo`)
*   **`GTiff` Creation Options** (local Debian GDAL 3.13.2 `gdalinfo` output; upstream builds with `libjxl` linked also expose `JXL` / `JXL_DNG_1_7`, and direct `libtiff` exposes `PIXARLOG` / `SGILOG`):
    *   `COMPRESS`: `NONE`, `LZW`, `PACKBITS`, `JPEG`, `CCITTRLE`, `CCITTFAX3`, `CCITTFAX4`, `DEFLATE`, `LZMA`, `ZSTD`, `WEBP`, `LERC`, `LERC_DEFLATE`, `LERC_ZSTD`.
    *   `PREDICTOR`: `1` (default), `2` (horizontal), `3` (floating point).
    *   `DISCARD_LSB`: Integer or comma-separated per-band count of least-significant mantissa/integer bits zeroed before lossless compression (e.g., `DEFLATE`/`ZSTD`).
    *   `ZLEVEL`: `1..12` (default `6`; `10..12` enabled when linked with `libdeflate`, vs. `1..9` for `zlib`).
    *   `ZSTD_LEVEL`: `1..22` (default `9`).
    *   `LZMA_PRESET`: `0..9` (default `6`).
    *   `MAX_Z_ERROR` / `MAX_Z_ERROR_OVERVIEW`: Float error tolerance for `LERC*` (default `0`, lossless).
    *   `NBITS`: Sub-byte (`1..7`), sub-`uint16` (`9..15`), sub-`uint32` (`17..31`), or `float32` stored as `16`-bit half-float (`NBITS=16`).
    *   `NUM_THREADS`: Worker count or `ALL_CPUS` (default `1`).
*   **`COG` Creation Options:**
    *   `COMPRESS` / `OVERVIEW_COMPRESS` (default `LZW`): `NONE`, `LZW`, `JPEG`, `DEFLATE`, `LZMA`, `ZSTD`, `WEBP`, `LERC`, `LERC_DEFLATE`, `LERC_ZSTD`.
    *   `LEVEL`: Unified level for `DEFLATE`/`ZSTD`/`LZMA`.
    *   `PREDICTOR` / `OVERVIEW_PREDICTOR`: `YES`, `NO`, `STANDARD` (`2`), `FLOATING_POINT` (`3`).
    *   `BLOCKSIZE`: Tile size in pixels (min `128`, default `512`).
    *   `INTERLEAVE`: `PIXEL` (default), `BAND`, `TILE`.

### 4.3 Esri LERC Internals (`Esri/lerc` C API v4.3.1, `Lerc2` v6)
*   **Supported `DataType` enum (`Lerc_types.h`):** `dt_char=0`, `dt_uchar=1`, `dt_short=2`, `dt_ushort=3`, `dt_int=4`, `dt_uint=5`, `dt_float=6`, `dt_double=7`.
*   **Core Quantization Equations (`doc/MORE.md`):**
    *   Number of quantization steps per block (`8×8` micro-block, doubled to `16×16` if `< 1 bpp` in Lerc2):
        $$N_{\text{steps}} = \frac{\max - \min}{2 \cdot \text{MaxZError}}$$
    *   If $N_{\text{steps}} < 2^{30}$ (feasible for bit-stuffing), each valid pixel $x_i$ is quantized to an unsigned integer:
        $$n_i = \left\lfloor \frac{x_i - \min}{2 \cdot \text{MaxZError}} + 0.5 \right\rfloor$$
        guaranteeing $|\hat{x}_i - x_i| \le \text{MaxZError}$, where $\hat{x}_i = \min + 2 \cdot \text{MaxZError} \cdot n_i$.
    *   Bit-width per quantized integer: $\text{NumBits} = \lceil \log_2(\lfloor N_{\text{steps}} + 0.5 \rfloor + 1) \rceil$.
*   **Lerc2 Format Evolution (`Lerc2.h`):**
    *   **v1:** All dtypes natively (no `Lerc1` float-cast bug), `8×8` micro-blocks (`16×16` if `< 1 bpp`), valid/invalid bitmask, `[min, max]` blob header, little-endian only.
    *   **v2:** Textbook Huffman coding added for 8-bit types (`char`/`uchar`), improving lossless ratios 10–30%.
    *   **v3:** Whole-blob checksum + aligned `uint` buffer for bit-stuffing.
    *   **v4:** `nDepth` values per pixel (RGB, complex, spectral), Huffman on original or delta for 8-bit, integer noise bit-plane dropping.
    *   **v5:** Decimal-precision auto-detection on floats (raising effective `MaxZError` without extra loss) + inter-depth delta encoding.
    *   **v6 (C API v4.0+):** `_4D()` API (`lerc_encode_4D`/`lerc_decode_4D`) supporting mixed valid/`noData` values along `nDepth`, improved lossless float/double compression, and `>32`-bit integers passed via `double`.
*   **Hardened Security Bounds (C API v4.2+):** Max `2 GB` uncompressed input per band, max `2 GB` compressed blob per band, max `4 GB` total compressed blob across all bands.

### 4.4 `libaec` / `SZIP` (CCSDS 121.0-B-3) & `JPEG-LS` (`ITU-T T.87`)
*   **`libaec` / `SZIP`:**
    *   Implements CCSDS 121.0-B adaptive Rice / Extended-Rice entropy coding for signed/unsigned integers `1..32` bits wide.
    *   Provides `libsz` ABI drop-in compatibility for HDF4/HDF5 (`H5Pset_szip`) and GRIB2 without the historical NCSA / University of Nebraska SZIP commercial-use licensing restrictions.
    *   Configurable block size $J \in \{8, 16, 32, 64\}$ (CCSDS standard typically $J = 8$ or $16$), reference sample interval $r \le 4096$ blocks (CDSes) per packet (i.e., up to $4096 \cdot J$ samples per packet), and optional preprocessing (nearest-neighbor prediction).
*   **`JPEG-LS` (`ITU-T T.87` / `ISO/IEC 14495-1` / `LOCO-I`):**
    *   Predicts $x$ using the median edge detector (MED) over causal neighbors $(a, b, c)$, forms gradients $(D_1, D_2, D_3) = (d-b, b-c, c-a)$, quantizes gradients against thresholds $(T_1, T_2, T_3)$ into `365` regular-mode contexts (switching to run mode when $|D_1|, |D_2|, |D_3| \le \text{NEAR}$).
    *   Quantizes prediction error $e = x - x_{\text{pred}}$ with bounded parameter $\text{NEAR} \ge 0$ (`NEAR=0` is lossless):
        $$q = \operatorname{sgn}(e) \left\lfloor \frac{|e| + \text{NEAR}}{2 \cdot \text{NEAR} + 1} \right\rfloor, \qquad \hat{x} = \operatorname{clip}\!\left(x_{\text{pred}} + q\,(2 \cdot \text{NEAR} + 1),\, 0,\, \text{MAXVAL}\right)$$
        enforcing $|x - \hat{x}| \le \text{NEAR}$ pointwise inside the prediction loop (with modulo-range reduction over $[-\lfloor\text{RANGE}/2\rfloor, \lceil\text{RANGE}/2\rceil - 1]$ before Golomb-Rice coding).

---

## 5. Open Verification Items

*   Exact `libtiff` byte-shuffle loop index arithmetic for big-endian vs. little-endian hosts in `tif_predict.c` `fpDiff()`/`fpAcc()` (line-level walkthrough to be verified in Phase 4 Ch 14 drafting).
*   LERC core patent verified in [`Esri/lerc/NOTICE`](https://github.com/Esri/lerc/blob/master/NOTICE): **U.S. Patent No. 9,002,126** ([US9002126B2](https://patents.google.com/patent/US9002126B2/en), *Limited Error Raster Compression*, granted under Apache 2.0 Clause 3 patent grant).

---

## 6. Candidate Figures & Worked Examples

1.  **Worked Example (Ch 14 — `PREDICTOR=3` Byte-Plane Dissection):** Take four adjacent `float32` DEM elevations `[1222.29, 1222.31, 1222.35, 1222.38]`, dump their big-endian IEEE-754 hex bytes, transpose into 4 byte planes (`MSB -> LSB`), apply horizontal modulo-256 differencing, and show why the MSB and exponent planes collapse to runs of `0x00`.
2.  **Worked Example (Ch 17 — LERC `4×4` Quantization Walkthrough):** Reproduce and verify the `Esri/lerc/doc/MORE.md` `4×4` example (`min = 1222.2943`, `max = 1280.8725`, 12 valid + 4 void pixels) at `MaxZError = 0.01` (`12 bits/px`) vs. `MaxZError = 1.0` (`5 bits/px`), computing exact reconstruction error for every pixel.
3.  **Candidate Figure (Ch 14 & Ch 17):** Heatmap / Pareto frontier of `libtiff` codecs (`NONE`, `LZW`, `DEFLATE` `zlib` vs `libdeflate`, `ZSTD` `1/9/22`, `LZMA`, `LERC_ZSTD`) × `PREDICTOR=1/2/3` across `uint8`, `int16`, and `float32` `example_grid` panels.
