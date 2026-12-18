# Research Dossier 1.15: Hardware Implementation & Acceleration (SIMD, GPU, FPGA, ASIC)

**Dossier ID:** 1.15
**Status:** Draft v1.0 (Phase 1 Primary-Source Dossier)
**Target Chapters & Appendices:** Ch 32 (*CPU Microarchitecture, SIMD, and ISA Offloads*), Ch 33 (*GPU Massively Parallel Compression*), Ch 34 (*FPGAs, ASICs, and Spaceborne Radiation-Hardened Silicon*), Ch 18, Ch 19

---

## 1. Scope & Chapters Fed

This dossier compiles primary repositories, developer specifications, and peer-reviewed hardware implementation papers across four compute tiers:

* **Ch 32 (CPU Microarchitecture, SIMD & ISA Offloads):** Vectorization of transforms (`DCT`/`DWT`), dictionary matching (`zlib-ng`, Intel `ISA-L`), multi-stream interleaved `rANS` (Giesen 2014), portable SIMD (`Google Highway`), ISA extensions (`SSE2`/`AVX2`/`AVX-512`/`NEON`/`SVE`/`RISC-V RVV 1.0`), and dedicated CPU/offload engines (Intel `QAT` / `qatlib`, IBM Nest Accelerator Unit `NXU` — [`libnxz/power-gzip`](https://github.com/libnxz/power-gzip)).
* **Ch 33 (GPU Massively Parallel Compression):** CUDA/GPU memory hierarchy and PCIe host-to-device (H2D) crossover models across `nvCOMP`, `cuSZ`, `cuZFP`/`ZFP`, `nvJPEG`, `nvJPEG2000`, `NVENC`/`NVDEC` Video Codec SDK, and fixed-rate GPU texture blocks (`BCn`/`ASTC`).
* **Ch 34 (FPGAs, ASICs & Spaceborne Radiation-Hardened Silicon):** Streaming line-buffer 2D/3D hardware architectures for `CCSDS 122.0` / `123.0` on space-grade rad-hard SRAM FPGAs (Virtex-5QV / XQRKU060, ESA SHyLoC 2.0), low-latency line-based `JPEG XS` (`ISO/IEC 21122`), and semiconductor energy-per-bit scaling (`pJ/pixel` / data-movement bounds from Horowitz 2014).

---

## 2. Key Questions

1. **Serial Entropy Bottleneck on Wide SIMD:** Why do sequential variable-length bitstreams (standard single-stream Huffman, CABAC, single-stream rANS) stall wide SIMD/GPU pipelines, and how do *interleaved rANS* (4-way/8-way/32-way) and *FBCOT* (`HTJ2K`) restore parallel throughput?
2. **CPU Offload vs. Software SIMD:** When does a PCIe or on-package hardware offload (`Intel QAT` via `qatlib`, IBM `NXU`) beat `AVX2`/`AVX-512` `zlib-ng`/`ISA-L`/`zstd` after accounting for buffer-copy and descriptor latency?
3. **GPU Transfer Crossover:** Under what compression ratio $R$, PCIe H2D bandwidth $B_{\text{PCIe}}$, and GPU decompression throughput $B_{\text{dec}}$ does transferring compressed chunks to GPU VRAM outperform sending raw arrays?
4. **FPGA Line-Buffer Streaming:** How do spaceborne `CCSDS 123.0` (`SHyLoC 2.0`, Tsigkanos et al.) and broadcast `JPEG XS` achieve multi-Gbps throughput with zero full-frame external DRAM using rolling row buffers?
5. **Energy per Pixel (`pJ/pixel`):** How does Horowitz's (2014) arithmetic-vs-DRAM energy hierarchy explain why moving uncompressed pixels off-chip costs orders of magnitude more energy than on-chip transform + entropy silicon?

---

## 3. Primary Sources Catalog

### 3.1 CPU SIMD, Interleaved Entropy & Hardware Offloads
1. **Fabian Giesen (2014), *Interleaved Entropy Coders*:** Introduces interleaved `rANS` streams for superscalar and SIMD vector execution — [arXiv:1402.3392](https://arxiv.org/abs/1402.3392) and reference SSE4.1 implementation [rygorous/ryg_rans](https://github.com/rygorous/ryg_rans).
2. **`zlib-ng` (SIMD DEFLATE):** Drop-in `zlib` replacement using `SSE2`/`AVX2`/`AVX-512`/`ARM NEON` — [zlib-ng Repository](https://github.com/zlib-ng/zlib-ng).
3. **Intel Intelligent Storage Acceleration Library (`ISA-L`):** High-speed `igzip` DEFLATE, CRC, and erasure coding with `x86` AVX2/AVX-512, `ARM64`, and `RISC-V RVV 1.0` vector assembly — [intel/isa-l Repository](https://github.com/intel/isa-l).
4. **`libjpeg-turbo`:** SIMD-accelerated baseline JPEG (`SSE2`/`AVX2`/`NEON`, plus community ISA ports) — [libjpeg-turbo Repository](https://github.com/libjpeg-turbo/libjpeg-turbo).
5. **Google `Highway`:** C++ portable SIMD library used in `libjxl` (`JPEG XL`) for runtime-dispatched `SSE4`/`AVX2`/`AVX-512`/`NEON`/`SVE`/`RVV` kernels — [google/highway Repository](https://github.com/google/highway).
6. **Intel QuickAssist Technology (`qatlib`):** Official user-space library and programmer documentation for QAT hardware DEFLATE/LZ4/Zstd/crypto offloads — [intel/qatlib Repository](https://github.com/intel/qatlib) and [Intel QAT Documentation](https://intel.github.io/quickassist/).

### 3.2 GPU Compression & Hardware Texture / Video Engines
7. **NVIDIA `nvCOMP`:** GPU compression SDK (`LZ4`, `Zstd`, `DEFLATE`, `GDeflate`, `Snappy`, `Bitcomp`, `ANS`) — [NVIDIA/nvcomp Repository](https://github.com/NVIDIA/nvcomp) and [NVIDIA nvCOMP Page](https://developer.nvidia.com/nvcomp).
8. **NVIDIA `nvJPEG` & `nvJPEG2000`:** GPU-accelerated JPEG and JPEG 2000 decode/encode libraries — [NVIDIA nvJPEG Page](https://developer.nvidia.com/nvjpeg) and [NVIDIA nvJPEG2000 Page](https://developer.nvidia.com/nvjpeg2000-downloads).
9. **NVIDIA Video Codec SDK (`NVENC` / `NVDEC`):** Dedicated fixed-function GPU ASIC blocks for H.264, HEVC, and AV1 encode/decode — [NVIDIA Video Codec SDK](https://developer.nvidia.com/video-codec-sdk).
10. **`cuSZ` (`szcompressor/cuSZ`) & `ZFP` / `cuZFP`:** GPU-accelerated error-bounded floating-point scientific compressors — [szcompressor/cuSZ](https://github.com/szcompressor/cuSZ), [llnl/zfp](https://github.com/llnl/zfp), and [mclarsen/cuZFP](https://github.com/mclarsen/cuZFP).
11. **Khronos KTX2 & ARM `astc-encoder` (`ASTC`):** GPU block-compressed texture specifications and reference encoder — [Khronos KTX Specification](https://github.com/KhronosGroup/KTX-Specification) and [ARM-software/astc-encoder](https://github.com/ARM-software/astc-encoder); ASTC paper by J. Nystad, A. Lassen, A. Pomianowski, S. Ellis, and T. Olson (2012), [DOI: 10.2312/EGGH/HPG12/105-114](https://doi.org/10.2312/EGGH/HPG12/105-114).
11b. **`PVRTC` (Fenney 2003):** S. Fenney, *"Texture Compression using Low-Frequency Signal Modulation"* (`PVRTC`) — [Eurographics Digital Library](https://diglib.eg.org/handle/10.2312/EGGH.EGGH03.084-091).
11c. **`ETC2` (Ström & Pettersson 2007):** J. Ström and M. Pettersson, *"ETC2: Texture Compression using Invalid Combinations"* — [DOI: 10.2312/EGGH/EGGH07/049-054](https://doi.org/10.2312/EGGH/EGGH07/049-054).
11d. **`H-ETC2` (Lee & Nah 2023):** H. Lee and J.-H. Nah, *"H-ETC2: Design of a CPU-GPU Hybrid ETC2 Encoder,"* *Computer Graphics Forum*, vol. 42, no. 7 — [Eurographics Digital Library](https://diglib.eg.org/handle/10.1111/cgf14969) ([DOI: 10.1111/cgf.14969](https://doi.org/10.1111/cgf.14969)), [gusrlLee/HETC2](https://github.com/gusrlLee/HETC2), [wolfpld/etcpak](https://github.com/wolfpld/etcpak), and [darksylinc/betsy](https://github.com/darksylinc/betsy).
11e. **`Crunch`:** R. Geldreich / Binomial LLC, [BinomialLLC/crunch](https://github.com/BinomialLLC/crunch) (`.CRN` and clustered RDO `.DDS` DXTn supercompression).
11f. **`GST` (Krajcevski et al. 2016):** P. Krajcevski, S. Pratapa, and D. Manocha, *"GST: GPU-Decodable Supercompressed Textures,"* *ACM Transactions on Graphics*, vol. 35, no. 6 — [DOI: 10.1145/2980179.2982439](https://doi.org/10.1145/2980179.2982439).

### 3.3 FPGAs, ASICs, JPEG XS & Energy Scaling
12. **Tsigkanos, Kranitis, Theodorou & Paschalis (2018/2021), *A 3.3 Gbps CCSDS 123.0-B-1 Multispectral & Hyperspectral Image Compression Hardware Accelerator on a Space-Grade SRAM FPGA*:** *IEEE Trans. Emerging Topics in Computing* (Vol. 9, No. 1, pp. 90–103) — [IEEE TETC DOI 10.1109/TETC.2018.2854412](https://doi.org/10.1109/TETC.2018.2854412).
13. **Barrios, Sánchez, Santos & Sarmiento (2020), *SHyLoC 2.0: A Versatile Hardware Solution for On-Board Data and Hyperspectral Image Compression on Future Space Missions*:** *IEEE Access* (ESA-backed CCSDS 121/123 VHDL IP cores) — [IEEE Access DOI 10.1109/ACCESS.2020.2980767](https://doi.org/10.1109/ACCESS.2020.2980767).
14. **Machairas & Kranitis (2020), CCSDS 122.0 Space-Grade SRAM FPGA DWT Architecture:** High-speed 9/7 DWT hardware design for spaceborne SRAM FPGAs — [MDPI Electronics DOI 10.3390/electronics9081234](https://doi.org/10.3390/electronics9081234).
15. **SHyLoC Fault-Injection & SEU Reliability Evaluation:** FPGA reliability analysis for CCSDS 123 IP cores — [MDPI Electronics DOI 10.3390/electronics9101681](https://doi.org/10.3390/electronics9101681).
16. **JPEG XS (`ISO/IEC 21122`) & `SVT-JPEG-XS`:** Low-latency line-based mezzanine wavelet codec targeting FPGA/ASIC and AVX2/AVX-512 CPUs — [JPEG Committee JPEG XS Overview](https://jpeg.org/jpegxs/) and [OpenVisualCloud/SVT-JPEG-XS](https://github.com/OpenVisualCloud/SVT-JPEG-XS).
17. **Horowitz (2014), *Computing's Energy Problem (and What We Can Do About It)*:** *IEEE ISSCC 2014*, Plenary Paper 1.1 (foundational CMOS operation vs. DRAM/off-chip data-movement energy hierarchy) — [IEEE ISSCC DOI 10.1109/ISSCC.2014.6757323](https://doi.org/10.1109/ISSCC.2014.6757323).

---

## 4. Exact Technical Data & Hardware Comparison

### 4.1 Hardware Acceleration Tier Matrix

| Compute Tier | Representative Targets / Codecs | Parallelism Mechanism | Primary Bottleneck | Key Engineering Tradeoff |
| :--- | :--- | :--- | :--- | :--- |
| **CPU SIMD (`AVX2`/`AVX-512`/`NEON`/`RVV`)** | `zlib-ng`, `ISA-L`, `libjpeg-turbo`, `libjxl` (`Highway`), `ryg_rans` | 128–512-bit vector lanes over pixels, 8×8/4×4 blocks, and $N$-way interleaved `rANS` states | Serial bitstream dependencies (bit-level Huffman, CABAC, un-interleaved LZ matches); AVX-512 frequency down-clocking considerations on older Intel server SKUs (`Chapter 32`) | Zero external PCIe copy; portable runtime dispatch (`Highway`); ideal when host CPU already holds the buffer |
| **CPU / Chipset Offload (`Intel QAT`, `IBM NXU`)** | DEFLATE, LZ4, Zstd (`QAT`), DEFLATE (`NXU`) | Dedicated hardware LZ matchers + Huffman encoders offloaded via ring descriptors or on-chip co-processor | PCIe/ring submission latency for small buffers (< 4–16 KiB) on discrete QAT; fixed compression ratio vs. software `zstd -19` | Frees host CPU cores for application compute; batching required to amortize offload setup cost |
| **GPU (`nvCOMP`, `cuSZ`, `cuZFP`, `nvJPEG2000`, `NVENC`, `BCn`/`ASTC`)** | Batch chunks (LZ4/Zstd/Bitcomp/ANS), 4×4×4 ZFP, tiled JP2K, fixed-rate textures | Thousands of warps/SIMT threads; hardware texture sampler units; dedicated `NVENC`/`NVDEC` silicon | Warp divergence on variable-length codes; PCIe H2D/D2H bandwidth unless data stays resident in VRAM | Massive aggregate GB/s on batched frames or resident VRAM arrays; poor latency on tiny single images |
| **FPGA (Spaceborne Rad-Hard & Broadcast)** | `CCSDS 122.0` (DWT), `CCSDS 123.0` (`SHyLoC 2.0`, Tsigkanos 3.3 Gbps core), `JPEG XS` (`ISO/IEC 21122`) | Deeply pipelined line buffers (few scanlines of BRAM); zero off-chip frame DRAM | BRAM/DSP slice capacity; Single-Event Upset (SEU) scrubbing/TMR overhead on SRAM FPGAs | Deterministic sub-millisecond latency & deterministic power budget; high RTL verification cost |
| **ASIC (Camera ISP, SoC Media, SSD/Tape)** | `NVENC`, smartphone HEVC/AV1/JPEG blocks, LTO drive ALDC/LTO-DC, SSD inline compressors | Hardwired datapaths with minimal control overhead | Fixed standard support (cannot patch in new codecs post-tapeout) | Lowest `pJ/pixel` and highest `Gbps/W` by orders of magnitude over general-purpose CPUs |

### 4.2 PCIe H2D GPU Transfer Crossover Formula (`Ch 33`)

For an uncompressed array of size $S$ bytes transferred from host RAM to GPU VRAM over PCIe bandwidth $B_{\text{PCIe}}$, compressed by ratio $R = S / S_{\text{comp}} \ge 1$ and decompressed on-GPU at throughput $B_{\text{dec}}$:

$$T_{\text{raw}} = \frac{S}{B_{\text{PCIe}}}, \qquad T_{\text{comp}} = \frac{S}{R \cdot B_{\text{PCIe}}} + \frac{S}{B_{\text{dec}}} + L_{\text{kernel}}$$

Compression accelerates end-to-end GPU ingestion whenever $T_{\text{comp}} < T_{\text{raw}}$, i.e., ignoring fixed launch latency $L_{\text{kernel}}$:

$$B_{\text{dec}} > \frac{B_{\text{PCIe}}}{1 - 1/R}$$

*Example:* On PCIe Gen4 ×16 ($B_{\text{PCIe}} \approx 25\text{ GB/s}$ effective) and a 2:1 compression ratio ($R = 2$), the GPU decoder must exceed $25 / (1 - 0.5) = 50\text{ GB/s}$ (achievable by GPU `nvCOMP` LZ4/ANS or `ZFP-CUDA`, whereas a 10 GB/s CPU-like decoder would *slow down* transfer).

---

## 5. Reconciled Verification Notes

1. **Horowitz (2014) per-operation `45 nm` CMOS energy hierarchy (`10.1109/ISSCC.2014.6757323`):** Verified and integrated in `Chapter 34` (`8`-bit int add `0.03 pJ`, `32`-bit int add `0.1 pJ`, `FP32` add `0.9 pJ`, `FP32` multiply `3.7 pJ`, `64`-bit `8–32 KiB SRAM` `10–20 pJ`, off-chip `DRAM` `1,300–2,600 pJ` per `64`-bit access — documented as *Literature-Synthesized*).
2. **IBM POWER9/POWER10 `NXU` primary reference:** Verified user-space accelerator repository [`libnxz/power-gzip`](https://github.com/libnxz/power-gzip) (integrates with `VAS`/`nx-gzip` in `Chapter 32`).
3. **`SHyLoC 2.0` & Tsigkanos (`2018`/`2021`) hardware metrics:** Reconciled directly against `IEEE Access 2020` (`10.1109/ACCESS.2020.2980767`) and `IEEE TETC` (`10.1109/TETC.2018.2854412`) in `Chapter 34` (clearly labeled *Literature-Synthesized* alongside local `bench/` measurements per Decision `D5`).

---

## 6. Candidate Figures & Worked Examples

1. **Figure 32.1 — Serial vs. 8-Way Interleaved `rANS` Pipeline (`SVG`):** Shows why a single-stream entropy decoder stalls an AVX2/AVX-512 CPU pipeline due to loop-carried state dependency $x_{t+1} = f(x_t)$, and how 8 interleaved states fill an 8-lane SIMD register with one table lookup per lane.
2. **Figure 33.1 — PCIe H2D Transfer Crossover Curve (`SVG`):** Plots effective ingestion speedup vs. compression ratio $R \in [1.2, 8.0]$ across PCIe Gen4 ($\sim 25\text{ GB/s}$) and Gen5 ($\sim 50\text{ GB/s}$) for GPU decoders at $20, 50, 150, 400\text{ GB/s}$.
3. **Figure 34.1 — Streaming 2D DWT Line-Buffer Architecture (`SVG`):** Contrasts software full-frame 2D DRAM access against a 3-to-5-row FPGA rolling BRAM line buffer executing vertical + horizontal lifting with zero external frame memory.
4. **Worked Example 32.1 — Portable SIMD Dispatch (`Highway`):** Walk through how a single C++ kernel compiles separate `SSE4`, `AVX2`, `AVX-512`, `NEON`, and `RVV` targets via `HWY_DYNAMIC_DISPATCH`.
