# Research Dossier 1.6: Scientific, Engineering & Downstream-Task Fidelity Metrics

*   **Dossier ID:** `1.6`
*   **Status:** Drafted (Phase 1)
*   **Date:** 2026-12-13
*   **Owner:** `@res-theory`

---

## 1. Scope & Chapters Fed

This dossier establishes the primary literature, exact equations, physical invariants, and downstream task validators for scientific and engineering data compression—and documents why human perceptual (HVS) metrics diverge catastrophically from scientific fidelity:
1.  **Terrain & Hydrology (DEMs):** Horn's finite-difference slope/aspect/TPI/curvature, O'Callaghan-Mark D8 flow accumulation & watershed delineation.
2.  **Multispectral & Hyperspectral:** Spectral Angle Mapper (`SAM`), Spectral Information Divergence (`SID`), `NDVI` spectral-index drift, linear spectral unmixing.
3.  **Radar / SAR & InSAR:** Equivalent Number of Looks (`ENL`), point-target Radar Cross Section (`RCS`), complex interferometric coherence $|\gamma|$ and Cramer-Rao phase variance.
4.  **Ocean / Atmosphere Fluid Physics (`HYCOM` & Climate):** Kinetic energy spectrum, velocity divergence $\nabla \cdot \mathbf{u}$, relative vorticity $\zeta$, mass/tracer conservation, and land-mask integrity.
5.  **Astronomy (`FITS`):** Aperture photometry flux error, centroid astrometry drift, PSF FWHM error, and Pence-Seaman-White background noise-floor rule (`RICE_1` quantization).
6.  **Medical Imaging (`DICOM`):** Hounsfield Unit (`HU`) MAE/$L_\infty$, segmentation Dice/Sørensen similarity, diagnostic ROC/AUC drift.
7.  **CAD, Maps & ML Pipelines:** Bidirectional Hausdorff edge distance, categorical class-code integrity, and deep neural network classification drift (plus generative hallucination risk).

**Chapters & Appendices Fed:**
*   **Ch 12** (*Scientific, Engineering, and Downstream-Task Fidelity Metrics*): full mathematical + operational specifications and HVS-vs-science reconciliation framework.
*   **Ch 26** (*Lossy Benchmark Analysis — Human Perceptual vs. Scientific Fidelity*): Spearman/Kendall rank correlation methodology between HVS and scientific tasks.
*   **Appendix D** (*Mathematical Cheat Sheet*) & **Appendix E** (*Decision Trees*).

---

## 2. Key Questions

1.  **Why can a lossy DEM with $\mathrm{SSIM} > 0.99$ break hydrological watershed networks and create spurious river sinks?** (Flat-valley quantization staircasing destroys sub-meter hydraulic gradients and flips D8 steepest-descent flow directions.)
2.  **Why do RGB/perceptual codecs corrupt hyperspectral `SAM`/`SID` and `NDVI` even at low RMSE?** (Chroma-style band transforms or independent band quantization alter inter-band ratios disproportionately at low-radiance pixels.)
3.  **Why does SAR speckle look "visually noisy" to HVS metrics while carrying physical statistical moments (`ENL`) and interferometric phase?** (Smoothing speckle raises `SSIM` or `PSNR` against a denoised reference while destroying radar scattering statistics and wrapping phase discontinuities across $\pm\pi$.)
4.  **How much lossy quantization noise can an astronomical sky background tolerate before biasing faint-source aperture photometry?** (Pence-White-Seaman 2010 rule: quantization step $\Delta \approx \sigma_{\text{sky}} / 4$ keeps added variance $\approx 0.52\%$, or $\approx 0.26\%$ in standard deviation.)
5.  **Why must categorical maps (`NLCD`), CAD blueprints, and medical Hounsfield Units enforce strict topological or $L_\infty$ bounds rather than average MSE?**

---

## 3. Primary Sources Catalog

### 3.1 Digital Elevation Models (DEMs) & Hydrology

1.  **Horn, B. K. P. (1981).** "Hill Shading and the Reflectance Map." *Proceedings of the IEEE*, Vol. 69, No. 1, pp. 14–47 (canonical $3\times 3$ Sobel-weighted slope/aspect estimator). [doi:10.1109/PROC.1981.11918](https://doi.org/10.1109/PROC.1981.11918)
2.  **O'Callaghan, J. F., & Mark, D. M. (1984).** "The Extraction of Drainage Networks from Digital Elevation Data." *Computer Vision, Graphics, and Image Processing*, Vol. 28, No. 3, pp. 323–344 (D8 flow direction & accumulation). [doi:10.1016/S0734-189X(84)80011-0](https://doi.org/10.1016/S0734-189X%2884%2980011-0)
3.  **OSGeo / GDAL.** *`gdaldem` — Tools to analyze and visualize DEMs* (Horn/Zevenbergen-Thorne slope, aspect, TPI, TRI, roughness). [https://gdal.org/en/stable/programs/gdaldem.html](https://gdal.org/en/stable/programs/gdaldem.html)
4.  **International Hydrographic Organization (2022).** *IHO Standards for Hydrographic Surveys, S-44 Edition 6.1.0* (bathymetry is a hydrography product, not hydrology; §3.2.3 and Table 1 give $\mathrm{TVU}_{\max}(d) = \sqrt{a^2 + (b \cdot d)^2}$ at 95% confidence with $a$/$b$ = `0.15 m`/`0.0075` Exclusive, `0.25 m`/`0.0075` Special, `0.5 m`/`0.013` Order 1a and 1b, `1.0 m`/`0.023` Order 2; feature detection of cubic features `> 1 m` Special and `> 0.5 m` Exclusive). [https://iho.int/uploads/user/pubs/standards/s-44/S-44_Edition_6.1.0.pdf](https://iho.int/uploads/user/pubs/standards/s-44/S-44_Edition_6.1.0.pdf)
5.  **OSGeo / GDAL.** *BAG — Bathymetry Attributed Grid* and *S102 — S-102 Bathymetric Surface Product* raster drivers (both `HDF5` profiles; band 1 elevation or depth, band 2 uncertainty; `S-102` depth positive-down vs. `BAG` elevation). [https://gdal.org/en/stable/drivers/raster/bag.html](https://gdal.org/en/stable/drivers/raster/bag.html) · [https://gdal.org/en/stable/drivers/raster/s102.html](https://gdal.org/en/stable/drivers/raster/s102.html)

### 3.2 Multispectral & Hyperspectral Remote Sensing

4.  **Tucker, C. J. (1979).** "Red and Photographic Infrared Linear Combinations for Monitoring Vegetation" (`NDVI`). *Remote Sensing of Environment*, Vol. 8, No. 2, pp. 127–150. [doi:10.1016/0034-4257(79)90013-0](https://doi.org/10.1016/0034-4257%2879%2990013-0)
5.  **Kruse, F. A., Lefkoff, A. B., Boardman, J. W., Heidebrecht, K. B., Shapiro, A. T., Barloon, P. J., & Goetz, A. F. H. (1993).** "The Spectral Image Processing System (SIPS)—Interactive Visualization and Analysis of Imaging Spectrometer Data" (`SAM`). *Remote Sensing of Environment*, Vol. 44, No. 2–3, pp. 145–163. [doi:10.1016/0034-4257(93)90013-N](https://doi.org/10.1016/0034-4257%2893%2990013-N)
6.  **Chang, C.-I. (2000).** "An information-theoretic approach to spectral variability, similarity, and discrimination for hyperspectral image analysis" (`SID`). *IEEE Transactions on Information Theory*, Vol. 46, No. 5, pp. 1927–1932. [doi:10.1109/18.857802](https://doi.org/10.1109/18.857802)

### 3.3 Synthetic Aperture Radar (SAR) & InSAR

7.  **Bamler, R., & Hartl, P. (1998).** "Synthetic aperture radar interferometry." *Inverse Problems*, Vol. 14, No. 4, pp. R1–R54. [doi:10.1088/0266-5611/14/4/001](https://doi.org/10.1088/0266-5611/14/4/001)
8.  **Anfinsen, S. N., Doulgeris, A. P., & Eltoft, T. (2009).** "Estimation of the Equivalent Number of Looks in Polarimetric Synthetic Aperture Radar Imagery" (`ENL`). *IEEE Transactions on Geoscience and Remote Sensing*, Vol. 47, No. 11, pp. 3795–3809. [doi:10.1109/TGRS.2009.2019269](https://doi.org/10.1109/TGRS.2009.2019269)

### 3.4 Ocean / Climate Modeling (`HYCOM`) & Fluid Invariants

9.  **Bleck, R. (2002).** "An oceanic general circulation model framed in hybrid isopycnic-cartesian coordinates" (`HYCOM`). *Ocean Modelling*, Vol. 4, No. 1, pp. 55–88. [doi:10.1016/S1463-5003(01)00012-9](https://doi.org/10.1016/S1463-5003%2801%2900012-9) | [https://www.hycom.org/](https://www.hycom.org/)
10. **Baker, A. H., Xu, H., Dennis, J. M., Levy, M. N., Nychka, D., Mickelson, S. A., Edwards, J., Vertenstein, M., & Wegener, A. (2014).** "A methodology for evaluating the impact of data compression on climate simulation data." *ACM HPDC 2014*, pp. 203–214. [doi:10.1145/2600212.2600217](https://doi.org/10.1145/2600212.2600217)

### 3.5 Astronomy (`FITS`), Medical (`DICOM`), Geometry & ML Drift

11. **Stetson, P. B. (1987).** "DAOPHOT: A computer program for crowded-field stellar photometry." *Publications of the Astronomical Society of the Pacific (PASP)*, Vol. 99, No. 613, pp. 191–222. [doi:10.1086/131977](https://doi.org/10.1086/131977)
12. **Pence, W. D., Seaman, R., & White, R. L. (2009).** "Lossless Astronomical Image Compression and the Effects of Noise." *Publications of the Astronomical Society of the Pacific (PASP)*, Vol. 121, No. 878, pp. 414–427. [doi:10.1086/599023](https://doi.org/10.1086/599023)
13. **Pence, W. D., White, R. L., & Seaman, R. (2010).** "Optimal Compression of Floating-Point Astronomical Images Without Significant Loss of Information." *Publications of the Astronomical Society of the Pacific (PASP)*, Vol. 122, No. 895, pp. 1065–1076. [doi:10.1086/656249](https://doi.org/10.1086/656249)
14. **Dice, L. R. (1945).** "Measures of the Amount of Ecologic Association Between Species." *Ecology*, Vol. 26, No. 3, pp. 297–302. [doi:10.2307/1932409](https://doi.org/10.2307/1932409)
15. **Hanley, J. A., & McNeil, B. J. (1982).** "The meaning and use of the area under a receiver operating characteristic (ROC) curve." *Radiology*, Vol. 143, No. 1, pp. 29–36. [doi:10.1148/radiology.143.1.7063747](https://doi.org/10.1148/radiology.143.1.7063747)
16. **Erickson, B. J. (2002).** "Irreversible compression of medical images." *Journal of Digital Imaging*, Vol. 15, No. 1, pp. 5–14. [doi:10.1007/s10278-002-0001-z](https://doi.org/10.1007/s10278-002-0001-z)
17. **Huttenlocher, D. P., Klanderman, G. A., & Rucklidge, W. J. (1993).** "Comparing images using the Hausdorff distance." *IEEE Transactions on Pattern Analysis and Machine Intelligence*, Vol. 15, No. 9, pp. 850–863. [doi:10.1109/34.232073](https://doi.org/10.1109/34.232073)
18. **Dodge, S., & Karam, L. (2016).** "Understanding how image quality affects deep neural networks." *2016 Eighth International Conference on Quality of Multimedia Experience (QoMEX)*, pp. 1–6. [doi:10.1109/QoMEX.2016.7498955](https://doi.org/10.1109/QoMEX.2016.7498955)

---

## 4. Exact Equations, Constants & Task Evaluators

### 4.1 DEM Slope, Aspect & D8 Hydrology (Horn 1981; O'Callaghan & Mark 1984)
On a $3\times 3$ elevation window $\begin{smallmatrix} a & b & c \\ d & e & f \\ g & h & i \end{smallmatrix}$ with grid spacing $\Delta x, \Delta y$:
$$\frac{\partial z}{\partial x} = \frac{(c + 2f + i) - (a + 2d + g)}{8\Delta x}, \qquad \frac{\partial z}{\partial y} = \frac{(g + 2h + i) - (a + 2b + c)}{8\Delta y}$$
$$\mathrm{Slope} = \arctan\!\sqrt{\left(\frac{\partial z}{\partial x}\right)^2 + \left(\frac{\partial z}{\partial y}\right)^2}, \qquad \mathrm{TPI} = e - \frac{1}{8}(a+b+c+d+f+g+h+i)$$
*   **D8 Flow Direction:** Assigns outflow from center $e$ to neighbor $k \in \{a,b,c,d,f,g,h,i\}$ maximizing $(e - z_k) / d_k$ ($d_k = 1$ cardinal, $\sqrt{2}$ diagonal). Quantization staircasing creates false flat terraces ($e - z_k = 0$) that sever stream connectivity.

### 4.2 Multispectral & Hyperspectral Metrics (Kruse 1993; Chang 2000; Tucker 1979)
For original and reconstructed $B$-band spectral vectors $\mathbf{s}, \hat{\mathbf{s}} \in \mathbb{R}_+^B$:
*   **Spectral Angle Mapper (`SAM`):** Scale-invariant angle in $[0, \pi/2]$ (radians):
    $$\mathrm{SAM}(\mathbf{s}, \hat{\mathbf{s}}) = \arccos\!\left(\frac{\mathbf{s} \cdot \hat{\mathbf{s}}}{\|\mathbf{s}\|_2 \,\|\hat{\mathbf{s}}\|_2}\right)$$
*   **Spectral Information Divergence (`SID`):** Symmetric KL divergence of normalized spectral probability vectors $p_b = s_b / \sum_j s_j$ and $q_b = \hat{s}_b / \sum_j \hat{s}_j$:
    $$\mathrm{SID}(\mathbf{s}, \hat{\mathbf{s}}) = D_{\mathrm{KL}}(p \| q) + D_{\mathrm{KL}}(q \| p) = \sum_{b=1}^B (p_b - q_b)\ln\!\left(\frac{p_b}{q_b}\right)$$
*   **Normalized Difference Vegetation Index (`NDVI`) Drift:**
    $$\mathrm{NDVI} = \frac{\rho_{\mathrm{NIR}} - \rho_{\mathrm{Red}}}{\rho_{\mathrm{NIR}} + \rho_{\mathrm{Red}}}, \qquad \Delta\mathrm{NDVI} = \widehat{\mathrm{NDVI}} - \mathrm{NDVI}$$

### 4.3 SAR Radiometry & InSAR Phase Coherence (Bamler & Hartl 1998; Anfinsen et al. 2009)
*   **Equivalent Number of Looks (`ENL`):** Over a homogeneous distributed target in intensity $I = |z|^2$:
    $$\mathrm{ENL} = \frac{\mu_I^2}{\sigma_I^2} \quad (\text{single-look Rayleigh/exponential } I \implies \mathrm{ENL} = 1)$$
    Lossy denoising/smoothing artificially inflates $\widehat{\mathrm{ENL}} > \mathrm{ENL}_{\text{true}}$, biasing radar backscatter texture classifiers.
*   **Complex Interferometric Coherence ($\gamma$):** Between SLC images $s_1, s_2 \in \mathbb{C}$ over an estimation window:
    $$\gamma = \frac{\mathbb{E}[s_1 s_2^*]}{\sqrt{\mathbb{E}[|s_1|^2]\,\mathbb{E}[|s_2|^2]}}, \qquad |\gamma| \in [0, 1], \qquad \Delta\phi = \arg(\hat{s}_1 \hat{s}_2^*) - \arg(s_1 s_2^*)$$
    Lossy magnitude/wavelet smoothing applied separately to real/imaginary or wrapped phase $[-\pi, \pi)$ smears $2\pi$ fringes and biases $|\hat{\gamma}|$.

### 4.4 Ocean/Atmosphere Conservation (`HYCOM` & Climate)
For 2D/3D velocity $\mathbf{u} = (u, v)$ on valid ocean mask $\Omega$ (with land `NaN` excluded):
*   **Kinetic Energy Error:** $\mathrm{KE} = \frac{1}{2}(u^2 + v^2)$; relative error $|\widehat{\mathrm{KE}} - \mathrm{KE}| / \mathrm{KE}$.
*   **Horizontal Divergence & Relative Vorticity:**
    $$\nabla \cdot \mathbf{u} = \frac{\partial u}{\partial x} + \frac{\partial v}{\partial y}, \qquad \zeta = \frac{\partial v}{\partial x} - \frac{\partial u}{\partial y}$$
    Independent compression of $u$ and $v$ with inconsistent error bounds injects spurious horizontal divergence $\nabla_h \cdot \mathbf{u}$ and corrupts 3D continuity checks ($\nabla \cdot \mathbf{u}_{\mathrm{3D}} = 0$) near coastlines unless land `NaN`s are masked cleanly.

### 4.5 Astronomical Noise-Preserving Quantization (Pence, White & Seaman 2010)
When floating-point astronomical pixels containing Gaussian sky noise $\sigma_{\text{sky}}$ are quantized with uniform step $\Delta = \sigma_{\text{sky}} / q$ (parameter `q` in FITS `QUANTIZE`), the added quantization variance is $\Delta^2 / 12$, giving total noise variance:
$$\sigma_{\text{tot}}^2 = \sigma_{\text{sky}}^2 + \frac{\Delta^2}{12} = \sigma_{\text{sky}}^2\left(1 + \frac{1}{12 q^2}\right)$$
At canonical FITS `q = 4` ($\Delta = \sigma_{\text{sky}} / 4$), noise increases by only $\frac{1}{192} \approx 0.52\%$ (or $\approx 0.26\%$ in standard deviation), preserving faint-object aperture photometry (`DAOPHOT`) while collapsing uncompressible mantissa bits!

### 4.6 Medical, Geometric & ML Task Metrics
*   **Dice / Sørensen Coefficient (Dice 1945):** For binary segmentation masks $A, B$: $\mathrm{DSC} = \frac{2|A \cap B|}{|A| + |B|} \in [0, 1]$.
*   **Bidirectional Hausdorff Distance (Huttenlocher et al. 1993):** For binary edge point sets $E, \hat{E}$ (CAD/vectors):
    $$H(E, \hat{E}) = \max\!\left(\sup_{a \in E} \inf_{b \in \hat{E}} \|a - b\|_2,\; \sup_{b \in \hat{E}} \inf_{a \in E} \|a - b\|_2\right)$$
*   **HVS vs. Science Reconciliation Statistic (Ch 26):** Spearman rank correlation $\rho_s$ and Kendall's $\tau$ across codecs $\{c_1, \dots, c_M\}$ at matched bitrate between HVS score (`SSIMULACRA2`, `SSIM`) and domain failure score (D8 watershed error, `SAM`, `InSAR` phase RMSE, `HYCOM` $\nabla\cdot\mathbf{u}$).

---

## 5. Open Verification Items

*   None remaining in this dossier. All primary DOIs and normative tool docs above were verified.

---

## 6. Candidate Figures & Worked Examples

1.  **Figure 6.1 (`ch12`, `ch26`):** *Where HVS and Science Catastrophically Diverge* — Scatter plot of `SSIM` / `SSIMULACRA2` rank vs. D8 watershed agreement (DEM) and InSAR phase coherence (SAR) across `JPEG`, `JPEG XL`, `JP2K`, `LERC`, and `ZFP`.
2.  **Figure 6.2 (`ch12`):** *FITS Noise-Preserving Quantization Curve* — Plotting $\sigma_{\text{tot}}/\sigma_{\text{sky}} = \sqrt{1 + 1/(12 q^2)}$ and `RICE_1` bpp vs. aperture photometry flux bias for `q = 1, 2, 4, 8, 16`.
3.  **Worked Example A (`ch12`, Layer 2):** Computing Horn $3\times 3$ slope and D8 flow direction before vs. after `1 m` quantization on a gentle $0.5\%$ coastal floodplain grid, watching a continuous channel fracture into isolated sinks.
4.  **Worked Example B (`ch12`, Layer 2):** Calculating `SAM` and `NDVI` error on a vegetation pixel $(R, \text{NIR}) = (40, 240)$ vs. dark shadow pixel $(4, 24)$ under identical $\pm 2$-count quantization noise.
