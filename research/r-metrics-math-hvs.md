# Research Dossier 1.5: Mathematical & Human Visual System (HVS) Quality Metrics

*   **Dossier ID:** `1.5`
*   **Status:** Drafted (Phase 1)
*   **Date:** 2026-12-13
*   **Owner:** `@res-theory`

---

## 1. Scope & Chapters Fed

This dossier establishes the normative equations, constants, psychophysical assumptions, and failure modes of **mathematical/numerical error metrics** ($L_\infty$, MAE, MSE, RMSE, NRMSE, PSNR, ULP error, relative error, bias, Power Spectral Density roll-off, cascaded generation loss) and **Human Visual System (HVS) perceptual quality metrics** (Contrast Sensitivity Function [CSF], luminance/contrast masking, $\Delta E_{2000}$, `SSIM`, `MS-SSIM`, `FSIM`, `VIF`, `Butteraugli`, `SSIMULACRA2`, `FLIP`, `VMAF`, `LPIPS`, `DISTS`, and `ITU-R BT.500` / `ITU-T P.910` subjective MOS/2AFC protocols).

**Chapters & Appendices Fed:**
*   **Ch 10** (*Mathematical, Statistical, and Numerical Error Metrics*)
*   **Ch 11** (*Perceptual Quality and the Human Visual System*)
*   **Ch 26** (*Lossy Benchmark Analysis — Human Perceptual vs. Scientific Fidelity*)
*   **Appendix D** (*Mathematical Cheat Sheet & Key Derivations*)

---

## 2. Key Questions

1.  **Why can two distorted images have identical MSE/PSNR while one is visually destroyed or scientifically unusable?** (A 10-unit uniform global bias vs. a single 1,000-unit localized spike; spatial/structural correlation blindness of pointwise $L_2$ norms.)
2.  **Why is PSNR deceptive across bit depths, floating-point dynamic ranges, and `NoData` images?** (Because PSNR normalizes by a fixed peak $L$ rather than local signal variance or physical units.)
3.  **What exact physiological properties of the Human Visual System do `SSIM`, `VIF`, `Butteraugli`, `SSIMULACRA2`, and `FLIP` model?** (Contrast sensitivity roll-off, Weber-Fechner luminance adaptation, texture/contrast masking, opponent-color chroma suppression.)
4.  **Where do HVS metrics fail even on human-viewed imagery (e.g., `SSIM` missing color shifts or ringing on sharp text, `LPIPS` hallucination tolerance vs. pixel faithfulness)?**
5.  **How are subjective Mean Opinion Scores (MOS) and Two-Alternative Forced Choice (2AFC) JND scales calibrated under `ITU-R BT.500` and `ITU-T P.910`?**

---

## 3. Primary Sources Catalog

### 3.1 Critique of MSE, HVS Contrast Sensitivity & Psychophysics

1.  **Mannos, J. L., & Sakrison, D. J. (1974).** "The Effects of a Visual Fidelity Criterion on the Encoding of Images." *IEEE Transactions on Information Theory*, Vol. 20, No. 4, pp. 525–536. [doi:10.1109/TIT.1974.1055250](https://doi.org/10.1109/TIT.1974.1055250)
2.  **Wang, Z., & Bovik, A. C. (2009).** "Mean Squared Error: Love It or Leave It? A New Look at Signal Fidelity Measures." *IEEE Signal Processing Magazine*, Vol. 26, No. 1, pp. 98–117. [doi:10.1109/MSP.2008.930649](https://doi.org/10.1109/MSP.2008.930649)
3.  **ITU-R (2023).** *Recommendation ITU-R BT.500-15: Methodologies for the subjective assessment of the quality of television images*. [https://www.itu.int/rec/R-REC-BT.500/en](https://www.itu.int/rec/R-REC-BT.500/en)
4.  **ITU-T (2023).** *Recommendation ITU-T P.910: Subjective video quality assessment methods for multimedia applications*. [https://www.itu.int/rec/T-REC-P.910/en](https://www.itu.int/rec/T-REC-P.910/en)

### 3.2 Perceptual Color Difference, Structural & Information-Theoretic Metrics

5.  **Luo, M. R., Cui, G., & Rigg, B. (2001).** "The development of the CIE 2000 colour-difference formula: CIEDE2000." *Color Research & Application*, Vol. 26, No. 5, pp. 340–350. [doi:10.1002/col.1049](https://doi.org/10.1002/col.1049)
6.  **Wang, Z., Simoncelli, E. P., & Bovik, A. C. (2003).** "Multiscale structural similarity for image quality assessment" (`MS-SSIM`). *Conference Record of the Thirty-Seventh Asilomar Conference on Signals, Systems and Computers*, Vol. 2, pp. 1398–1402. [doi:10.1109/ACSSC.2003.1292216](https://doi.org/10.1109/ACSSC.2003.1292216)
7.  **Wang, Z., Bovik, A. C., Sheikh, H. R., & Simoncelli, E. P. (2004).** "Image quality assessment: from error visibility to structural similarity" (`SSIM`). *IEEE Transactions on Image Processing*, Vol. 13, No. 4, pp. 600–612. [doi:10.1109/TIP.2003.819861](https://doi.org/10.1109/TIP.2003.819861)
8.  **Sheikh, H. R., & Bovik, A. C. (2006).** "Image information and visual quality" (`VIF`). *IEEE Transactions on Image Processing*, Vol. 15, No. 2, pp. 430–444. [doi:10.1109/TIP.2005.859378](https://doi.org/10.1109/TIP.2005.859378)
9.  **Zhang, L., Zhang, L., Mou, X., & Zhang, D. (2011).** "FSIM: A Feature Similarity Index for Image Quality Assessment." *IEEE Transactions on Image Processing*, Vol. 20, No. 8, pp. 2378–2386. [doi:10.1109/TIP.2011.2109730](https://doi.org/10.1109/TIP.2011.2109730)

### 3.3 Calibrated Modern HVS, HDR, Video & Learned Metrics

10. **Alakuijala, J., et al. (Google Research).** `google/butteraugli` & JPEG XL `libjxl` Butteraugli implementation. [https://github.com/google/butteraugli](https://github.com/google/butteraugli) | [https://github.com/libjxl/libjxl](https://github.com/libjxl/libjxl)
11. **Sneyers, J. (Cloudinary).** `cloudinary/ssimulacra2`: Structural SIMilarity Unveiling Local And Compression Artifacts v2. [https://github.com/cloudinary/ssimulacra2](https://github.com/cloudinary/ssimulacra2)
12. **Andersson, P., Nilsson, J., Akenine-Möller, T., Oskarsson, M., Åström, K., & Fairchild, M. D. (2020).** "FLIP: A Difference Evaluator for Alternating Images." *Proceedings of the ACM on Computer Graphics and Interactive Techniques*, Vol. 3, No. 2, Article 15. [doi:10.1145/3406183](https://doi.org/10.1145/3406183) | [https://github.com/NVlabs/flip](https://github.com/NVlabs/flip)
13. **Rassool, R. (2017) & Netflix.** "VMAF reproducibility: Validating a perceptual practical video quality metric." *IEEE BMSB 2017* & `Netflix/vmaf` repository. [doi:10.1109/BMSB.2017.7986143](https://doi.org/10.1109/BMSB.2017.7986143) | [https://github.com/Netflix/vmaf](https://github.com/Netflix/vmaf)
14. **Zhang, R., Isola, P., Efros, A. A., Shechtman, E., & Wang, O. (2018).** "The Unreasonable Effectiveness of Deep Features as a Perceptual Metric" (`LPIPS`). *IEEE/CVF CVPR 2018*, pp. 586–595. [doi:10.1109/CVPR.2018.00068](https://doi.org/10.1109/CVPR.2018.00068) | [https://github.com/richzhang/PerceptualSimilarity](https://github.com/richzhang/PerceptualSimilarity)
15. **Ding, K., Ma, K., Wang, S., & Simoncelli, E. P. (2020 [early access] / 2022).** "Image Quality Assessment: Unifying Structure and Texture Similarity" (`DISTS`). *IEEE Transactions on Pattern Analysis and Machine Intelligence*, Vol. 44, No. 5, pp. 2567–2581. [doi:10.1109/TPAMI.2020.3045810](https://doi.org/10.1109/TPAMI.2020.3045810) | [https://github.com/dingkeyan93/DISTS](https://github.com/dingkeyan93/DISTS)

---

## 4. Exact Equations, Constants & Bit Layouts

### 4.1 Mathematical & Numerical Norms
For reference array $x \in \mathbb{R}^N$ and reconstruction $\hat{x} \in \mathbb{R}^N$ (excluding masked/NoData elements):
*   **Maximum Absolute Error ($L_\infty$):**
    $$\|x - \hat{x}\|_\infty = \max_{1 \le i \le N} |x_i - \hat{x}_i|$$
*   **Mean Bias, MAE ($L_1$), MSE, RMSE ($L_2$), NRMSE:**
    $$\mathrm{Bias} = \frac{1}{N}\sum_{i=1}^N (\hat{x}_i - x_i), \quad \mathrm{MAE} = \frac{1}{N}\sum_{i=1}^N |x_i - \hat{x}_i|, \quad \mathrm{MSE} = \frac{1}{N}\sum_{i=1}^N (x_i - \hat{x}_i)^2, \quad \mathrm{RMSE} = \sqrt{\mathrm{MSE}}$$
    $$\mathrm{NRMSE}_{\text{range}} = \frac{\mathrm{RMSE}}{x_{\max} - x_{\min}}, \qquad \mathrm{NRMSE}_{\sigma} = \frac{\mathrm{RMSE}}{\sigma_x}$$
*   **Peak Signal-to-Noise Ratio (PSNR):** Given dynamic-range peak $L$ (e.g., $255$ for `uint8`, $65535$ for `uint16`, or explicit data range $x_{\max} - x_{\min}$ for floats):
    $$\mathrm{PSNR} = 10 \log_{10}\!\left(\frac{L^2}{\mathrm{MSE}}\right) = 20 \log_{10}\!\left(\frac{L}{\mathrm{RMSE}}\right) \quad [\text{dB}]$$
*   **Floating-Point ULP Error (IEEE-754):** Treating non-NaN bit-patterns $b(x), b(\hat{x})$ as sign-magnitude integers mapped to monotonic two's complement space $\tau(b)$:
    $$\mathrm{ULP\_err}(x, \hat{x}) = |\tau(b(x)) - \tau(b(\hat{x}))|$$
*   **2D Power Spectral Density (PSD) Error:** Compares radially averaged 2D DFT log-power $\bar{P}(f_r)$ of $x$ vs. $\hat{x}$ to expose high-frequency roll-off (blurring) or aliasing spikes invisible to MSE.

### 4.2 Contrast Sensitivity Function & Structural/Perceptual Metrics
*   **Mannos-Sakrison HVS CSF (1974):** Radial spatial frequency $f_r$ (cycles/degree):
    $$A(f_r) = 2.6\,(0.0192 + 0.114 f_r)\exp\!\big[-(0.114 f_r)^{1.1}\big]$$
    Peaks near $f_r \approx 8\text{ cycles/degree}$ (with $f_r \to 0$ sensitivity suppression and steep high-frequency attenuation).
*   **SSIM (Wang et al. 2004):** Computed on local Gaussian-weighted windows ($\sigma = 1.5$, $11\times 11$ kernel) with means $\mu_x, \mu_y$, variances $\sigma_x^2, \sigma_y^2$, and covariance $\sigma_{xy}$:
    $$\mathrm{SSIM}(x, y) = \frac{(2\mu_x\mu_y + C_1)(2\sigma_{xy} + C_2)}{(\mu_x^2 + \mu_y^2 + C_1)(\sigma_x^2 + \sigma_y^2 + C_2)}$$
    Canonical constants for range $L$: $C_1 = (K_1 L)^2$ with $K_1 = 0.01$, $C_2 = (K_2 L)^2$ with $K_2 = 0.03$.
*   **MS-SSIM (Wang et al. 2003):** Across $M = 5$ dyadic scales ($j=1\dots 5$) with luminance $l_M$ only at coarsest scale $M$ and contrast/structure $c_j, s_j$ at all scales:
    $$\mathrm{MS\text{-}SSIM}(x, y) = \big[l_M(x, y)\big]^{\alpha_M} \prod_{j=1}^{5} \big[c_j(x, y)\big]^{\beta_j} \big[s_j(x, y)\big]^{\gamma_j}$$
    Standard empirically calibrated exponents ($\alpha_5 = \beta_j = \gamma_j$):
    $$\{0.0448,\; 0.2856,\; 0.3001,\; 0.2363,\; 0.1333\}$$
*   **Visual Information Fidelity (`VIF`, Sheikh & Bovik 2006):** Ratio of mutual information extracted by the HVS from distorted image $D$ vs. reference image $C$ across wavelet subbands $k$ under additive neural noise $N$:
    $$\mathrm{VIF} = \frac{\sum_{k} I(C_k; F_k \mid s_k)}{\sum_{k} I(C_k; E_k \mid s_k)} \ge 0 \quad (\mathrm{VIF} = 1\text{ for exact reference; } > 1\text{ possible under contrast enhancement})$$
*   **CIEDE2000 ($\Delta E_{2000}$, Luo et al. 2001):** Non-Euclidean perceptual distance in CIELAB incorporating lightness/chroma/hue weighting functions $S_L, S_C, S_H$, parametric factors $k_L = k_C = k_H = 1$, and a blue-region chroma-hue rotation term $R_T \Delta C' \Delta H'$:
    $$\Delta E_{00} = \sqrt{\left(\frac{\Delta L'}{k_L S_L}\right)^2 + \left(\frac{\Delta C'}{k_C S_C}\right)^2 + \left(\frac{\Delta H'}{k_H S_H}\right)^2 + R_T \left(\frac{\Delta C'}{k_C S_C}\right)\left(\frac{\Delta H'}{k_H S_H}\right)}$$
    $\Delta E_{00} \approx 1.0$ corresponds roughly to 1 Just Noticeable Difference (JND).
*   **`Butteraugli` (Google / `libjxl`):** Operates in opsin/XYB space with asymmetric frequency masking; outputs a spatial distance map whose $p$-norm / max represents JND units ($< 1.0$ perceptually indistinguishable; $> 2.0$ visible artifacts).
*   **`SSIMULACRA2` (Cloudinary):** Multiscale SSIM + edge/blocking/ringing asymmetry penalties in linear XYB space, calibrated against human subjective datasets onto $(-\infty, 100]$ ($90+$ visually lossless, $70$ high quality, $50$ medium).
*   **`FLIP` (Andersson et al. 2020):** Evaluates alternating image flicker at explicit display viewing distance (pixels-per-degree $\text{ppd}$), combining spatial CSF-filtered color difference (CIELAB-based Hunt adjustment + HyAB color-difference metric) with edge/point feature difference maps.
*   **`VMAF` (Netflix):** Support Vector Regressor (SVR) trained on MOS fusing multi-scale `VIF` (4 scales), Detail Loss Metric (`DLM`), and temporal `Motion` / `Motion2` (mean absolute pixel difference of Gaussian-blurred adjacent luma frames, distinct from ITU-T P.910 `TI`).
*   **`LPIPS` (Zhang et al. 2018) & `DISTS` (Ding et al. 2020):** Weighted $\ell_2$ (`LPIPS`) or SSIM-like global mean/variance structure+texture (`DISTS`) distance over normalized VGG/AlexNet convolutional activations; captures perceptual texture similarity yet **fails strict pixel/measurement fidelity** when generative/neural decoders hallucinate plausible high-frequency texture.

---

## 5. Open Verification Items

*   None remaining in this dossier. All primary DOIs, ITU standards, and upstream metric repositories above were verified.

---

## 6. Candidate Figures & Worked Examples

1.  **Figure 5.1 (`ch10`):** *The Identical-MSE Illusion* — Three perturbations of a `512×512` tile ($N = 262{,}144$ pixels) all engineered to exact $\mathrm{MSE} = 100$ ($\mathrm{PSNR} = 28.13\text{ dB}$ for $L=255$): (a) uniform $+10$ bias, (b) Gaussian white noise $\sigma=10$, (c) localized $\approx 20\times 20$ block (`403` pixels at `255`-unit error on `uint8`, or a single localized `5,120`-unit spike on `float32`; note a single `255`-unit pixel gives $\mathrm{MSE}=0.248$, $\mathrm{PSNR}=54.19\text{ dB}$) — showing how $L_\infty$, MAE, PSD, and SSIM separate them cleanly.
2.  **Figure 5.2 (`ch11`):** *Metric Comparison Contact Sheet on Screenshots & CGI* — Rendering `PSNR`, `SSIM`, `Butteraugli`, `SSIMULACRA2`, and `FLIP` error heatmaps on `4:2:0` subsampled UI text (`img_text`) and banded Phong spheres.
3.  **Worked Example A (`ch10`, Layer 2):** Computing exact `ULP` error between `float32(1.0)` and `float32(1.0001)`, showing why relative error stays bounded while `ULP` count reveals mantissa bit truncation.
4.  **Worked Example B (`ch11`, Layer 2):** Hand-calculating `SSIM` on two $3 \times 3$ patches (exact match vs. brightness shift vs. contrast inversion) using $K_1 = 0.01, K_2 = 0.03$.
