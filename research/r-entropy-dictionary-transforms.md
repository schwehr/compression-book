# Research Dossier 1.4: Entropy Coding, Dictionary/Context Modeling, Predictors & Transforms

*   **Dossier ID:** `1.4`
*   **Status:** Drafted (Phase 1)
*   **Date:** 2026-12-13
*   **Owner:** `@res-theory`

---

## 1. Scope & Chapters Fed

This dossier establishes the primary literature, exact algorithms, constants, and mathematical equations for the core building blocks of the unified 4-stage pipeline (*Preconditioner/Predictor → Transform → Quantizer → Entropy Coder*):
1.  **Entropy Coding:** Canonical Huffman, Golomb & Rice codes, Arithmetic / Range / MQ / CABAC coders, Asymmetric Numeral Systems (`rANS`, `tANS` / FSE).
2.  **Run-Length, Dictionary & Context Modeling:** RLE / PackBits, 1D/2D CCITT T.4/T.6 & JBIG/JBIG2, `LZ77`, `LZSS`, `LZ78`, `LZW`, `LZMA`, `LZ4`, `Zstandard` (`RFC 8878`), Burrows-Wheeler Transform (`BWT`), `PPM`, and context mixing (`PAQ`).
3.  **Spatial/Spectral Predictors & Preconditioners:** PNG `Paeth` (`RFC 2083`), JPEG-LS `MED` (`LOCO-I`), `CALIC` `GAP`, `SZ`/`FPZIP` `Lorenzo` predictor, byte/bit-shuffle, and IEEE-754 XOR predictors (`Gorilla`, `Chimp`, `ALP`).
4.  **Decorrelating Transforms:** DFT/FFT (Cooley-Tukey), `DCT-II` (Ahmed-Natarajan-Rao), second-generation wavelet lifting (`Sweldens`), integer-to-integer `CDF 5/3` and lossy `CDF 9/7` wavelets (`Calderbank-Daubechies-Sweldens-Yeo`), `KLT`/`PCA` (Hotelling), and Multilinear SVD / Tucker decomposition (`De Lathauwer et al.` / `TTHRESH`).

**Chapters & Appendices Fed:**
*   **Ch 6** (*Entropy Coding — Huffman, Golomb-Rice, Arithmetic, and ANS*)
*   **Ch 7** (*Run-Length, Dictionary, and Context-Modeling Compressors*)
*   **Ch 8** (*Decorrelating Predictors and Bit-Level Preconditioners*)
*   **Ch 9** (*Spatial, Spectral, and Multidimensional Transforms*)
*   **Appendix A** (*Master Chronological Timeline*) & **Appendix D** (*Mathematical Cheat Sheet*)

---

## 2. Key Questions

1.  **Why does Huffman coding lose up to $1\text{ bit/symbol}$ on skewed distributions (e.g., $p=0.99$ binary flags), and how do Arithmetic coding and ANS break the integer-bit-per-symbol barrier?**
2.  **How do `rANS` (range-style arithmetic on a single integer state) and `tANS`/`FSE` (table-driven finite-state automaton) achieve arithmetic-like fractional entropy rates at Huffman-like throughput, and why does `rANS` decode in LIFO reverse order?**
3.  **Why do 1D sliding-window dictionary compressors (`LZ77`, `LZ4`, `Zstd`) miss 2D vertical correlation in raw rasters unless preceded by a spatial predictor or byte-shuffle?**
4.  **How do `Paeth`, `MED`, `GAP`, and `Lorenzo` predict smooth surfaces vs. sharp horizontal/vertical edges with zero division?**
5.  **Why do floating-point XOR predictors (`Gorilla`, `Chimp`, `ALP`) exploit leading/trailing zero runs in time-series/scientific floats?**
6.  **How does the wavelet lifting scheme (`CDF 5/3`) achieve exact bit-for-bit integer reversibility without floating-point rounding drift, and why does `KLT` beat `DCT` on hyperspectral bands while `DCT` wins on stationary natural 2D blocks?**

---

## 3. Primary Sources Catalog

### 3.1 Entropy Coding (Huffman, Golomb-Rice, Arithmetic, ANS)

1.  **Huffman, D. A. (1952).** "A Method for the Construction of Minimum-Redundancy Codes." *Proceedings of the IRE*, Vol. 40, No. 9, pp. 1098–1101. [doi:10.1109/JRPROC.1952.273898](https://doi.org/10.1109/JRPROC.1952.273898)
2.  **Golomb, S. W. (1966).** "Run-length encodings." *IEEE Transactions on Information Theory*, Vol. 12, No. 3, pp. 399–401. [doi:10.1109/TIT.1966.1053907](https://doi.org/10.1109/TIT.1966.1053907)
3.  **Rice, R. F., & Plaunt, J. R. (1971).** "Adaptive Variable-Length Coding for Efficient Compression of Spacecraft Television Data." *IEEE Transactions on Communication Technology*, Vol. 19, No. 6, pp. 889–897. [doi:10.1109/TCOM.1971.1090789](https://doi.org/10.1109/TCOM.1971.1090789)
4.  **Rissanen, J., & Langdon, G. G. (1979).** "Arithmetic Coding." *IBM Journal of Research and Development*, Vol. 23, No. 2, pp. 149–162. [doi:10.1147/rd.232.0149](https://doi.org/10.1147/rd.232.0149)
5.  **Witten, I. H., Neal, R. M., & Cleary, J. G. (1987).** "Arithmetic coding for data compression." *Communications of the ACM*, Vol. 30, No. 6, pp. 520–540. [doi:10.1145/214762.214771](https://doi.org/10.1145/214762.214771)
6.  **Marpe, D., Schwarz, H., & Wiegand, T. (2003).** "Context-based adaptive binary arithmetic coding in the H.264/AVC video compression standard." *IEEE Transactions on Circuits and Systems for Video Technology*, Vol. 13, No. 7, pp. 620–636. [doi:10.1109/TCSVT.2003.815173](https://doi.org/10.1109/TCSVT.2003.815173)
7.  **Duda, J. (2013).** "Asymmetric numeral systems: entropy coding combining speed of Huffman coding with compression rate of arithmetic coding." *arXiv:1311.2540*. [https://arxiv.org/abs/1311.2540](https://arxiv.org/abs/1311.2540)
8.  **Giesen, F. (2014).** `ryg_rans`: Public-domain interleaved rANS reference implementations. [https://github.com/rygorous/ryg_rans](https://github.com/rygorous/ryg_rans)

### 3.2 Run-Length, Dictionary & Context Modeling

9.  **ITU-T (1993 / 1988).** *Rec. T.4 (Group 3 Fax)* & *Rec. T.6 (Group 4 Fax MMR)*. [https://www.itu.int/rec/T-REC-T.4/en](https://www.itu.int/rec/T-REC-T.4/en) | [https://www.itu.int/rec/T-REC-T.6/en](https://www.itu.int/rec/T-REC-T.6/en)
10. **ITU-T / ISO/IEC (1993 / 2000).** *Rec. T.82 (JBIG1)* & *Rec. T.88 (JBIG2)*. [https://www.itu.int/rec/T-REC-T.82/en](https://www.itu.int/rec/T-REC-T.82/en) | [https://www.itu.int/rec/T-REC-T.88/en](https://www.itu.int/rec/T-REC-T.88/en)
11. **Ziv, J., & Lempel, A. (1977).** "A Universal Algorithm for Sequential Data Compression" (`LZ77`). *IEEE Transactions on Information Theory*, Vol. 23, No. 3, pp. 337–343. [doi:10.1109/TIT.1977.1055714](https://doi.org/10.1109/TIT.1977.1055714)
12. **Ziv, J., & Lempel, A. (1978).** "Compression of Individual Sequences via Variable-Rate Coding" (`LZ78`). *IEEE Transactions on Information Theory*, Vol. 24, No. 5, pp. 530–536. [doi:10.1109/TIT.1978.1055934](https://doi.org/10.1109/TIT.1978.1055934)
13. **Storer, J. A., & Szymanski, T. G. (1982).** "Data compression via textual substitution" (`LZSS`). *Journal of the ACM*, Vol. 29, No. 4, pp. 928–951. [doi:10.1145/322344.322346](https://doi.org/10.1145/322344.322346)
14. **Welch, T. A. (1984).** "A Technique for High-Performance Data Compression" (`LZW`). *Computer*, Vol. 17, No. 6, pp. 8–19. [doi:10.1109/MC.1984.1659158](https://doi.org/10.1109/MC.1984.1659158)
15. **Cleary, J. G., & Witten, I. H. (1984).** "Data Compression Using Adaptive Coding and Partial String Matching" (`PPM`). *IEEE Transactions on Communications*, Vol. 32, No. 4, pp. 396–402. [doi:10.1109/TCOM.1984.1096090](https://doi.org/10.1109/TCOM.1984.1096090)
16. **Burrows, M., & Wheeler, D. J. (1994).** *A Block-Sorting Lossless Data Compression Algorithm* (`BWT`). Digital Equipment Corporation Systems Research Center Report 124. [http://www.bitsavers.org/pdf/dec/tech_reports/SRC-RR-124.pdf](http://www.bitsavers.org/pdf/dec/tech_reports/SRC-RR-124.pdf)
17. **Mahoney, M. V. (2005).** "Adaptive Weighing of Context Models for Lossless Data Compression" (`PAQ`). Florida Institute of Technology Technical Report CS-2005-16. [https://mattmahoney.net/dc/paq.html](https://mattmahoney.net/dc/paq.html)
18. **Pavlov, I.** *LZMA SDK (Lempel-Ziv-Markov chain Algorithm)*. [https://www.7-zip.org/sdk.html](https://www.7-zip.org/sdk.html)
19. **Collet, Y., & Kucherawy, M. (2021).** *RFC 8878: Zstandard Compression and the 'application/zstd' Media Type* & upstream repositories (`zstd`, `lz4`). [https://www.rfc-editor.org/info/rfc8878/](https://www.rfc-editor.org/info/rfc8878/) | [https://github.com/facebook/zstd](https://github.com/facebook/zstd) | [https://github.com/lz4/lz4](https://github.com/lz4/lz4)

### 3.3 Spatial Predictors & Floating-Point Preconditioners

20. **Boutell, T., et al. (1997).** *RFC 2083: PNG (Portable Network Graphics) Specification Version 1.0* (Filter types 0–4 including `Paeth`). [https://www.rfc-editor.org/info/rfc2083/](https://www.rfc-editor.org/info/rfc2083/)
21. **Wu, X., & Memon, N. (1997).** "Context-based, adaptive, lossless image coding" (`CALIC` / `GAP`). *IEEE Transactions on Communications*, Vol. 45, No. 4, pp. 437–444. [doi:10.1109/26.585919](https://doi.org/10.1109/26.585919)
22. **Weinberger, M. J., Seroussi, G., & Sapiro, G. (2000).** "The LOCO-I lossless image compression algorithm: principles and standardization into JPEG-LS" (`MED`). *IEEE Transactions on Image Processing*, Vol. 9, No. 8, pp. 1309–1324. [doi:10.1109/83.855427](https://doi.org/10.1109/83.855427)
23. **Ibarria, L., Lindstrom, P., Rossignac, J., & Szymczak, A. (2003).** "Out-of-Core Compression and Decompression of Large n-Dimensional Scalar Fields" (`Lorenzo` predictor). *Computer Graphics Forum*, Vol. 22, No. 3, pp. 343–348. [doi:10.1111/1467-8659.00681](https://doi.org/10.1111/1467-8659.00681)
24. **Pelkonen, T., Franklin, S., Teller, J., Cavallaro, P., Huang, Q., Meza, J., & Veeraraghavan, K. (2015).** "Gorilla: A Fast, Scalable, In-Memory Time Series Database." *PVLDB*, Vol. 8, No. 12, pp. 1816–1827. [doi:10.14778/2824032.2824078](https://doi.org/10.14778/2824032.2824078)
25. **Liakos, P., Papakonstantinopoulou, K., & Kotidis, Y. (2022).** "Chimp: efficient lossless floating point compression for time series databases." *PVLDB*, Vol. 15, No. 11, pp. 3058–3070. [doi:10.14778/3551793.3551852](https://doi.org/10.14778/3551793.3551852)
26. **Afroozeh, A., Kuffo, L., & Boncz, P. (2023).** "ALP: Adaptive Lossless floating-Point Compression." *Proceedings of the ACM on Management of Data*, Vol. 1, No. 4, Article 230 (Dec. 2023; presented at SIGMOD 2024). [doi:10.1145/3626717](https://doi.org/10.1145/3626717)

### 3.4 Spatial, Spectral & Tensor Transforms

27. **Hotelling, H. (1933).** "Analysis of a complex of statistical variables into principal components." *Journal of Educational Psychology*, Vol. 24, No. 6, pp. 417–441 & No. 7, pp. 498–520. [doi:10.1037/h0071325](https://doi.org/10.1037/h0071325) | [doi:10.1037/h0070888](https://doi.org/10.1037/h0070888)
28. **Cooley, J. W., & Tukey, J. W. (1965).** "An algorithm for the machine calculation of complex Fourier series." *Mathematics of Computation*, Vol. 19, No. 90, pp. 297–301. [doi:10.1090/S0025-5718-1965-0178586-1](https://doi.org/10.1090/S0025-5718-1965-0178586-1)
29. **Ahmed, N., Natarajan, T., & Rao, K. R. (1974).** "Discrete Cosine Transform." *IEEE Transactions on Computers*, Vol. C-23, No. 1, pp. 90–93. [doi:10.1109/T-C.1974.223784](https://doi.org/10.1109/T-C.1974.223784)
30. **Sweldens, W. (1998).** "The Lifting Scheme: A Construction of Second Generation Wavelets." *SIAM Journal on Mathematical Analysis*, Vol. 29, No. 2, pp. 511–546. [doi:10.1137/S0036141095289051](https://doi.org/10.1137/S0036141095289051)
31. **Calderbank, A. R., Daubechies, I., Sweldens, W., & Yeo, B.-L. (1998).** "Wavelet Transforms That Map Integers to Integers." *Applied and Computational Harmonic Analysis*, Vol. 5, No. 3, pp. 332–369. [doi:10.1006/acha.1997.0238](https://doi.org/10.1006/acha.1997.0238)
32. **De Lathauwer, L., De Moor, B., & Vandewalle, J. (2000).** "A Multilinear Singular Value Decomposition." *SIAM Journal on Matrix Analysis and Applications*, Vol. 21, No. 4, pp. 1253–1278. [doi:10.1137/S0895479896305696](https://doi.org/10.1137/S0895479896305696)

---

## 4. Exact Equations, Constants & Bit Layouts

### 4.1 Entropy Coders
*   **Golomb-Rice Coding ($M = 2^k$, Golomb 1966; Rice 1971):** Optimal for geometric / two-sided Laplacian residuals mapped to non-negative integers via zigzag mapping $n = \begin{cases} 2r, & r \ge 0 \\ -2r - 1, & r < 0 \end{cases}$.
    *   Quotient $q = \lfloor n / 2^k \rfloor = n \gg k$, coded in unary ($q$ ones + `0`, or $q$ zeros + `1` depending on convention);
    *   Remainder $r_k = n \bmod 2^k = n \mathbin{\&} (2^k - 1)$, coded in $k$ raw binary bits.
*   **Range / Arithmetic Coding (Rissanen & Langdon 1979; Witten et al. 1987):** Maintains interval $[L, L + R)$ representing cumulative probability. On symbol $s$ with scaled frequency $[C_s, C_s + F_s)$ over total $M = 2^P$:
    $$L' = L + \left\lfloor \frac{R \cdot C_s}{M} \right\rfloor, \qquad R' = \left\lfloor \frac{R \cdot F_s}{M} \right\rfloor$$
    Outputs top bytes/bits whenever $L$ and $L+R$ share MSB prefixes (or via carryless range renormalization).
*   **rANS State Transition (Duda 2013):** With probability denominator $M = 2^P$, symbol frequency $F_s$, cumulative frequency $C_s$, and integer state $x \in [L, bL)$ (e.g., $b = 2^8$ or $2^{16}$, $L = 2^{16}$):
    *   *Encode:* While $x \ge (x_{\max} \text{ for } s) = (b L / M) \cdot F_s$, emit $x \bmod b$ and set $x \leftarrow \lfloor x / b \rfloor$; then update:
        $$C(x, s) = \left\lfloor \frac{x}{F_s} \right\rfloor M + C_s + (x \bmod F_s)$$
    *   *Decode (in reverse / LIFO order!):* Let $r = x \bmod M$; look up symbol $s$ with $C_s \le r < C_s + F_s$; update:
        $$x' = F_s \left\lfloor \frac{x}{M} \right\rfloor + (r - C_s)$$
        While $x' < L$, read next byte/word $w$ and set $x' \leftarrow x' \cdot b + w$.
    *   **tANS / FSE (Collet RFC 8878):** Precomputes the exact transitions $(x, s) \to x'$ into a finite-state lookup table of size $M = 2^{R}$, where `RFC 8878` §4.1 bounds `Accuracy_Log` $R \in [5, 9]$ for Literals Length and Match Length, $[5, 8]$ for Offsets, and $[5, 6]$ for FSE-compressed Huffman weights (note: `11` is the maximum *Huffman code bit length*, not FSE `Accuracy_Log`), eliminating all runtime integer divisions.

### 4.2 Spatial & Floating-Point Predictors
Given first-ring causal neighbors $A = x[r, c-1]$ (left/$W$), $B = x[r-1, c]$ (above/$N$), $C = x[r-1, c-1]$ (above-left/$NW$), $D = x[r-1, c+1]$ (above-right/$NE$), and second-ring causal neighbors $WW = x[r, c-2]$, $NN = x[r-2, c]$, $NNE = x[r-2, c+1]$:
*   **PNG Filter Types (RFC 2083, byte-wise mod 256):**
    *   `0`: None; `1`: Sub ($x - A$); `2`: Up ($x - B$); `3`: Average ($x - \lfloor(A+B)/2\rfloor$);
    *   `4`: **Paeth**: let $p = A + B - C$; pick $\arg\min_{v \in \{A, B, C\}} |p - v|$ (tie-break order: $A$, then $B$, then $C$).
*   **JPEG-LS `MED` (Median Edge Detector, Weinberger et al. 2000):**
    $$\hat{x}_{\mathrm{MED}} = \begin{cases} \min(A, B), & C \ge \max(A, B) \\ \max(A, B), & C \le \min(A, B) \\ A + B - C, & \text{otherwise} \end{cases}$$
*   **CALIC `GAP` (Gradient-Adjusted Predictor, Wu & Memon 1997):** Uses horizontal/vertical gradients $d_h = |A - WW| + |B - C| + |D - B|$ and $d_v = |A - C| + |B - NN| + |D - NNE|$ to switch smoothly across thresholds $\pm 80, \pm 32, \pm 8$ between sharp-edge selection and blended planar prediction.
*   **$d$-Dimensional `Lorenzo` Predictor (Ibarria et al. 2003):** Alternating inclusion-exclusion over the $2^d - 1$ already-decoded cube corners:
    *   2D: $\hat{x}[r,c] = A + B - C$
    *   3D: $\hat{x}[i,j,k] = x_{i-1,j,k} + x_{i,j-1,k} + x_{i,j,k-1} - x_{i-1,j-1,k} - x_{i-1,j,k-1} - x_{i,j-1,k-1} + x_{i-1,j-1,k-1}$
    *(Zero residual on any polynomial of total degree $< d$ and any additively separable function $\sum_i g_i(x_i)$, since the residual is the mixed difference $\Delta_1 \cdots \Delta_d f$; cross-product terms such as $x_1 x_2 \cdots x_d$ yield nonzero constant residual $1$.)*

### 4.3 Transforms (DCT & Wavelet Lifting)
*   **1D Orthonormal DCT-II (Ahmed, Natarajan, Rao 1974):** For $N$ samples $x_0, \dots, x_{N-1}$:
    $$X_k = \sqrt{\frac{2}{N}}\, c_k \sum_{n=0}^{N-1} x_n \cos\!\left[\frac{\pi (2n + 1) k}{2N}\right], \qquad c_k = \begin{cases} \frac{1}{\sqrt{2}}, & k = 0 \\ 1, & k > 0 \end{cases}$$
*   **CDF 5/3 Reversible Integer Lifting (JPEG 2000 Lossless, Calderbank et al. 1998):** Split into even $s_i^{(0)} = x_{2i}$ and odd $d_i^{(0)} = x_{2i+1}$:
    $$d_i = d_i^{(0)} - \left\lfloor \frac{s_i^{(0)} + s_{i+1}^{(0)}}{2} \right\rfloor, \qquad s_i = s_i^{(0)} + \left\lfloor \frac{d_{i-1} + d_i + 2}{4} \right\rfloor$$
    Exact integer inverse requires reversing operations in opposite order (no rounding drift!).
*   **CDF 9/7 Irreversible Lifting Constants (ISO/IEC 15444-1, JPEG 2000 Lossy):** Four lifting steps + scaling $K$:
    $$\alpha = -1.586134342059924, \quad \beta = -0.052980118572961, \quad \gamma = 0.882911075530934, \quad \delta = 0.443506852043971$$
    $$K = 1.230174104914001 \quad (\text{lowpass scaled by } 1/K,\; \text{highpass by } K)$$
*   **Tucker / HOSVD (De Lathauwer et al. 2000):** Factorizes a $d$-order tensor $\mathcal{A} \in \mathbb{R}^{I_1 \times \dots \times I_d}$ into a core tensor $\mathcal{G}$ and orthogonal factor matrices $U^{(n)}$: $\mathcal{A} = \mathcal{G} \times_1 U^{(1)} \times_2 \dots \times_d U^{(d)}$, where $U^{(n)}$ comes from the SVD of the mode-$n$ matricization $\mathbf{A}_{(n)}$.

---

## 5. Open Verification Items

*   None remaining in this dossier. All primary DOIs, RFCs, ITU recommendations, and GitHub/technical report URLs above were verified.

---

## 6. Candidate Figures & Worked Examples

1.  **Figure 4.1 (`ch06`):** *Huffman vs. Arithmetic Interval Narrowing vs. rANS State Trajectory* — Tracing symbol stream `"ABAC"` through all three coders side by side, highlighting integer-bit rounding vs. continuous interval vs. single-integer state + reverse decoding.
2.  **Figure 4.2 (`ch08`):** *Residual Histograms on `example_grid` Terrain & Edges* — Comparing raw `int16` elevation histogram vs. `Left`, `Paeth`, `MED`, and `3D Lorenzo` residuals, annotated with zero-order Shannon entropy drop.
3.  **Figure 4.3 (`ch09`):** *2D 8×8 DCT-II Basis Grid vs. CDF 5/3 & 9/7 Wavelet Lifting Factor Graph* — Showing energy compaction on Sentinel-2 13-band spectral cubes (`DCT` vs. `KLT`).
4.  **Worked Example A (`ch06`, Layer 2):** Exact hand encode/decode of `"ABAC"` in Golomb-Rice ($k=2$), canonical Huffman, and 16-bit `rANS` ($M=8$).
5.  **Worked Example B (`ch09`, Layer 2):** 8-sample integer `CDF 5/3` forward and inverse lifting table proving exact bit-for-bit reversibility by hand.
