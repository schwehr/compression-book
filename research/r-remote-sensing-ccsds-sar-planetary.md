# Research Dossier 1.10: Remote Sensing, CCSDS, SAR, and Planetary Compression

*   **Dossier ID:** `1.10`
*   **Status:** Phase 1 Draft
*   **Last Verified:** 2026-12-13

---

## 1. Scope & Chapters Fed

This dossier covers spaceborne and remote-sensing compression standards, radar raw-data quantization algorithms, and deep-space planetary mission codecs: `CCSDS 121.0-B-3` (Extended-Rice lossless), `CCSDS 122.0-B-2` (2D DWT image compression), `CCSDS 122.1-B-1` (3D spectral preprocessing), `CCSDS 123.0-B-2` (3D lossless & near-lossless hyperspectral prediction), SAR raw I/Q quantization (`BAQ`, Sentinel-1 `FBAQ`/`FDBAQ`, NISAR `BFPQ`, `ECBAQ`), and planetary heritage (`Voyager` Rice/DPCM, `Galileo ICT`, `MRO HiRISE` 14→8-bit LUT, `MER/MSL ICER`, `JWST` Rice & up-the-ramp).

*   **Feeds Chapters & Appendices:**
    *   **Ch 18** (*Remote Sensing, Spaceborne, and Planetary Compression Platforms*, `ch18-remote-sensing-spaceborne.qmd`)
    *   **Ch 12** (*Scientific, Engineering, and Downstream-Task Fidelity Metrics* — SAR ENL/phase, spectral SAM/SID)
    *   **Ch 30** (*Impact of Transmission and Storage Media* — deep-space radio links)
    *   **Ch 34** (*FPGAs, ASICs, and Spaceborne Radiation-Hardened Silicon* — streaming line-buffer architectures)
    *   **Appendix A & Appendix B** (*Timeline* and *Codec Quick-Reference Matrix*)

---

## 2. Key Questions

1.  How do the four CCSDS data compression Blue Books (`121.0`, `122.0`, `122.1`, `123.0`) partition 1D/2D/3D spaceborne compression, and what changed between `123.0-B-1` (lossless) and `123.0-B-2` (near-lossless error bounds + hybrid entropy coder)?
2.  How does `CCSDS 123.0-B-2`'s fast adaptive linear predictor work on `BSQ`/`BIL`/`BIP` hyperspectral cubes with minimal memory footprint (suitable for rad-hard FPGAs)?
3.  Why does raw complex SAR I/Q telemetry behave like zero-mean Gaussian noise (defeating lossless compression), and how do `BAQ` (Magellan), `FDBAQ` (Sentinel-1), `BFPQ` (NISAR), and `ECBAQ` exploit block-level dynamic range and local SNR?
4.  How did planetary missions adapt to severe radiation, CPU, and bit-error constraints (`Galileo` Integer Cosine Transform after high-gain antenna failure, `MER` `ICER` error-containment segments, `HiRISE` 14→8-bit companding LUT, `JWST` Rice + `MULTIACCUM` up-the-ramp)?

---

## 3. Primary Sources Catalog

### CCSDS Normative Blue Books
*   [CCSDS 121.0-B-3: Lossless Data Compression (Issue 3, Aug 2020)](https://ccsds.org/publications/bluebooks/entry/3215/) ([PDF](https://ccsds.org/wp-content/uploads/gravity_forms/5-448e85c647331d9cbaf66c096458bdd5/2025/01//121x0b3.pdf)) — Normative Adaptive Entropy Coder (Extended-Rice, $1..32$-bit samples, optional unit-delay / 2D preprocessing).
*   [CCSDS 122.0-B-2: Image Data Compression (Issue 2, Sep 2017)](https://ccsds.org/publications/bluebooks/entry/3218/) ([PDF](https://ccsds.org/wp-content/uploads/gravity_forms/5-448e85c647331d9cbaf66c096458bdd5/2025/01//122x0b2e1.pdf)) — 3-level 2D DWT (`9/7` integer or float) + Bit-Plane Encoder (`BPE`) segmented for packet-loss isolation.
*   [CCSDS 122.1-B-1: Spectral Preprocessing Transform for Multispectral and Hyperspectral Image Compression (Issue 1, Sep 2017)](https://ccsds.org/publications/bluebooks/entry/3221/) ([PDF](https://ccsds.org/wp-content/uploads/gravity_forms/5-448e85c647331d9cbaf66c096458bdd5/2025/01//122x1b1e1.pdf)) — Spectral Integer `POT` (Pairwise Orthogonal Transform) / `KLT` / `5/3` DWT coupled with `122.0-B-2`.
*   [CCSDS 123.0-B-2: Low-Complexity Lossless and Near-Lossless Multispectral and Hyperspectral Image Compression (Issue 2, Feb 2019; incl. Cor. 1–3)](https://ccsds.org/publications/bluebooks/entry/3217/) ([PDF](https://ccsds.org/wp-content/uploads/gravity_forms/5-448e85c647331d9cbaf66c096458bdd5/2025/01//123x0b2e2c3.pdf)) — Fast 3D adaptive LMS predictor + closed-loop quantizer (`absolute` & `relative` error limits) + sample/block/hybrid entropy coder.

### SAR Quantization & Planetary Mission Primary Papers
*   R. Kwok and W. T. K. Johnson, *"Block adaptive quantization of Magellan SAR data,"* IEEE Transactions on Geoscience and Remote Sensing, vol. 27, no. 4, pp. 375–383, July 1989 — [DOI: 10.1109/36.29557](https://doi.org/10.1109/36.29557).
*   E. Attema, C. Cafforio, M. Gottwald, P. Guccione, A. M. Guarnieri, F. Rocca, and P. Snoeij, *"Flexible Dynamic Block Adaptive Quantization for Sentinel-1 SAR Missions,"* IEEE Geoscience and Remote Sensing Letters, vol. 7, no. 4, pp. 766–770, Oct. 2010 — [DOI: 10.1109/LGRS.2010.2047242](https://doi.org/10.1109/LGRS.2010.2047242).
*   A. Kiely and M. Klimesh, *"The ICER Progressive Wavelet Image Compressor,"* JPL Interplanetary Network Progress Report, vol. 42-155, pp. 1–46, Nov. 15, 2003 — [JPL IPN Progress Report 42-155 PDF](https://ipnpr.jpl.nasa.gov/progress_report/42-155/155J.pdf).
*   A. S. McEwen et al., *"Mars Reconnaissance Orbiter's High Resolution Imaging Science Experiment (HiRISE),"* Journal of Geophysical Research: Planets, vol. 112, E05S02, 2007 — [DOI: 10.1029/2005JE002605](https://doi.org/10.1029/2005JE002605).
*   K.-M. Cheung, F. Pollara, and M. Shahshahani, *"Integer Cosine Transform for Image Compression,"* JPL TDA Progress Report 42-105, pp. 61–75, May 15, 1991 — [NASA NTRS 19940025116](https://ntrs.nasa.gov/citations/19940025116).
*   B. J. Rauscher et al., *"Detectors for the James Webb Space Telescope Near-Infrared Spectrograph I: Readout Mode, Noise Model, and Calibration Considerations,"* PASP, vol. 119, pp. 768–786, 2007 — [DOI: 10.1086/520887](https://doi.org/10.1086/520887) ([arXiv:0706.2344](https://arxiv.org/abs/0706.2344)).
*   [NASA Earthdata NISAR Mission Overview](https://www.earthdata.nasa.gov/sensors/nisar) and [NISAR L1/L2 ATBD JPL D-95677 (PDF)](https://nisar.asf.earthdatacloud.nasa.gov/NISAR-SAMPLE-DATA/DOCS/NISAR_D-95677_NASA_L1_L2_ATBD_20231112_R3.4_w-sigs.pdf) — NISAR L-SAR BFPQ raw I/Q compression architecture.

---

## 4. Exact Specifications, Tags, Options & Constants

### 4.1 CCSDS Blue Book Family Comparison
| Standard | Dimension | Transform / Predictor | Rate Control / Fidelity | Entropy Coder |
| :--- | :---: | :--- | :--- | :--- |
| **`121.0-B-3`** | 1D / general | Optional unit-delay or 2D predictor | Strictly lossless | Adaptive Extended-Rice ($J \in \{8, 16, 32, 64\}$; zero-block, second-extension, split-sample $k$, unsplit) |
| **`122.0-B-2`** | 2D | 3-level 2D DWT (9/7 integer reversible or float) | Lossless (int DWT) or progressive lossy (`SegByteLimit`) | Bit-Plane Encoder (`BPE`) on $8\times 8$ subband blocks across independent segments |
| **`122.1-B-1`** | 3D | Spectral preprocessing (`POT`, `IWT` 5/3, or `KLT`) + `122.0` | Lossless (int) or lossy | Coupled to `122.0` BPE |
| **`123.0-B-2`** | 3D | Fast local 3D causal adaptive predictor (full or reduced mode, sign-LMS weight update) | Lossless or near-lossless **in-loop** bounded error ($|e| \le a_z$ absolute and/or $m_z(t) = \lfloor r_z |\hat{s}_z(t)|/2^D \rfloor$ relative, where $D \in [2, 16]$ is sample dynamic-range bit depth, combined via $\min(a_z, m_z(t))$) | Sample-adaptive Golomb-Power-of-Two, Block-adaptive (`121.0`), or **Hybrid** (high-precision low-entropy) |

*   **Key `CCSDS 123.0-B-2` Insight:** Because quantization occurs *inside* the prediction feedback loop (using reconstructed $\hat{s}$ to predict subsequent pixels), quantization errors do **not** accumulate across bands or rows; the worst-case pointwise error bound is mathematically guaranteed (*Literature-Synthesized* from [CCSDS 123.0-B-2](https://ccsds.org/Pubs/123x0b2e2c3.pdf), yielding roughly `~2–4x` bitrate reduction vs. lossless at tight in-loop error tolerances; see `Chapter 18`).

### 4.2 SAR Raw I/Q Quantization Family
*   **Why Raw SAR Defeats Lossless:** Unfocused raw radar echoes are coherent sums of thousands of scatterers inside each illuminated footprint—by the Central Limit Theorem, $I$ and $Q$ are nearly uncorrelated zero-mean Gaussian random variables with slowly varying block variance $\sigma$.
*   **BAQ (`Magellan`, Kwok & Johnson 1989):** Divides each range line into blocks (e.g., 128 samples), estimates block $\sigma$ from average magnitude $|I|+|Q|$, and applies Lloyd-Max optimal Gaussian scalar quantization (storing one 8-bit scale factor per block). Operational `Magellan` SAR flew fixed `8→2`-bit BAQ (`2` bits/sample), whereas Kwok & Johnson (1989) also analyzed `3`- and `4`-bit rates later adopted operationally across Envisat ASAR and Sentinel-1 BAQ/FDBAQ modes (`Chapter 18`).
*   **FDBAQ (`Sentinel-1`, Attema et al. 2010):** Flexible Dynamic BAQ assigns bit allocation dynamically per block (choosing among 5 Huffman-coded quantizer modes typically averaging ~2.0–4.0 effective bits/sample, *Literature-Synthesized* from Attema et al. 2010 & ESA Sentinel-1 docs) based on local echo SNR, preserving high-RCS point targets while shrinking low-SNR noise segments.
*   **BFPQ (`NISAR` L-SAR):** Block Floating-Point Quantization groups raw I/Q blocks (64-sample blocks with a shared 5-bit exponent and `3`, `4`, or `5`-bit mantissas per [NISAR ATBD JPL D-95677 §3.2](https://nisar.asf.earthdatacloud.nasa.gov/NISAR-SAMPLE-DATA/DOCS/NISAR_D-95677_NASA_L1_L2_ATBD_20231112_R3.4_w-sigs.pdf)), decoded via mission BFPQ lookup tables.
*   **ECBAQ:** Entropy-Constrained BAQ replaces fixed-length quantizer labels with variable-length entropy codes tuned to the Gaussian block variance, enabling non-integer average bitrates and roughly `~1–2 dB` SQNR improvement (*Literature-Synthesized*, `Chapter 18`) over fixed-length BAQ at matched rate.

### 4.3 Planetary Case Study Constants
*   **Galileo `ICT`:** After Galileo's high-gain antenna failed to unfurl (dropping downlink from ~134 kbps to ~10–160 bps, *Literature-Synthesized* from [Cheung et al. 1991](https://ntrs.nasa.gov/citations/19940025116)), JPL uploaded a multiplication-free **Integer Cosine Transform (`ICT`)** software patch using small integer dyadic matrices (`8×8` blocks) + Huffman coding to transmit Europa/Io imagery.
*   **MER / MSL `ICER`:** Kiely & Klimesh (2003) 2D wavelet compressor supporting lossless and progressive lossy modes, partitioning images into independently decodable rectangular segments so deep-space packet drops affect only localized regions rather than whole frames.
*   **MRO `HiRISE`:** Compresses `14`-bit CCD pixels to `8`-bit via onboard nonlinear square-root-like Look-Up Tables (`LUT`s matched to Poisson photon shot noise $\sigma \propto \sqrt{N}$) followed by lossless FPGA **FELICS** encoding (`~1.7:1–2.4:1` typical onboard compression ratio on 8-bit LUT-mapped pixels, *Literature-Synthesized* from [McEwen et al. 2007](https://doi.org/10.1029/2005JE002605), `Chapter 18`).
*   **JWST (`NIRCam`/`NIRSpec`/`MIRI`):** Uses non-destructive **up-the-ramp (`MULTIACCUM`)** sampling; frames or frame differences are compressed onboard using `CCSDS 121.0`-family lossless **Rice** compression ([Rauscher et al. 2007](https://doi.org/10.1086/520887)).

---

## 5. Reconciled Verification Notes

*   Linked primary [NISAR L1/L2 ATBD JPL D-95677 PDF](https://nisar.asf.earthdatacloud.nasa.gov/NISAR-SAMPLE-DATA/DOCS/NISAR_D-95677_NASA_L1_L2_ATBD_20231112_R3.4_w-sigs.pdf) documenting `3`/`4`/`5`-bit BFPQ mantissas with shared 5-bit block exponents.
*   Explicitly tagged *Literature-Synthesized* mission metrics (`JWST` Rice via Rauscher et al. 2007, `Galileo ICT` via Cheung et al. 1991, `FDBAQ`/`ECBAQ` SAR modes, and `HiRISE` LUT+FELICS via McEwen et al. 2007) cleanly separate from local `bench/results/` measurements in `Chapter 18`.

---

## 6. Candidate Figures & Worked Examples

1.  **Worked Example (Ch 18 — `CCSDS 123.0-B-2` Closed-Loop Prediction & Error Bound):** Trace 4 spectral bands of one AVIRIS pixel using a minimal Python `CCSDS 123.0` predictor with `abs_err_limit = 2`, showing how quantizing inside the prediction loop prevents drift while enforcing $|x - \hat{x}| \le 2$.
2.  **Worked Example (Ch 18 — 2/3/4-bit `BAQ` vs `FDBAQ` on Synthetic SAR I/Q):** Generate 256 complex Gaussian samples with varying block $\sigma$, quantize with Lloyd-Max 3-bit `BAQ` vs. dynamic SNR-adaptive `FDBAQ`, and measure SQNR (dB) and phase error (radians).
3.  **Candidate Figure (Ch 18):** Rate-distortion comparison (`bpp` vs. `SAM` spectral angle and $L_\infty$) of `CCSDS 123.0-B-2` vs. `LERC_ZSTD` vs. `ZFP` vs. `JPEG 2000` on a `224`-band classic AVIRIS cube (noting contrast with `~425`-band AVIRIS-NG).
