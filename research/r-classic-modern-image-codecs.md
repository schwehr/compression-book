# Research Dossier 1.8: Classic & Modern General-Purpose Image Codecs

*   **Dossier ID:** `1.8`
*   **Status:** Phase 1 Draft
*   **Last Verified:** 2026-12-13

---

## 1. Scope & Chapters Fed

This dossier covers the normative specifications, bitstream architectures, color transforms, entropy coders, and reference repositories for classic and modern 2D raster image codecs: bi-level/document/palette codecs (`PackBits`, `CCITT Group 3/4`, `JBIG`/`JBIG2`, `GIF`, `PNG`, `WebP` lossless, `QOI`) and block-transform / hybrid / HDR image codecs (`JPEG-1`, `JPEG XR`, `WebP` lossy/`VP8`, `HEIF`, `AVIF`, `JPEG XL`, `OpenEXR`).

*   **Feeds Chapters & Appendices:**
    *   **Ch 13** (*Bi-Level, Document, Line-Art, and Palette Codecs*, `ch13-bilevel-palette-codecs.qmd`)
    *   **Ch 15** (*Block-Transform Classic and Modern Image Codecs*, `ch15-block-transform-codecs.qmd`)
    *   **Ch 19** (*Specialized Raster Domains* — HDR & screen content cross-links)
    *   **Ch 36 & Appendix F** (*Security Vulnerabilities* — `libpng`, `libwebp`, `libjxl`, `JBIG2` parser context)
    *   **Appendix B** (*Complete Codec & Container Quick-Reference Matrix*, `app-b-codec-matrix.qmd`)

---

## 2. Key Questions

1.  How do `CCITT T.4` (MH/MR), `T.6` (MMR), `JBIG` (`T.82`), and `JBIG2` (`T.88`) compress 1-bit bi-level CAD/document images, and what architectural mechanism enables `JBIG2` lossy symbol matching (and its infamous substitution risk)?
2.  What are the exact `PNG` filter strategies (`0..4`: `None`, `Sub`, `Up`, `Average`, `Paeth`), `Adam7` interlacing passes, and `Third Edition` HDR/APNG chunks (`cICP`, `mDCV`, `cLLI`, `acTL`/`fcTL`/`fdAT`)?
3.  Why does `QOI` achieve 20×–50× faster encoding and 3×–4× faster decoding than `PNG` (as reported by [qoiformat.org](https://qoiformat.org/)) in ~300 lines of C using 6 opcodes (`4` 2-bit tags `INDEX`/`DIFF`/`LUMA`/`RUN` plus `2` full-byte tags `RGB`/`RGBA`) and a 64-entry hash table?
4.  How does `WebP` combine two completely unrelated codecs inside a `RIFF` container (`VP8` intra-frame DCT for lossy vs. spatial/color/LZ77+Huffman for `VP8L` lossless)?
5.  How do `JPEG-1` (`T.81`), `JPEG XR` (`T.832`), `HEIF` (`23008-12`), `AVIF`, and `JPEG XL` (`18181`) differ in block sizes, transforms, color spaces (`YCbCr` vs `YCoCg` vs `XYB`), lossless modes (`DPCM`, `Modular`), and legacy JPEG lossless transcoding?
6.  What compression modes does `OpenEXR` provide (`PIZ`, `ZIPS`, `ZIP`, `PXR24`, `B44`/`B44A`, `DWAA`/`DWAB`, and newer `HTJ2K256`/`HTJ2K32`), and how do they treat `fp16` (`half`) vs. `fp32` channels?

---

## 3. Primary Sources Catalog

### Normative Specifications & Standards
*   [ITU-T Recommendation T.4: Standardization of Group 3 Facsimile Terminals (MH & MR)](https://www.itu.int/rec/T-REC-T.4/en) — 1D Modified Huffman and 2D Modified READ bi-level coding.
*   [ITU-T Recommendation T.6: Facsimile Coding Schemes for Group 4 Apparatus (MMR)](https://www.itu.int/rec/T-REC-T.6/en) — 2D Modified Modified READ coding.
*   [ITU-T Recommendation T.82 / ISO/IEC 11544: Progressive Bi-Level Image Compression (JBIG1)](https://www.itu.int/rec/T-REC-T.82/en) — Context-adaptive QM-coder.
*   [ITU-T Recommendation T.88 / ISO/IEC 14492: Lossy/Lossless Coding of Bi-Level Images (JBIG2)](https://www.itu.int/rec/T-REC-T.88/en) — Generic region, halftone, and symbol dictionary coding.
*   [W3C GIF89a Specification (`spec-gif89a.txt`)](https://www.w3.org/Graphics/GIF/spec-gif89a.txt) — 8-bit palette + variable-width LZW (9–12 bit codes, clear/EOI codes).
*   [W3C Portable Network Graphics (PNG) Specification (Third Edition)](https://www.w3.org/TR/png-3/) — Filters 0–4, zlib/DEFLATE `IDAT`, `Adam7`, APNG, and HDR `cICP`/`mDCV`/`cLLI`.
*   [QOI — The Quite OK Image Format Specification (PDF)](https://qoiformat.org/qoi-specification.pdf) & [phoboslab/qoi GitHub](https://github.com/phoboslab/qoi).
*   [Google WebP RIFF Container Specification](https://developers.google.com/speed/webp/docs/riff_container) & [WebP Lossless Bitstream Specification (`VP8L`)](https://developers.google.com/speed/webp/docs/webp_lossless_bitstream_specification).
*   [IETF RFC 6386: VP8 Data Format and Decoding Guide](https://datatracker.ietf.org/doc/html/rfc6386) — Underlies lossy WebP intra coding.
*   [ITU-T Recommendation T.81 / ISO/IEC 10918-1: Digital Compression and Coding of Continuous-Tone Still Images (JPEG-1)](https://www.itu.int/rec/T-REC-T.81/en) — Baseline DCT, Progressive, 12-bit Extended, and Lossless DPCM (`Process 14`).
*   [ITU-T Recommendation T.832 / ISO/IEC 29199-2: JPEG XR Image Coding System](https://www.itu.int/rec/T-REC-T.832/en) — Lapped biorthogonal transform and `YCoCg-R` HDR coding.
*   [Alliance for Open Media AV1 Bitstream & Decoding Process Specification (PDF)](https://aomediacodec.github.io/av1-spec/av1-spec.pdf) & [AV1 Image File Format (AVIF) Specification](https://aomediacodec.github.io/av1-avif/).
*   [ISO/IEC 18181-1 (JPEG XL Core Coding System Catalog)](https://www.iso.org/standard/85424.html) & [JPEG XL Official Portal (`jpeg.org`)](https://jpeg.org/jpegxl/).
*   [OpenEXR Technical Introduction (`openexr.com`)](https://openexr.com/en/latest/TechnicalIntroduction.html) — Canonical reference for `PIZ`, `ZIP`/`ZIPS`, `PXR24`, `B44`/`B44A`, `DWAA`/`DWAB`, and `HTJ2K`.

### Reference Source Repositories
*   [libjxl (`libjxl/libjxl`)](https://github.com/libjxl/libjxl) — Reference JPEG XL encoder (`cjxl`), decoder (`djxl`), `VarDCT`, `Modular`, and `XYB` implementation.
*   [libwebp (`webmproject/libwebp`)](https://github.com/webmproject/libwebp) / [libpng (`pnggroup/libpng`)](https://github.com/pnggroup/libpng) / [libjpeg-turbo](https://github.com/libjpeg-turbo/libjpeg-turbo).

---

## 4. Exact Specifications, Tags, Options & Constants

### 4.1 Bi-Level, Line-Art & Palette Constants
*   **PackBits (`TIFF 32773`):** Signed control byte $n \in [-127, 127]$: if $n \ge 0$, copy next $n+1$ literal bytes; if $-127 \le n \le -1$, repeat next byte $1 - n$ times; $n = -128$ is a no-op.
*   **CCITT T.4 / T.6:** Terminating codes (run lengths $0..63$) + Make-up codes ($64, 128, \dots, 2560$). `T.4` uses `EOL` (`000000000001` 12-bit sync) per line; `T.6` (Group 4 MMR) omits line-by-line `EOL` and encodes only relative changing-element transitions (`Pass`, `Horizontal`, `Vertical(0, ±1, ±2, ±3)`) terminated by `EOFB` (two consecutive `EOL`s).
*   **GIF89a (`LZW`):** LZW code widths start at `min_code_size + 1` (up to `12` bits max, dictionary cap `4096` entries), with `Clear = 2^{min_code_size}` and `EOI = Clear + 1`.
*   **PNG (`w3.org/TR/png-3`):**
    *   Magic signature: `89 50 4E 47 0D 0A 1A 0A`.
    *   Scanline filter byte `0..4`: `0=None`, `1=Sub(x-a)`, `2=Up(x-b)`, `3=Average(x-floor((a+b)/2))`, `4=Paeth(x-PaethPredictor(a,b,c))`.
    *   Bit depths: `1, 2, 4, 8, 16` (palette `1, 2, 4, 8`; RGB/RGBA/Gray+Alpha `8, 16`).
    *   3rd Edition HDR/Animation chunks: `cICP` (4 bytes: colour primaries, transfer function, matrix coefficients, video full-range flag), `mDCV` (mastering display color volume), `cLLI` (content light level), `acTL`/`fcTL`/`fdAT` (APNG).
*   **QOI (`qoiformat.org`):**
    *   14-byte header: `"qoif"`, `uint32be width`, `uint32be height`, `uint8 channels (3|4)`, `uint8 colorspace (0=sRGB+linearA, 1=all linear)`.
    *   64-entry running pixel array indexed by `(r*3 + g*5 + b*7 + a*11) % 64`.
    *   Total of `6` opcodes: four 2-bit tag opcodes `00xxxxxx` (`QOI_OP_INDEX`, 0..63), `01xxxxxx` (`QOI_OP_DIFF`, `dr,dg,db in [-2..1]`), `10xxxxxx` (`QOI_OP_LUMA`, `dg in [-32..31]`, `dr-dg, db-dg in [-8..7]`), `11xxxxxx` (`QOI_OP_RUN`, length `1..62`); and two full-byte literal tags `0xFE` (`QOI_OP_RGB`), `0xFF` (`QOI_OP_RGBA`). Terminated by `00 00 00 00 00 00 00 01` (8 bytes).
*   **WebP Lossless (`VP8L`):** Signature byte `0x2F`, 4 spatial/color transform types signaled via a 2-bit transform header (`Predictor` with 14 modes, `CrossColor`, `SubtractGreen`, `ColorIndexing` palette; up to 4 transforms may be chained per image), LZ77 with 2D distance prefix codes, color cache (`1..11` bits), and canonical Huffman prefix codes.

### 4.2 Block-Transform & Modern Image Codecs
*   **JPEG-1 (`ITU-T T.81`):**
    *   Markers: `SOI=0xFFD8`, `EOI=0xFFD9`, `SOF0=0xFFC0` (Baseline 8-bit), `SOF1=0xFFC1` (Extended), `SOF2=0xFFC2` (Progressive), `SOF3=0xFFC3` (Lossless DPCM, predictors `1..7`), `DHT=0xFFC4`, `DQT=0xFFDB`, `DRI=0xFFDD`, `SOS=0xFFDA`, `RST0..7=0xFFD0..0xFFD7`.
    *   `8×8` Type-II DCT, `YCbCr` (ITU-R BT.601 full-range), chroma subsampling `4:4:4`, `4:2:2`, `4:2:0`.
*   **JPEG XR (`ITU-T T.832`):** Hierarchical 2-stage lapped biorthogonal transform (`4×4` Photo Core Transform + optional Photo Overlap Transform) with reversible `YCoCg-R` supporting `8/16`-bit int, fixed-point, and `fp16`/`fp32` HDR.
*   **HEIF (`ISO/IEC 23008-12`) & AVIF (`av1-avif`):** ISO Base Media File Format (`ftyp` brands `heic`/`mif1` for HEVC, `avif`/`avis` for AV1). AVIF supports `4:4:4`/`4:2:2`/`4:2:0`, `8/10/12`-bit depth, AV1 superblock coding partitions up to `128×128` with intra prediction/transform blocks from `4×4` to `64×64`, CDEF + loop restoration, film-grain synthesis, and lossless AV1 mode (`quantizer=0` + lossless `4×4` WHT transform).
*   **JPEG XL (`ISO/IEC 18181`):**
    *   Dual architecture: **VarDCT** (variable block sizes `2×2`..`256×256`, `XYB` perceptual opsin color space, adaptive quantization, Gaborish deblocking, ANS entropy coding) + **Modular** (lossless/near-lossless reversible integer predictor + MA tree + ANS, supporting `1..32`-bit & `fp16`/`fp32` and arbitrary channel counts).
    *   Supports **bit-exact lossless JPEG-1 transcoding** (~16–22% size reduction on existing `.jpg` files via DCT coefficient re-encoding with ANS/context modeling).
*   **OpenEXR (`openexr.com/en/latest/TechnicalIntroduction.html`):**
    *   Channel types: `UINT` (32-bit), `HALF` (`fp16`), `FLOAT` (`fp32`).
    *   Compressors: `NONE`, `RLE` (lossless, scanline), `ZIPS` (lossless, 1 scanline), `ZIP` (lossless, 16-scanline blocks), `PIZ` (lossless, Haar-like wavelet + Huffman on 16-bit ints), `PXR24` (lossless for `HALF`/`UINT`; **lossy** for `FLOAT`—truncates 32-bit float to 24-bit before delta+zlib), `B44`/`B44A` (lossy fixed-rate `4×4` block packing for `HALF`, ~44% size), `DWAA`/`DWAB` (lossy DCT-based on 32 / 256 scanlines, controlled by `dwaCompressionLevel`), `HTJ2K256`/`HTJ2K32` (lossless HTJ2K chunks).

---

## 5. Open Verification Items

*   Exact ISO/IEC 23008-12 edition date and latest amendment URL for HEIF container (`iso.org` page to be checked in Phase 4 Ch 15 drafting).
*   Exact `OpenEXR` version that introduced `HTJ2K256`/`HTJ2K32` (seen in live `openexr.com/en/latest/TechnicalIntroduction.html`—check release tag in Phase 4 Ch 15/19).

---

## 6. Candidate Figures & Worked Examples

1.  **Worked Example (Ch 13 — `QOI` 4-Opcode Byte Trace):** Hand-encode a `4×2` RGBA UI screenshot strip containing flat background, a 1-px antialiased border, and repeated pixels, verifying every tag byte (`QOI_OP_RGB`, `QOI_OP_DIFF`, `QOI_OP_LUMA`, `QOI_OP_RUN`, `QOI_OP_INDEX`).
2.  **Worked Example (Ch 15 — `4:2:0` Chroma Bleed vs. `4:4:4` & `JXL Modular`):** Compress a crisp red-on-blue 1-px text line (`img_text_google_aa`) with `JPEG 4:2:0`, `JPEG 4:4:4`, `AVIF 4:4:4`, and `JXL Modular` and plot horizontal RGB scanlines across the stroke.
3.  **Candidate Figure (Ch 15):** OpenEXR `PXR24` vs. `PIZ` vs. `DWAA` vs. `B44` bit-truncation / HDR error comparison on synthetic linear-light ray-traced CGI (`fp16` and `fp32`).
