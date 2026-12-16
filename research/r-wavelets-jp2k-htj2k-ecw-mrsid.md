# Research Dossier 1.9: Wavelets, JPEG 2000, HTJ2K, ECW, MrSID, and NITF

*   **Dossier ID:** `1.9`
*   **Status:** Phase 1 Draft
*   **Last Verified:** 2026-12-13

---

## 1. Scope & Chapters Fed

This dossier covers wavelet-based raster codecs and defense/geospatial containers: `JPEG 2000` (`ISO/IEC 15444-1` Part 1, `-2` Part 2, `-11` JPWL), High-Throughput JPEG 2000 (`HTJ2K`, `ISO/IEC 15444-15` / `ITU-T T.814`), open and commercial JPEG 2000 implementations (`OpenJPEG`, `OpenJPH`, `Grok`, `Kakadu`), proprietary geospatial wavelet formats (`ECW` v2/v3, `MrSID` MG2/MG3/MG4), and the `NITF 2.1` (`MIL-STD-2500C`) imagery container.

*   **Feeds Chapters & Appendices:**
    *   **Ch 16** (*Wavelet Image Codecs — JPEG 2000, HTJ2K, ECW, and MrSID*, `ch16-wavelet-codecs.qmd`)
    *   **Ch 9** (*Spatial, Spectral, and Multidimensional Transforms* — CDF 5/3 & 9/7 lifting)
    *   **Ch 29** (*Arbitrary Subset Retrieval and Multi-Resolution Overviews*, `ch29-subsets-overviews.qmd`)
    *   **Ch 31** (*Object Storage and Cloud-Optimized Architectures* — HTJ2K byte-range streaming)
    *   **Ch 35** (*Data Corruption, Truncation, Partial Decoding, and Error Correction* — `SOP`/`EPH`/`JPWL`)
    *   **Ch 39 & Appendix G** (*Patents & Ecosystem Lock-In* — ECW/MrSID SDK restrictions)
    *   **Appendix B** (*Complete Codec & Container Quick-Reference Matrix*, `app-b-codec-matrix.qmd`)

---

## 2. Key Questions

1.  How does JPEG 2000 Part 1 structure a codestream into tiles, components, resolution levels, precincts, code-blocks, and quality layers (`EBCOT` Tier-1 MQ-coder + Tier-2 `PCRD-opt`), and how do the five progression orders (`LRCP`, `RLCP`, `RPCL`, `PCRL`, `CPRL`) change byte-range random access?
2.  What exact wavelet filters (`5/3` reversible integer vs. `9/7` irreversible floating-point) and color transforms (`RCT` vs. `ICT`) are mandated by `ISO/IEC 15444-1`?
3.  How does `HTJ2K` (`ISO/IEC 15444-15`) replace the serial MQ bit-plane coder with `FBCOT` (Fast Block Coder with Optimized Truncation — MagSgn + MEL + VLC), achieving 10×+ throughput while enabling **lossless transcoding** to/from Part 1?
4.  What are the exact capabilities, bit-depth limits, and licensing models of `OpenJPEG`, `OpenJPH`, `Grok`, `Kakadu`, `ECW` (v2 vs. v3), and `MrSID` (MG2 vs. MG3 vs. MG4)?
5.  How does `NITF 2.1` (`MIL-STD-2500C`) wrap uncompressed (`NC`), JPEG (`C3`/`M3`), VQ (`C4`), and JPEG 2000 (`C8`) payloads (`NPJE` profiles)?

---

## 3. Primary Sources Catalog

### Normative Specifications & Standards
*   [ITU-T Recommendation T.800 / ISO/IEC 15444-1: JPEG 2000 Image Coding System — Core Coding System (Part 1)](https://www.itu.int/rec/T-REC-T.800/en) — Normative DWT 5/3 & 9/7, EBCOT, markers, progression orders, `JP2` boxes.
*   [ITU-T Recommendation T.814 / ISO/IEC 15444-15: High-Throughput JPEG 2000 (HTJ2K)](https://www.itu.int/rec/T-REC-T.814/en) — Normative FBCOT block coder, `CAP` (`0xFF50`) and `CPF` (`0xFF59`) markers, Part 1 lossless transcoding.
*   [MIL-STD-2500C: National Imagery Transmission Format Version 2.1 (NGA GWG NITFS)](https://gwg.nga.mil/), [Library of Congress BIIF / NITF FDD (`fdd000242`)](https://www.loc.gov/preservation/digital/formats/fdd/fdd000242.shtml), and [GDAL NITF Driver Documentation](https://gdal.org/en/stable/drivers/raster/nitf.html) — Defense/intelligence image container (`IC=NC/C3/C4/C8`, `NPJE`).
*   [Library of Congress Format Description: JPEG 2000 Part 1 (`fdd000143`)](https://www.loc.gov/preservation/digital/formats/fdd/fdd000143.shtml) & [ECW (`fdd000648`)](https://www.loc.gov/preservation/digital/formats/fdd/fdd000648.shtml) & [MrSID MG2 (`fdd000031`)](https://www.loc.gov/preservation/digital/formats/fdd/fdd000031.shtml) / [MrSID MG3 (`fdd000184`)](https://www.loc.gov/preservation/digital/formats/fdd/fdd000184.shtml).

### Seminal Papers
*   David S. Taubman, *"High performance scalable image compression with EBCOT,"* IEEE Transactions on Image Processing, vol. 9, no. 7, pp. 1158–1170, July 2000 — [DOI: 10.1109/83.847830](https://doi.org/10.1109/83.847830).
*   David S. Taubman, Aous Naman, and Reji Mathew, *"High Throughput Block Coding in the HTJ2K Compression Standard,"* IEEE International Conference on Image Processing (ICIP), 2019 — [DOI: 10.1109/ICIP.2019.8803774](https://doi.org/10.1109/ICIP.2019.8803774).

### Reference Implementations & Driver Documentation
*   [OpenJPEG (`uclouvain/openjpeg`)](https://github.com/uclouvain/openjpeg) — C reference open-source Part 1/2 codec, including [`j2k.h`](https://github.com/uclouvain/openjpeg/blob/master/src/lib/openjp2/j2k.h).
*   [OpenJPH (`aous72/OpenJPH`)](https://github.com/aous72/OpenJPH) — Open-source C++ HTJ2K (Part 15) implementation by Aous Naman.
*   [Grok (`GrokImageCompression/grok`)](https://github.com/GrokImageCompression/grok) — Open-source C++ JPEG 2000 & HTJ2K implementation.
*   [Kakadu Software (`kakadusoftware.com`)](https://www.kakadusoftware.com/) — Commercial high-performance JPEG 2000 / HTJ2K SDK.
*   [GDAL `JP2OpenJPEG` Driver Documentation](https://gdal.org/en/stable/drivers/raster/jp2openjpeg.html) & [GDAL `JP2KAK` Driver Documentation](https://gdal.org/en/stable/drivers/raster/jp2kak.html).
*   [GDAL `ECW` Driver Documentation](https://gdal.org/en/stable/drivers/raster/ecw.html) & [GDAL `MrSID` Driver Documentation](https://gdal.org/en/stable/drivers/raster/mrsid.html).

---

## 4. Exact Specifications, Tags, Options & Constants

### 4.1 JPEG 2000 Part 1 & Part 15 (HTJ2K) Marker Segments
Verified directly from [`uclouvain/openjpeg/src/lib/openjp2/j2k.h`](https://github.com/uclouvain/openjpeg/blob/master/src/lib/openjp2/j2k.h):

| Marker | Hex Code | Meaning |
| :--- | :---: | :--- |
| `SOC` / `EOC` | `0xFF4F` / `0xFFD9` | Start of Codestream / End of Codestream |
| `SIZ` | `0xFF51` | Image and tile size, bit depth, component subsampling |
| `CAP` | `0xFF50` | Extended capabilities (flags HTJ2K Part 15 usage) |
| `COD` / `COC` | `0xFF52` / `0xFF53` | Coding style default / component (DWT filter, progression order, code-block size, layers) |
| `QCD` / `QCC` | `0xFF5C` / `0xFF5D` | Quantization default / component (reversible vs. scalar dead-zone step sizes) |
| `CPF` | `0xFF59` | Corresponding profile (Part 15) |
| `RGN` | `0xFF5E` | Region of Interest (ROI max-shift) |
| `POC` | `0xFF5F` | Progression Order Change |
| `TLM` / `PLM` / `PLT` | `0xFF55` / `0xFF57` / `0xFF58` | Tile-part lengths & Packet lengths (critical for O(1) HTTP byte-range tile/packet seeking!) |
| `PPM` / `PPT` | `0xFF60` / `0xFF61` | Packed packet headers (main / tile-part) |
| `SOT` / `SOD` | `0xFF90` / `0xFF93` | Start of Tile-part / Start of Data |
| `SOP` / `EPH` | `0xFF91` / `0xFF92` | Start of Packet / End of Packet Header (resynchronization markers) |
| `CRG` / `COM` | `0xFF63` / `0xFF64` | Component registration / Comment |

### 4.2 Wavelets, Color Transforms & Progression Orders (`ISO/IEC 15444-1`)
*   **Reversible Integer 5/3 DWT (`REVERSIBLE=TRUE`):** Lifting steps produce exact integers for lossless coding (`RCT` reversible color transform: $Y = \lfloor(R + 2G + B)/4\rfloor$, $C_b = B - G$, $C_r = R - G$).
*   **Irreversible 9/7 DWT (`REVERSIBLE=FALSE`):** Floating-point CDF 9/7 biorthogonal lifting with dead-zone scalar quantization (`ICT` irreversible color transform, ITU-R BT.601 coefficients).
*   **Five Progression Orders:**
    *   `LRCP`: Layer → Resolution → Component → Position (quality progressive).
    *   `RLCP`: Resolution → Layer → Component → Position (resolution progressive).
    *   `RPCL`: Resolution → Position → Component → Layer (**optimal for spatial ROI + overview cloud streaming**, e.g., DICOM HTJ2K `1.2.840.10008.1.2.4.202` and COG-like geospatial queries).
    *   `PCRL`: Position → Component → Resolution → Layer (spatial random access first).
    *   `CPRL`: Component → Position → Resolution → Layer (band-by-band access).
*   **HTJ2K (`ISO/IEC 15444-15` / `FBCOT`):** Replaces the bit-serial adaptive MQ arithmetic coder (which requires 3 coding passes per bit-plane) with an ultra-fast block coder using `1–3` coding passes per code-block: a single **HT Cleanup** pass across all bit-planes combining an adaptive **MEL** run-length coder (for insignificant $2\times 2$ quads), **VLC** significance pattern codes, and raw **MagSgn** bits across three byte streams, optionally followed by **HT SigProp** and **HT MagRef** refinement passes. Targets 10×+ block-coder decode speedup with ~5–15% typical rate overhead depending on bitrate regime (Taubman, Naman & Mathew, *High Throughput Block Coding in the HTJ2K Compression Standard*, ICIP 2019, [DOI: 10.1109/ICIP.2019.8803774](https://doi.org/10.1109/ICIP.2019.8803774)) and **bit-exact lossless transcoding** to/from Part 1.

### 4.3 GDAL `JP2OpenJPEG` & `NITF` Options (Verified via Local `gdalinfo`)
*   **`JP2OpenJPEG`:** `CODEC=JP2|J2K`, `GeoJP2=YES|NO`, `GMLJP2=YES|NO`, `QUALITY` (comma-separated layers in `0..100`, default `25`), `REVERSIBLE=true|false`, `RESOLUTIONS=1..30`, `BLOCKXSIZE`/`BLOCKYSIZE` (default `1024`), `PROGRESSION=LRCP|RLCP|RPCL|PCRL|CPRL` (default `LRCP`), `SOP`, `EPH`, `YCC=YES|NO`, `YCBCR420=YES|NO`, `NBITS`.
*   **`NITF` (`MIL-STD-2500C`):** `IC=NC` (none), `C3`/`M3` (JPEG), `C4` (VQ for CADRG), `C8` (JPEG 2000), `PROFILE=BASELINE_1|BASELINE_2|NPJE|NPJE_VISUALLY_LOSSLESS|NPJE_NUMERICALLY_LOSSLESS`, `J2KLRA` TRE.

### 4.4 Proprietary Wavelets: `ECW` and `MrSID`
*   **ECW (Earth Resource Mapping → ERDAS → Hexagon):** Streaming unidirectional DWT exploiting L1/L2 cache without intermediate tile disk I/O.
    *   **v2 (1998/1999):** 8-bit per band only.
    *   **v3 (2013):** Added 16-bit (`uint16`) radiometric depth, multispectral bands, and alpha masks.
    *   **Licensing:** Free desktop decode via ERDAS ECW/JP2 SDK; commercial license required for encoding and server deployment.
*   **MrSID (LANL → LizardTech → Extensis [2018] → Monotype [2024] → [GeoWGS84 Corp.](https://www.lizardtech.com/) [Nov 2025]; [LoC MG2 `fdd000031`](https://www.loc.gov/preservation/digital/formats/fdd/fdd000031.shtml), [LoC MG3 `fdd000184`](https://www.loc.gov/preservation/digital/formats/fdd/fdd000184.shtml)):** Multi-resolution wavelet pyramid with embedded spatial indexing.
    *   **MG2 (1998):** 2 GB file limit; 8-bit grayscale or 24-bit RGB (`fdd000031`).
    *   **MG3 (2003–2004 era):** Lifted 2 GB limit; added lossless compression, composite multi-image files, and AOI/crop optimization (`fdd000184`).
    *   **MG4 (2009–2010 era):** Added multispectral/hyperspectral support, alpha transparency channels, and 3D LiDAR point-cloud compression (`fdd000184`, 2010 MG4 White Paper).

---

## 5. Open Verification Items

*   Optional direct PDF deep link for `MIL-STD-2500C` (NGA GWG portal `https://gwg.nga.mil/`, LoC BIIF/NITF `fdd000242`, and GDAL NITF documentation all return HTTP 200; direct PDF links on `gwg.nga.mil` and `quicksearch.dla.mil` return 403/404 to automated user-agents).

---

## 6. Candidate Figures & Worked Examples

1.  **Worked Example (Ch 9 & Ch 16 — Exact Integer 5/3 Lifting Transform):** Hand-trace an 8-pixel 1D row `[10, 12, 15, 19, 20, 18, 13, 11]` through one level of CDF 5/3 predict ($d[n] = x[2n+1] - \lfloor (x[2n] + x[2n+2])/2 \rfloor$) and update ($s[n] = x[2n] + \lfloor (d[n-1] + d[n] + 2)/4 \rfloor$) and show exact integer inverse reconstruction.
2.  **Worked Example (Ch 16 & Ch 31 — `LRCP` vs `RPCL` Byte-Range Access):** Diagram packet ordering in a 2-tile, 3-resolution, 2-layer codestream and show why `RPCL` + `PLT`/`TLM` markers allow a cloud client to fetch a spatial ROI at 4× overview in 1–2 HTTP `Range` requests instead of scanning the file.
3.  **Candidate Figure (Ch 16):** Decode throughput (`Mpx/s`) vs. bits-per-pixel Pareto curve comparing `OpenJPEG` (Part 1 EBCOT) vs. `OpenJPH` (Part 15 HTJ2K FBCOT) across `example_grid` `uint8` and `int16` tiles.
