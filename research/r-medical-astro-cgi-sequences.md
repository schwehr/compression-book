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
*   [Binomial LLC Crunch (`BinomialLLC/crunch`)](https://github.com/BinomialLLC/crunch) — Public-domain `crnlib` RDO DXTn texture compressor and fast `.CRN` / clustered `.DDS` transcoder (`bc7enc_rdo`: [richgel999/bc7enc_rdo](https://github.com/richgel999/bc7enc_rdo)).
*   [ARM ASTC Encoder (`ARM-software/astc-encoder`)](https://github.com/ARM-software/astc-encoder).
*   E. J. Delp and O. R. Mitchell, *"Image Compression Using Block Truncation Coding,"* *IEEE Transactions on Communications*, vol. 27, no. 9, pp. 1335–1342, Sep. 1979 — [DOI: 10.1109/TCOM.1979.1094560](https://doi.org/10.1109/TCOM.1979.1094560).
*   G. Campbell, T. A. DeFanti, J. Frederiksen, S. A. Joyce, L. A. Leske, J. A. Lindberg, and D. J. Sandin, *"Two bit/pixel full color encoding,"* *ACM SIGGRAPH Computer Graphics*, vol. 20, no. 4, pp. 215–223, 1986 — [DOI: 10.1145/15886.15910](https://doi.org/10.1145/15886.15910) (Color Cell Compression).
*   A. C. Beers, M. Agrawala, and N. Chaddha, *"Rendering from compressed textures,"* *Proc. 23rd Annual Conference on Computer Graphics and Interactive Techniques (SIGGRAPH '96)*, pp. 373–378, 1996 — [DOI: 10.1145/237170.237276](https://doi.org/10.1145/237170.237276).
*   S3 Graphics S3TC Patents & Specifications: Konstantine I. Iourcha, Krishna S. Nayak, and Zhou Hong, [U.S. Patent 5,956,431 (`US5956431A`)](https://patents.google.com/patent/US5956431A/en) (filed 1997-10-02, granted 1999-09-21, expired 2017-10-02); continuation [U.S. Patent 6,775,417 (`US6775417B2`)](https://patents.google.com/patent/US6775417B2/en) (filed 2002-01-17, granted 2004-08-10, adjusted expiration 2018-03-16); Khronos [EXT_texture_compression_s3tc](https://github.com/KhronosGroup/OpenGL-Registry/blob/main/extensions/EXT/EXT_texture_compression_s3tc.txt); [Microsoft Direct3D 11 Block Compression (`BC1`–`BC7`)](https://learn.microsoft.com/en-us/windows/win32/direct3d11/texture-block-compression-in-direct3d-11); [Mesa 17.3.0 Release Notes](https://docs.mesa3d.org/relnotes/17.3.0.html).
*   S. Fenney, *"Texture Compression using Low-Frequency Signal Modulation,"* *Proc. ACM SIGGRAPH/EUROGRAPHICS Conference on Graphics Hardware (HWWS '03)*, pp. 84–91, 2003 — [Eurographics Digital Library](https://diglib.eg.org/handle/10.2312/EGGH.EGGH03.084-091); Khronos [IMG_texture_compression_pvrtc](https://github.com/KhronosGroup/OpenGL-Registry/blob/main/extensions/IMG/IMG_texture_compression_pvrtc.txt) and [IMG_texture_compression_pvrtc2](https://github.com/KhronosGroup/OpenGL-Registry/blob/main/extensions/IMG/IMG_texture_compression_pvrtc2.txt).
*   J. Ström and T. Akenine-Möller, *"iPACKMAN: High-Quality, Low-Complexity Texture Compression for Mobile Phones,"* *Proc. HWWS '05*, pp. 63–70, 2005 — [DOI: 10.1145/1071866.1071877](https://doi.org/10.1145/1071866.1071877); Khronos [OES_compressed_ETC1_RGB8_texture](https://github.com/KhronosGroup/OpenGL-Registry/blob/main/extensions/OES/OES_compressed_ETC1_RGB8_texture.txt).
*   J. Ström and M. Pettersson, *"ETC2: Texture Compression using Invalid Combinations,"* *Proc. 22nd ACM SIGGRAPH/EUROGRAPHICS Symposium on Graphics Hardware (GH '07)*, pp. 49–54, 2007 — [DOI: 10.2312/EGGH/EGGH07/049-054](https://doi.org/10.2312/EGGH/EGGH07/049-054); reference encoders [Ericsson/ETCPACK](https://github.com/Ericsson/ETCPACK), [wolfpld/etcpak](https://github.com/wolfpld/etcpak), [darksylinc/betsy](https://github.com/darksylinc/betsy), and [google/etc2comp](https://github.com/google/etc2comp).
*   H. Lee and J.-H. Nah, *"H-ETC2: Design of a CPU-GPU Hybrid ETC2 Encoder,"* *Computer Graphics Forum* (Proc. Pacific Graphics 2023), vol. 42, no. 7, e14969, 2023 — [Eurographics Digital Library](https://diglib.eg.org/handle/10.1111/cgf14969) ([DOI: 10.1111/cgf.14969](https://doi.org/10.1111/cgf.14969)) and [gusrlLee/HETC2](https://github.com/gusrlLee/HETC2).
*   J. Nystad, A. Lassen, A. Pomianowski, S. Ellis, and T. Olson, *"Adaptive Scalable Texture Compression,"* *Proc. 4th ACM SIGGRAPH / Eurographics Conference on High-Performance Graphics (HPG '12)*, pp. 105–114, 2012 — [DOI: 10.2312/EGGH/HPG12/105-114](https://doi.org/10.2312/EGGH/HPG12/105-114); Khronos [KHR_texture_compression_astc_hdr](https://github.com/KhronosGroup/OpenGL-Registry/blob/main/extensions/KHR/KHR_texture_compression_astc_hdr.txt).
*   J. Ström and P. Wennersten, *"Lossless Compression of Already Compressed Textures,"* *Proc. HPG '11*, pp. 177–182, 2011 — [DOI: 10.1145/2018323.2018351](https://doi.org/10.1145/2018323.2018351).
*   P. Krajcevski, S. Pratapa, and D. Manocha, *"GST: GPU-Decodable Supercompressed Textures,"* *ACM Transactions on Graphics* (SIGGRAPH Asia 2016), vol. 35, no. 6, pp. 1–10, 2016 — [DOI: 10.1145/2980179.2982439](https://doi.org/10.1145/2980179.2982439).
*   K. Vaidyanathan, M. Salvi, B. Wronski, T. Akenine-Möller, P. Ebelin, and A. Lefohn, *"Random-Access Neural Compression of Material Textures,"* *ACM Transactions on Graphics* (SIGGRAPH 2023), vol. 42, no. 4, Article 88, pp. 1–25, 2023 — [arXiv:2305.17105](https://arxiv.org/abs/2305.17105) ([DOI: 10.1145/3592407](https://doi.org/10.1145/3592407)).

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

### 4.3 GPU Texture Block Compression (`KTX2` / `DataFormat` / `S3TC` / `ETC` / `PVRTC` / `ASTC` / `Crunch`)
*   **Fixed-Rate Block Random Access:** Every block maps a fixed pixel footprint ($4\times 4$ for `BCn`/`ETC1`/`ETC2`, $4\times 4$ or $8\times 4$ for `PVRTC`, or $4\times 4$ up to $12\times 12$ in 2D and $3\times 3\times 3$ up to $6\times 6\times 6$ in 3D for `ASTC`) to a fixed byte size (`64` or `128` bits), giving O(1) GPU memory address arithmetic during bilinear texture sampling without decoding neighbors (for `PVRTC`, a $2\times 2$ neighborhood of four 64-bit words).
*   **Format Bitrates & Modes:**
    *   `S3TC` (`DXT1`–`DXT5`) & `Direct3D BC1`–`BC7`:
        *   `BC1` (`DXT1`): `64 bits` per `4×4` (`4 bpp`), two `RGB565` endpoints + 16 2-bit/px indices; `c0 > c1` gives 4 opaque colors, `c0 <= c1` gives 3 colors + transparent black (premultiplied-black halo hazard under linear filtering).
        *   `BC2` (`DXT2`/`DXT3`): `128 bits` per `4×4` (`8 bpp`), 64-bit explicit 4-bit/texel alpha + 64-bit 4-color `DXT1` (`DXT2` premultiplied, `DXT3` non-premultiplied).
        *   `BC3` (`DXT4`/`DXT5`): `128 bits` per `4×4` (`8 bpp`), 64-bit endpoint-interpolated alpha (`alpha0 > alpha1` -> 6 intermediate steps; `alpha0 <= alpha1` -> 4 intermediate steps + `0` and `255`) + 64-bit `DXT1` (`DXT4` premultiplied, `DXT5` straight).
        *   `BC4` / `BC5` (ATI `3Dc`): `4 bpp` (1-channel) / `8 bpp` (2-channel tangent-space normal maps).
        *   `BC6H`: `128 bits` per `4×4` (`8 bpp`), unsigned/signed `fp16` HDR RGB across 14 modes!
        *   `BC7` (`BPTC`): `128 bits` per `4×4` (`8 bpp`), 8 partition/endpoint modes for high-quality RGBA8 with strict hardware conformance bounds.
    *   `ETC1` / `ETC2` / `EAC` (`4×4` blocks):
        *   `ETC1` (`iPACKMAN`): `64 bits` (`4 bpp`), two `4×2` or `2×4` subblocks (`flipbit`), `diffbit=0` (`4:4:4` + `4:4:4`) or `diffbit=1` (`5:5:5` + 3-bit signed delta `[-4,+3]`), two 3-bit table codewords selecting from 8 hardcoded 4-entry luminance modifier tables + 2-bit texel selectors.
        *   `ETC2` (`RGB8`, `RGB8_PUNCHTHROUGH_ALPHA1`, `RGBA8_ETC2_EAC`): Backward-compatible `4 bpp` RGB extension using invalid differential overflows when `diffbit=1` (`R + R_d not in [0,31]` -> `T`-mode; else `G + G_d not in [0,31]` -> `H`-mode; else `B + B_d not in [0,31]` -> `Planar` mode with three `6:7:6` corners), plus `EAC` `R11`/`RG11` unsigned/signed 11-bit blocks (`64`/`128` bits).
        *   `H-ETC2` (Lee & Nah 2023): CPU–GPU hybrid ETC2 encoder combining fast SIMD CPU `etcpak` block encoding + MSE sorting with `Betsy` GPU shader re-encoding of the top-error fraction (`10%`/`40%`/`100%`).
    *   `PVRTC1` / `PVRTC2` (Fenney 2003; `64 bits` per block, `4 bpp` `4×4` or `2 bpp` `8×4`):
        *   Low-frequency signal modulation: stores two low-resolution images (`A_Low`, `B_Low`) bilinearly upscaled over overlapping $7\times 7$ support (`2×2` 4-word neighborhood per $2\times 2$ texels) and blended via 2-bit/1-bit per-texel modulation weights (`M_Sig`); native RGB and ARGB at both `4 bpp` and `2 bpp`. `PVRTC1` uses reflected Morton order, power-of-two dims, and per-color opaque bits (`Color A` 15b, `Color B` 16b); `PVRTC2` uses a shared opacity flag `Op` (1b) + hard-transition flag `H` (1b) (`Color A` 14b, `Color B` 15b) and supports NPOT & block-aligned sub-texturing.
    *   `ASTC`: Always `128 bits` per block, across `14` standard 2D footprints (`4×4` at `8.00 bpp` down to `12×12` at `0.89 bpp`) and `10` 3D footprints (`3×3×3` at `4.74 bpp` down to `6×6×6` at `0.59 bpp`); uses `BISE` (trits: 5 in 8 bits; quints: 3 in 7 bits), decoupled weight grids (up to 64 weights), 1–4 spatial partitions, dual-plane uncorrelated channels, void-extent blocks, and pseudo-logarithmic HDR.
    *   `Crunch` (`BinomialLLC/crunch` `crnlib`) & Supercompression:
        *   `Crunch` optimizes `4×4`/`8×4`/`4×8`/`8×8` macroblocks via endpoint clustering + selector VQ + canonical Huffman into `.CRN` (`~1–1.25 bpp` color, `~1.75–2 bpp` normal maps, `100–250 Mtexels/s` single-threaded DXTn transcode via `inc/crn_decomp.h`) or RDO clustered `.DDS` (`DXT1`, `DXT5`, `DXT5A`, `DXN`/`3DC`).
        *   `KTX2` Supercompression: Wraps `Basis Universal` (`ETC1S` compact LZ+VQ or `UASTC` high-quality `BC7`-like intermediate) optionally supercompressed with `Zstd` (`supercompressionScheme = 2`); also `bc7enc_rdo`, `BCPack`, and GPU-decodable `GST`.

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
