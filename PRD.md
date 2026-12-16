# Product Requirements Document (PRD): Compression for Raster Images and Multidimensional Matrices

*   **Document Status**: Draft v0.1 — Design Only (nothing implemented yet).
*   **Date**: 2026-12-13
*   **Working Book Title**: *Compression for Raster Images and Multidimensional Matrices: From Information Theory and Analog Foundations to Cloud-Native, Scientific, and Hardware-Accelerated Systems*
*   **Related Documents**:
    *   [Master Implementation & Editorial Plan (`PLAN.md`)](PLAN.md)
    *   [Phased Task Backlog (`TASKS.md`)](TASKS.md)

---

## 1. Executive Summary & Problem Statement

### 1.1 Context

Compression of 2D raster images and $N$-dimensional ($N$D) matrices sits at the foundation of modern Earth observation, medical imaging, astronomy, numerical weather and ocean prediction, computer graphics, archival preservation, and cloud-scale data engineering. Yet the discipline is fractured across isolated communities:

*   **Information theorists** teach Shannon entropy, Kraft-McMillan, and rate-distortion $R(D)$ using abstract memoryless sources, rarely connecting them to IEEE-754 mantissa bits, GeoTIFF predictors, or Zarr chunk boundaries.
*   **Web and photography practitioners** optimize for the Human Visual System (HVS) using JPEG, WebP, AVIF, and JPEG XL, where chroma subsampling, perceptual quantization matrices, and generative detail are desirable—choices that silently corrupt scientific measurements.
*   **Geospatial and remote-sensing engineers** navigate `libtiff`, GDAL, Cloud Optimized GeoTIFFs (COGs), `LERC`, `szip`/`libaec`, JPEG 2000, HTJ2K, ECW, MrSID, and CCSDS spaceborne standards (`121.0`, `122.0`, `123.0`) or SAR raw quantization (`BAQ`/`FDBAQ`), often relying on folklore rather than empirical distortion and random-access measurements.
*   **High-performance computing (HPC) and scientific array users** deploy HDF5, NetCDF-4, GRIB2, Zarr, Blosc2, FPZIP, Pcodec, ZFP, SZ3, MGARD, SPERR, and TTHRESH, facing distinct challenges: floating-point NaNs, land/ocean masks (e.g., HYCOM), non-Euclidean grids, and downstream PDE conservation invariants.
*   **Systems, security, and preservation engineers** deal with hardware SIMD/GPU/FPGA/ASIC acceleration, media physics (radio links, LTO tape, DRAM, SMR HDDs, NVMe SSDs, S3/GCS/Azure Blob), parser CVEs and decompression bombs, covert steganographic channels, blind lossy forensics, and long-term digital obsolescence.

### 1.2 Problem Statement

No single, rigorous, novice-to-expert reference unifies the entire domain from first principles through production operations:

1.  There is no end-to-end pedagogical bridge taking a reader with almost no prior background from Shannon's 1948 axioms and analog pre-digital compression all the way to wavelet lifting, CCSDS spacecraft codecs, tensor decompositions, SIMD/GPU kernels, and compressed-domain computing.
2.  Existing codec comparisons typically evaluate narrow natural-photo datasets with PSNR/SSIM alone, ignoring scientific data types (`int8`..`float64`, complex I/Q), categorical rasters, elevation models, CAD blueprints, rendered CGI, radar/SAR, ocean flow fields, and medical/astronomical imagery—and failing to expose how human perceptual ratings diverge from scientific/engineering fidelity.
3.  Practical operational dimensions—code complexity and clean-room burden, arbitrary subset and overview retrieval amplification, behavior under truncation or missing packets, chain-of-custody and blind lossy forensics, parser security/DoS surfaces, steganography, storage-medium physics, patent wars, and historical failures—are scattered across disconnected papers, bug trackers, and tribal knowledge.

### 1.3 Proposed Solution

Produce an open, reproducible, multi-track handbook and an accompanying deterministic benchmark suite:

*   **The Book** (44 chapters across 11 Parts, Front Matter `FM-1`–`FM-3`, and Appendices `A`–`J`, built with **Quarto**): Written in progressive depth so beginners build intuition through concrete visual and hand-worked examples while experts access exact bit layouts, derivations, source-level complexity and programming-language audits, hardware architectures, and linked primary-source citations.
*   **The Benchmark Suite (`bench/`)**: A deterministic, scripted evaluation harness combining a multi-dtype, multi-band extension of Kurt Schwehr's 83-panel synthetic diagnostic grid ([*Creating a Synthetic Test GeoTIFF Image*](https://schwehr.blogspot.com/2026/11/creating-synthetic-test-geotiff-image.html), [`schwehr/gdal-autotest2/generate/example_grid`](https://github.com/schwehr/gdal-autotest2/tree/master/generate/example_grid)) with 15 domain-authentic corpus categories. It measures lossless and lossy codecs across compression ratio, wall time, CPU utilization, peak RAM, code complexity, cross-language implementation tradeoffs, random-access/overview amplification, dual HVS vs. scientific distortion, corruption/truncation survival, and forensic detectability.

---

## 2. Audience, Personas & Reader Journeys

### 2.1 Target Personas

| Persona | Entry Knowledge | Primary Needs | Key Book Destinations |
| :--- | :--- | :--- | :--- |
| **Complete Novice / Student** | Basic programming & high-school math; no signal processing | Clear intuition for entropy, pixels, lossless vs. lossy, and why different formats exist | `FM-1`, Ch 1–5, Ch 13, Ch 40, Appendix E |
| **Geospatial & EO Engineer** | Uses GDAL/QGIS/COG; knows raster bands and projections | Exact `libtiff`/GDAL/LERC/JP2K/HTJ2K/CCSDS tradeoffs, overview interactions, cloud range-read optimization | Ch 14, Ch 16–18, Ch 24–31, Ch 40–41, Appendix I |
| **Scientific / HPC Researcher** | Uses NumPy, HDF5, NetCDF, or Zarr on 3D/4D simulations | Floating-point representation, error-bounded lossy (`ZFP`, `SZ3`, `MGARD`), physical invariant preservation, HYCOM/sparse grids | Ch 4, Ch 8–10, Ch 12, Ch 20–23, Ch 26, Ch 42–43 |
| **Systems / Cloud Storage Architect** | Understands storage, HTTP, and systems performance | Throughput vs. ratio Pareto curves, implementation language tradeoffs, CPU SIMD/GPU offload, tape/SMR/SSD/S3 media physics, TCO models | Ch 5, Ch 25, Ch 27–34, Ch 41, Ch 44 |
| **Security, Forensics & Archival Specialist** | AppSec, digital forensics, or library/museum preservation | Parser CVEs, memory-safe vs. unsafe languages, zipbombs, blind lossy forensics, chain of custody, steganography, corruption recovery, long-term preservation | Ch 28, Ch 35–39, Appendix A, Appendix F, Appendix G |
| **Spacecraft / Hardware Engineer** | Embedded/FPGA/ASIC/RF background | CCSDS 121–123, SAR BAQ/FDBAQ, radiation-hardened FPGA cores, fixed-rate/power budgets, FEC & link framing | Ch 3, Ch 18, Ch 28, Ch 30, Ch 32–35 |

### 2.2 Novice-to-Expert Reading Paths (`FM-1`)

The book explicitly prevents beginners from drowning in PDE metrics or MQ-coder arithmetic state tables while allowing specialists to dive straight to depth:

1.  **Track A — Zero-to-Practitioner (Linear Core)**: `FM-1` → `FM-3` → Ch 1–5 (skipping starred `[*]` mathematical proofs on first pass) → Ch 6–9 (intuitive sections) → Ch 10–15 → Ch 40 → Appendix E & I.
2.  **Track B — Geospatial & Remote Sensing Mastery**: Ch 4–5 → Ch 8 → Ch 10, 12 → Ch 14, 16, 17, 18 → Ch 24–26, 29, 31 → Ch 35, 37, 40–41.
3.  **Track C — Scientific Computing & Multidimensional Arrays**: Ch 2, 4, 5 → Ch 8–10, 12 → Ch 20–23 → Ch 25–26, 28–33 → Ch 42–44.
4.  **Track D — Security, Forensics, Resilience & Preservation**: Ch 4–7 → Ch 13–16 → Ch 27–28 → Ch 35–39 → Appendix A, F, G.
5.  **Track E — Full Expert / Graduate Reference**: Sequential Part I through Part XI + Appendices A–J, including all starred `[*]` derivations, bit-level walkthroughs, and empirical benchmark reproductions.

---

## 3. Goals, Non-Goals & Guiding Principles

### 3.1 Goals

*   **G1 (Novice-to-Expert Arc)**: Take a reader from zero prior compression knowledge to expert systems, mathematical, and forensic mastery using a layered 4-tier pedagogy inside every chapter.
*   **G2 (Historical & Analog Continuity)**: Ground digital algorithms in information theory (Shannon, Hartley, Nyquist, Kolmogorov) and pre-digital analog compression (halftoning, fax, NTSC/PAL, companding, chirp radar, optical Fourier filtering, compressed sensing).
*   **G3 (Exhaustive Codec & Domain Coverage)**: Cover every major raster and $N$D compressor in active use across `libtiff`, GDAL, `szip`/`libaec`, `LERC`, remote sensing/spacecraft, medical, astronomy, CGI/textures, scientific arrays, and image sequences.
*   **G4 (Reproducible Multi-Domain Benchmarking)**: Build and run an open benchmark suite covering synthetic diagnostic panels (`example_grid` lineage) plus all 15 requested real-world/domain input categories across wide sizes and bit depths.
*   **G5 (Dual Lossy Fidelity Evaluation)**: Quantify lossy distortion simultaneously through mathematical, human perceptual (HVS), and domain-scientific downstream-task lenses—demonstrating where perceptual and scientific rankings agree or catastrophically diverge.
*   **G6 (Systems, Access & Media Physics)**: Measure and analyze CPU/RAM/code-complexity costs, arbitrary subset and overview retrieval amplification, hardware acceleration (SIMD, GPU, FPGA, ASIC), and transmission/storage media effects (deep-space radio through S3/GCS/Azure Blob).
*   **G7 (Security, Resilience, Provenance & Failures)**: Document security vulnerabilities, decompression bombs, steganographic capacity, corruption/truncation/partial-decoding survival, chain-of-custody/blind forensics, real-world disasters, and format obsolescence.
*   **G8 (Actionable Decision Frameworks)**: Deliver per-algorithm "when to pick / when to avoid" guidance, decision trees, TCO models, and future research trajectories.
*   **G9 (Complete Historical Timeline & Reference Appendices)**: Provide an authoritative chronological timeline table (discoveries, publications, patents/expirations, source code, start/stop usage lifespans) and supporting reference appendices.
*   **G10 (Programmatic Honesty & Consistency)**: Enforce zero fabricated numbers or citations and 100% numeric agreement between benchmark artifacts and book tables via CI checks.

### 3.2 Non-Goals

*   **NG1**: Replacing official normative ISO/IEC, ITU-T, CCSDS, DICOM, or OGC standard documents, or reproducing paywalled specification text verbatim.
*   **NG2**: Covering pure 1D audio/speech (MP3, AAC, Opus) or pure text/tabular databases except where they share core primitives (e.g., $\mu$-law companding, LZ77, ANS, Gorilla/XOR, Pcodec) or appear in containers.
*   **NG3**: Covering general consumer entertainment video streaming ecosystems (DASH/HLS DRM, ABR player tuning) beyond image-sequence compression, intra-frame/inter-frame tradeoffs, and scientific/surveillance sequence datasets.
*   **NG4**: Providing weaponized exploit scripts or live malicious decompression bombs; security chapters use bounded, non-destructive proof-of-concept diagnostics in isolated unit tests.
*   **NG5**: Checking multi-gigabyte raw or compressed benchmark datasets into git; large corpora are generated deterministically or fetched via documented open-data scripts with SHA-256 manifests.

### 3.3 Guiding Principles

1.  **Honesty Over Completeness**: Never invent a date, patent number, CVE identifier, benchmark figure, or standard clause. Mark any unconfirmed claim `(verify)` during drafting and resolve or remove it before publication.
2.  **Primary Sources First — Linked & Checked**: Cite original papers (with DOI/arXiv/publisher URLs), RFCs, ISO/ITU/CCSDS/OGC/DICOM specs, GDAL/`libtiff` source files, CVE advisories, and USPTO/EPO records. **Every primary reference must carry a direct clickable link** in both the manuscript and `.bibtex`, and be programmatically verified for HTTP/DOI liveness and target accuracy. Treat blogs or Wikipedia strictly as pointers backed by primary sources.
3.  **Empirical Over Folklore**: Every performance, ratio, distortion, amplification, and corruption resilience claim for open-source codecs must trace directly to a reproducible script in `bench/` and a versioned output file.
4.  **Unified Conceptual Model**: Map every algorithm onto a single 4-stage pipeline (*Preconditioner/Predictor → Transform → Quantizer → Entropy Coder*) so disparate codecs become comparable rather than memorized as black boxes.
5.  **Dual Evaluation Lens**: Never judge scientific, elevation, radar, medical, or ocean data with RGB perceptual metrics alone—and never judge human photography with MSE alone.
6.  **Show the Bits, Math, and Code**: Support intuition with byte layouts, small worked numerical examples, and runnable Python/CLI snippets tested in CI.
7.  **Measured vs. Literature-Synthesized Separation**: Where local hardware is unavailable (e.g., radiation-hardened spaceborne FPGAs, LTO-9 tape drives, proprietary ECW/MrSID SDKs), explicitly tag data as *Literature-Synthesized* with primary citations rather than mixing it silently with locally measured benchmarks.
8.  **Reproducible Engineering**: Pin seeds, library versions, compiler flags, and OS/CPU metadata in every benchmark manifest.
9.  **Multi-Model Independent Verification, Auditable `LEDGER.md` & Git Check-Ins**: Govern all agent work via top-level `AGENTS.md`, maintain a chronological `LEDGER.md` recording every agent action, decision, spike, and commit hash, check every major change into git atomically, and verify research dossiers, benchmark interpretations, and chapters independently across multiple distinct LLM model families (`reviews/`).

---

## 4. Deep Analysis of Additional Topics & Appendices ("What Else Should Be Included?")

An audit of the prompt against operational failures, standards history, and modern data systems identified **ten essential topic areas** and **nine companion appendices** (beyond the explicitly requested timeline) that are necessary to take a reader from zero knowledge to true expert mastery:

### 4.1 Additional Technical Topics Identified

| # | Missing / Implicit Topic Area | Why Essential for Novice-to-Expert Mastery | Target Location |
| :--- | :--- | :--- | :--- |
| **1** | **IEEE-754 Float Anatomy, Color Spaces & Sentinel/Mask Traps** | Beginners and even senior engineers lose 10× compression or corrupt data by ignoring IEEE-754 sign/exponent/mantissa bit layout, subnormals, `-0.0` vs `+0.0`, NaN payloads, sRGB vs. linear light, YCbCr/RCT/XYB transforms, premultiplied alpha, and `NoData` sentinel collisions (`-9999` or `NaN` bleeding into lossy transforms). | Ch 4, Ch 8, Ch 14, Ch 17 |
| **2** | **Container vs. Codec Separation & Multidimensional Memory Layouts** | Confusing TIFF/COG/HDF5/NetCDF/Zarr/FITS/DICOM/NITF (containers) with DEFLATE/LERC/ZFP/JP2K (codecs) is a universal source of architecture errors. Interleaving (`BSQ`, `BIL`, `BIP`), chunk shape vs. access slice orientation, Zarr v3 sharding, and space-filling curves (Morton/Hilbert) dominate I/O cost as much as the codec itself. | Ch 4, Ch 20, Ch 29, Ch 31 |
| **3** | **High Dynamic Range (HDR), Bit-Depth Scaling & Chroma Subsampling Traps** | 10/12/16-bit and float HDR imaging (`PQ`/`HLG`, OpenEXR half-float `fp16`, `PIXARLOG`, `SGILOG`) behave completely differently from 8-bit sRGB. Chroma subsampling (`4:2:0` vs. `4:4:4`) causes subtle edge/class-boundary errors in maps, UI screenshots, and multispectral imagery. | Ch 4, Ch 11, Ch 15, Ch 19 |
| **4** | **Rate-Distortion Optimization (RDO), Bit Allocation & Cascaded Generation Loss** | Explains *how* encoders actually choose quantization steps (Lagrangian $\min D + \lambda R$), why PCRD-opt makes JP2K rate-accurate, and what happens under repeated transcode/crop/re-save cycles (generation loss and spatial grid shift). | Ch 2, Ch 5, Ch 10, Ch 15–16, Ch 37 |
| **5** | **Sparse, Masked, Curvilinear & Non-Euclidean / DGGS Grids** | Global ocean models (HYCOM land masks), sparse lidar/voxel fields (OpenVDB/NanoVDB), curvilinear swath data, and discrete global grid systems (HEALPix, H3, S2, icosahedral meshes) violate naive dense rectangular-matrix assumptions. | Ch 23 |
| **6** | **ML/AI Training Pipelines & Generative Compression Hallucination Risk** | Modern computer vision and Earth-observation foundation models train on compressed WebDataset/COG/Zarr shards and increasingly propose neural/diffusion codecs (`JPEG AI`, `COOL-CHIC`, `CompressAI`). Measuring downstream ML inference drift and distinguishing *hallucinated texture* from *physical measurement* is critical for science and forensics. | Ch 12, Ch 26, Ch 43 |
| **7** | **Standards Governance, Licensing & Patent Thickets** | Why technically superior codecs stalled while inferior ones dominated (Unisys LZW/GIF tax, arithmetic coding patents, JPEG 2000 Part 1 vs. Part 2, HEVC patent pools, ECW/MrSID SDK lock-in, royalty-free AOM/Alliance ecosystems). | Ch 39, Appendix A, Appendix G |
| **8** | **Total Cost of Ownership (TCO), Energy & Break-Even Read Modeling** | Selecting `ZSTD` level 22 vs. level 3 or `LERC` vs. `JPEG XL` is an economic optimization: storage $/TB-month vs. CPU $/vCPU-hour vs. cloud egress $/GB vs. expected read multiplicity (write-once-read-never vs. hot ML training corpus) and carbon/energy cost (pJ/pixel). | Ch 34, Ch 41 |
| **9** | **Practical Inspection, Verification & Migration Cookbooks** | Practitioners need runnable recipes to inspect headers/Q-tables/chunks (`gdalinfo`, `tiffinfo`, `tiffdump`, `h5dump`, `zarr`, `exiftool`, `jxlinfo`), verify losslessness/error bounds in CI, and migrate legacy archives safely. | Ch 41, Appendix I |
| **10** | **Programming Language Choice & Implementation Ecosystems** | The choice of implementation language—**C**, **C++**, **Rust**, **Assembly**, **Wuffs**, **Fortran**, **Go**, **Java/C#**, **Python/Cython/Julia**, **JS/WebAssembly**, GPU kernel languages, and HDLs—directly governs SIMD throughput, memory-safety CVEs, ABI/FFI portability, binary size, and long-term maintenance. | Ch 28, Ch 32, Ch 36 |

### 4.2 Companion Appendices Beyond the Master Timeline (`Appendix A`)

*   **Appendix A**: *Master Chronological Timeline Table* (explicitly requested: discoveries, inventions, publications, patents & expirations, reference code, standards, adoption start/stop lifespans).
*   **Appendix B**: *Complete Codec & Container Quick-Reference Specification Matrix* (bit depths, color/band limits, predictors, error-bound support, tiling/progressive support, license, MIME/TIFF tag IDs).
*   **Appendix C**: *Benchmark Corpus Catalog, Extended `example_grid` Layout & Provenance Manifest* (exact panel/dataset specs, licenses, SHA-256 hashes).
*   **Appendix D**: *Mathematical Cheat Sheet & Key Derivations* (entropy, Kraft-McMillan, DCT/DWT matrices, lifting steps, Lloyd-Max, PSNR/SSIM/SAM/ENL formulas, Taylor error bounds).
*   **Appendix E**: *Printable Decision Trees & Domain Selection Playbooks* (one-page flowcharts per domain: EO/GIS, HPC science, medical, astronomy, web/UI, archival).
*   **Appendix F**: *Security Vulnerability (CVE) Catalog & Safe-Decoding Checklist* (historical parser bugs, fuzzing/Wuffs/Rust/resource-cap mitigations).
*   **Appendix G**: *Standards, Specifications & Patent/IPR Directory* (ISO/IEC, ITU-T/R, CCSDS, OGC, DICOM, IAU FITS, Khronos, AOMedia, key patent families & expiration dates).
*   **Appendix H**: *Glossary of Terms, Acronyms & Mathematical Notation* (>350 terms cross-linked to chapters).
*   **Appendix I**: *Command-Line & Python Engineering Cookbook* (reproducible GDAL, `libtiff`, `imagecodecs`, `zarr`, `hdf5plugin`, `numcodecs`, `ffmpeg` recipes).
*   **Appendix J**: *Annotated Bibliography & Curated Further Reading* (canonical textbooks, seminal papers, open-source repositories).

---

## 5. Functional Requirements

### 5.1 Book Content Requirements (`REQ-CONT-01` – `REQ-CONT-21`)

| ID | Priority | Requirement | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| `REQ-CONT-01` | **P0** | **Novice-to-Expert Pedagogical Arc**: Book progresses smoothly from zero prerequisites to expert depth via layered chapter structure and multi-track reading paths. | `FM-1` defines 5 tracks; every chapter opens with an accessible intuition section, worked numerical/visual example, and separates advanced starred `[*]` theory; glossary defines terms on first use. |
| `REQ-CONT-02` | **P0** | **Information Theory Foundations**: Deep dive starting from Hartley, Nyquist-Shannon sampling, Shannon 1948 entropy $H(X)$, joint/conditional entropy, mutual information, Kraft-McMillan inequality, Source Coding Theorem, AEP, Kolmogorov complexity, rate-distortion theory $R(D)$, and Slepian-Wolf/Wyner-Ziv. | Ch 2 derives core bounds with small finite-alphabet worked examples, connects $R(D)$ to MSE/Gaussian bounds, and explains why lossless cannot compress incompressible noise. |
| `REQ-CONT-03` | **P0** | **Analog & Pre-Digital Compression**: Thorough coverage of analog bandwidth and physical media reduction alongside digital methods. | Ch 3 covers telegraph/Morse variable-length coding, optical halftoning & film grain, microform, analog fax (Group 1/2), NTSC/PAL/SECAM interlace & chroma modulation, MUSE/HD-MAC, $\mu$-law/A-law/Dolby companding, radar chirp pulse compression, optical Fourier filtering, and compressed sensing/single-pixel cameras. |
| `REQ-CONT-04` | **P0** | **Digital Data Representation & Memory Layouts**: Cover quantization, dithering, integer/IEEE-754 floats, complex numbers, color spaces, alpha/NoData/NaN masks, and array layouts. | Ch 4 includes bit-level IEEE-754 diagrams (`fp16`, `bf16`, `fp32`, `fp64`), color-space math (YCbCr, RCT, XYB), `BSQ`/`BIL`/`BIP`, and Morton/Hilbert curves. |
| `REQ-CONT-05` | **P0** | **Unified Pipeline & Tradeoff Analysis**: Frame all codecs on the 4-stage pipeline and analyze fundamental multi-axis tradeoffs. | Ch 5 defines the 10 tradeoff axes (ratio, distortion, encode/decode speed, RAM, code complexity, random access, error resilience, progressive decode, hardware affinity, patent/ecosystem openness) with Pareto intuition. |
| `REQ-CONT-06` | **P0** | **LibTIFF, GDAL, `szip`/`libaec`, and `LERC` Ecosystem**: Complete coverage of every compression scheme supported by `libtiff` and GDAL, plus `szip`/`libaec` and `LERC`. | Ch 14 & Ch 16–17 explicitly cover `NONE`, `PACKBITS`, `CCITTRLE`/`FAX3`/`FAX4`, `LZW`, `DEFLATE`/`libdeflate`, `ZSTD`, `LZMA`, `JPEG`, `WEBP`, `JXL`, `PIXARLOG`, `SGILOG`/`SGILOG24`, `PREDICTOR=1/2/3`, `DISCARD_LSB`, `szip`/`libaec`, `LERC`/`LERC_DEFLATE`/`LERC_ZSTD`, `JPEG2000`, `HTJ2K`, `ECW`, `MrSID`, and `JPEG-LS`. |
| `REQ-CONT-07` | **P0** | **Remote Sensing & Spaceborne Platforms**: Dedicated coverage of onboard/downlink compression used by EO, SAR, and planetary missions. | Ch 18 covers `CCSDS 121.0`, `122.0`, `122.1`, `123.0` (Issues 1 & 2), SAR `BAQ`, `FBAQ`/`FDBAQ` (Sentinel-1), `BFPQ` (NISAR), `ECBAQ`, plus planetary case studies (Voyager, Galileo ICT, HiRISE LUT, Mars rover ICER, JWST Rice/up-the-ramp). |
| `REQ-CONT-08` | **P0** | **Multidimensional Matrices, Containers & Scientific Array Compressors**: Full coverage of $N$D containers, lossless float codecs, error-bounded lossy scientific codecs, and non-dense grids. | Ch 20–23 cover HDF5, NetCDF-4, Zarr v2/v3, TileDB, GRIB2, OpenVDB/NanoVDB; Blosc2, Bitshuffle, FPZIP, FPC, Pcodec, Gorilla/Chimp/Alp, SZIP; ZFP, SZ2/SZ3/cuSZ, MGARD, SPERR, TTHRESH, BitRound; and HYCOM-style masked/sparse/curvilinear/DGGS grids. |
| `REQ-CONT-09` | **P0** | **Deep Dive on Comparing Original vs. Lossy Results**: Comprehensive mathematical, perceptual (HVS), and scientific/engineering comparison methodologies, plus human vs. scientific ratings. | Ch 10–12 & Ch 26 examine $L_\infty$/MSE/PSNR/ULP/spectral error, SSIM/MS-SSIM/VIF/Butteraugli/SSIMULACRA2/VMAF/FLIP/LPIPS, and domain metrics (DEM slope/watershed, hyperspectral SAM/SID, SAR ENL/InSAR phase, PDE conservation/vorticity, astronomy photometry, medical HU/ROC, ML drift), explicitly highlighting where HVS and science disagree. |
| `REQ-CONT-10` | **P0** | **Arbitrary Subset & Subsampled Overview Retrieval**: Analyze algorithmic difficulty and amplification cost of spatial/spectral/temporal slicing and pyramids. | Ch 29 & Ch 31 contrast strips vs. tiles vs. $N$D chunks, wavelet native subbands (JP2K/HTJ2K/SPERR) vs. explicit COG pyramids, ZFP direct fixed-rate addressing, and empirical read/decode amplification results. |
| `REQ-CONT-11` | **P0** | **Processing History, Lineage & Chain of Custody**: Explain how downstream consumers trace lossy provenance explicitly and blindly. | Ch 37 covers metadata provenance (EXIF, XMP, GeoTIFF/GDAL metadata, STAC, CF-NetCDF, DICOM, W3C PROV, C2PA cryptographic signing) and blind lossy forensics (JPEG Q-tables, double-compression histograms, JP2K dead-zone patterns, LERC/bitround quantization combs). |
| `REQ-CONT-12` | **P0** | **Security Issues & Parser Attack Surfaces**: Detail memory corruption, integer overflows, decompression bombs, and defensive engineering. | Ch 36 & Appendix F examine buffer/heap/integer overflows, zipbomb/TIFF/PNG/JP2K/SVG-style DoS amplification, polyglots, primary CVE case studies (`libtiff`, `libwebp`, `OpenJPEG`, `libpng`, `libjxl`, `GDAL`, `HDF5`), fuzzing, Wuffs, Rust codecs, and sandboxing. |
| `REQ-CONT-13` | **P1** | **Information Hiding & Covert Channels**: Analyze steganography and watermarking capacity and fragility across codecs. | Ch 38 covers spatial LSB, metadata/chunk covert channels, lossless entropy match-choice hiding, DCT/DWT embedding (JSteg, F5, J-UNIWARD), robust vs. fragile watermarking, and steganalysis. |
| `REQ-CONT-14` | **P0** | **Corruption Tolerance, Truncation, Partial Decoding & FEC**: Analyze failure behavior under bit flips, missing chunks, truncation, and slow links. | Ch 35 documents error propagation lengths, restart/SOP/EPH/JPWL markers, progressive slow-link decoding (progressive JPEG, JP2K/HTJ2K, Adam7/interlacing), checksums vs. Reed-Solomon/LDPC/Fountain FEC, and joint source-channel coding. |
| `REQ-CONT-15` | **P0** | **Historical Failures, Recovery, Obsolescence & Patent Wars**: Case studies of problems caused by compression and long-term preservation strategies. | Ch 39 covers real-world failures (Xerox JBIG2 substitution bug, medical/GIS/science lossy corruption incidents), damaged-file recovery forensics, forgotten/obsolete codecs, OAIS/LoC/NARA preservation rules, and patent/licensing conflicts. |
| `REQ-CONT-16` | **P0** | **Transmission & Storage Medium Impact**: Analyze interaction between codecs and physical/cloud media. | Ch 30–31 cover deep-space radio links, LTO tape (drive compression & shoe-shining), DRAM/HBM random access, HDD sectors & SMR shingled zones, NVMe SSD parallelism/TBW, and S3/GCS/Azure Blob HTTP range-read & COG/Zarr v3 optimization. |
| `REQ-CONT-17` | **P0** | **Hardware Implementation Impact**: Evaluate CPU SIMD, GPU, FPGA, and ASIC acceleration. | Ch 32–34 cover SSE2/AVX2/AVX-512/NEON/RVV, Intel QAT, GPU architectures (`nvCOMP`, `cuSZ`, `ZFP-CUDA`, `nvJPEG2000`, `BCn`/`ASTC`, `NVENC`), spaceborne FPGAs, broadcast/mobile ASICs, and energy/throughput scaling. |
| `REQ-CONT-18` | **P0** | **Per-Algorithm Selection Analysis & TCO Economics**: Concrete "when to choose / when to avoid" dossiers and cost modeling. | Ch 40 provides structured selection dossiers for every major codec + domain matrices; Ch 41 provides cloud/HPC TCO and break-even models plus migration playbooks. |
| `REQ-CONT-19` | **P1** | **Future Algorithm Improvements**: Explore theoretical, neural, and systems frontiers. | Ch 42–44 cover Shannon/Kolmogorov gaps, physics-informed/PDE-constrained compression, neural/INR/diffusion codecs (and scientific hallucination hazards), compressed-domain analytics, SmartSSDs, and archival media. |
| `REQ-CONT-20` | **P0** | **Master Timeline & Reference Appendices**: Complete Appendices A–J anchored by the chronological timeline table. | Appendix A contains the complete timeline table (discoveries, inventions, publications, patents/expirations, source code, adoption start/stop dates); Appendices B–J fulfill §4.2. |
| `REQ-CONT-21` | **P0** | **Programming Language Impacts on Compression Libraries**: Deep analysis of how implementation language shapes performance, SIMD, memory safety, ABI/FFI, and adoption. | Ch 28 thoroughly compares **C**, **C++**, **Rust**, **Assembly** (x86-64/ARM64/RISC-V), **Wuffs**, **Fortran**, **Go**, **Java/JVM**, **C#/.NET**, **Python/Cython/Numba/Julia**, **JS/TS/WebAssembly**, GPU kernel languages (`CUDA`/`HIP`/`WGSL`), and HDLs (`Verilog`/`SystemVerilog`/`VHDL`/HLS). |

### 5.2 Benchmark Corpus & Harness Specification (`REQ-BENCH-01` – `REQ-BENCH-13`)

#### `REQ-BENCH-01`: Synthetic Diagnostic Compression Grid (Extending `example_grid`)
*   **Priority**: P0
*   **Lineage**: Directly extends Kurt Schwehr's 83-panel, 14-family `example_grid` ([blog post](https://schwehr.blogspot.com/2026/11/creating-synthetic-test-geotiff-image.html), [`make_resample_grids.py`](https://github.com/schwehr/gdal-autotest2/tree/master/generate/example_grid)), preserving deterministic per-panel `SeedSequence` seeding, explicit guard bands, and `manifest.json` / GeoJSON panel metadata.
*   **Compression-Specific Extensions**:
    1.  **Bit-depth & Type Expansion**: Generate aligned `uint8`, `int16`, `float32`, `float64`, and `complex64` variants (plus a 3-band `uint8` RGB variant and an 8-band `uint16` spectral variant).
    2.  **Original 14 Pattern Families Preserved**: Calibration constants/rounding/ties/impulses; Categorical Voronoi/NLCD/thin features/dither; High-frequency lines; Checkerboards & stripes; Frequency sweeps (zone plate, chirps, Siemens star, sine gratings, USAF-1951); Sparse posts & holes; Axis-aligned steps; Diagonal steps & ISO-12233 slanted edges; Smooth terrain/saddles/ridges/peaks; Curved terraces; Linear ramps & sawtooth slopes; Random noise; Imagery & text; Nodata masks (`-9999` and `NaN`).
    3.  **Added Compression Diagnostic Panels (Row 14–16)**:
        *   *Quantization & Predictor Probes*: polynomial surfaces (exact 0 residual under 2nd/3rd-order predictors), IEEE-754 subnormal & high-dynamic-range exponential fields ($10^{-6}$ to $10^{6}$), prime-period stripes (defeating naive dictionary periods), and sparse-matrix islands.
        *   *Additional Noise Families*: Poisson shot noise, multiplicative speckle (Rayleigh/Gamma SAR-like), pink $1/f$ noise, Brownian/red $1/f^2$ noise, correlated anisotropic 2D noise, and structured banding/striping sensor artifacts.
        *   *3D Cube Extension*: Synthetic spatiotemporal and spectral-spatial diagnostic cubes (smooth advected Gaussian vortices, sharp moving fronts, spectral absorption bands + noise) for testing 3D/4D codecs (`ZFP`, `SZ3`, `MGARD`, `SPERR`, `CCSDS 123.0`, `FFV1`, `AV1`).

#### `REQ-BENCH-02`: Fifteen Required Domain Input Categories (P0)
Every single input domain named in the user prompt must be represented in `bench/corpus/` with verified open/CC0/public-domain or deterministically synthesized datasets:

| # | Required Input Category | Representative Datasets (Open / Synthetic) | Dimensions & Dtypes | Key Compression Stressors | Primary Quality Metrics |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | **Wide range of noise types** | Uniform, Gaussian, Salt-and-Pepper, Poisson shot, Multiplicative Speckle (1-look & 4-look), Perlin/Simplex/fBm, Pink ($1/f$), Red ($1/f^2$), correlated detector striping | 2D `1024²` & `4096²` (`uint8`, `int16`, `float32`, `float64`) | High Shannon entropy; breaks dictionary/LZ & naive predictors; exposes lossy noise-floor quantization & hallucination | $L_\infty$, RMSE, PSD/FFT spectrum, entropy bound vs. actual bpp |
| **2** | **Single-band, multispectral & hyperspectral** | Landsat 8/9 OLI panchromatic & multispectral (8–11 bands), Sentinel-2 L1C/L2A (13 bands), AVIRIS / EnMAP / PRISMA hyperspectral cubes (200–224 bands) | 2D & 3D (`1024²×1`, `1024²×13`, `512²×224`, `uint16`, `float32`) | Strong inter-band correlation; mixed spatial resolutions; calibration/atmospheric spikes; `BSQ` vs `BIP` vs `BIL` | SAM, SID, spectral RMSE, NDVI/spectral-index drift, PSNR |
| **3** | **Scientific & engineering data types** | Multi-type synthetic + physical grids spanning `uint8`, `int8`, `uint16`, `int16`, `uint32`, `int32`, `int64`, `float16`, `float32`, `float64`, `complex64`, `complex128` (plus `NaN`/sparse masks) | 2D & 3D (`512²` to `4096²×32`) | Exponent vs. mantissa entropy; `NaN`/Inf preservation; signed/unsigned wrap; complex I/Q decorrelation | ULP error, $L_\infty$, relative error, zero bit-corruption on masks |
| **4** | **Elevation models (DEMs)** | Airborne lidar DTM & DSM (with buildings/canopy), SRTM/Copernicus GLO-30 global DEM, multibeam bathymetry (NOAA/GEBCO) with NoData gaps | 2D `2048²`–`8192²` (`int16`, `float32`) | Smooth slopes + sharp cliff/building edges; NoData coastline masks; integer quantization staircasing | $L_\infty$, RMSE, slope/aspect/TPI/curvature error, watershed/flow-accumulation agreement |
| **5** | **Geophysical data types** | SEG-Y/2D-3D seismic reflection amplitude cubes, gravity/magnetics grids, InSAR wrapped interferogram phase $[-\pi, \pi)$ & unwrapped deformation | 2D & 3D (`1024²`, `512³`, `float32`, `complex64`) | Oscillatory bipolar waveforms; $2\pi$ phase-wrap discontinuities (destroys naive interpolation/wavelets); high dynamic range | Phase coherence error, unwrapping failure rate, spectral/zero-crossing fidelity |
| **6** | **Astronomical image types** | NASA/ESA/STScI FITS optical/IR exposures (JWST/HST/SDSS), radio interferometry synthesis cubes (ALMA/VLA), low-photon Poisson sky fields + cosmic rays | 2D & 3D (`2048²`, `512²×64`, `int16`, `int32`, `float32`) | Extreme dynamic range (faint $1\sigma$ sky background + saturated stars); Poisson noise; FITS WCS headers | Aperture photometry flux error, centroid astrometry drift, PSF FWHM error |
| **7** | **Orthogonal, oblique & Radar/SAR** | High-res NAIP/aerial orthophoto, oblique UAV/aerial perspective frames, Sentinel-1 / NISAR-like SAR (both raw I/Q, Single Look Complex `complex64`, and GRD detected amplitude) | 2D (`2048²`–`8192²`, `uint8` RGB, `complex64`, `float32`) | Oblique depth/scale gradients; SAR heavy speckle & phase; raw I/Q Gaussian behavior | HVS (`SSIMULACRA2`/PSNR) for ortho/oblique; SQNR, ENL, target-RCS & phase error for SAR |
| **8** | **Screenshots & computer screens** | Crisp UI text/menus, terminal/code editor, web browser mixed text+photo, vector charts/dashboards, 4K desktop | 2D (`1920×1080`, `3840×2160`, `uint8` RGB/RGBA) | Sharp 1-px subpixel text edges; large flat regions; alpha channel; catastrophic chroma-subsampling color bleed | Text legibility/edge PSNR, `Butteraugli`, `FLIP`, exact flat-region preservation |
| **9** | **Rendered CGI** | Synthetic Blender/Mitsuba scenes covering: (a) Gouraud-shaded mesh, (b) Phong-shaded specular mesh, (c) Monte Carlo path-traced (with/without denoising), (d) radiosity indoor illumination, (e) real-time video game framebuffers (albedo/HUD + motion/DOF) | 2D (`1920×1080`, `uint8` sRGB + `float16`/`float32` linear OpenEXR) | Smooth analytical gradients (banding under quantization); HDR fireflies in ray tracing; crisp HUD text over 3D scenes | `FLIP` (HDR/SDR), `SSIMULACRA2`, banding/contour detection, dynamic-range preservation |
| **10** | **Image sequences (varying temporal/spatial correlation)** | High-correlation smooth fluid/cloud satellite loops (GOES), medium-correlation camera pan/UAV video, low-correlation turbulent plasma/random-walk sequences, zero-correlation shuffled frames | 3D `(T, H, W)` (`64`–`256` frames × `512²`–`1080p`, `uint8`/`float32`) | Temporal motion prediction breakdown; intra-frame vs. inter-frame efficiency crossover; random-frame seek penalty | VMAF, temporal PSNR/SSIM, frame-seek latency, temporal flicker metric |
| **11** | **Blueprints & CAD rendered plans** | 1-bit bi-level scanned engineering/architectural drawings, high-DPI crisp vector-rendered CAD schematics, layered PCB/mechanical plans | 2D (`4096²`–`8192²`, 1-bit `bool` & `uint8` grayscale/indexed) | Extreme sparsity; 1-px thin lines & dimension text; JBIG2 symbol-substitution risk | Bit-exact / Hausdorff edge distance, OCR/character error rate, zero symbol substitution |
| **12** | **Maps, charts, topo & weather maps** | USGS topographic quad, NOAA ENC/RNC nautical chart, radar/isobar synoptic weather map, categorical NLCD land-cover | 2D (`4096²`, `uint8` indexed/RGBA & `uint8` categorical) | Indexed palettes; crisp contour/symbol labels; strict prohibition on inventing intermediate class codes | Exact class-code integrity, `Butteraugli` on cartography, zero ringing halos |
| **13** | **Renderings of vector datasets** | Anti-aliased vs. aliased rasterized road networks (OpenStreetMap), building footprints, polygon choropleths at varying stroke density | 2D (`2048²`–`4096²`, `uint8` RGB/RGBA & `uint8` mask) | High-frequency thin lines & acute intersections; sparse backgrounds; sensitivity to `4:2:0` subsampling | Edge sharpness, morphological topology preservation, subpixel line survival |
| **14** | **Flow fields & ocean models (HYCOM)** | Global/regional HYCOM 4D ocean reanalysis ($u, v$ velocity, temperature, salinity, SSH across depth levels & time) + synthetic 2D/3D Navier-Stokes / Kolmogorov turbulence fields | 3D/4D (`(T, Z, Y, X)`, `float32` with land `NaN` masks) | Land-mask irregular boundaries; vector-component coupling ($u, v$); divergence-free / mass conservation physics | Velocity magnitude/angle error, vorticity & $\nabla \cdot \mathbf{u}$ conservation error, land-mask integrity |
| **15** | **Medical images** | Digital X-ray / mammography (12–16-bit mono), 3D Brain MRI volume, 3D Chest CT volume (Hounsfield Units), gigapixel Whole Slide Pathology Image (WSI / OME-TIFF) | 2D (`2048²`–`16384²`) & 3D (`512³`, `int16`, `uint16`, `uint8` RGB) | Diagnostic subtle contrast; strict HU calibration; gigapixel tile random access; regulatory/legal sensitivity | HU MAE/$L_\infty$, structural pathology preservation, SSIM, downstream segmentation/classifier AUC drift |

#### `REQ-BENCH-03`: Size & Dimensionality Sweep (P0)
Benchmark across scales: micro chips (`64×64`, `256×256`), standard tiles (`512×512`, `1024×1024`), large rasters (`4096×4096`, `16384×16384`), gigapixel-scale tiled rasters (with `--full` memory-safe streaming), and 3D/4D volumes (`128³`, `512×512×224`, `32×40×512×512`).

#### `REQ-BENCH-04`: Comprehensive Codec Matrix (P0)
Benchmark all available open-source configurations across 8 codec families (and document proprietary codecs per Decision `D4`):

1.  **LibTIFF & GDAL General/Lossless**: `NONE`, `PACKBITS`, `CCITTRLE`, `CCITTFAX3`, `CCITTFAX4`, `LZW`, `DEFLATE` (`zlib` & `libdeflate`), `ZSTD` (levels 1, 9, 22), `LZMA`, `PIXARLOG`, `SGILOG`, `SGILOG24`, `PREDICTOR=1/2/3`, `DISCARD_LSB`, `SZIP`/`libaec` (AEC CCSDS).
2.  **Error-Bounded Raster (`LERC`)**: `LERC`, `LERC_DEFLATE`, `LERC_ZSTD` across `MAX_Z_ERROR` sweeps (`0`, `1e-4`, `1e-2`, `0.1`, `1.0`).
3.  **Bi-Level, Line-Art & Palette**: `JBIG`, `JBIG2` (lossless & lossy symbol-matching), `PNG` (filter strategies 0–4 + adaptive), `GIF`/`LZW`, `WebP` lossless, `QOI`.
4.  **Classic & Modern Image Codecs**: `JPEG-1` (4:4:4 & 4:2:0, baseline/progressive, 8- & 12-bit, lossless), `JPEG-LS` (lossless & near-lossless `NEAR=1..5`), `JPEG XR`, `WebP` lossy, `HEIF`/`HEVC-intra`, `AVIF` (`libaom`/`rav1e`/`svt-av1`), `JPEG XL` (Modular lossless, near-lossless, VarDCT lossy), `OpenEXR` (`PIZ`, `PXR24`, `B44`, `DWAA`, `DWAB`).
5.  **Wavelet & Geospatial**: `JPEG 2000` (`OpenJPEG` lossless 5/3 & lossy 9/7 across bitrates and progression orders), `HTJ2K` (`OpenJPH`), plus documented architecture/literature coverage of `ECW` & `MrSID`.
6.  **Remote Sensing & Spaceborne**: `CCSDS 121.0` (Rice via `libaec`), `CCSDS 122.0` (2D DWT), `CCSDS 123.0` Issue 1 & 2 (3D predictor), `FITS` (`RICE_1`, `GZIP_1/2`, `PLIO_1`, `HCOMPRESS_1`), `BAQ` & `FDBAQ` reference simulators on SAR I/Q.
7.  **Scientific $N$D Array Codecs**: `Blosc2` (`LZ4`, `ZSTD`, `ZLIB` × `NOSHUFFLE`/`SHUFFLE`/`BITSHUFFLE`), `FPZIP`, `FPC`, `Pcodec` (`pco`), `SZIP`/`libaec`, `ZFP` (fixed-rate, fixed-precision, fixed-accuracy), `SZ3`, `MGARD`, `SPERR`, `TTHRESH`, `BitRound` + `Zstd`.
8.  **Image Sequences, GPU & Neural (P1)**: `FFV1`, `H.264`/`x264`, `HEVC`/`x265`, `AV1` (`svt-av1`), `Motion JPEG 2000`; GPU texture `BC1`–`BC7`/`ASTC` (`compressonator`/`astcenc`) & GPU `nvCOMP`/`cuSZ` (if NVIDIA GPU available per `D5`); `CompressAI` hyperprior baseline (per `D9`).

#### `REQ-BENCH-05`: Compression & Decompression Performance Profiling (P0)
Measure for both encode and decode: wall-clock latency (`time.perf_counter_ns`, median + IQR over $\ge 3$ warm runs), throughput (`MB/s` and `Mpx/s`), single-thread vs. multi-thread scaling (1, 2, 4, 8 threads), peak RSS memory (`getrusage` / `/usr/bin/time -v`), and CPU instruction/IPC counts (`perf stat` when available).

#### `REQ-BENCH-06`: Code Complexity & Maintenance Burden Census (P0)
Measure per reference library/codec: source lines of code (`cloc`/`tokei` for C/C++/Rust/Python codec core), cyclomatic complexity summary (`lizard`), transitive library dependency count, specification page count, and qualitative clean-room implementability rating (1–5 scale).

#### `REQ-BENCH-07`: Arbitrary Subset & Subsampled Overview Probe (P0)
Measure for 2D tiled/striped/JP2K/HTJ2K/LERC/COG/Zarr/HDF5 and 3D chunked/ZFP arrays:
*   Random 2D bounding-box crop (`256×256`, `512×512`) and 3D orthogonal slice ($XY$, $XZ$, $YZ$) + 1D time-series drill-through.
*   Multi-resolution overview retrieval (`2×`, `4×`, `8×`, `16×`, `32×`).
*   Record: wall time, **read amplification** (bytes read / bytes requested), **decode amplification** (pixels decompressed / pixels requested), and HTTP byte-range `GET` request count against a local range-capable HTTP server.

#### `REQ-BENCH-08`: Dual Lossy Comparison Pipeline (P0)
For all lossy sweeps, compute:
*   **Mathematical**: $L_\infty$, MAE, MSE, RMSE, NRMSE, PSNR, bias, max/mean ULP error, spectral PSD error.
*   **Perceptual (HVS)**: SSIM, MS-SSIM, VIF, $\Delta E_{2000}$/OKLab, Butteraugli, SSIMULACRA2, FLIP, VMAF (sequences), LPIPS (P1).
*   **Scientific / Downstream Task**: DEM slope/aspect/watershed error; hyperspectral SAM/SID/NDVI drift; SAR ENL & phase coherence; HYCOM divergence/vorticity & kinetic energy error; astronomical aperture photometry error; medical HU MAE & segmentation overlap; CAD Hausdorff edge error.
*   Compute Spearman/Kendall rank correlation between HVS scores and scientific task fidelity to quantify metric divergence.

#### `REQ-BENCH-09`: Corruption, Truncation & Partial-Decode Resilience Probe (P0)
Inject controlled faults into compressed bitstreams:
*   Prefix truncation (`10%`, `25%`, `50%`, `75%`, `90%`, `99%` received — simulating slow/interrupted links).
*   Single-bit flips in header vs. payload at increasing offsets.
*   Zeroed/missing tile or chunk payloads (`1%`, `10%`, `25%` chunk loss).
*   Record: decoder exit status (clean error vs. crash/hang), fraction of image/cube recovered, recovered region RMSE, and whether built-in error resilience (restart markers, JP2K SOP/EPH/JPWL, chunk CRCs) isolates the fault.

#### `REQ-BENCH-10`: Lineage & Forensic Detection Probe (P1)
Verify metadata round-tripping across conversions and evaluate automated forensic detectors (JPEG quantization table extraction, double-JPEG blocking/DCT histogram periodicity, LERC/bit-rounding quantization comb detection, float trailing-zero bit signatures).

#### `REQ-BENCH-11`: Deterministic Reproducibility & Dual Execution Profiles (P0)
Support `--profile=small` (CI smoke test: `< 2 min`, `< 500 MB`) and `--profile=full` (publication corpus: deterministic `--seed`, pinned library versions recorded in JSON/Parquet manifests, SHA-256 input checksums, free-disk preflight guard).

#### `REQ-BENCH-12`: Automated Prose-to-Data Consistency (`tools/check_bench_consistency.py`) (P0)
Every numeric table, benchmark claim, and figure caption in the manuscript referencing `bench/results/` must match the generated Parquet/CSV outputs within explicit rounding tolerance, checked automatically in CI.

#### `REQ-BENCH-13`: Cross-Language Implementation Benchmark (`bench/probes/lang_compare.py`) (P0)
Benchmark identical compression algorithms (e.g., DEFLATE, LZ4, QOI, JPEG) across multiple implementation languages—C (`zlib`, `libdeflate`), C++, Rust (`zlib-rs`/`flate2`, `zune-jpeg`, `qoi`), Assembly-tuned (`libjpeg-turbo`/SIMD), Go (`klauspost/compress`), pure Python, and WebAssembly/Wasm SIMD—measuring encode/decode MB/s, peak RSS, binary size, and memory-safety class (`lang_comparison.parquet`).

### 5.3 Pedagogical, Companion Code, Governance & Tooling Requirements (`REQ-PED-01` – `REQ-PED-09`)

*   `REQ-PED-01` (**P0**): Standardized Quarto chapter template (Abstract, Intuitive Overview, Worked Example, Formal Theory/Bit Layout, Systems & Ecosystem, Benchmark Spotlight, Failure/Security/Lineage Lens, Key Takeaways, Tiered Exercises [Novice/Intermediate/Expert], References).
*   `REQ-PED-02` (**P0**): Runnable companion Python/CLI and targeted C/Rust/Wasm code (`code/`) covering every core concept and codec workflow, executed and asserted in `pytest`.
*   `REQ-PED-03` (**P0**): Programmatically generated figures (`figures/`) using colorblind-safe palettes (Okabe-Ito / `viridis`) and explicit `example_grid`-style diagnostic colormaps (marking overshoot above range, undershoot below range, and `NaN`/NoData clearly).
*   `REQ-PED-04` (**P0**): Strict `(verify)` lifecycle, **100% Linked Primary References & Automated Link Checking**: zero unresolved `(verify)` tokens at release; every chapter has a paired `.bibtex` merged into `BIBLIOGRAPHY.bib`; **every primary reference** (paper DOI/URL, standard URL, patent URL, CVE advisory URL, source repo URL) carries a direct clickable link checked automatically by `tools/check_citations.py`.
*   `REQ-PED-05` (**P0**): Automated repository checkers (`check_book.py`, `check_xrefs.py`, `check_citations.py`, `build_bibliography.py`, `check_bench_consistency.py`, `generate_reviews.py`).
*   `REQ-PED-06` (**P0**): **Quarto Book** pipeline (`_quarto.yml`, `.qmd` chapters/appendices, `quarto render`) producing Web HTML and Print PDF validated in GitHub Actions CI.
*   `REQ-PED-07` (**P0**): Explicit licensing & provenance (`LICENSE`, `CITATION.cff`, `data/PROVENANCE.md`, `figures/LICENSES.md`).
*   `REQ-PED-08` (**P0**): Novice accessibility: define every acronym and symbol on first appearance, link to `Appendix H` glossary, and include concrete analogies before formalism.
*   `REQ-PED-09` (**P0**): **Agent Governance, Git Check-In Hygiene & Multi-Model LLM Verification**: Top-level `AGENTS.md` governing `LEDGER.md` (recording every agent action, decision, spike, and commit hash), mandatory atomic git check-ins for every major change, and independent verification of dossiers, benchmark interpretations, chapters, and appendices across ≥2–3 distinct LLM model families (`reviews/<model-id>/`).

### 5.4 Complete Prompt Traceability Matrix

| Prompt Requirement | PRD Requirement IDs | Book Chapters / Appendices | Benchmark Component |
| :--- | :--- | :--- | :--- |
| SDD `PRD.md`, `PLAN.md`, `TASKS.md`, `AGENTS.md`, `LEDGER.md` | All, `REQ-PED-09` | Project Governance | — |
| Quarto book format (`_quarto.yml`, `.qmd`, HTML + PDF) | `REQ-PED-06`, `D1` | All chapters & appendices | — |
| Atomic git check-ins on major changes | `REQ-PED-09` | `AGENTS.md`, `LEDGER.md` | Versioned manifests |
| All primary references linked & checked | `REQ-PED-04` | All `.qmd` + `.bibtex` + `research/` | `check_citations.py` |
| Multiple checks across distinct LLM models | `REQ-PED-09` | `reviews/<model-id>/`, `LEDGER.md` | Phase 1, 3, 4–7 gates |
| Novice to expert progression | `REQ-CONT-01`, `REQ-PED-01`, `REQ-PED-08` | `FM-1`–`FM-3`, Ch 1–44 | — |
| Go back to start: information theory | `REQ-CONT-02` | Ch 1, Ch 2, App D | Entropy lower bounds |
| Both lossless and lossy compression | `REQ-CONT-05`..`09` | Ch 5–9, Ch 13–23, Ch 25–26 | `REQ-BENCH-04` |
| Tradeoffs between algorithms | `REQ-CONT-05`, `REQ-CONT-18` | Ch 5, Ch 25–27, Ch 40–41 | Pareto suites |
| Lossy: deep dive comparing original vs. lossy | `REQ-CONT-09` | Ch 10–12, Ch 26 | `REQ-BENCH-08` |
| Analog methods alongside digital | `REQ-CONT-03` | Ch 3, App A | — |
| Extensive analysis of all major algorithms in use | `REQ-CONT-06`..`08` | Ch 13–23, Ch 40, App B | `REQ-BENCH-04` |
| Benchmark across sizes, dimensions, content (`example_grid` + 15 types) | `REQ-BENCH-01`..`03` | Ch 24–26, App C | `bench/corpus/` |
| Time, memory, CPU, code/complexity for compress & decompress | `REQ-BENCH-05`, `REQ-BENCH-06` | Ch 25, Ch 27 | `bench/harness/`, `complexity.py` |
| Programming language impacts (C, C++, Rust, Assembly, etc.) | `REQ-CONT-21`, `REQ-BENCH-13` | Ch 28, Ch 32, Ch 36 | `probes/lang_compare.py` |
| Arbitrary subset or subsampled overview difficulty | `REQ-CONT-10`, `REQ-BENCH-07` | Ch 29, Ch 31 | `probes/random_access.py` |
| All `libtiff` & GDAL codecs, `szip`/`libaec`, `LERC` | `REQ-CONT-06` | Ch 14, Ch 16–17, Ch 21, App B | Codec Families 1, 2, 5, 7 |
| Remote sensing platform compression algorithms | `REQ-CONT-07` | Ch 18, Ch 30, Ch 34 | Codec Family 6 |
| Rate lossy for human use vs. scientific/engineering use | `REQ-CONT-09`, `REQ-BENCH-08` | Ch 11–12, Ch 26 | HVS vs. Task evaluators |
| Trace processing history / lineage / chain of custody | `REQ-CONT-11`, `REQ-BENCH-10` | Ch 37 | `probes/forensics.py` |
| Security issues (buffer overflow, zipbomb DoS) | `REQ-CONT-12` | Ch 28, Ch 36, App F | Bounded resource-cap tests |
| Potentials for hiding information (stego/watermarking) | `REQ-CONT-13` | Ch 38 | Stego capacity notes |
| Corruption/loss tolerance, missing chunks, truncation, slow-link partial decode, FEC | `REQ-CONT-14`, `REQ-BENCH-09` | Ch 35 | `probes/corruption.py` |
| Problems caused by compression, recovery, long-term forgotten algorithms | `REQ-CONT-15` | Ch 39 | Recovery demos |
| Media impact: space radio, tape, RAM, HDD/SMR, SSD, S3/GCS/Azure, COG | `REQ-CONT-16` | Ch 30, Ch 31 | Local HTTP range probe |
| Hardware implementation: SSE2/SIMD, JP2K HW, CPU, GPU, FPGA, ASIC | `REQ-CONT-17` | Ch 32, Ch 33, Ch 34 | SIMD/GPU profiles |
| When people/systems should pick each algorithm | `REQ-CONT-18` | Ch 40, Ch 41, App E | Synthesis of all metrics |
| Potentials for future algorithm improvement | `REQ-CONT-19` | Ch 42, Ch 43, Ch 44 | CompressAI baseline |
| Appendices: Timeline table (discoveries, inventions, pubs, patents/expirations, code, start/stop use) + what else | `REQ-CONT-20` | Appendices A–J | `r-timeline-patents-code.md` |

---

## 6. Non-Functional Requirements

*   **NFR-1 (Determinism & Platform Compatibility)**: The corpus generator, benchmark harness, and book checkers must run cleanly on standard Ubuntu Linux (`x86_64`, Python $\ge 3.11$) using a pinned dependency lockfile, producing bit-identical synthetic inputs for a fixed seed.
*   **NFR-2 (Resource & Storage Safety)**: `--small` CI smoke profile completes in `< 2 min` and `< 500 MB` disk. `--full` checks available disk space (`>= 1.25x` estimated output) before starting and throttles thread/process concurrency to stay within workstation RAM.
*   **NFR-3 (Safety & Responsible Disclosure)**: No live malware, weaponized parser exploits, or unbounded decompression bombs stored on disk; DoS amplification tests must execute inside resource-capped (`ulimit`/byte-budget) harnesses.
*   **NFR-4 (Editorial & Visual Accessibility)**: Web output supports responsive tables, SVG figures with legible typography, alt text, and colorblind-safe colormaps. Print PDF compiles cleanly with no broken cross-references or overflowed code blocks.
*   **NFR-5 (Provenance & IP Hygiene)**: Every external image/dataset and figure records its source URL, license, and retrieval date in `data/PROVENANCE.md` or `figures/LICENSES.md`.

---

## 7. Success Metrics & Release Gates

| Gate | Target Scope | Quantitative Pass Criteria |
| :--- | :--- | :--- |
| **Alpha (M1)** | Phases 0–3 complete (`research/` + `bench/` + `figures/`) | All 23 research dossiers drafted and linked; `--small` benchmark passes in CI (`< 2 min`); `--full` benchmark completes with SHA-256 manifest, `bench_results.parquet`, `distortion_results.parquet`, `random_access.parquet`, `corruption_matrix.parquet`, `lang_comparison.parquet`, `complexity_census.csv`, core figures, multi-model Phase 1/3 reviews in `reviews/`, and atomic git commits logged in `LEDGER.md`. |
| **Beta (M2)** | Phases 4–6 complete (all 44 chapters + `FM-1..3` + Appendices `A–J`) | All 44 Quarto `.qmd` chapters (`4,000–7,500` words target), 10 appendices, and companion code snippets written and committed to git; `check_book.py` passes structural checks. |
| **v1.0 Release (M3)** | Phase 7 verification & publication build complete | `0` unresolved `(verify)` tags; `100%` BibTeX key parity; `100%` clickable primary reference URLs/DOIs verified live; `0` broken xrefs; `check_bench_consistency.py` reports `0` numeric mismatches; multi-model verification completed across `>= 2` distinct LLM families with reconciliation in `LEDGER.md`; `pytest` `100%` pass; `quarto render` HTML & PDF builds succeed with `0` errors. |

---

## 8. Risks, Mitigations & Open Decisions

### 8.1 Key Project Risks

| Risk | Severity | Mitigation |
| :--- | :--- | :--- |
| **Scope creep across 44 chapters & 60+ codecs** | High | Enforce strict Quarto chapter template (`PLAN.md §3`), P0/P1/P2 phase gates, and shared data-driven tables generated from `bench/results/`. |
| **Factual/historical hallucination (patents, CVEs, dates)** | High | Mandatory `(verify)` policy (`REQ-PED-04`), Phase 1 primary-source dossiers with 100% linked & checked URLs/DOIs, and independent multi-model LLM reviews (`REQ-PED-09`). |
| **Missing/incompatible local codec builds (e.g., `libjxl` in GDAL, `SZ3`, `CCSDS 123`)** | Medium | Phase 0 feasibility spike (`TASKS.md 0.2`) inventories installed libraries; graceful capability detection in `CodecAdapter` plus reproducible container/build recipe. |
| **Large benchmark disk/memory exhaustion** | Medium | Two-tier `--small` / `--full` profiles (`D6`), streaming tile processing, cleanup of intermediate compressed artifacts after metrics are logged, and disk preflight check. |
| **Prose drifting out of sync with benchmark results** | Medium | `tools/check_bench_consistency.py` reads `bench/results/` directly and fails CI if quoted manuscript tables disagree. |

### 8.2 Open Decisions (`D1`–`D10`) — Owner Approval Required Before Phase 1 (Except `D1`, Decided)

| ID | Decision Topic | Options | Recommended Default | Status |
| :--- | :--- | :--- | :--- | :--- |
| **D1** | Publishing & build toolchain | **Quarto Book** (`_quarto.yml`, `.qmd`, HTML + LaTeX/Typst PDF via `quarto render`) | **Quarto Book** | **Decided** |
| **D2** | Content, data & code licenses | CC-BY-4.0 vs. CC0 for prose/figures; CC0 synthetic grids; Apache-2.0 vs. MIT for code | CC-BY-4.0 prose/figures; CC0 synthetic grids; Apache-2.0 code | Default adopted |
| **D3** | First-edition release scope | Full 44 chapters + 10 appendices vs. Phased Core Edition (Parts I–VII) | Full 44 chapters + 10 appendices (with P0/P1/P2 gates) | Default adopted |
| **D4** | Proprietary codecs (`ECW`, `MrSID`, `Kakadu`) | Open-source native + cited literature/architecture analysis (+ optional local hook) vs. omit | Native open-source + cited literature + optional hook | Default adopted |
| **D5** | Hardware & non-local media profiling | Local x86-64 CPU (+ optional GPU) measured + literature synthesis for FPGA/ASIC/tape/SMR vs. multi-lab hardware | Local measured + explicitly labeled literature synthesis | Default adopted |
| **D6** | Benchmark corpus size & git policy | `--small` (`< 500 MB`) in CI + `--full` (`~10–25 GB`) generated/cached out-of-tree vs. checked-in samples | Two-tier `--small` + `--full` out-of-tree with SHA-256 manifests | Default adopted |
| **D7** | Real-world sample licensing policy | Strict CC0 / Public Domain / permissive open datasets only with `PROVENANCE.md` | Strict open/public-domain only | Default adopted |
| **D8** | Verification & consistency strictness | Zero `(verify)` + automated `check_bench_consistency.py` enforced in CI vs. advisory | Strictly enforced in CI | Default adopted |
| **D9** | Neural / learned codec empirical baseline | Include `CompressAI` hyperprior baseline in `--full` (P1) vs. theoretical coverage only | Include 1 reproducible `CompressAI` baseline (P1) | Default adopted |
| **D10** | Companion code languages | Python primary + targeted C/C++/Rust/Assembly/Go/Wasm educational & benchmark demos (aligning with Ch 28) vs. Python-only | Python primary + multi-language demos (all CI-tested) | Default adopted |
