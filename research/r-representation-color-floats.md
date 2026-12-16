# Research Dossier 1.3: Digital Data Representation, Color Spaces, IEEE-754 Floats & Memory Layouts

*   **Dossier ID:** `1.3`
*   **Status:** Drafted (Phase 1)
*   **Date:** 2026-12-13
*   **Owner:** `@res-theory`

---

## 1. Scope & Chapters Fed

This dossier catalogs the normative specifications, mathematical transformations, and exact bit layouts governing how continuous physical fields and images are discretized into digital arrays before compression: scalar/dead-zone/Lloyd-Max quantization, Floyd-Steinberg and blue-noise dithering, signed/unsigned integer representations, IEEE-754 floating-point anatomy (`binary16`, `bfloat16`, `binary32`, `binary64`, subnormals, `-0.0`, `NaN` payloads, `Inf`), complex I/Q numbers, color spaces and component transforms (`sRGB`, linear light, `ITU-R BT.601`/`709`/`2020`, HDR `PQ`/`HLG` `BT.2100`, `CIELAB`, `OKLab`, JPEG 2000 `RCT`/`ICT`, JPEG XL `XYB`), Porter-Duff alpha premultiplication, GDAL `NoData` sentinel collisions (`GDAL_NODATA` TIFF tag `42113`), multidimensional interleaving (`BSQ`, `BIL`, `BIP`), and space-filling curves (Morton Z-order and Hilbert curves).

**Chapters & Appendices Fed:**
*   **Ch 4** (*Digital Representation of Rasters and Multidimensional Matrices*): complete bit-level and mathematical foundation.
*   **Ch 8** (*Decorrelating Predictors and Bit-Level Preconditioners*): IEEE-754 byte-plane/bit-plane structure explaining `PREDICTOR=3`, `Bitshuffle`, `BitRound`, and XOR float predictors.
*   **Ch 14, Ch 15, Ch 17** (`libtiff`/GDAL, block transforms, LERC): `NoData` sentinel traps and `4:2:0` chroma subsampling errors.
*   **Appendix D** (*Mathematical Cheat Sheet*): color matrices, PQ/HLG OETF/EOTF equations, IEEE-754 bit tables.

---

## 2. Key Questions

1.  **Why do standard lossless byte compressors (`DEFLATE`, `ZSTD`, `LZ4`) fail on raw `float32`/`float64` arrays unless byte-shuffled or transposed?** (IEEE-754 interleaves low-entropy sign+exponent bytes with high-entropy LSB mantissa bytes across a 4- or 8-byte stride.)
2.  **How do `-0.0`, subnormal numbers, quiet/signaling `NaN` payloads, and `NoData=-9999` break naive compressors or silently corrupt scientific products?** (`-9999` creates extreme step discontinuities against terrain `[0, 4000]` that induce wavelet Gibbs ringing across valid coastal pixels.)
3.  **What distinguishes dead-zone uniform quantization, Lloyd-Max nonuniform quantization, and error-diffusion/blue-noise dithering?**
4.  **How do `YCbCr`, reversible integer `RCT`, perceptual `CIELAB`/`OKLab`, and `JPEG XL` `XYB` decorrelate RGB channels, and when does `4:2:0` chroma subsampling destroy non-photographic imagery (text, CAD, maps)?**
5.  **Why does premultiplied vs. straight alpha matter when lossily compressing RGBA graphics, and how do `BSQ`/`BIL`/`BIP` vs. Morton/Hilbert orderings govern cache locality and slice amplification?**

---

## 3. Primary Sources Catalog

Every primary source below carries a verified clickable DOI, standards link, or primary technical reference URL.

### 3.1 Quantization, Dithering & Floating-Point Standards

1.  **Max, J. (1960).** "Quantizing for minimum distortion." *IRE Transactions on Information Theory*, Vol. 6, No. 1, pp. 7–12. [doi:10.1109/TIT.1960.1057548](https://doi.org/10.1109/TIT.1960.1057548)
2.  **Lloyd, S. P. (1982 [orig. Bell Labs memo 1957]).** "Least squares quantization in PCM." *IEEE Transactions on Information Theory*, Vol. 28, No. 2, pp. 129–137. [doi:10.1109/TIT.1982.1056489](https://doi.org/10.1109/TIT.1982.1056489)
3.  **Floyd, R. W., & Steinberg, L. (1976).** "An adaptive algorithm for spatial greyscale." *Proceedings of the Society for Information Display (SID)*, Vol. 17, No. 2, pp. 75–77 (defines the canonical $\frac{1}{16}[0, \star, 7;\, 3, 5, 1]$ error-diffusion kernel; archived and analyzed in Ulichney 1987 MIT Press monograph). [Floyd & Steinberg (1976), documented in Ulichney (1987)](https://doi.org/10.7551/mitpress/2421.001.0001)
4.  **Ulichney, R. (1987).** *Digital Halftoning*. MIT Press (blue-noise dithering & error diffusion). [doi:10.7551/mitpress/2421.001.0001](https://doi.org/10.7551/mitpress/2421.001.0001)
5.  **IEEE (2019).** *IEEE Std 754-2019: IEEE Standard for Floating-Point Arithmetic* (superseding IEEE 754-2008). [doi:10.1109/IEEESTD.2019.8766229](https://doi.org/10.1109/IEEESTD.2019.8766229)
6.  **Kalamkar, D., Mudigere, D., Mellempudi, N., Das, D., Banerjee, K., Avancha, S., et al. (2019).** "A Study of BFLOAT16 for Deep Learning Training." *arXiv:1905.12322*. [https://arxiv.org/abs/1905.12322](https://arxiv.org/abs/1905.12322)

### 3.2 Color Spaces, HDR Transfer Functions, Alpha & Component Transforms

7.  **IEC (1999).** *IEC 61966-2-1: Multimedia systems and equipment — Colour measurement and management — Part 2-1: Colour management — Default RGB colour space — sRGB*. [https://webstore.iec.ch/publication/6168](https://webstore.iec.ch/publication/6168)
8.  **W3C (2024).** *CSS Color Module Level 4* (normative open formulas for sRGB, CIELAB, OKLab, and XYZ matrices). [https://www.w3.org/TR/css-color-4/](https://www.w3.org/TR/css-color-4/)
9.  **CIE (2018).** *CIE 015:2018: Colorimetry, 4th Edition* (normative CIELAB / ISO/CIE 11664-4 definitions). [doi:10.25039/TR.015.2018](https://doi.org/10.25039/TR.015.2018)
10. **Ottosson, B. (2020).** "A perceptual color space for image processing" (OKLab specification and derivation). [https://bottosson.github.io/posts/oklab/](https://bottosson.github.io/posts/oklab/)
11. **ITU-R (2011).** *Recommendation ITU-R BT.601-7: Studio encoding parameters of digital television for standard 4:3 and wide screen 16:9 aspect ratios*. [https://www.itu.int/rec/R-REC-BT.601/en](https://www.itu.int/rec/R-REC-BT.601/en)
12. **ITU-R (2015).** *Recommendation ITU-R BT.709-6: Parameter values for the HDTV standards for production and international programme exchange*. [https://www.itu.int/rec/R-REC-BT.709/en](https://www.itu.int/rec/R-REC-BT.709/en)
13. **ITU-R (2015).** *Recommendation ITU-R BT.2020-2: Parameter values for ultra-high definition television systems for production and international programme exchange*. [https://www.itu.int/rec/R-REC-BT.2020/en](https://www.itu.int/rec/R-REC-BT.2020/en)
14. **ITU-R (2018).** *Recommendation ITU-R BT.2100-2: Image parameter values for high dynamic range television for use in production and international programme exchange* (PQ & HLG). [https://www.itu.int/rec/R-REC-BT.2100/en](https://www.itu.int/rec/R-REC-BT.2100/en)
15. **ITU-T / ISO/IEC (2002).** *ITU-T Rec. T.800 / ISO/IEC 15444-1: JPEG 2000 Image Coding System: Core Coding System* (RCT and ICT color transforms). [https://www.itu.int/rec/T-REC-T.800/en](https://www.itu.int/rec/T-REC-T.800/en)
16. **ISO/IEC & `libjxl` (2024).** *ISO/IEC 18181-1:2024: JPEG XL Image Coding System — Part 1: Core Coding System* & reference implementation (`XYB` transform). [https://www.iso.org/standard/85424.html](https://www.iso.org/standard/85424.html) | [https://github.com/libjxl/libjxl](https://github.com/libjxl/libjxl)
17. **Porter, T., & Duff, T. (1984).** "Compositing Digital Images." *ACM SIGGRAPH Computer Graphics*, Vol. 18, No. 3, pp. 253–259. [doi:10.1145/800031.808606](https://doi.org/10.1145/800031.808606)

### 3.3 `NoData` Sentinels & Space-Filling Memory Curves

18. **OSGeo / GDAL.** *GTiff — GeoTIFF File Format Driver Documentation & Source* (`GDAL_NODATA` TIFF tag `42113` / `INTERLEAVE=PIXEL|BAND` / `PREDICTOR`). [https://gdal.org/en/stable/drivers/raster/gtiff.html](https://gdal.org/en/stable/drivers/raster/gtiff.html) | [https://github.com/OSGeo/gdal/blob/master/frmts/gtiff/geotiff.cpp](https://github.com/OSGeo/gdal/blob/master/frmts/gtiff/geotiff.cpp)
19. **Hilbert, D. (1891).** "Ueber die stetige Abbildung einer Linie auf ein Flächenstück." *Mathematische Annalen*, Vol. 38, pp. 459–460. [doi:10.1007/BF01199431](https://doi.org/10.1007/BF01199431)
20. **Morton, G. M. (1966).** *A Computer Oriented Geodetic Data Base and a New Technique in File Sequencing*. IBM Ltd., Ottawa, Technical Report (cataloged at Google Books). [https://books.google.com/books/about/A_Computer_Oriented_Geodetic_Data_Base_a.html?id=H8kHnwEACAAJ](https://books.google.com/books/about/A_Computer_Oriented_Geodetic_Data_Base_a.html?id=H8kHnwEACAAJ)

---

## 4. Exact Equations, Constants & Bit Layouts

### 4.1 Scalar Quantization & Dithering
*   **Uniform Mid-Tread Quantizer (step $\Delta$):**
    $$q = \operatorname{round}\!\left(\frac{x}{\Delta}\right), \qquad \hat{x} = q \cdot \Delta, \qquad |x - \hat{x}| \le \frac{\Delta}{2}$$
    High-rate variance: $D \approx \Delta^2 / 12$.
*   **Dead-Zone Quantizer (used in JPEG 2000 / wavelet subbands, dead-zone width $2\tau$ around 0, step $\Delta$):**
    $$q = \operatorname{sgn}(x)\left\lfloor \frac{|x|}{\Delta} \right\rfloor \quad (\text{canonical } 2\Delta\text{ dead-zone}), \qquad \hat{x} = \begin{cases} 0, & q = 0 \\ \operatorname{sgn}(q)(|q| + r)\Delta, & q \neq 0,\; r \in [0, 1) \end{cases}$$
    Typically reconstruction bias $r \approx 0.5$ (or $r \approx 0.375$ for Laplacian subbands).
*   **Lloyd-Max Optimal Quantizer Conditions (Max 1960; Lloyd 1982):** Given PDF $f_X(x)$, $L$ reconstruction levels $\{y_k\}_{k=1}^L$ and decision thresholds $\{t_k\}_{k=0}^L$:
    1.  *Nearest-neighbor thresholds:* $t_k = \frac{y_k + y_{k+1}}{2}$ ($k=1,\dots,L-1$).
    2.  *Centroid reconstruction levels:* $y_k = \dfrac{\int_{t_{k-1}}^{t_k} x f_X(x)\,dx}{\int_{t_{k-1}}^{t_k} f_X(x)\,dx}$.
*   **Floyd-Steinberg Error Diffusion Kernel (1976):** Quantization error $e = x[r,c] - \hat{x}[r,c]$ is diffused forward in raster scan order:
    $$\begin{bmatrix} \cdot & \mathbf{*} & \tfrac{7}{16} \\ \tfrac{3}{16} & \tfrac{5}{16} & \tfrac{1}{16} \end{bmatrix}$$

### 4.2 IEEE-754 & `bfloat16` Bit Layouts
Every IEEE-754 binary float encodes value $(-1)^s \cdot (1 + m \cdot 2^{-p}) \cdot 2^{e - B}$ for normal numbers ($1 \le e \le e_{\max} - 1$), and $(-1)^s \cdot (m \cdot 2^{-p}) \cdot 2^{1 - B}$ for **subnormals** ($e = 0, m \neq 0$):

| Format | Total Bits | Sign ($s$) | Exponent ($e$) | Significand ($p$) | Bias ($B$) | Normal Range & Machine $\epsilon$ | Special Values ($e = e_{\max}$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **`binary16` (`fp16`)** | 16 | 1 | 5 | 10 | 15 | $\pm 65{,}504$, $\epsilon = 2^{-10} \approx 9.77\times 10^{-4}$ | $e=31$: $m=0 \to \pm\infty$; $m\neq 0 \to \text{NaN}$ |
| **`bfloat16` (`bf16`)** | 16 | 1 | 8 | 7 | 127 | $\pm 3.39\times 10^{38}$, $\epsilon = 2^{-7} \approx 7.81\times 10^{-3}$ | $e=255$: $m=0 \to \pm\infty$; $m\neq 0 \to \text{NaN}$ |
| **`binary32` (`fp32`)** | 32 | 1 | 8 | 23 | 127 | $\pm 3.40\times 10^{38}$, $\epsilon = 2^{-23} \approx 1.19\times 10^{-7}$ | $e=255$: $m=0 \to \pm\infty$; $m\neq 0 \to \text{NaN}$ |
| **`binary64` (`fp64`)** | 64 | 1 | 11 | 52 | 1023 | $\pm 1.80\times 10^{308}$, $\epsilon = 2^{-52} \approx 2.22\times 10^{-16}$ | $e=2047$: $m=0 \to \pm\infty$; $m\neq 0 \to \text{NaN}$ |

*   **Signed Zero & NaN Payload Hazard:** `+0.0` (`0x00000000`) and `-0.0` (`0x80000000`) compare numerically equal (`+0.0 == -0.0`) yet differ in bit 31; `NaN` admits $2^{24}-2$ distinct quiet/signaling bit patterns in `fp32` (`0x7fc00000` canonical quiet NaN vs. arbitrary diagnostic payloads). Bit-exact lossless float codecs must preserve exact bit patterns; lossy error-bounded codecs must define NaN/Inf bypass masks explicitly.
*   **`ULP` (Unit in the Last Place):** Near normal $x$ with unbiased exponent $E = e - B$, $1\text{ ULP}(x) = 2^{E - p}$.

### 4.3 Color Spaces & Decorrelating Component Transforms

*   **sRGB Transfer Function (IEC 61966-2-1):** For linear component $C_{\text{lin}} \in [0, 1]$:
    $$C_{\text{sRGB}} = \begin{cases} 12.92\, C_{\text{lin}}, & C_{\text{lin}} \le 0.0031308 \\ 1.055\, C_{\text{lin}}^{1/2.4} - 0.055, & C_{\text{lin}} > 0.0031308 \end{cases}$$
*   **YCbCr (ITU-R BT.601 vs. BT.709 vs. BT.2020):** With $Y' = K_R R' + (1 - K_R - K_B) G' + K_B B'$, $C_B = \frac{B' - Y'}{2(1 - K_B)}$, $C_R = \frac{R' - Y'}{2(1 - K_R)}$:
    *   **BT.601 (and JPEG JFIF full-range):** $K_R = 0.299$, $K_B = 0.114$, $K_G = 0.587$.
    *   **BT.709 (HDTV):** $K_R = 0.2126$, $K_B = 0.0722$, $K_G = 0.7152$.
    *   **BT.2020 (UHDTV):** $K_R = 0.2627$, $K_B = 0.0593$, $K_G = 0.6780$.
*   **JPEG 2000 Reversible Color Transform (`RCT`, ISO/IEC 15444-1):** Exact integer-to-integer lossless decorrelation:
    $$Y = \left\lfloor \frac{R + 2G + B}{4} \right\rfloor, \qquad U = B - G, \qquad V = R - G$$
    Exact inverse: $G = Y - \left\lfloor \frac{U + V}{4} \right\rfloor$, $R = V + G$, $B = U + G$.
    *(Notice $U, V$ require 1 extra sign/range bit: $N+1$-bit signed integers for $N$-bit unsigned RGB!)*
*   **JPEG XL `XYB` Space (`ISO/IEC 18181-1` / `libjxl`):** Converts linear sRGB $\to$ LMS cone-like space with bias + cube-root $\sqrt[3]{\cdot}$ nonlinearity, then computes $X = \frac{L - M}{2}$ (red-green opponent), $Y = \frac{L + M}{2}$ (luminance), and $B = S$ (or $S - Y$ yellow-blue channel depending on transform stage) to equalize perceptual JND thresholds across channels.
*   **HDR Transfer Functions (ITU-R BT.2100):**
    *   **PQ (SMPTE ST 2084, $10{,}000\text{ cd/m}^2$ absolute):** $E' = \left(\frac{c_1 + c_2 Y^{m_1}}{1 + c_3 Y^{m_1}}\right)^{m_2}$ with $m_1 = \frac{2610}{16384}$, $m_2 = \frac{2523}{4096} \times 128$, $c_1 = \frac{3424}{4096}$, $c_2 = \frac{2413}{4096} \times 32$, $c_3 = \frac{2392}{4096} \times 32$.
    *   **HLG (Hybrid Log-Gamma, scene-referred):** $E' = \begin{cases} \sqrt{3 E}, & 0 \le E \le \frac{1}{12} \\ a \ln(12 E - b) + c, & \frac{1}{12} < E \le 1 \end{cases}$ with $a = 0.17883277$, $b = 1 - 4a = 0.28466892$, $c = 0.5 - a \ln(4a) = 0.55991073$.
*   **CIELAB (`CIE 015:2004`, $L^*a^*b^*$):** Given CIE XYZ tristimulus $(X, Y, Z)$ and reference white $(X_n, Y_n, Z_n)$, with piecewise cube-root $f(t) = t^{1/3}$ for $t > (6/29)^3 = 216/24389$ and $f(t) = \frac{1}{3}(29/6)^2 t + \frac{4}{29} = \frac{841}{108} t + \frac{4}{29}$ otherwise:
    $$L^* = 116\, f(Y/Y_n) - 16, \qquad a^* = 500\,[f(X/X_n) - f(Y/Y_n)], \qquad b^* = 200\,[f(Y/Y_n) - f(Z/Z_n)]$$
*   **OKLab (Ottosson 2020):** Linear sRGB $\xrightarrow{M_1}$ cone $(l,m,s) \xrightarrow{(\cdot)^{1/3}} (l',m',s') \xrightarrow{M_2} (L, a, b)$, yielding substantially better hue linearity in blue/purple regions than CIELAB ($L^*a^*b^*$):
    $$M_1 = \begin{bmatrix} 0.4122214708 & 0.5363325363 & 0.0514459929 \\ 0.2119034982 & 0.6806995451 & 0.1073969566 \\ 0.0883024619 & 0.2817188376 & 0.6299787005 \end{bmatrix}, \qquad M_2 = \begin{bmatrix} 0.2104542553 & 0.7936177850 & -0.0040720468 \\ 1.9779984951 & -2.4285922050 & 0.4505937099 \\ 0.0259040371 & 0.7827717662 & -0.8086757660 \end{bmatrix}$$
*   **Porter-Duff Premultiplied Alpha (1984):** Store $(R_\alpha, G_\alpha, B_\alpha, \alpha) = (\alpha R, \alpha G, \alpha B, \alpha)$ so linear spatial filtering/mipmapping interpolates weighted color without bleeding undefined RGB values from $\alpha=0$ transparent pixels.

### 4.4 Array Interleaving & Space-Filling Curves
*   **3D Band/Channel Memory Layouts (`(B, H, W)`):**
    *   **`BSQ` (Band Sequential / `INTERLEAVE=BAND`):** Channel-major `[B][H][W]`; maximizes spatial compression per band and single-band extraction, worst for multi-band pixel spectral vectors.
    *   **`BIL` (Band Interleaved by Line):** `[H][B][W]`; common in pushbroom line-scanner satellite telemetry.
    *   **`BIP` (Band Interleaved by Pixel / `INTERLEAVE=PIXEL`):** `[H][W][B]`; optimizes pixel-vector lookups and SIMD RGB transforms, degrades naive single-band spatial predictors unless stride-aware.
*   **Morton Z-Order Curve (Morton 1966):** Interleaves binary bits of $(x, y)$: $z = \sum_i (x_i 2^{2i} + y_i 2^{2i+1})$. Fast bit-twiddling (`PDEP`/`PEXT`), preserves $2^k \times 2^k$ quadrant locality, but exhibits diagonal jump discontinuities at power-of-two boundaries.
*   **Hilbert Curve (Hilbert 1891):** Continuous recursive U-turn fractal traversal across $2^k \times 2^k$ grids; every step moves to an immediate 4-connected neighbor (eliminating Morton's power-of-two quadrant jumps and giving stronger average locality bounds on smooth 2D grids, though 1D LZ/RLE gains remain workload-dependent and incur higher index-mapping cost).

---

## 5. Open Verification Items

1.  **Floyd & Steinberg (1976) direct SID paper scan URL:** Currently linked via Ulichney (1987) *Digital Halftoning* MIT Press DOI (`10.7551/mitpress/2421.001.0001`). Confirm whether an official SID / IEEE or ACM reprint link exists for the 1976 paper before final Ch 4 bibliography generation.

---

## 6. Candidate Figures & Worked Examples

1.  **Figure 3.1 (`ch04`):** *IEEE-754 `fp32` / `fp16` / `bf16` Bit-Plane Anatomy & Entropy Map* — Stacked bit-index diagram showing sign bit (31), exponent bits (30–23), and mantissa bits (22–0) alongside empirical bit-plane Shannon entropy $H(b_k)$ of a smooth elevation grid vs. turbulent velocity field.
2.  **Figure 3.2 (`ch04`, `ch17`):** *The `NoData = -9999` Wavelet Ringing Disaster* — Side-by-side coastline DEM (`[0, 500]` valid meters + `-9999` ocean mask) compressed with lossy JPEG 2000 9/7 without vs. with valid-mask/LERC separation, using the `example_grid` red/blue/magenta residual colormap.
3.  **Figure 3.3 (`ch04`):** *Row-Major vs. Morton Z-Order vs. Hilbert Curve Traversal* — $8 \times 8$ curve paths + empirical `LZ4` ratio on a 2D smooth gradient linearized along each traversal order.
4.  **Worked Example A (`ch04`, Layer 2):** Bit-level hex & binary dissection of `float32(3.14159)`, `float32(-0.0)`, `float32(1e-40)` (subnormal), and `NaN`, plus byte-shuffle reorganization into 4 separate byte streams.
5.  **Worked Example B (`ch04`, Layer 2):** Exact hand trace of JPEG 2000 `RCT` forward and inverse integer transform on pixel $(R, G, B) = (210, 185, 92)$, showing exact integer recovery and the 9-bit signed $(U, V)$ range expansion.
