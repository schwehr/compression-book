# Master Table of Contents Blueprint (`TABLE_OF_CONTENTS.md`)

Expanded section-by-section blueprint for Front Matter (`FM-1`–`FM-3`), all 44 chapters (`Ch 1`–`Ch 44` across Parts I–XI), and Appendices `A`–`K`, expanding `PLAN.md §4`. Every chapter follows the standardized `STYLE_GUIDE.md` template (`Intuition → Worked Example → [*] Theory → Benchmark Spotlight → Media/Hardware → Failure/Security/Lineage → Try It Yourself → Key Takeaways → Exercises → References`).

---

## Front Matter (`book/front-matter/`)

- **`FM-1` How to Use This Book (`fm01-how-to-use.qmd`)**
  - `FM-1.1` Who This Book Is For (6 Target Personas)
  - `FM-1.2` Five Curated Reading Tracks (Tracks A–E)
  - `FM-1.3` How to Read `[*]` Advanced Sections & Callouts
  - `FM-1.4` Running Companion Code (`code/`) and Benchmarks (`bench/`)
- **`FM-2` Notation, Units & Bit-Ordering Conventions (`fm02-notation.qmd`)**
  - `FM-2.1` Bits, Bytes, Rates (`b`, `B`, `bpp`, `bpv`) and SI vs. IEC Prefixes (`MB` vs. `MiB`)
  - `FM-2.2` Endianness, Bit Numbering (MSB-first vs. LSB-first), and Memory Strides
  - `FM-2.3` Signal, Matrix, and Norm Notation ($x[n]$, $\hat{x}$, $\| \cdot \|_1$, $\| \cdot \|_2$, $\| \cdot \|_\infty$)
  - `FM-2.4` IEEE-754 Floating-Point Bit Field Conventions
- **`FM-3` Visual Quick-Start Tour (`fm03-quick-tour.qmd`)**
  - `FM-3.1` Five Representative Domains at a Glance (Satellite, DEM, Medical CT, UI Screenshot, HYCOM Ocean Field)
  - `FM-3.2` Side-by-Side Compression Gallery (6 Representative Codecs)
  - `FM-3.3` Spotting Lossless Limits, Ringing, Blocking, Overshoot, and Scientific Failure

---

## Part I: Foundations — Information, Signals, and Analog Origins

- **Ch 1: Why Compression Works — From Everyday Intuition to Redundancy (`ch01-why-compression-works.qmd`)**
  - 1.1 Core Intuition: Pattern, Surprise, and Description Length
  - 1.2 Worked Example: Hand-Compressing an 8×8 Binary Checkerboard and Smooth Ramp
  - 1.3 Four Forms of Redundancy (Spatial, Spectral, Temporal, Statistical)
  - 1.4 Lossless vs. Lossy: The Incompressibility Theorem & Why Noise Refuses to Shrink
  - 1.5 Benchmark Spotlight, Media/Hardware, Failure/Security/Lineage, Try It Yourself, Takeaways, Exercises
- **Ch 2: Information Theory from the Ground Up (`ch02-information-theory.qmd`)**
  - 2.1 Hartley's Information Measure ($I = \log_2 M$) and Nyquist-Shannon Sampling
  - 2.2 Worked Example: Shannon Entropy $H(X)$ of a Skewed 4-Symbol Pixel Source
  - 2.3 Joint Entropy, Conditional Entropy $H(Y|X)$, Mutual Information, and KL Divergence
  - 2.4 Kraft-McMillan Inequality, Prefix Codes, Source Coding Theorem, and AEP `[*]`
  - 2.5 Kolmogorov Complexity, Minimum Description Length (MDL), and Rate-Distortion $R(D)$ `[*]`
  - 2.6 Distributed Source Coding: Slepian-Wolf and Wyner-Ziv `[*]`
- **Ch 3: Analog Compression and Pre-Digital Bandwidth Reduction (`ch03-analog-compression.qmd`)**
  - 3.1 Core Intuition: Compressing Before Transistors Existed
  - 3.2 Worked Example: NTSC Luminance vs. Chroma Bandwidth Allocation & Radar Matched Filtering
  - 3.3 Morse Variable-Length Telegraphy, Optical Halftoning, Film Grain, and Microform
  - 3.4 Analog Facsimile (Group 1/2 AM/FM Scan-Skip) and Analog TV (NTSC/PAL/SECAM Interlace, MUSE/HD-MAC)
  - 3.5 Nonlinear Companding ($\mu$-law, A-law, Dolby) and Chirp Radar Pulse Compression
  - 3.6 Optical Fourier Filtering and the Analog-to-Digital Bridge: Compressed Sensing & Single-Pixel Cameras `[*]`
- **Ch 4: Digital Representation of Rasters and Multidimensional Matrices (`ch04-digital-representation.qmd`)**
  - 4.1 Core Intuition: Numbers, Grids, and Hidden Bits
  - 4.2 Worked Example: Bit-Level Dissection of `float32` `3.14159`, `NaN`, and `NoData = -9999`
  - 4.3 Sampling Lattices, Uniform/Dead-Zone/Lloyd-Max Quantization, and Dithering (Floyd-Steinberg, Blue Noise)
  - 4.4 Integer Types and IEEE-754 Float Anatomy (`fp16`, `bf16`, `fp32`, `fp64`, Subnormals, `-0.0`, `NaN`/`Inf`), Complex I/Q
  - 4.5 Color Spaces (sRGB, Linear, YCbCr, RCT, XYB, CIELAB, OKLab), Alpha Premultiplication, and `NoData` Traps
  - 4.6 Memory Layouts (`BSQ`, `BIL`, `BIP`), Tiling, and Morton (Z-Order) / Hilbert Space-Filling Curves
- **Ch 5: The Unified Four-Stage Compression Pipeline and Tradeoff Space (`ch05-unified-pipeline.qmd`)**
  - 5.1 Core Intuition: One Architecture Behind Sixty Codecs
  - 5.2 Worked Example: Mapping PNG, JPEG, ZSTD+Predictor, JP2K, LERC, and ZFP onto the 4-Stage Pipeline
  - 5.3 Stage Breakdown: Preconditioner/Predictor → Transform → Quantizer → Entropy Coder
  - 5.4 The 10-Axis Tradeoff Space (Ratio, Distortion, Enc/Dec Speed, RAM, Complexity, Random Access, Resilience, Progressive, Hardware, Openness)
  - 5.5 Pareto Frontiers and Multi-Objective Optimization `[*]`

---

## Part II: Core Building Blocks — Entropy Coding, Dictionaries, Predictors, and Transforms

- **Ch 6: Entropy Coding — Huffman, Golomb-Rice, Arithmetic, and ANS (`ch06-entropy-coding.qmd`)**
  - 6.1 Core Intuition: Assigning Shorter Codes to Frequent Events
  - 6.2 Worked Example: Hand-Encoding `"ABAC"` with Canonical Huffman, Golomb-Rice ($k=2$), and Integer rANS
  - 6.3 Prefix Trees, Canonical Huffman, and Bounded-Length Codes
  - 6.4 Golomb-Rice Coding for Geometric/Laplacian Residuals (`CCSDS 121.0`, `FITS`, `LOCO-I`)
  - 6.5 Arithmetic and Range Coding (CDF Intervals, Carry Propagation, MQ-Coder, CABAC) `[*]`
  - 6.6 Asymmetric Numeral Systems (`rANS`, `tANS`, FSE in `ZSTD` and `JPEG XL`) `[*]`
- **Ch 7: Run-Length, Dictionary, and Context-Modeling Compressors (`ch07-dictionary-context.qmd`)**
  - 7.1 Core Intuition: Replacing Repeated Phrases with Back-References
  - 7.2 Worked Example: Tracing `LZ77` Tokens and `LZW` Dictionary Construction on a Synthetic Tile
  - 7.3 RLE, `PackBits`, and 1D/2D Facsimile Coding (`CCITT T.4 MH`, `T.6 MMR`, `JBIG`, `JBIG2`)
  - 7.4 `LZ77` Sliding Windows, `LZ78`/`LZW` Tries, `LZSS`, and `LZMA`
  - 7.5 Burrows-Wheeler Transform (`BWT` + MTF), `PPM`, and Context Mixing (`PAQ`/`CMIX`) `[*]`
  - 7.6 Modern High-Throughput LZ (`LZ4`, `Zstandard`) and Why 2D Rasters Defeat Naive 1D Windows
- **Ch 8: Decorrelating Predictors and Bit-Level Preconditioners (`ch08-predictors-preconditioners.qmd`)**
  - 8.1 Core Intuition: Predicting the Next Pixel so Only Small Residuals Remain
  - 8.2 Worked Example: Residual Histograms Before/After `Paeth`, `MED`, and `PREDICTOR=3` on `example_grid`
  - 8.3 Spatial Predictors (Left, Top, Average, PNG `Paeth`, JPEG-LS `MED`, `CALIC GAP`, `SZ3 Lorenzo`/Regression)
  - 8.4 Byte-Plane & Bit-Level Preconditioners (`GDAL`/`TIFF` `PREDICTOR=2/3`, Byte-Shuffle, Bit-Shuffle)
  - 8.5 Floating-Point XOR Predictors (`Gorilla`, `Chimp`, `Alp`) and Bit-Grooming / `BitRound`
  - 8.6 3D Spectral Linear Prediction (`CCSDS 123.0`) `[*]`
- **Ch 9: Spatial, Spectral, and Multidimensional Transforms (`ch09-transforms.qmd`)**
  - 9.1 Core Intuition: Rotating Correlated Pixels into Sparse Frequencies
  - 9.2 Worked Example: Step-by-Step Integer CDF 5/3 Lifting Transform on 8 Pixels
  - 9.3 1D/2D DFT/FFT, DCT-II/IV, Integer Approximations, and DST `[*]`
  - 9.4 Haar and Biorthogonal Wavelets (CDF 5/3 Reversible, CDF 9/7 Lossy) via the Lifting Scheme `[*]`
  - 9.5 Spectral Decorrelation (`KLT`/PCA), `ZFP` 4×4×4 Block Transform, Multigrid (`MGARD`), and HOSVD/Tucker (`TTHRESH`) `[*]`

---

## Part III: Measuring Distortion — Comparing Original and Lossy Results

- **Ch 10: Mathematical, Statistical, and Numerical Error Metrics (`ch10-math-error-metrics.qmd`)**
  - 10.1 Core Intuition: Distance Between Two Arrays Is Not One Number
  - 10.2 Worked Example: Two Distorted Images with Identical MSE = 100 Separated by $L_\infty$ and PSD
  - 10.3 Pointwise Norms ($L_\infty$, MAE/$L_1$, MSE/RMSE/$L_2$, NRMSE), SNR, and PSNR Pitfalls
  - 10.4 IEEE-754 ULP Error, Relative Error, Bias, and Extreme-Value / Quantile Preservation
  - 10.5 Power Spectral Density (PSD) Roll-Off and Cascaded Generation Loss Under Recompression `[*]`
- **Ch 11: Perceptual Quality and the Human Visual System (`ch11-perceptual-metrics.qmd`)**
  - 11.1 Core Intuition: What Eyes Notice vs. What MSE Penalizes
  - 11.2 Worked Example: Comparing `PSNR`, `SSIM`, `Butteraugli`, and `SSIMULACRA2` on Text, Photos, and CGI
  - 11.3 Contrast Sensitivity Function (CSF), Luminance/Texture Masking, $\Delta E_{2000}$, and OKLab
  - 11.4 Structural & Information Metrics (`SSIM`, `MS-SSIM`, `FSIM`, `VIF`) `[*]`
  - 11.5 Calibrated Modern HVS Metrics (`Butteraugli`, `SSIMULACRA2`, `FLIP`, `VMAF`) and Deep Metrics (`LPIPS`, `DISTS`)
  - 11.6 Psychophysical MOS / 2AFC Protocols and HVS Blind Spots
- **Ch 12: Scientific, Engineering, and Downstream-Task Fidelity Metrics (`ch12-scientific-metrics.qmd`)**
  - 12.1 Core Intuition: Why "Visually Identical" Can Mean Scientifically Broken
  - 12.2 Worked Example: A High-SSIM Lossy DEM Breaking D8 Watershed Stream Networks
  - 12.3 DEM Geomorphometry (Slope, Aspect, TPI, Curvature, Hydrological Flow) and Bathymetry (Hydrographic `IHO S-44` Vertical Uncertainty)
  - 12.4 Multispectral/Hyperspectral Fidelity (`SAM`, `SID`, NDVI, Spectral Unmixing) and SAR (`ENL`, RCS, InSAR Phase)
  - 12.5 Ocean/Atmosphere Physics (HYCOM KE, $\nabla \cdot \mathbf{u}$, Vorticity), Astronomy (Photometry, PSF), Medical (HU, Dice, AUC), and ML Drift
  - 12.6 Human vs. Scientific Fidelity Reconciliation Framework

---

## Part IV: Major Raster Image Compression Algorithms in Use

- **Ch 13: Bi-Level, Document, Line-Art, and Palette Codecs (`ch13-bilevel-palette-codecs.qmd`)**
  - 13.1 Core Intuition: Exploiting Sparsity, Runs, and Repeated Glyphs
  - 13.2 Worked Example: Tracing `QOI` 4-Op Byte Tags on a Screenshot Patch
  - 13.3 `PackBits`, `CCITT Group 3` (MH/MR) & `Group 4` (MMR), `JBIG`, and `JBIG2`
  - 13.4 Palette & Filter Codecs: `GIF` (`LZW`), `PNG` (Filters 0–4 + `DEFLATE` + `Adam7`)
  - 13.5 Modern Lossless Screen/Graphics: `WebP` Lossless and `QOI`
- **Ch 14: The LibTIFF and GDAL Ecosystem — Lossless & General-Purpose Codecs (`ch14-libtiff-gdal-codecs.qmd`)**
  - 14.1 Core Intuition: Inside a TIFF IFD and GDAL Creation Options
  - 14.2 Worked Example: Inspecting IFD Tags with `tiffdump` and Benchmarking Predictors on `example_grid`
  - 14.3 `NONE`, `LZW`, `DEFLATE` (`zlib` vs. `libdeflate`), `ZSTD` (1–22), and `LZMA`
  - 14.4 Log/HDR TIFF Codecs (`PIXARLOG`, `SGILOG`, `SGILOG24`) and `PREDICTOR=1/2/3` + `DISCARD_LSB`
  - 14.5 `szip`/`libaec` (CCSDS 121.0), `JPEG-LS` (`LOCO-I` / `NEAR`), and FITS `RICE_1`/`PLIO_1`/`HCOMPRESS_1`
- **Ch 15: Block-Transform Classic and Modern Image Codecs (`ch15-block-transform-codecs.qmd`)**
  - 15.1 Core Intuition: Dividing Images into Blocks and Discarding High Frequencies
  - 15.2 Worked Example: `8×8` DCT Basis vs. `JPEG XL` Variable Blocks on Screenshots and CGI
  - 15.3 `JPEG-1` (DCT, Zig-Zag, Q-Tables, Baseline/Progressive, `4:2:0`/`4:4:4`, 12-Bit, Lossless DPCM)
  - 15.4 `JPEG XR`, `JPEG XT`, `WebP` Lossy (VP8 Intra), `HEIF`/`HEIC`, and `AVIF`
  - 15.5 `JPEG XL` (`VarDCT`, `XYB`, `Modular` Lossless/Near-Lossless), `OpenEXR` (`PIZ`, `PXR24`, `B44`, `DWAA`, `DWAB`), and `Spectral JPEG XL` (DC-normalized cosine moments)
- **Ch 16: Wavelet Image Codecs — JPEG 2000, HTJ2K, ECW, and MrSID (`ch16-wavelet-codecs.qmd`)**
  - 16.1 Core Intuition: Multi-Resolution Subbands Without Block Boundaries
  - 16.2 Worked Example: `RLCP` vs. `LRCP` Progression Byte Layout and `OpenJPEG` vs. `OpenJPH` Decode Speed
  - 16.3 `JPEG 2000 Part 1` (Tiles, Precincts, Code-Blocks, 5/3 & 9/7 DWT, EBCOT, PCRD-opt, Part 2 MCT) `[*]`
  - 16.4 **HTJ2K** (ISO 15444-15 / `OpenJPH` FBCOT High-Throughput Block Coding)
  - 16.5 `OpenJPEG`, `Kakadu`, `Grok`, Proprietary `ECW`/`MrSID` Architectures, and `NITF`/`NSIF` Containers
- **Ch 17: Error-Bounded Raster Compression — LERC and Near-Lossless Schemes (`ch17-lerc-near-lossless.qmd`)**
  - 17.1 Core Intuition: Guaranteeing Maximum Pointwise Error (`MAX_Z_ERROR`)
  - 17.2 Worked Example: Inspecting `LERC` Block Modes on a DEM with Coastline `NaN`s
  - 17.3 Esri `LERC` v1–v4 Internals (Constant/Raw/Quantized Block Modes, Bit-Packing, Validity Masks)
  - 17.4 `LERC_DEFLATE` and `LERC_ZSTD` Pipelines inside GDAL `GTiff` and `COG`
  - 17.5 Comparing `LERC` vs. `JPEG-LS` (`NEAR`), `JXL Modular`, and `DISCARD_LSB`
- **Ch 18: Remote Sensing, Spaceborne, and Planetary Compression Platforms (`ch18-remote-sensing-spaceborne.qmd`)**
  - 18.1 Core Intuition: Compressing Under Radiation, Power, and Kilobit Deep-Space Budgets
  - 18.2 Worked Example: Minimal `CCSDS 123.0` Predictor on Hyperspectral Data & `BAQ`/`FDBAQ` SQNR Simulation
  - 18.3 `CCSDS 121.0` (Rice/Adaptive), `CCSDS 122.0` (2D DWT), and `CCSDS 122.1` (Spectral)
  - 18.4 `CCSDS 123.0` Issues 1 & 2 (3D Local Adaptive Linear Predictor + Sample/Hybrid Entropy + Error Bound) `[*]`
  - 18.5 SAR Raw I/Q Quantization (`BAQ`, Sentinel-1 `FBAQ`/`FDBAQ`, NISAR `BFPQ`, `ECBAQ`)
  - 18.6 Planetary Case Studies: Voyager, Galileo `ICT`, Mars `HiRISE` LUT, Mars Rover `ICER`, `JWST` Rice/Up-the-Ramp
- **Ch 19: Specialized Raster Domains — Medical, Astronomy, CGI/GPU Textures, and Sequences (`ch19-specialized-domains.qmd`)**
  - 19.1 Core Intuition: Domain Physics Dictates Codec Architecture
  - 19.2 Worked Example: `BC7`/`ASTC` Texture Error on CGI & `FFV1` vs. `AV1` vs. `ZSTD` Across Temporal Correlation
  - 19.3 Medical Imaging: `DICOM` Transfer Syntaxes and Gigapixel Whole Slide Imaging (`OME-TIFF`, SVS)
  - 19.4 Astronomical Imaging: `FITS` Tiled Compression (`RICE_1`, `GZIP_2`, `PLIO_1`, `HCOMPRESS_1`) and Noise Preservation
  - 19.5 CGI & GPU Textures (`BC1`–`BC7`, `ETC2`, `ASTC`, Basis Universal) and Screen Content Coding
  - 19.6 Image Sequences (`FFV1`, `H.264`, `HEVC`, `AV1`, `Motion JP2K`) from High to Zero Temporal Correlation

---

## Part V: Multidimensional Matrices, Scientific Arrays, and Tensor Compression

- **Ch 20: Multidimensional Containers, Chunking, and Array Storage Systems (`ch20-multidimensional-containers.qmd`)**
  - 20.1 Core Intuition: Separating the Container Index from the Chunk Codec
  - 20.2 Worked Example: Read Amplification for `(1, 512, 512)` vs. `(64, 64, 64)` Chunks Under $XY$ vs. $T$ Queries
  - 20.3 `HDF5` Filter Pipelines & B-Tree Indexes, `NetCDF-4` CF Conventions, and `GRIB2` Packing
  - 20.4 `Zarr v2` vs. `Zarr v3` (Codecs & Sharding), `TileDB`, `OpenVDB`/`NanoVDB`, and `Kerchunk`/`VirtualiZarr`
- **Ch 21: Lossless Scientific Array and Floating-Point Compressors (`ch21-lossless-scientific-arrays.qmd`)**
  - 21.1 Core Intuition: Why Generic Byte-Stream LZ Fails on `float32`/`float64`
  - 21.2 Worked Example: Mantissa Entropy Inspection & `ZSTD` vs. `Bitshuffle+ZSTD` vs. `Pcodec` vs. `FPZIP`
  - 21.3 `Blosc`/`Blosc2` (L1/L2 Cache Blocking + `SHUFFLE`/`BITSHUFFLE`) and `Bitshuffle`
  - 21.4 `FPZIP`, `FPC`/`pFPC`, `SPDP`, and `Pcodec` (`pco` Bin-Based Numerical Entropy)
  - 21.5 Streaming XOR Float Codecs (`Gorilla`, `Chimp`, `Alp`) and `SZIP`/`libaec`
- **Ch 22: Error-Bounded Lossy Scientific Compressors (`ch22-lossy-scientific-arrays.qmd`)**
  - 22.1 Core Intuition: Trading Bounded Mantissa Precision for 10×–100× Array Reduction
  - 22.2 Worked Example: Verifying Strict $L_\infty \le \epsilon$ Across `ZFP`, `SZ3`, `MGARD`, and `SPERR`
  - 22.3 `ZFP` (4×4×4 Block Transform, Embedded Coding, Fixed-Rate / Precision / Accuracy) `[*]`
  - 22.4 `SZ2`/`SZ3`/`cuSZ` (Lorenzo + Spline/Regression Prediction + Outlier Bypass) `[*]`
  - 22.5 `MGARD` (Hierarchical Multigrid + QoI Guarantees), `SPERR` (3D SPECK), `TTHRESH` (HOSVD), `BitRound`, `ISABELA`
- **Ch 23: Sparse, Masked, Curvilinear, and Non-Euclidean Grids (`ch23-sparse-masked-non-euclidean.qmd`)**
  - 23.1 Core Intuition: When Real Grids Are Full of Holes, Coastlines, or Spheres
  - 23.2 Worked Example: Harmonic Land-Mask Inpainting on HYCOM Boundaries Before `SZ3`/`ZFP`
  - 23.3 Masked Geophysical Grids (HYCOM Land Masks, Chunk Skipping, Boundary Artifacts)
  - 23.4 Sparse Matrices (`CSR`/`CSC`/`COO`/Bitmaps) and Sparse Voxel Trees (`OpenVDB`/`NanoVDB`)
  - 23.5 Curvilinear Swaths and Discrete Global Grid Systems (`HEALPix`, `H3`, `S2`, Icosahedral Meshes) `[*]`

---

## Part VI: Empirical Benchmark Design, Evaluation, and Language Impacts

- **Ch 24: Designing a Comprehensive Benchmark Corpus (`ch24-benchmark-corpus-design.qmd`)**
  - 24.1 Core Intuition: Why Testing Only on Lena and Kodak Misleads Everyone
  - 24.2 Worked Example: Walkthrough of the Extended `example_grid` and 15 Domain Thumbnails
  - 24.3 Extending Kurt Schwehr's 83-Panel `example_grid` to Multi-Dtype, Multi-Band, and 3D Cubes
  - 24.4 Taxonomy of All 15 Domain Categories (Noise, Spectral, Scientific, DEM, Geo, Astro, SAR, UI, CGI, Sequences, CAD, Maps, Vectors, HYCOM, Medical)
  - 24.5 Determinism, Seeding, SHA-256 Manifests, and Size-Sweep Methodology
- **Ch 25: Lossless and Near-Lossless Benchmark Analysis (`ch25-lossless-benchmarks.qmd`)**
  - 25.1 Core Intuition: Reading Speed-vs-Ratio Pareto Frontiers
  - 25.2 Worked Example: Fastest-at-Ratio Winners per Dtype (`uint8`, `int16`, `float32`, `complex64`)
  - 25.3 Compression Ratio & Throughput Across All 15 Domains and `example_grid`
  - 25.4 Predictor Gains vs. Penalties, `ZSTD` Level Scaling (1 vs. 9 vs. 22), and Thread Scaling (1/2/4/8)
  - 25.5 Peak RSS Memory and CPU Instruction Cost Analysis
- **Ch 26: Lossy Benchmark Analysis — Human Perceptual vs. Scientific Fidelity (`ch26-lossy-benchmarks.qmd`)**
  - 26.1 Core Intuition: Where Rate-Distortion Curves Cross and Metrics Disagree
  - 26.2 Worked Example: Side-by-Side Contact Sheets & Spearman Rank-Correlation Scatter Plots
  - 26.3 Rate-Distortion Frontiers Across `JPEG`, `WebP`, `AVIF`, `JXL`, `JP2K`, `HTJ2K`, `LERC`, `ZFP`, `SZ3`, `MGARD`, `SPERR`, `CompressAI`
  - 26.4 Metric Divergence Deep Dive: High HVS Score vs. Broken Science (DEM, Spectral, SAR, HYCOM, Medical)
- **Ch 27: Code Complexity, Implementation Burden, and Ecosystem Footprint (`ch27-code-complexity.qmd`)**
  - 27.1 Core Intuition: Why a 100k-LOC Codec Has Hidden Operational Costs
  - 27.2 Worked Example: Comparing a Clean-Room `QOI` (~300 LOC) Decoder Against `OpenJPEG` and `libaom`
  - 27.3 Empirical Complexity Census (`cloc`/`tokei` LOC, `lizard` Cyclomatic Complexity, Shared-Lib Deps, Spec Pages)
  - 27.4 Clean-Room Implementability, Dependency Risk, and Supply-Chain Footprint
- **Ch 28: Programming Languages for Compression Libraries — C, C++, Rust, Assembly, and Beyond (`ch28-implementation-languages.qmd`)**
  - 28.1 Core Intuition: How Language Semantics Govern SIMD, Safety, and FFI
  - 28.2 Worked Example: Cross-Language `lang_comparison.parquet` Results (DEFLATE, LZ4, QOI, JPEG)
  - 28.3 Systems & SIMD Heavyweights: C, C++, Rust, Assembly (x86-64/ARM64/RVV), and Wuffs
  - 28.4 Scientific, Managed & Web Ecosystems: Fortran (`ecCodes`), Go (`klauspost`), Java/C#, Python/Cython/Julia, JS/WebAssembly
  - 28.5 Hardware-Adjacent Languages (CUDA/HIP/WGSL, Verilog/SystemVerilog/VHDL/HLS) and ABI/Safety Tradeoffs

---

## Part VII: Random Access, Storage Media, and Cloud-Native Reading

- **Ch 29: Arbitrary Subset Retrieval and Multi-Resolution Overviews (`ch29-subsets-overviews.qmd`)**
  - 29.1 Core Intuition: Paying to Read 100 MB Just to View 256×256 Pixels
  - 29.2 Worked Example: Read & Decode Amplification Across Striped TIFF, COG, Zarr, ZFP, and HTJ2K
  - 29.3 Anatomy of 2D ROI Crops, 3D Orthogonal Slices ($XY$, $XZ$, $YZ$), and 1D Time-Series Drills
  - 29.4 Native Wavelet Subbands (`JP2K`/`HTJ2K`/`SPERR`) vs. Explicit COG Overview Pyramids
- **Ch 30: Impact of Transmission and Storage Media (`ch30-transmission-storage-media.qmd`)**
  - 30.1 Core Intuition: A Codec Cannot Be Chosen Without Knowing the Wire or Platter
  - 30.2 Worked Example: LTO-9 Shoe-Shining Risk & DRAM-Bandwidth Compute Speedup Models
  - 30.3 Deep-Space / RF Links, LTO-8/9 Magnetic Tape, and DRAM / HBM Cache-Line Compression
  - 30.4 Spinning HDDs & SMR Shingled Zones vs. NVMe SSD Parallelism and TBW Endurance
- **Ch 31: Object Storage and Cloud-Optimized Architectures (`ch31-cloud-object-storage.qmd`)**
  - 31.1 Core Intuition: High TTFB Latency Turns Small Random Reads Into Performance Collapse
  - 31.2 Worked Example: HTTP `Range` Request Counts on Striped TIFF vs. COG vs. Zarr v2/v3 vs. HTJ2K
  - 31.3 S3, GCS, and Azure Blob Physics & Request Billing Models
  - 31.4 COG Header Packing, Zarr v3 Sharding, HTJ2K Byte-Range Streaming, PMTiles, and Kerchunk/VirtualiZarr

---

## Part VIII: Hardware Implementation and Acceleration

- **Ch 32: CPU Microarchitecture, SIMD, and ISA Offloads (`ch32-cpu-simd-offloads.qmd`)**
  - 32.1 Core Intuition: Why Serial Bitstreams Stall Wide Vector ALUs
  - 32.2 Worked Example: Scalar vs. AVX2 Benchmarks & 8-Way Interleaved `rANS`
  - 32.3 SIMD Evolution (`MMX`, `SSE2`, `AVX2`, `AVX-512`, `ARM NEON`/`SVE`, `RISC-V RVV`)
  - 32.4 Vectorizing DCT, Lifting, `libdeflate`, `libjpeg-turbo`, `ZSTD`, `ZFP`, `HTJ2K` FBCOT, and `Intel QAT` / `IBM NXU`
- **Ch 33: GPU Massively Parallel Compression (`ch33-gpu-compression.qmd`)**
  - 33.1 Core Intuition: Thousands of Threads Hate Sequential Dependencies
  - 33.2 Worked Example: PCIe Host-to-Device Transfer Crossover Equation
  - 33.3 Warp Divergence, Memory Coalescing, `nvCOMP`, `cuSZ`, `ZFP-CUDA`, `nvJPEG`, and `nvJPEG2000`
  - 33.4 Dedicated Texture Hardware (`BC1`–`BC7`, `ASTC`) and `NVENC`/`NVDEC` Engines
- **Ch 34: FPGAs, ASICs, and Spaceborne Radiation-Hardened Silicon (`ch34-fpga-asic-silicon.qmd`)**
  - 34.1 Core Intuition: Streaming Pixels Through Line Buffers Without Full-Frame DRAM
  - 34.2 Worked Example: Tracing a 3-Line Rolling Buffer for 2D DWT Lifting & `pJ/pixel` Synthesis
  - 34.3 Spaceborne Radiation-Hardened FPGAs/ASICs (`CCSDS 122.0` and `123.0`)
  - 34.4 Broadcast `JP2K`/`JPEG XS`, Camera ISPs, Smartphone SoC Media Blocks, and SSD/Tape Controller ASICs

---

## Part IX: Resilience, Security, Provenance, Information Hiding, and Failures

- **Ch 35: Data Corruption, Truncation, Partial Decoding, and Error Correction (`ch35-corruption-truncation-fec.qmd`)**
  - 35.1 Core Intuition: How One Bit Flip Desynchronizes an Entire Entropy Stream
  - 35.2 Worked Example: Empirical `corruption_matrix.parquet` Recovery Across Prefix Truncation & Bit Flips
  - 35.3 Progressive Slow-Link Survival (Progressive JPEG, `JP2K`/`HTJ2K`, `PNG Adam7`, Independent Chunks)
  - 35.4 Resync Markers (`RST`, `SOP`/`EPH`, `JPWL`), CRCs, Reed-Solomon, LDPC, Fountain Codes, and JSCC `[*]`
- **Ch 36: Security Vulnerabilities, Parsers, and Decompression Bombs (`ch36-security-vulnerabilities.qmd`)**
  - 36.1 Core Intuition: Untrusted Headers Are Code Execution & Memory-Exhaustion Vectors
  - 36.2 Worked Example: Bounded Inspection of an Oversized Header & Hard-Capped GDAL/Pillow Wrapper
  - 36.3 Memory Corruption (`libtiff`, `libwebp`, `OpenJPEG`, `libpng`, `libjxl`, `GDAL`, `HDF5` Primary CVEs)
  - 36.4 Decompression Bombs (`42.zip`, PNG `iDAT`, TIFF/JP2K Header Bombs, `JBIG2` VM) and Format Polyglots
  - 36.5 Defensive Engineering: `OSS-Fuzz`, `Wuffs`, Rust Codecs, `seccomp`/Wasm Sandboxes, Pixel/Memory Caps
- **Ch 37: Lineage, Processing History, Chain of Custody, and Lossy Forensics (`ch37-lineage-forensics.qmd`)**
  - 37.1 Core Intuition: Reading Both the Declared Envelope and the Mathematical Scars
  - 37.2 Worked Example: Extracting JPEG Q-Tables and Detecting Double-JPEG / `LERC` Quantization Combs
  - 37.3 Explicit Provenance (`EXIF`, `XMP`, `GeoTIFF`/`GDAL`, `STAC`, `CF-NetCDF`, `DICOM`, `W3C PROV`, `C2PA`)
  - 37.4 Blind Lossy Forensics (DCT Histogram Periodicity, JP2K Dead-Zones, Float Mantissa Truncation) `[*]`
- **Ch 38: Steganography, Watermarking, and Information Hiding Across Codecs (`ch38-steganography-watermarking.qmd`)**
  - 38.1 Core Intuition: Hiding Bits Inside Noise vs. Surviving Lossy Recompression
  - 38.2 Worked Example: Payload Capacity Calculation & Spatial LSB Collapse Under `JPEG` / `LERC`
  - 38.3 Spatial LSB, Metadata/Slack Channels, and Lossless Entropy-Coding Covert Channels (LZ77/Huffman)
  - 38.4 Transform-Domain Embedding (`JSteg`, `F5`, `J-UNIWARD`), Watermarking, and Statistical Steganalysis `[*]`
- **Ch 39: Real-World Disasters, Forensic Recovery, Digital Preservation, and Patent Wars (`ch39-failures-preservation-patents.qmd`)**
  - 39.1 Core Intuition: Technical Shortcuts Become Institutional Failures Decades Later
  - 39.2 Worked Example: Forensic Header-Reconstruction Recovery of a Truncated TIFF/JPEG Raster
  - 39.3 Real-World Disasters (Xerox `JBIG2` Digit Substitution, Medical/GIS/Climate Lossy Incidents)
  - 39.4 Format Obsolescence, OAIS/LoC/NARA Preservation Standards, and Patent Wars (LZW, Arithmetic, JPEG, HEVC, ECW/MrSID)

---

## Part X: Practical Selection, Economics, and Operational Playbooks

- **Ch 40: Comprehensive Algorithm Selection Guide — When to Choose Every Codec (`ch40-algorithm-selection-guide.qmd`)**
  - 40.1 Core Intuition: Matching Data Physics and Access Patterns to the Right Codec
  - 40.2 Worked Example: Walking Through 5 End-to-End Selection Scenarios
  - 40.3 Structured Per-Algorithm Decision Dossiers (When to Pick, When to Avoid, Guardrails, Drop-In Replacements)
  - 40.4 Cross-Domain Selection Matrices Synthesized from `bench/results/`
- **Ch 41: Economics, Energy, and Production Migration Playbooks (`ch41-economics-migration.qmd`)**
  - 41.1 Core Intuition: Storage Is Cheap Until Egress and Re-Compute Dominate
  - 41.2 Worked Example: Break-Even Read-Count $N^*$ for `LERC_ZSTD` vs. Uncompressed `float32` on S3
  - 41.3 Total Cost of Ownership (TCO) Equations and Energy/Carbon Analysis (`ZSTD` Level 22 vs. Level 3)
  - 41.4 Migration Playbooks (Striped TIFF → COG, HDF4/5 → Zarr v3 Sharded, DICOM → HTJ2K) and CI Quality Gates

---

## Part XI: The Frontier — Future of Raster and Matrix Compression

- **Ch 42: Approaching Information-Theoretic Limits and Physics-Informed Priors (`ch42-future-info-limits-physics.qmd`)**
  - 42.1 Core Intuition: How Much Redundancy Current Codecs Still Leave on the Table
  - 42.2 Worked Example: Best-in-Class Codecs vs. Estimated Entropy Bounds Across All 15 Corpus Categories
  - 42.3 Multi-Variable 4D/5D Cross-Field Coupling and PDE-Constrained Compression `[*]`
  - 42.4 Task-Oriented and Semantic Rate-Distortion Theory `[*]`
- **Ch 43: Learned, Neural, and Generative Compression — Promise and Scientific Peril (`ch43-neural-generative-compression.qmd`)**
  - 43.1 Core Intuition: Replacing Hand-Crafted Transforms with Trained Neural Networks
  - 43.2 Worked Example: `CompressAI` Hyperprior vs. `JPEG XL` & `LERC` on Satellite and Medical/DEM Panels
  - 43.3 Learned VAEs (`Ballé` et al., `CompressAI`), INRs (`SIREN`, `COIN`, `COOL-CHIC`), and `JPEG AI`
  - 43.4 Diffusion Codecs, VRAM/Compute Barriers, and the Scientific & Forensic Hallucination Crisis
- **Ch 44: Compressed-Domain Computing and Hardware-Software Co-Design (`ch44-compressed-domain-computing.qmd`)**
  - 44.1 Core Intuition: Computing Answers Without Decompressing Bytes
  - 44.2 Worked Example: Extracting Tile Means & Histograms Directly from `LERC`/`ZFP`/`COG` Block Headers
  - 44.3 Compressed-Domain Analytics, Computational Storage (`SmartSSDs`), and `CXL` Memory-Pool Compression
  - 44.4 SIMD/GPU-First Format Co-Design and Century-Scale Archival Horizons (DNA, Laser-Written Silica Glass)

---

## Appendices (`book/appendices/`)

- **Appendix A: Master Chronological Timeline Table (`app-a-timeline.qmd`)** — 1838–2026+ table (Year/Era, Category, Milestone/People, Primary Linked Source, Patent IDs & Filing/Expiration, Adoption Start, Peak/Sunset/Status).
- **Appendix B: Complete Codec & Container Quick-Reference Specification Matrix (`app-b-codec-matrix.qmd`)** — 60+ codecs/containers with dtypes, max dims, predictors/transforms, entropy coder, random access, progressive decode, resilience, license/patents, languages, TIFF tag/MIME/GDAL string.
- **Appendix C: Benchmark Corpus Catalog, Extended `example_grid` & Provenance (`app-c-corpus-catalog.qmd`)** — Rows 0–16 layout + all 15 domain datasets, dimensions, dtypes, byte sizes, licenses, URLs, SHA-256 digests.
- **Appendix D: Mathematical Cheat Sheet & Key Derivations (`app-d-math-cheatsheet.qmd`)** — Entropy, $R(D)$, DCT-II, CDF 5/3 & 9/7 lifting, Lloyd-Max, PSNR/SSIM/SAM/ENL/ULP, error bounds.
- **Appendix E: Printable Decision Trees & Domain Selection Playbooks (`app-e-decision-trees.qmd`)** — Printable ASCII decision flowcharts & 1-page sheets per domain.
- **Appendix F: Security Vulnerability (CVE) Catalog & Safe-Decoding Checklist (`app-f-security-cve-catalog.qmd`)** — Verified CVE catalog + production hardening checklist.
- **Appendix G: Standards, Specifications & Patent/IPR Directory (`app-g-standards-patents.qmd`)** — Linked standards index + patent families & expiration status.
- **Appendix H: Glossary of Terms, Acronyms & Mathematical Notation (`app-h-glossary.qmd`)** — 255 cross-domain glossary entries with stable `#sec-app-h-<letter>` anchors.
- **Appendix I: Command-Line & Python Engineering Cookbook (`app-i-cookbook.qmd`)** — Tested recipes for `gdal_translate`, `gdaladdo`, `tiffinfo`/`tiffdump`, `h5dump`, `zarr`, `imagecodecs`, `numcodecs`, `pcodec`, `zfpy`, `openjph`.
- **Appendix J: Annotated Bibliography & Curated Further Reading (`app-j-bibliography.qmd`)** — Grouped textbooks, papers, standards portals, and open-source codebases (100% linked).
- **Appendix K: Top 20 Online Courses and Top 20 Books (`app-k-courses-books.qmd`)** — Student-profile pairing guide, 20 live-verified online courses, 20 textbooks, and curriculum gap synthesis.
