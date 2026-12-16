# Research Dossier 1.17: Security Vulnerabilities, Parser Attack Surfaces & Decompression Bombs

**Dossier ID:** 1.17
**Status:** Draft v1.0 (Phase 1 Primary-Source Dossier)
**Target Chapters & Appendices:** Ch 36 (*Security Vulnerabilities, Parsers, and Decompression Bombs*), Ch 28 (*Programming Languages for Compression Libraries*), Appendix F (*Security Vulnerability CVE Catalog & Safe-Decoding Checklist*)

---

## 1. Scope & Chapters Fed

This dossier establishes verified primary CVE records, decompression-bomb amplification mechanisms, polyglot structures, and memory-safe/sandboxed defensive architectures:

* **Ch 36 (Security Vulnerabilities, Parsers, and Decompression Bombs):** Grounds integer overflows in `width × height × bpp` buffer sizing, out-of-bounds Huffman/LZ/color-conversion writes, Turing-complete JBIG2 parsing (`CVE-2021-30860` / FORCEDENTRY), non-recursive and pixel-header decompression bombs (`42.zip`, Fifield `zbsm.zip`/`zbxl.zip`, PNG `IDAT`/`zTXt` bombs, TIFF strip/tile allocation bombs, JPEG 2000 billion-pixel headers), and engineering defenses (`OSS-Fuzz`, `Wuffs`, Rust parsers, Pillow `MAX_IMAGE_PIXELS`, `seccomp`/WASM sandboxing).
* **Ch 28 & Appendix F:** Supplies the verified CVE catalog linking C/C++ memory-safety failure modes to memory-safe alternatives (`Wuffs`, Rust `zune-jpeg`/`image-rs`).

---

## 2. Key Questions

1. **Why Compression Parsers Are High-Value Attack Surfaces:** Why do image/container decoders sit directly on untrusted network boundaries (browsers, messaging apps, cloud GIS ingestion workers, medical PACS) while combining complex pointer/bitstream state machines with attacker-controlled allocation sizes?
2. **Memory Corruption Taxonomy:** How do integer overflows in stride/tile allocation (`TIFFReadRGBATileExt`, `raw2tiff.c`), Huffman-table bounds miscalculations (`libwebp` `CVE-2023-4863`, `libjxl` `CVE-2024-11403`), and JBIG2 segment integer overflows (`CVE-2021-30860`) escalate into heap overflows or zero-click arbitrary code execution?
3. **Decompression Bombs Without Recursion:** How do David Fifield's overlapping DEFLATE kernels (`zbsm.zip` 42 kB → 5.5 GB; `zbxl.zip` 46 MB → 4.5 PB) and single-file image bombs (TIFF/PNG/JP2K sparse or constant-run headers claiming $10^9+$ pixels) defeat naive file-size caps and recursive-archive depth guards?
4. **Defensive Engineering Hierarchy:** How do fuzzing (`OSS-Fuzz`), compile-time memory/bounds-proof languages (`Wuffs`), ownership-checked languages (`Rust`), hard pixel/memory caps (`Image.MAX_IMAGE_PIXELS`, `MAX_TEXT_CHUNK`, `ulimit`), and OS/WASM sandboxing combine into defense-in-depth?

---

## 3. Primary Sources Catalog

### 3.1 Verified Vulnerability Databases & Primary Advisories (NVD / MITRE / Vendor)
1. **CVE-2023-4863 (`libwebp`):** Heap buffer overflow in `libwebp` (fixed in `1.3.2` / Chrome `116.0.5845.187`), Huffman table out-of-bounds write exploited in the wild — [NVD CVE-2023-4863](https://nvd.nist.gov/vuln/detail/CVE-2023-4863).
2. **CVE-2021-30860 (Apple CoreGraphics / Xpdf JBIG2 — *FORCEDENTRY*):** Integer overflow in JBIG2 parser enabling zero-click RCE via a Turing-complete JBIG2 logic-gate VM inside a `.gif`-disguised PDF — [NVD CVE-2021-30860](https://nvd.nist.gov/vuln/detail/CVE-2021-30860) and [Google Project Zero Analysis (Part 1)](https://projectzero.google/2021/12/a-deep-dive-into-nso-zero-click.html).
3. **`libtiff` CVE-2023-41175:** Multiple integer overflows in `raw2tiff.c` — [NVD CVE-2023-41175](https://nvd.nist.gov/vuln/detail/CVE-2023-41175).
4. **`libtiff` CVE-2023-40745:** Integer overflow in `tiffcp.c` — [NVD CVE-2023-40745](https://nvd.nist.gov/vuln/detail/CVE-2023-40745).
5. **`libtiff` CVE-2023-6228:** Heap-based buffer overflow in `cpStripToTile()` (`tools/tiffcp.c`) — [NVD CVE-2023-6228](https://nvd.nist.gov/vuln/detail/CVE-2023-6228).
6. **`libtiff` CVE-2022-3970:** Integer overflow in `TIFFReadRGBATileExt()` (`libtiff/tif_getimage.c`) — [NVD CVE-2022-3970](https://nvd.nist.gov/vuln/detail/CVE-2022-3970).
7. **`OpenJPEG` CVE-2021-3575:** Heap-based buffer overflow in `color.c:379` (`sycc420_to_rgb`) — [NVD CVE-2021-3575](https://nvd.nist.gov/vuln/detail/CVE-2021-3575).
8. **`OpenJPEG` CVE-2020-27845:** Out-of-bounds read in `src/lib/openjp2/pi.c` prior to `2.4.0` — [NVD CVE-2020-27845](https://nvd.nist.gov/vuln/detail/CVE-2020-27845).
9. **`OpenJPEG` CVE-2020-15389:** Use-after-free / double-free in `opj_decompress.c` through `2.3.1` — [NVD CVE-2020-15389](https://nvd.nist.gov/vuln/detail/CVE-2020-15389).
10. **`libpng` CVE-2015-8540:** Integer underflow in `png_check_keyword()` (`pngwutil.c`) — [NVD CVE-2015-8540](https://nvd.nist.gov/vuln/detail/CVE-2015-8540).
11. **`libjxl` CVE-2024-11403:** Out-of-bounds read/write in JPEG recompression decoder on incomplete Huffman codes — [NVD CVE-2024-11403](https://nvd.nist.gov/vuln/detail/CVE-2024-11403).
12. **`libjxl` CVE-2024-11498:** Stack exhaustion DoS in JPEG XL decoder — [NVD CVE-2024-11498](https://nvd.nist.gov/vuln/detail/CVE-2024-11498).
13. **`libjxl` CVE-2023-35790:** Integer underflow in `dec_patch_dictionary.cc` before `0.8.2` — [NVD CVE-2023-35790](https://nvd.nist.gov/vuln/detail/CVE-2023-35790).
14. **`GDAL` CVE-2019-17545:** `poolDestroy` double-free in `OGRExpatRealloc` (`ogr_expat.cpp`, GDAL through `3.0.1`) — [NVD CVE-2019-17545](https://nvd.nist.gov/vuln/detail/CVE-2019-17545).
15. **`HDF5` CVE-2024-29160:** Heap buffer overflow in `H5HG__cache_heap_deserialize` (through `1.14.3`) — [NVD CVE-2024-29160](https://nvd.nist.gov/vuln/detail/CVE-2024-29160).
16. **`HDF5` CVE-2024-32621:** Heap-based buffer overflow in `H5HG_read` (through `1.14.3`) — [NVD CVE-2024-32621](https://nvd.nist.gov/vuln/detail/CVE-2024-32621).
17. **`HDF5` CVE-2021-45830:** Heap-based buffer overflow in `H5F_addr_decode_len` (`1.13.1-1`) — [NVD CVE-2021-45830](https://nvd.nist.gov/vuln/detail/CVE-2021-45830).

### 3.2 Decompression Bombs & Defensive Engineering
18. **David Fifield (2019), *A Better Zip Bomb*:** *USENIX WOOT '19*, demonstrating non-recursive overlapping DEFLATE file entries achieving up to $4.5\text{ PB}$ from $46\text{ MB}$ (`zbxl.zip`, Zip64) and $5.5\text{ GB}$ from $42\text{ kB}$ (`zbsm.zip`) — [USENIX WOOT '19 Paper](https://www.usenix.org/conference/woot19/presentation/fifield) and [Fifield Project Page](https://www.bamsoftware.com/hacks/zipbomb/).
19. **Pillow Image Decompression Bomb Protections:** Upstream documentation of `Image.MAX_IMAGE_PIXELS` (`89,478,485` pixels default; warning at `>1x`, `DecompressionBombError` at `>2x`) and PNG `zTXt`/`iTXt` memory limits (`MAX_TEXT_CHUNK`, `MAX_TEXT_MEMORY`) — [Pillow `Image` Reference](https://pillow.readthedocs.io/en/stable/reference/Image.html).
20. **Google `Wuffs` (*Wrangling Untrusted File Formats Safely*):** Compile-time memory-safe, zero-unsafe-bounds-check parser language translating to standalone C/C++ — [google/wuffs Repository](https://github.com/google/wuffs).
21. **Google `OSS-Fuzz`:** Continuous coverage-guided fuzzing infrastructure covering `libtiff`, `libwebp`, `OpenJPEG`, `libpng`, `libjxl`, `GDAL`, and `HDF5` — [google/oss-fuzz Repository](https://github.com/google/oss-fuzz).

---

## 4. Exact Technical Data & CVE Records Table

### 4.1 Verified CVE Catalog (Selected Representative Records)

| CVE ID | Library / Target | Published Date (MITRE) | Root Cause / Function | Impact & Language Class | Primary Link |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `CVE-2023-4863` | `libwebp` (`< 1.3.2`) | 2023-09-12 | Heap buffer overflow in Huffman table construction (out-of-bounds write) | Zero-day RCE in browsers & apps (C) | [NVD](https://nvd.nist.gov/vuln/detail/CVE-2023-4863) |
| `CVE-2021-30860` | Apple CoreGraphics / JBIG2 | 2021-08-24 | Integer overflow in JBIG2 parser; exploited to build a JBIG2 NAND-gate VM | Zero-click RCE + sandbox escape (C/C++) | [NVD](https://nvd.nist.gov/vuln/detail/CVE-2021-30860) |
| `CVE-2023-41175` | `libtiff` | 2023-10-05 | Multiple integer overflows in `raw2tiff.c` | Heap overflow / DoS / potential RCE (C) | [NVD](https://nvd.nist.gov/vuln/detail/CVE-2023-41175) |
| `CVE-2022-3970` | `libtiff` | 2022-11-13 | Integer overflow in `TIFFReadRGBATileExt()` (`tif_getimage.c`) | Critical heap corruption / DoS (C) | [NVD](https://nvd.nist.gov/vuln/detail/CVE-2022-3970) |
| `CVE-2021-3575` | `OpenJPEG` | 2022-03-04 | Heap buffer overflow in `color.c:379` (`sycc420_to_rgb`) | Potential RCE via crafted `.j2k` (C) | [NVD](https://nvd.nist.gov/vuln/detail/CVE-2021-3575) |
| `CVE-2020-27845` | `OpenJPEG` (`< 2.4.0`) | 2021-01-05 | Out-of-bounds read in `src/lib/openjp2/pi.c` | DoS via crafted JP2K (C) | [NVD](https://nvd.nist.gov/vuln/detail/CVE-2020-27845) |
| `CVE-2015-8540` | `libpng` (`0.90`–`1.5.25`; fixed in `1.0.66`/`1.2.56`/`1.4.19`/`1.5.26`) | 2016-04-14 | Integer underflow in `png_check_keyword()` (`pngwutil.c`) | Out-of-bounds read (C) | [NVD](https://nvd.nist.gov/vuln/detail/CVE-2015-8540) |
| `CVE-2024-11403` | `libjxl` (pre-`9cc451b9`) | 2024-11-25 | Out-of-bounds read/write on incomplete Huffman codes in JPEG decoder | Memory corruption (C++) | [NVD](https://nvd.nist.gov/vuln/detail/CVE-2024-11403) |
| `CVE-2023-35790` | `libjxl` (`< 0.8.2`) | 2023-06-16 | Integer underflow in `dec_patch_dictionary.cc` | Infinite loop DoS (C++) | [NVD](https://nvd.nist.gov/vuln/detail/CVE-2023-35790) |
| `CVE-2019-17545` | `GDAL` (`<= 3.0.1`) | 2019-10-14 | Double-free (`poolDestroy`) in `OGRExpatRealloc` (`ogr_expat.cpp`) | Critical memory corruption (C++) | [NVD](https://nvd.nist.gov/vuln/detail/CVE-2019-17545) |
| `CVE-2024-29160` | `HDF5` (`<= 1.14.3`) | 2024-05-14 (`NVD published`; MITRE `2024-05-09`) | Heap buffer overflow in `H5HG__cache_heap_deserialize` | IP corruption / DoS / RCE (C) | [NVD](https://nvd.nist.gov/vuln/detail/CVE-2024-29160) |
| `CVE-2024-32621` | `HDF5` (`<= 1.14.3`) | 2024-05-14 (`NVD published`; MITRE `2024-05-09`) | Heap-based buffer overflow in `H5HG_read` (`H5HG.c`) | IP corruption / DoS / RCE (C) | [NVD](https://nvd.nist.gov/vuln/detail/CVE-2024-32621) |

### 4.2 Decompression Bomb Amplification Taxonomies

1. **DEFLATE Non-Recursive Overlapping Bombs (Fifield 2019):**
   * `zbsm.zip`: $42,374\text{ bytes}$ ($\sim 42\text{ kB}$) expands to $5,461,307,620\text{ bytes}$ ($\sim 5.5\text{ GB}$, ratio $\approx 128,883\times$) across 250 files sharing one overlapping DEFLATE stream without Zip64.
   * `zbxl.zip`: $\sim 46\text{ MB}$ expands to $4.5\text{ PB}$ using Zip64 + overlapping files (matching classic 5-layer nested `42.zip` $4.5\text{ PB}$ output without recursion).
2. **Raster Header & Entropy-Amplified Bombs (Bounded Defensive Pattern):**
   * **PNG `IDAT` / `zTXt` bombs:** DEFLATE achieves up to $1032:1$ theoretical expansion ratio on constant zero runs ([RFC 1951](https://datatracker.ietf.org/doc/html/rfc1951) max match `258` bytes = `2064` bits encoded via a 1-bit dynamic Huffman length code `285` + 1-bit distance code `0` = `2` bits → `2064 / 2 = 1032:1`, per [Fifield 2019](https://www.bamsoftware.com/hacks/zipbomb/)); a $100\text{ kB}$ PNG declaring `100,000 × 100,000` RGBA requires `40 GB` of decoded framebuffer RAM if the decoder allocates `width * height * 4` blindly before streaming.
   * **TIFF / GeoTIFF Sparse & Tile Bombs:** `TileOffsets`/`TileByteCounts` pointing repeatedly to a single zeroed compressed tile (or `0`-byte sparse tiles) allow tiny files to declare gigapixels.
   * **JPEG 2000 `SIZ` Marker Bomb:** 4-byte `Xsiz`/`Ysiz` fields permit up to $(2^{32}-1) \times (2^{32}-1)$ grids with trivial empty packets.

---

## 5. Open Verification Items

1. **DEFLATE Theoretical Maximum Expansion Ratio (`1032:1`, Verified):** Under [RFC 1951](https://datatracker.ietf.org/doc/html/rfc1951), the maximum LZ77 match length is `258` bytes (`2,064` bits; length symbol `285`, 0 extra bits) with distance symbol `0` (0 extra bits). With a minimal dynamic Huffman tree assigning 1 bit to symbol `285` and 1 bit to distance `0` (2 bits total per match), the asymptotic compression limit is `2064 / 2 = 1032:1` ([Fifield 2019](https://www.bamsoftware.com/hacks/zipbomb/)).
2. **Format Polyglot Specifications & Real-World Cases (Verified):** Documented via Ange Albertini's primary polyglot corpora ([corkami/pocs](https://github.com/corkami/pocs) and [corkami/mitra](https://github.com/corkami/mitra)) covering `PNG+ZIP`, `GIF+HTML`, and `TIFF+PDF` dual-parser constructions for Ch 36.

---

## 6. Candidate Figures & Worked Examples

1. **Figure 36.1 — Anatomy of `width × height × bpp` Integer Overflow & Heap Overwrite (`SVG`):** Visualizes 32-bit `uint32` multiplication wraparound (`65536 × 65537 × 4` wrapping to small byte allocation followed by full loop copy).
2. **Figure 36.2 — Nested vs. Non-Recursive Overlapping Zip Bomb (`SVG`):** Contrasts recursive `42.zip` (caught by depth limits) against Fifield's `zbsm.zip` overlapping central-directory pointers into a single quoted DEFLATE kernel.
3. **Worked Example 36.1 — Safe Bounded Raster Ingestion Wrapper (`Python` + `ulimit`):** Demonstrates non-destructive header preflight (`PIL.Image.MAX_IMAGE_PIXELS`, `gdalinfo` pixel-budget guard, PNG `MAX_TEXT_MEMORY`) inside a resource-capped test (`NFR-3`).
