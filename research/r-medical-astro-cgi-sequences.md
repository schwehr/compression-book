# Research Dossier 1.11: Medical, Astronomical, CGI/GPU Textures, and Image Sequences

*   **Dossier ID:** `1.11`
*   **Status:** Phase 1 Draft
*   **Last Verified:** 2026-12-13

---

## 1. Scope & Chapters Fed

This dossier catalogs the specifications, transfer syntaxes, header conventions, and codec architectures for four domain-specialized raster and sequence families: **Medical Imaging** (`DICOM PS3.5` transfer syntaxes + Whole Slide Imaging `OME-TIFF`/pyramid TIFF), **Astronomy** (`IAU FITS 4.0` tiled image & binary-table compression: `RICE_1`, `GZIP_1`, `GZIP_2`, `PLIO_1`, `HCOMPRESS_1`, noise-preserving float quantization), **CGI & GPU Hardware Textures** (`Khronos KTX2`, `Data Format Specification`, `BC1`–`BC7`/`BPTC`, `ETC2`, `ASTC`, `Basis Universal` `ETC1S`/`UASTC`), and **Image Sequences** (`FFV1` / `RFC 9043`, `H.264/AVC`, `H.265/HEVC`, `AV1`, `VVC`, `Motion JPEG 2000`, Screen Content Coding).

*   **Feeds Chapters & Appendices:**
    *   **Ch 19** (*Specialized Raster Domains — Medical, Astronomy, CGI/GPU Textures, and Sequences*, `ch19-specialized-domains.qmd`)
    *   **Ch 12** (*Scientific, Engineering, and Downstream-Task Fidelity Metrics* — HU bias, photometry, `FLIP`)
    *   **Ch 24** (*Designing a Comprehensive Benchmark Corpus* — medical, FITS, CGI, sequence datasets)
    *   **Ch 33** (*GPU Massively Parallel Compression* — hardware `BCn`/`ASTC` texture units & `NVENC`)
    *   **Appendix B** (*Complete Codec & Container Quick-Reference Matrix*, `app-b-codec-matrix.qmd`)

---

## 2. Key Questions

1.  What are the exact DICOM Transfer Syntax UIDs for `RLE`, `JPEG` (`Baseline`/`12-bit`/`Lossless`), `JPEG-LS`, `JPEG 2000`, `HTJ2K` (Supplement 235), `Deflated`, and `H.264/HEVC`, and why does `HTJ2K` (`RPCL`) transform cloud-native PACS/WSI streaming?
2.  How does the FITS Tiled Image Compression Convention store compressed tiles inside `BINTABLE` variable-length arrays (`ZCMPTYPE`, `ZQUANTIZ`, `GZIP_2` byte-shuffling, `RICE_1`, `HCOMPRESS_1`), and how does subtractive dithering preserve faint sky noise statistics?
3.  How do fixed-rate GPU block compression formats (`BC1`–`BC7`, `ETC2`, `ASTC`) guarantee O(1) random-access hardware texel decoding, and how does `Basis Universal` inside `KTX2` transcode across desktop and mobile GPUs?
4.  At what temporal correlation ($\rho$) crossover point do inter-frame video codecs (`H.264`, `HEVC`, `AV1`) stop beating intra-frame codecs (`FFV1`, `Motion JP2K`, per-frame `JXL`/`ZSTD`) on scientific image sequences?

---

## 3. Primary Sources Catalog

### Normative Specifications & Standards
*   [DICOM Standard PS3.5: Data Structures and Encoding](https://dicom.nema.org/medical/dicom/current/output/chtml/part05/PS3.5.html) & [DICOM Standard PS3.18: Web Services (DICOMweb)](https://dicom.nema.org/medical/dicom/current/output/chtml/part18/PS3.18.html) — Canonical Transfer Syntaxes (Annex A), encapsulated pixel frames, `HTJ2K` Supplement 235, and WADO-RS / bulkdata retrieval.
*   [ITU-T Recommendation T.802 / ISO/IEC 15444-3: Motion JPEG 2000](https://www.itu.int/rec/T-REC-T.802/en) — Frame-sequence wrapper (`MJ2`) for lossless and lossy JPEG 2000 frame streams.
*   [Open Microscopy Environment: OME-TIFF Specification](https://www.openmicroscopy.org/ome-files/) — Multi-resolution pyramidal TIFF/BigTIFF with embedded `OME-XML` for gigapixel Whole Slide Imaging (WSI).
*   [NASA/GSFC FITS Standard Version 4.0 (PDF)](https://fits.gsfc.nasa.gov/standard40/fits_standard40aa-le.pdf) & [Registered FITS Tiled Image Compression Convention](https://fits.gsfc.nasa.gov/registry/tilecompression.html).
*   [Khronos KTX 2.0 File Format Specification (`KhronosGroup/KTX-Specification`)](https://github.com/KhronosGroup/KTX-Specification) & [Khronos Data Format Specification (`KhronosGroup/DataFormat`)](https://github.com/KhronosGroup/DataFormat) — Normative definitions of `BC1`–`BC7`, `ETC2`, and `ASTC`.
*   [IETF RFC 9043: FFV1 Video Coding Format Versions 0, 1, and 3](https://datatracker.ietf.org/doc/html/rfc9043) — Archival lossless intra-frame codec specification (`FFmpeg/FFV1`).
*   [Alliance for Open Media AV1 Specification (PDF)](https://aomediacodec.github.io/av1-spec/av1-spec.pdf) — Intra/inter prediction, Screen Content Tools (Palette mode & Intra Block Copy `IBC`), lossless mode.
*   [ITU-T Recommendation H.264 (AVC)](https://www.itu.int/rec/T-REC-H.264/en), [ITU-T Recommendation H.265 (HEVC)](https://www.itu.int/rec/T-REC-H.265/en), and [ITU-T Recommendation H.266 (VVC)](https://www.itu.int/rec/T-REC-H.266/en).

### Seminal Papers & Reference Repositories
*   R. L. White, M. Postman, and M. G. Lattanzi, *"Compression of the Guide Star Digitised Schmidt Plates,"* *Digitised Optical Sky Surveys*, pp. 167–175, 1992 — [DOI: 10.1007/978-94-011-2472-0_22](https://doi.org/10.1007/978-94-011-2472-0_22) (introduces `HCOMPRESS`).
*   R. L. White, P. Greenfield, W. Pence, D. Tody, and R. Seaman, *"Tiled Image Convention for Storing Compressed Images in FITS Binary Tables,"* arXiv:1201.1336, 2012 — [DOI: 10.48550/arXiv.1201.1336](https://doi.org/10.48550/arXiv.1201.1336).
*   W. D. Pence, R. Seaman, and R. L. White, *"Lossless Astronomical Image Compression and the Effects of Noise,"* Publications of the Astronomical Society of the Pacific (PASP), vol. 121, no. 878, pp. 414–427, Apr. 2009 — [DOI: 10.1086/599023](https://doi.org/10.1086/599023) ([arXiv:0903.2140](https://arxiv.org/abs/0903.2140)).
*   W. D. Pence, R. L. White, and R. Seaman, *"Optimal Compression of Floating-Point Astronomical Images Without Significant Loss of Information,"* PASP, vol. 122, no. 895, pp. 1065–1076, Sep. 2010 — [DOI: 10.1086/656249](https://doi.org/10.1086/656249) (theoretical basis for `ZQUANTIZ` noise-scaled quantization and subtractive dithering).
*   [Binomial LLC Basis Universal (`BinomialLLC/basis_universal`)](https://github.com/BinomialLLC/basis_universal) — `ETC1S` and `UASTC` GPU-transcodable texture codecs.
*   [ARM ASTC Encoder (`ARM-software/astc-encoder`)](https://github.com/ARM-software/astc-encoder).

---

## 4. Exact Specifications, Tags, Options & Constants

### 4.1 DICOM Transfer Syntax UIDs (`PS3.5` Annex A)
| Transfer Syntax UID | Name | Compression / Notes |
| :--- | :--- | :--- |
| `1.2.840.10008.1.2` | Implicit VR Little Endian | Uncompressed default |
| `1.2.840.10008.1.2.1.99` | Deflated Explicit VR Little Endian | Whole dataset compressed with RFC 1951 DEFLATE |
| `1.2.840.10008.1.2.5` | RLE Lossless | PackBits-like byte-plane RLE |
| `1.2.840.10008.1.2.4.50` | JPEG Baseline (Process 1) | 8-bit lossy DCT |
| `1.2.840.10008.1.2.4.51` | JPEG Extended (Process 2 & 4) | 8/12-bit lossy DCT |
| `1.2.840.10008.1.2.4.57` | JPEG Lossless, Non-Hierarchical (Process 14) | Lossless DPCM |
| `1.2.840.10008.1.2.4.70` | JPEG Lossless, First-Order Prediction (SV1) | Default DICOM lossless JPEG |
| `1.2.840.10008.1.2.4.80` | JPEG-LS Lossless | `ISO/IEC 14495-1` (`NEAR=0`) |
| `1.2.840.10008.1.2.4.81` | JPEG-LS Lossy (Near-Lossless) | `ISO/IEC 14495-1` (`NEAR>0`) |
| `1.2.840.10008.1.2.4.90` | JPEG 2000 Image Compression (Lossless Only) | `ISO/IEC 15444-1` (`5/3` DWT) |
| `1.2.840.10008.1.2.4.91` | JPEG 2000 Image Compression | Lossless or lossy (`5/3` or `9/7`) |
| `1.2.840.10008.1.2.4.102` | MPEG-4 AVC/H.264 High Profile / Level 4.1 | Multi-frame cine/endoscopy |
| `1.2.840.10008.1.2.4.201` | High-Throughput JPEG 2000 (Lossless Only) | `ISO/IEC 15444-15` (Supplement 235) |
| `1.2.840.10008.1.2.4.202` | HTJ2K with RPCL Options (Lossless Only) | Resolution-progressive byte-range streaming |
| `1.2.840.10008.1.2.4.203` | High-Throughput JPEG 2000 | Lossless or lossy `HTJ2K` |

### 4.2 FITS 4.0 Tiled Image Compression Keywords & Algorithms
*   **Container Model:** Compressed tiles reside in variable-length array columns (`COMPRESSED_DATA`, optional `GZIP_COMPRESSED_DATA`, `ZSCALE`/`ZZERO` per tile) of a FITS binary table (`XTENSION='BINTABLE'`, `ZIMAGE=T`).
*   **Header Keywords:** `ZCMPTYPE` (algorithm), `ZBITPIX` (original `8, 16, 32, 64, -32, -64`), `ZNAXIS` & `ZNAXISn` (original shape), `ZTILEn` (tile dimensions, default row-by-row `[NAXIS1, 1, ...]`), `ZNAMEi`/`ZVALi` (algorithm parameters), `ZQUANTIZ` (`NO_DITHER`, `SUBTRACTIVE_DITHER_1`, `SUBTRACTIVE_DITHER_2`), `ZDITHER0` (PRNG seed offset).
*   **`ZCMPTYPE` Values:**
    *   `RICE_1` (`RICE_ONE`): Fast adaptive Rice coding (default block size `32` samples) for integer pixels (and quantized floats).
    *   `GZIP_1`: Standard RFC 1952/1951 DEFLATE per tile.
    *   `GZIP_2`: **Byte-plane shuffled** DEFLATE (MSB-to-LSB plane transposition prior to gzip—dramatically outperforms `GZIP_1` on `int16`/`int32`/`float32`).
    *   `PLIO_1`: IRAF Pixel List I/O compression for sparse/mask integer arrays.
    *   `HCOMPRESS_1`: 2D Haar (`H-transform`) + bit-plane quadtree coding (`SCALE` parameter `0` = lossless integers; `> 0` = lossy).
    *   `NOCOMPRESS`: Uncompressed tiles.
*   **Noise-Preserving Float Quantization (`ZQUANTIZ`):** Floating-point sky background has uncorrelated random mantissa bits; `ZQUANTIZ` quantizes floats to integers spaced at a fraction of the sky RMS noise $\sigma$ (typically `q = 4..16` levels per $\sigma$) and adds uniform dither $[-0.5, 0.5]$ subtracted during decoding (`SUBTRACTIVE_DITHER_1`/`2`) to prevent quantization bias in stacked aperture photometry.

### 4.3 GPU Texture Block Compression (`KTX2` / `DataFormat`)
*   **Fixed-Rate Block Random Access:** Every block maps a fixed pixel footprint ($4\times 4$ for `BCn`/`ETC2`, or $4\times 4$ up to $12\times 12$ for `ASTC`) to a fixed byte size (`64` or `128` bits), giving O(1) GPU memory address arithmetic during bilinear texture sampling without decoding neighbors.
*   **Format Bitrates & Modes:**
    *   `BC1` (`DXT1`): `64 bits` per `4×4` (`4 bpp`), RGB + optional 1-bit alpha (two 5:6:5 endpoints + 2-bit/px indices).
    *   `BC3` (`DXT5`): `128 bits` per `4×4` (`8 bpp`), RGB + interpolated 8-bit alpha.
    *   `BC4` / `BC5`: `4 bpp` (1-channel) / `8 bpp` (2-channel normal maps).
    *   `BC6H`: `128 bits` per `4×4` (`8 bpp`), unsigned/signed `fp16` HDR RGB!
    *   `BC7` (`BPTC`): `128 bits` per `4×4` (`8 bpp`), 8 partition/endpoint modes for high-quality RGBA8.
    *   `ASTC`: Always `128 bits` per block, across 14 standard 2D block footprints from `4×4` (`8.00 bpp`) up to `12×12` (`0.89 bpp`), supporting LDR and HDR.
    *   `KTX2` Supercompression: Wraps `Basis Universal` (`ETC1S` compact LZ+VQ or `UASTC` high-quality `BC7`-like intermediate) optionally supercompressed with `Zstd` (`supercompressionScheme = 2`).

### 4.4 Image Sequences (`FFV1` & Video Standards)
*   **`FFV1` (`RFC 9043`):** Lossless intra-frame (with v3 CRC-protected slices) using median/gradient predictor + entropy coding (`coder_type == 0` Golomb-Rice, permitted only for `bits_per_raw_sample <= 8`, or `coder_type == 1` context-adaptive Range Coder, valid across v0, v1, and v3); supports `8..16+`-bit gray/YCbCr/RGB/RGBA.
*   **`AV1` / `HEVC` / `H.264`:** Inter-frame block motion compensation + loop filters; `AV1` and `HEVC-SCC` add **Palette Mode** and **Intra Block Copy (`IBC`)** specifically for screenshots/UI/CAD content.

---

## 5. Open Verification Items

*   None currently open for primary URLs or Transfer Syntax UIDs; exact `OME-TIFF` pyramidal sub-resolution `IFD` (`SubIFDs`) schema version differences (`OME 2016-06` vs. `OME-NGFF`/`Zarr`) to be cross-referenced with Dossier 1.13 during Phase 4 Ch 19 drafting.

---

## 6. Candidate Figures & Worked Examples

1.  **Worked Example (Ch 19 — FITS `SUBTRACTIVE_DITHER_1` Photometry Preservation):** Simulate a noisy sky background (`float32`, $\mu = 100.0, \sigma = 5.0$) + faint Gaussian star; compare `float32` raw, naive uniform quantization (`q=4` per $\sigma$), and subtractive dithering (`q=4` per $\sigma$), measuring aperture flux bias over 1,000 pixels.
2.  **Worked Example (Ch 19 — `BC1`/`BC7` `4×4` Endpoint Interpolation):** Hand-decode a 64-bit `BC1` block (two `RGB565` endpoints + 16 2-bit selector indices) and compute its `4×4` `FLIP` / MSE error on a sharp UI edge vs. smooth Phong highlight.
3.  **Candidate Figure (Ch 19):** Bits/pixel vs. temporal correlation $\rho \in \{0.99, 0.80, 0.30, 0.0\}$ comparing `FFV1`, `AV1 (SVT-AV1)`, `HEVC (x265)`, `Motion HTJ2K`, and per-frame `ZSTD` on synthetic Navier-Stokes turbulence sequences.
