# Research Dossier 1.20: Future Frontiers — Neural Compression, Physics-Informed Priors, and Compressed-Domain Computing

* **Dossier ID**: 1.20 (`r-future-neural-compressed-compute.md`)
* **Status**: Phase 1 Draft — Primary Sources Linked & Verified
* **Owner**: `@res-forensics`
* **Date**: 2026-12-13

---

## 1. Scope & Chapters Fed

| Target Location | Title | Specific Sections / Artifacts Informed |
| :--- | :--- | :--- |
| **Chapter 42** | *Approaching Information-Theoretic Limits and Physics-Informed Priors* (`ch42-future-info-limits-physics.qmd`) | Gap between operational codecs and Shannon/Kolmogorov bounds across data types; PDE-constrained and conservation-law priors; task-oriented & semantic rate-distortion theory |
| **Chapter 43** | *Learned, Neural, and Generative Compression — Promise and Scientific Peril* (`ch43-neural-generative-compression.qmd`) | Variational autoencoder hyperpriors (`Ballé` 2018, `Minnen` 2018, `CompressAI`); Implicit Neural Representations (`COOL-CHIC`); `JPEG AI` (`ISO/IEC 6048`); GAN/diffusion generative compression (`HiFiC`); the Perception-Distortion Tradeoff (`Blau & Michaeli` 2018); **scientific hallucination risk** (plausible synthesis vs. false measurements) |
| **Chapter 44** | *Compressed-Domain Computing and Hardware-Software Co-Design* (`ch44-compressed-domain-computing.qmd`) | Statistics, convolutions, and slicing directly on compressed bitstreams; Computational Storage Drives (`SmartSSDs`); `CXL` memory-pool compression; SIMD-first & GPU-first format design (`Zarr v3` + `Pcodec`/`ZFP`); century-scale archival media (DNA Fountain, Project Silica laser-written glass) |
| **Phase 2/3 Baseline** | `bench/codecs/video_gpu_neural.py` (`D9`) | Reproducible `CompressAI` hyperprior evaluation on natural vs. scientific/DEM/medical panels |

---

## 2. Key Questions

1. **Where Do Classical Codecs Sit Relative to Entropy Bounds?** For which domains (smooth terrains, correlated multispectral cubes, turbulent CFD) do `Pcodec`, `CCSDS 123.0`, or `JXL Modular` approach empirical Shannon limits, and where do cross-variable physical couplings leave untapped redundancy?
2. **How Do Learned Hyperpriors and INRs Work?** How do variational scale hyperpriors (`Ballé` 2018), autoregressive context models (`Minnen` 2018), and per-image coordinate-MLP codecs (`COOL-CHIC`) trade encoder/decoder FLOPs, VRAM, and determinism for bits/pixel?
3. **Why Are Generative Codecs Dangerous for Science and Forensics?** Given Blau & Michaeli's Perception-Distortion Tradeoff, when does a GAN or diffusion decoder (`HiFiC`, diffusion codecs) invent realistic texture that improves HVS scores (`LPIPS`, MOS) while breaking scientific invariants, DEM hydrology, or medical diagnostics?
4. **What Does `JPEG AI` (`ISO/IEC 6048`) Standardize?** How does the first AI-based international still-image coding standard unify human visualization and machine-vision compressed-domain tasks?
5. **What Hardware-Software Co-Design & Ultra-Long-Term Archival Horizons Are Emerging?** How do `SmartSSDs`, `CXL 3.x` memory tiering, DNA Fountain codes, and Microsoft Project Silica laser-written glass (birefringent voxels in fused silica, phase voxels in borosilicate) reshape bandwidth, energy, and 10,000-year storage?

---

## 3. Primary Sources Catalog (100% Clickable Primary URLs / DOIs)

### 3.1 Learned, Neural & Generative Compression

| ID | Paper / Standard / Repo | Authors / Org & Venue | Year | Primary Link |
| :--- | :--- | :--- | :--- | :--- |
| **Bal18** | *Variational Image Compression with a Scale Hyperprior* | Johannes Ballé, David Minnen, Saurabh Singh, Sung Jin Hwang, Nick Johnston (*ICLR*) | 2018 | [https://arxiv.org/abs/1802.01436](https://arxiv.org/abs/1802.01436) |
| **Min18** | *Joint Autoregressive and Hierarchical Priors for Learned Image Compression* | David Minnen, Johannes Ballé, George D. Toderici (*NeurIPS*) | 2018 | [https://arxiv.org/abs/1809.02736](https://arxiv.org/abs/1809.02736) |
| **BM18** | *The Perception-Distortion Tradeoff* | Yochai Blau, Tomer Michaeli (*IEEE/CVF CVPR*) | 2018 | [https://doi.org/10.1109/CVPR.2018.00652](https://doi.org/10.1109/CVPR.2018.00652) |
| **Che20** | *Learned Image Compression with Discretized Gaussian Mixture Likelihoods and Attention Modules* | Zhengxue Cheng, Heming Sun, Masaru Takeuchi, Jiro Katto (*IEEE/CVF CVPR*) | 2020 | [https://arxiv.org/abs/2001.01568](https://arxiv.org/abs/2001.01568) |
| **HiFiC** | *High-Fidelity Generative Image Compression* | Fabian Mentzer, George D. Toderici, Michael Tschannen, Eirikur Agustsson (*NeurIPS*) | 2020 | [https://arxiv.org/abs/2006.09965](https://arxiv.org/abs/2006.09965) |
| **CompAI** | *CompressAI: A PyTorch Library and Evaluation Platform for End-to-End Compression Research* | Jean Bégaint, Fabien Racapé, Simon Feltman, Akshay Pushparaja (InterDigital) | 2020 | [https://arxiv.org/abs/2011.03029](https://arxiv.org/abs/2011.03029) · [InterDigitalInc/CompressAI (GitHub)](https://github.com/InterDigitalInc/CompressAI) |
| **COOL** | *COOL-CHIC: Coordinate-based Low Complexity Hierarchical Image Codec* | Théo Ladune, Pierrick Philippe, Félix Henry, Gordon Clare (Orange Innovation, *ICCV* 2023) | 2022–2023 | [https://arxiv.org/abs/2212.05458](https://arxiv.org/abs/2212.05458) |
| **JPEG-AI** | *JPEG AI (`ISO/IEC 6048-1:2025` / `ITU-T T.840.1`) Learning-based Image Coding Standard* | ISO/IEC JTC 1/SC 29/WG 1 & ITU-T | 2025 | [JPEG AI Official Portal](https://jpeg.org/jpegai/) · [ITU-T T.840.1 Recommendation](https://www.itu.int/rec/T-REC-T.840.1/en) |
| **YM23** | *Lossy Image Compression with Conditional Diffusion Models* (`CDC`) | Ruihan Yang, Stephan Mandt (*ICLR* 2023) | 2022–2023 | [https://arxiv.org/abs/2209.06950](https://arxiv.org/abs/2209.06950) |
| **Car24** | *Towards Image Compression with Perfect Realism at Ultra-Low Bitrates* (`PerCo`) | Marlène Careil, Matthew J. Muckley, Jakob Verbeek, Stéphane Lathuilière (*ICLR* 2024) | 2023–2024 | [https://arxiv.org/abs/2310.10325](https://arxiv.org/abs/2310.10325) |

### 3.2 Compressed-Domain Compute, CXL, SmartSSD & Future Archival Media

| ID | Technology / Paper | Authors / Consortium | Year | Primary Link |
| :--- | :--- | :--- | :--- | :--- |
| **CXL** | *Compute Express Link (CXL) Specifications & Resource Library* | CXL Consortium | 2019–2025 | [CXL Consortium Resource Library](https://computeexpresslink.org/resource-library/) |
| **SNIA-CS** | *Computational Storage Architecture and Programming Model v1.0* | Storage Networking Industry Association (SNIA) | 2022 | [SNIA CS Architecture v1.0 PDF](https://www.snia.org/sites/default/files/technical-work/computational/release/SNIA-Computational-Storage-Architecture-and-Programming-Model-1.0.pdf) |
| **SmartSSD** | *AMD/Samsung SmartSSD Computational Storage Drive (`UG1382`) & Near-Storage Studies* | AMD/Xilinx & Jang et al. (*HPCA* 2024) / Shi et al. (2025) | 2021–2025 | [AMD UG1382 Docs](https://docs.amd.com/r/en-US/ug1382-smartssd) · [Smart-Infinity arXiv:2403.06664](https://arxiv.org/abs/2403.06664) · [Shi et al. arXiv:2504.15293](https://arxiv.org/abs/2504.15293) |
| **EZ17** | *DNA Fountain Enables a Robust and Efficient Storage Architecture* | Yaniv Erlich, Dina Zielinski (*Science*, 355(6328), 950–954) | 2017 | [https://doi.org/10.1126/science.aaj2038](https://doi.org/10.1126/science.aaj2038) |
| **Sil26** | *Laser Writing in Glass for Dense, Fast and Efficient Archival Data Storage* (Project Silica) | Microsoft Research (*Nature*, 650, 606–612) | 2026 | [https://doi.org/10.1038/s41586-025-10042-w](https://doi.org/10.1038/s41586-025-10042-w) |
| **ZFP** | *Fixed-Rate Compressed Floating-Point Arrays* | Peter Lindstrom (*IEEE TVCG*, 20(12), 2674–2683) | 2014 | [https://doi.org/10.1109/TVCG.2014.2346458](https://doi.org/10.1109/TVCG.2014.2346458) · [LLNL/zfp (GitHub)](https://github.com/LLNL/zfp) |
| **MGARD** | *Multilevel Techniques for Compression and Reduction of Scientific Data — The Multivariate Case* | Mark Ainsworth, Ozan Tugluk, Ben Whitney, Scott Klasky (*SIAM J. Sci. Comput.*) | 2019 | [https://doi.org/10.1137/18M1166651](https://doi.org/10.1137/18M1166651) · [CODARcode/MGARD (GitHub)](https://github.com/CODARcode/MGARD) |

---

## 4. Architecture, Tradeoff & Frontier Tables

### 4.1 Neural & Generative Compression Paradigms

| Paradigm | Representative Work | Encoding Model | Decoding Complexity | Key Advantage | Key Risk / Limitation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Factorized / Hyperprior VAE** | `bmshj2018-hyperprior` ([Bal18](https://arxiv.org/abs/1802.01436), [CompAI](https://github.com/InterDigitalInc/CompressAI)) | Learned analysis CNN $g_a(x) \to y$ + hyperprior $h_a(y) \to z$ predicting latent scales $\sigma$ | High GPU/NPU MACs ($\sim 10^5$–$10^6$ FLOPs/px); fast on batch GPU, slow on CPU | Parallelizable latent entropy decoding; smooth rate-distortion frontier | Heavy decoder VRAM/compute; domain shift on `float32`/SAR/medical inputs |
| **Autoregressive Context VAE** | `mbt2018` ([Min18](https://arxiv.org/abs/1809.02736)), `cheng2020` ([Che20](https://arxiv.org/abs/2001.01568)) | Masked spatial context over latent grid + hyperprior | **Serial** spatial context dependency bottlenecks decoding | Beats BPG/HEVC-intra on natural photos at low bitrates | Inherently sequential spatial context decoding unless checkerboard/channel-split |
| **Implicit Neural Representation (INR)** | `COOL-CHIC` ([COOL](https://arxiv.org/abs/2212.05458)) | Per-image optimization over small multi-resolution latent grids + tiny synthesis MLP | **Ultra-low decoder MACs** ($\sim 10^2$–$10^3$ MACs/px; CPU-viable) | No massive global training distribution mismatch; tiny decoder weights | Slow per-image encoding (gradient descent per frame/tile) |
| **Generative / GAN / Diffusion** | `HiFiC` ([HiFiC](https://arxiv.org/abs/2006.09965)), `CDC` ([YM23](https://arxiv.org/abs/2209.06950)), `PerCo` ([Car24](https://arxiv.org/abs/2310.10325)) | Rate-distortion + adversarial discriminator or conditional reverse-diffusion synthesis | High decoder compute + multi-step sampling / stochastic synthesis | High human realism / low FID at extreme $<0.15$ bpp | **Hallucination hazard**: invents plausible cracks, foliage, lesions, or coastline features ([BM18](https://doi.org/10.1109/CVPR.2018.00652)) |
| **Standardized AI Coding** | `JPEG AI` (`ISO/IEC 6048-1:2025` / `ITU-T T.840.1`, [JPEG-AI](https://www.itu.int/rec/T-REC-T.840.1/en)) | End-to-end learned transform + hyperprior/context in unified bitstream | Standardized interoperable neural decoder profiles | Single compressed latent supports both human reconstruction and machine vision | Hardware ecosystem infancy; unsuited for unvalidated float/scientific error bounds |

### 4.2 Physics-Informed, Compressed-Domain, and Archival Frontiers

| Frontier Direction | Technical Mechanism | Concrete Example / Target Metric | Current Maturity |
| :--- | :--- | :--- | :--- |
| **PDE & QoI-Constrained Compression** | Projecting residuals onto mass/momentum manifolds or bounding linear Quantities of Interest (`QoI`) | `MGARD` ([MGARD](https://doi.org/10.1137/18M1166651)) hierarchical $L^2$/$H^s$ guarantees; preserving 3D continuity $\nabla \cdot \mathbf{u}_{\text{3D}} = 0$ (and bounding spurious horizontal divergence $\nabla_h \cdot \mathbf{u}_h = -\partial w / \partial z$) in HYCOM ocean fields | Production C++ libraries (`MGARD`, `SZ3`) + active research |
| **Compressed-Domain Analytics** | Computing tile min/max/mean/histograms, spatial crops, or neural classification directly from headers or quantized latents without full inverse transform | `LERC` block min/max header pruning; `ZFP` fixed-rate block random-access; `JPEG AI` latent-domain CV tasks | Partial in `COG`/`LERC`/`ZFP`; emerging in `JPEG AI` |
| **Computational Storage (`SmartSSD`) & `CXL`** | Offloading `LZ4`/`ZSTD`/filtering onto SSD-embedded FPGAs or CXL memory controllers (`CXL.mem`) | Eliminating PCIe host-memory copy amplification for analytical scans and LLM/AI workloads ([CXL](https://computeexpresslink.org/resource-library/), [SNIA-CS](https://www.snia.org/sites/default/files/technical-work/computational/release/SNIA-Computational-Storage-Architecture-and-Programming-Model-1.0.pdf), [SmartSSD](https://docs.amd.com/r/en-US/ug1382-smartssd)) | SNIA v1.0 CS spec, commercial SmartSSD CSDs (Gen1 EOL notice XCN24008 / Gen2+) & CXL 3.0/3.1 |
| **DNA Data Storage** | Fountain-coded (`LT` / Raptor) binary-to-oligonucleotide mapping respecting homopolymer and GC-content biochemical constraints | `215 PB/g` theoretical information density demonstrated with error-free retrieval ([EZ17](https://doi.org/10.1126/science.aaj2038)) | Laboratory demonstrations; synthesis/sequencing cost & latency barrier |
| **Laser-Written Optical Glass Storage** | Femtosecond laser writing of voxels across multi-layer glass plates: birefringent voxels in fused silica, phase voxels in lower-cost borosilicate | `4.8 TB` per `120 × 120 × 2 mm` fused-silica plate across 301 layers (`2.02 TB` across 258 layers in borosilicate); `>10,000-year` lifetime extrapolated from accelerated ageing of borosilicate phase voxels ([Sil26](https://doi.org/10.1038/s41586-025-10042-w)) | Research milestone published in *Nature* (Feb 2026) |

---

## 5. Open Verification Items

1. **Isolated `CompressAI` Environment (`D9`)**: Phase 0.2 confirmed `compressai==1.2.8` requires `numpy<2` (`numpy==1.26.4`), conflicting with `.venv`'s core `numpy>=2`/GDAL/scipy stack, and `torch`+`compressai`+`lpips` pull CUDA packages on a CPU-only host. Keep `D9` isolated via `[project.optional-dependencies].neural` or a dedicated secondary environment rather than the core `.venv`.
2. **Subsequent `ISO/IEC 6048` Parts (`-2` through `-5`)**: Confirmed on [jpeg.org/jpegai/](https://jpeg.org/jpegai/) and ITU-T Recommendations: Part 1 Core coding system ([ITU-T T.840.1](https://www.itu.int/rec/T-REC-T.840.1/en), `03/25` / `ISO/IEC 6048-1:2025`), Part 2 Profiling ([ITU-T T.840.2](https://www.itu.int/rec/T-REC-T.840.2/en), `01/26`), Part 3 Reference software ([ITU-T T.840.3](https://www.itu.int/rec/T-REC-T.840.3/en), `01/26`), Part 4 Conformance ([ITU-T T.840.4](https://www.itu.int/rec/T-REC-T.840.4/en), `06/26`), and Part 5 File format ([ITU-T T.840.5](https://www.itu.int/rec/T-REC-T.840.5/en), `01/26`).

---

## 6. Candidate Figures & Worked Examples

1. **Worked Example (Ch 43)**: Running `CompressAI` (`bmshj2018_hyperprior`) vs. `JPEG XL` vs. `LERC_ZSTD` on `example_grid` panels (`img_landsat`, `terrain_peaks`, `img_text_google_aa`) to measure PSNR, `SSIMULACRA2`, and scientific $L_\infty$/slope error.
2. **Candidate Figure (Ch 43)**: **Blau-Michaeli Perception-Distortion Plane** — plotting PSNR/RMSE (distortion) vs. `LPIPS`/hallucinated-edge artifacts across classical codecs (`JXL`, `AVIF`) and generative/hyperprior models (`HiFiC`, `CompressAI`), visually highlighting hallucinated artifacts on scientific data.
3. **Candidate Figure (Ch 44)**: **Storage & Latency Hierarchy Across Centuries** — comparing DRAM, CXL memory pools, NVMe/SmartSSD, LTO-9 tape, DNA Fountain (`PB/g`), and Project Silica glass (`4.8 TB` per fused-silica plate; `10,000 yr` retention extrapolated for borosilicate) by access latency, bandwidth, and retention horizon.
