# Research Dossier 1.12: Scientific Multidimensional Arrays, Sparse, and Non-Euclidean Grids

*   **Dossier ID:** `1.12`
*   **Status:** Phase 1 Draft
*   **Last Verified:** 2026-12-13

---

## 1. Scope & Chapters Fed

This dossier covers lossless and error-bounded lossy scientific $N$-dimensional array compressors, container ecosystems, and non-dense/non-Euclidean grid representations: **Lossless/Bit-Level Scientific Codecs** (`Blosc`/`Blosc2`, `Bitshuffle`, `FPZIP`, `FPC`, `Pcodec`/`pco`, `Gorilla`, `Chimp`, `ALP`, `SZIP`/`libaec`), **Error-Bounded Lossy Scientific Codecs** (`ZFP`, `SZ2`/`SZ3`/`cuSZ`, `MGARD`, `SPERR`, `TTHRESH`, `BitRound`, `ISABELA`), and **Sparse, Masked & Non-Euclidean Grids** (`OpenVDB`/`NanoVDB`, `HYCOM` land/ocean masks, `HEALPix`, `H3`, `S2`).

*   **Feeds Chapters & Appendices:**
    *   **Ch 20** (*Multidimensional Containers, Chunking, and Array Storage Systems*, `ch20-multidimensional-containers.qmd`)
    *   **Ch 21** (*Lossless Scientific Array and Floating-Point Compressors*, `ch21-lossless-scientific-arrays.qmd`)
    *   **Ch 22** (*Error-Bounded Lossy Scientific Compressors*, `ch22-lossy-scientific-arrays.qmd`)
    *   **Ch 23** (*Sparse, Masked, Curvilinear, and Non-Euclidean Grids*, `ch23-sparse-masked-non-euclidean.qmd`)
    *   **Ch 8 & Ch 9** (*Predictors* and *Multidimensional Transforms* — `Lorenzo`, `ZFP` 4×4×4, `MGARD`, `HOSVD`)
    *   **Appendix B & Appendix D** (*Codec Matrix* and *Math Cheat Sheet*)

---

## 2. Key Questions

1.  Why do generic byte-stream LZ compressors (`Zstd`, `LZ4`) perform poorly on raw `float32`/`float64` arrays, and how do `Blosc2` (`SHUFFLE`/`BITSHUFFLE`), `Bitshuffle`, `FPZIP`, `FPC`, `Pcodec` (`pco`), and `ALP` exploit IEEE-754 structure or numerical binning?
2.  How do `ZFP` (`4×4×4` lifted near-orthogonal block transform + embedded bit-plane coding), `SZ3` (modular Lorenzo/spline/regression + Huffman/Zstd + outlier bypass), `MGARD` (multilevel finite-element decomposition with Quantity-of-Interest `QoI` bounds), `SPERR` (3D SPECK wavelet), and `TTHRESH` (HOSVD Tucker tensor decomposition) differ in mathematical error guarantees ($L_\infty$, $L_2$, `QoI`) and random access?
3.  Why does `ZFP` fixed-rate mode provide O(1) constant-stride direct addressing (supporting random-access reads/writes in compressed memory), and what caveats apply to its non-strict `accuracy` mode bounds vs. `SZ3`/`MGARD`/`SPERR`?
4.  How does `BitRound` (Klöwer et al. 2021) compute the exact mutual information of IEEE-754 mantissa bits (`preserve_bits`) before lossless coding?
5.  Why do masked ocean grids (e.g., `HYCOM` land `NaN`s) and sparse volumes (`OpenVDB`/`NanoVDB`) or spherical/hexagonal grids (`HEALPix`, `H3`, `S2`) break naive dense rectangular transforms?

---

## 3. Primary Sources Catalog

### Lossless Scientific Array Papers & Repositories
*   [Blosc2 (`Blosc/c-blosc2` GitHub)](https://github.com/Blosc/c-blosc2) — L1/L2 cache-blocked meta-compressor (`BLOSCLZ`, `LZ4`, `LZ4HC`, `ZLIB`, `ZSTD`, `NDLZ`, `ZFP`) and filters (`SHUFFLE`, `BITSHUFFLE`, `DELTA`, `TRUNC_PREC`).
*   [Bitshuffle (`kiyo-masui/bitshuffle` GitHub)](https://github.com/kiyo-masui/bitshuffle) — Bit-level matrix transposition filter + LZ4/Zstd for HDF5/NumPy.
*   Peter Lindstrom and Martin Isenburg, *"Fast and Efficient Compression of Floating-Point Data,"* (`FPZIP`), IEEE TVCG, vol. 12, no. 5, 2006 — [DOI: 10.1109/TVCG.2006.143](https://doi.org/10.1109/TVCG.2006.143) ([LLNL/fpzip](https://github.com/LLNL/fpzip)).
*   Martin Burtscher and Paruj Ratanaworabhan, *"FPC: A High-Speed Compressor for Double-Precision Floating-Point Data,"* IEEE Trans. Computers, vol. 58, no. 1, 2009 — [DOI: 10.1109/TC.2008.131](https://doi.org/10.1109/TC.2008.131).
*   [Pcodec / Pco (`pcodec/pcodec` GitHub)](https://github.com/pcodec/pcodec) & [Pco Format Specification (`docs/format.md`)](https://github.com/pcodec/pcodec/blob/main/docs/format.md) — Numerical latent binning + delta (`Consecutive`, `Lookback`, `Conv1`) + 4-way interleaved tANS.
*   Tuomas Pelkonen et al., *"Gorilla: A Fast, Scalable, In-Memory Time Series Database,"* VLDB 2015 — [DOI: 10.14778/2824032.2824078](https://doi.org/10.14778/2824032.2824078).
*   Panagiotis Liakos, Katia Papakonstantinopoulou, and Yannis Kotidis, *"Chimp: Efficient Lossless Floating Point Compression for Time Series Databases,"* PVLDB, vol. 15, no. 11, pp. 3058–3070, July 2022 — [DOI: 10.14778/3551793.3551852](https://doi.org/10.14778/3551793.3551852).
*   Azim Afroozeh, Leonardo X. Kuffo, and Peter Boncz, *"ALP: Adaptive Lossless floating-Point Compression,"* Proc. ACM Manag. Data (PACMMOD), vol. 1, no. 4, Art. 230, Dec. 2023 (presented at SIGMOD 2024) — [DOI: 10.1145/3626717](https://doi.org/10.1145/3626717) ([cwida/ALP](https://github.com/cwida/ALP)).

### Error-Bounded Lossy Scientific Compressors
*   Peter Lindstrom, *"Fixed-Rate Compressed Floating-Point Arrays,"* (`ZFP`), IEEE TVCG, vol. 20, no. 12, 2014 — [DOI: 10.1109/TVCG.2014.2346458](https://doi.org/10.1109/TVCG.2014.2346458) ([LLNL/zfp](https://github.com/LLNL/zfp)).
*   Xin Liang et al., *"Error-Controlled Lossy Compression Optimized for High Compression Ratios of Scientific Datasets,"* (`SZ2`), IEEE BigData 2018 — [DOI: 10.1109/BigData.2018.8622520](https://doi.org/10.1109/BigData.2018.8622520).
*   Xin Liang et al., *"SZ3: A Modular Framework for Composing Prediction-Based Error-Bounded Lossy Compressors,"* IEEE Trans. Big Data, vol. 9, no. 2, pp. 485–498, 2023 — [DOI: 10.1109/TBDATA.2022.3201176](https://doi.org/10.1109/TBDATA.2022.3201176) ([szcompressor/SZ3](https://github.com/szcompressor/SZ3)).
*   Jiannan Tian et al., *"cuSZ: An Efficient GPU-Based Error-Bounded Lossy Compression Framework for Scientific Data,"* ACM PACT 2020 — [DOI: 10.1145/3410463.3414624](https://doi.org/10.1145/3410463.3414624) ([szcompressor/cuSZ](https://github.com/szcompressor/cuSZ)).
*   Mark Ainsworth, Ozan Tugluk, Ben Whitney, and Scott Klasky, *"Multilevel Techniques for Compression and Reduction of Scientific Data—The Multivariate Case,"* SIAM J. Sci. Comput., vol. 41, no. 2, 2019 — [DOI: 10.1137/18M1166651](https://doi.org/10.1137/18M1166651) & *"Quantitative Control of Accuracy in Derived Quantities,"* vol. 41, no. 4, 2019 — [DOI: 10.1137/18M1208885](https://doi.org/10.1137/18M1208885) ([CODARcode/MGARD](https://github.com/CODARcode/MGARD)).
*   Shaomeng Li, Peter Lindstrom, and John Clyne, *"Lossy Scientific Data Compression With SPERR,"* IEEE IPDPS 2023 — [DOI: 10.1109/IPDPS54959.2023.00104](https://doi.org/10.1109/IPDPS54959.2023.00104) ([NCAR/SPERR](https://github.com/NCAR/SPERR)).
*   Rafael Ballester-Ripoll, Peter Lindstrom, and Renato Pajarola, *"TTHRESH: Tensor Compression for Multidimensional Visual Data,"* IEEE TVCG, 2019 — [DOI: 10.1109/TVCG.2019.2904063](https://doi.org/10.1109/TVCG.2019.2904063) ([rballester/tthresh](https://github.com/rballester/tthresh)).
*   Milan Klöwer et al., *"Compressing atmospheric data into its real information content,"* (`BitRound` / `Xbitinfo`), Nature Computational Science, 2021 — [DOI: 10.1038/s43588-021-00156-2](https://doi.org/10.1038/s43588-021-00156-2).
*   Sriram Lakshminarasimhan et al., *"Compressing the Incompressible with ISABELA,"* Euro-Par 2011 — [DOI: 10.1007/978-3-642-23400-2_34](https://doi.org/10.1007/978-3-642-23400-2_34).

### Sparse, Masked & Non-Euclidean Grids
*   Ken Museth, *"VDB: High-resolution sparse volumes with dynamic topology,"* ACM TOG, vol. 32, no. 3, 2013 — [DOI: 10.1145/2487228.2487235](https://doi.org/10.1145/2487228.2487235) ([AcademySoftwareFoundation/openvdb](https://github.com/AcademySoftwareFoundation/openvdb)).
*   Ken Museth, *"NanoVDB: A GPU-Friendly and Portable VDB Data Structure For Real-Time Rendering and Simulation,"* ACM SIGGRAPH 2021 Talks — [DOI: 10.1145/3450623.3464653](https://doi.org/10.1145/3450623.3464653).
*   K. M. Górski et al., *"HEALPix: A Framework for High-Resolution Discretization and Fast Analysis of Data Distributed on the Sphere,"* ApJ, vol. 622, 2005 — [DOI: 10.1086/427976](https://doi.org/10.1086/427976) ([healpy/healpy](https://github.com/healpy/healpy)).
*   [Uber H3 Hierarchical Hexagonal Spatial Index (`h3geo.org`)](https://h3geo.org/) & [Google S2 Spherical Geometry (`s2geometry.io`)](https://s2geometry.io/).
*   [HYCOM (Hybrid Coordinate Ocean Model) Portal (`hycom.org`)](https://www.hycom.org/).

---

## 4. Exact Specifications, Tags, Options & Constants

### 4.1 Lossless Scientific Array Codecs
*   **`Blosc2` (`blosc2.h`):**
    *   Filter IDs: `BLOSC_NOSHUFFLE=0`, `BLOSC_SHUFFLE=1` (byte-plane transpose), `BLOSC_BITSHUFFLE=2` (bit-plane transpose), `BLOSC_DELTA=3`, `BLOSC_TRUNC_PREC=4`.
    *   Builtin Codecs: `BLOSC_BLOSCLZ=0`, `BLOSC_LZ4=1`, `BLOSC_LZ4HC=2`, `BLOSC_ZLIB=4`, `BLOSC_ZSTD=5` (plus `NDLZ`, `ZFP_ACC`/`ZFP_PREC`/`ZFP_RATE` plugins).
*   **`Pcodec` (`docs/format.md` v4.1):**
    *   5 Modes (`4-bit`): `0=Classic`, `1=IntMult`, `2=FloatMult`, `3=FloatQuant`, `4=Dict`.
    *   4 Delta Encodings (`4-bit`): `0=NoOp`, `1=Consecutive(order 1..7)`, `2=Lookback`, `3=Conv1` (quantized linear AR).
    *   Page Layout: `256`-number batches using **4-way interleaved tANS** (max `ans_size_log = 14`, i.e., table size $2^{14}$) + exact per-bin `offset_bits` packed in little-endian order.
*   **`FPZIP` vs. `FPC`:**
    *   `FPZIP` maps `float32`/`float64` monotonically to sign-magnitude integers, predicts in 1D/2D/3D via **Lorenzo predictor**, and entropy-codes leading-zero bit-plane differences (supports lossless and mantissa-precision lossy).
    *   `FPC` uses dual hash-table predictors (**FCM** Finite Context Method + **DFCM** Differential FCM) on 1D `float64` streams, emitting a 1-bit predictor choice + 3-bit zero-byte count + nonzero residual bytes.
*   **`Gorilla` / `Chimp` / `ALP`:** XOR-based streaming (`Gorilla`/`Chimp` XOR consecutive IEEE-754 floats and encode leading/trailing zero runs) vs. `ALP` (Adaptive Lossless floating-Point: multiplies decimal-like floats by $10^e \cdot 10^{-s}$ into integers, applying Frame-of-Reference + bit-packing + exception patching, achieving far higher speed and ratio on decimal-origin floats).

### 4.2 Error-Bounded Lossy Scientific Codecs
| Codec | Core Decomposition / Predictor | Error-Bound Modes | Random Access / Notes |
| :--- | :--- | :--- | :--- |
| **`ZFP`** | $4^d$ block lifted near-orthogonal transform ($C_f^{-1} \ne C_f^T$, Lindstrom 2014 §3.3; `1D..4D`, e.g., $4\times 4\times 4$ = 64 floats) | `fixed-rate` (`bits/value`), `fixed-precision` (bitplanes), `fixed-accuracy` ($\approx L_\infty$ tolerance), `reversible` (lossless) | **O(1) constant-byte block access in `fixed-rate` mode**; handles IEEE-754 cleanly but beware `NaN` blocks |
| **`SZ3`** | Modular pipeline: dynamic `Lorenzo` / `Interp` (cubic spline) / linear regression + quantization + `Huffman` + `Zstd` + outlier bypass | Strict pointwise `ABS` ($L_\infty \le \epsilon$), `REL` ($\le \epsilon \cdot \text{range}$), `PW_REL`, `PSNR` | Strict $L_\infty$ guarantee via exact outlier bypass; `cuSZ` provides CUDA GPU acceleration |
| **`MGARD`** | Hierarchical multilevel $L^2$-orthogonal finite-element projection (`1D..4D` uniform or non-uniform grids) | Strict $L_\infty$, $L_2$, and **linear Quantity-of-Interest (`QoI`)** error bounds | Supports derived physical quantity error guarantees ($\nabla \cdot \mathbf{u}$, integrals) |
| **`SPERR`** | 2D/3D CDF 9/7 DWT + **SPECK** (Set Partitioning Embedded Block) wavelet tree + outlier coding | `BPP` (rate), `PSNR` (dB), and strict `PWE` ($L_\infty$ via outlier correction) | Embedded progressive bitstreams; `2D` & `3D` |
| **`TTHRESH`** | Higher-Order SVD (**HOSVD** / Tucker decomposition) + bit-plane coding of core & factor matrices | `RMSE`, `PSNR`, or relative $L_2$ (`eps`) | Exceptional ratios on smooth 3D/4D volumes; higher RAM/compute cost |
| **`BitRound`** | Information-theoretic bitwise mutual-information (`Xbitinfo`) to retain $k$ real-information mantissa bits + zeroing (`round-to-nearest` ties to even) | Mantissa-bit retention ($k$ bits $\implies$ relative error $\le 2^{-k-1}$) | Zeroes noisy LSBs before `Zstd`/`Bitshuffle` in NetCDF/Zarr |

### 4.3 Sparse, Masked & Non-Euclidean Grids
*   **`HYCOM` & Masked Ocean Models:** Global ocean arrays (`(T, Z, Y, X)`) contain substantial masked land/seafloor fractions (~29% land at the surface $z=0$, increasing monotonically with depth $z$ as continental shelves and abyssal basins narrow, per [HYCOM](https://www.hycom.org/dataserver)) marked by `NaN` or large sentinels (`1e20` / `-9999`). Naive lossy block transforms (`ZFP` `4×4×4`, `SZ3` spline, `SPERR` DWT) fail or blow up at coastline edges unless land cells are masked out or smoothly inpainted before compression.
*   **`OpenVDB` / `NanoVDB`:** Hierarchical 3D `B+tree` (`5-4-3` bit branching: root → $2^5 = 32^3$ internal → $2^4 = 16^3$ internal → $2^3 = 8^3$ leaf nodes with active-voxel bitmasks) for sparse fluid/smoke/lidar fields; `NanoVDB` flattens the tree into a single linear read-only buffer for GPU traversal.
*   **Spherical / DGGS Grids:** `HEALPix` ($N_{\text{pix}} = 12 N_{\text{side}}^2$ equal-area isolatitude pixels, nested Morton/Z-order or ring indexing), Uber `H3` (icosahedral aperture-7 hexagonal hierarchy, resolutions `0..15`), Google `S2` (cube-face Hilbert curve cell IDs).

---

## 5. Open Verification Items

*   Pen-Shu Yeh, Wei Xia-Serafino, Lowell Miles, Ben Kobler, and Daniel Menascé (2002), *"Implementation of CCSDS Lossless Data Compression in HDF,"* NASA Earth Science Technology Conference (ESTC 2002) — verified via [NASA NTRS 20020081027](https://ntrs.nasa.gov/citations/20020081027) (already complemented by `CCSDS 121.0-B-3` in Dossier 1.7).

---

## 6. Candidate Figures & Worked Examples

1.  **Worked Example (Ch 21 — `Pcodec` vs `Bitshuffle+ZSTD` on Smooth & Decimal Floats):** Compress 1,000 `float32` ocean temperature samples (`14.23°C`..`14.87°C` at `0.01` precision) using raw `ZSTD`, `Bitshuffle+ZSTD`, and `Pcodec` (`FloatMult` / `FloatQuant` + `Consecutive` delta + 4-way tANS), inspecting exact bits-per-value.
2.  **Worked Example (Ch 22 — Strict $L_\infty$ Verification on `ZFP`, `SZ3`, `MGARD`, `SPERR`):** Run each codec with target tolerance $\epsilon = 10^{-3}$ on a 3D Advected Vortex cube and plot the empirical histogram of $|x - \hat{x}| / \epsilon$ to expose outlier-bypass strictness vs. transform-domain overshoot.
3.  **Candidate Figure (Ch 23 — Coastline `NaN` Inpainting for `HYCOM`):** Side-by-side contact sheet of a `HYCOM` surface velocity slice compressed with `ZFP` / `SZ3` before vs. after harmonic land-mask inpainting (ocean pixels shaded via `viridis`, coastline overshoot in red/blue, land mask in magenta).
