# Research Dossier 1.1: Information Theory Foundations

*   **Dossier ID:** `1.1`
*   **Status:** Drafted (Phase 1)
*   **Date:** 2026-12-13
*   **Owner:** `@res-theory`

---

## 1. Scope & Chapters Fed

This dossier establishes the primary mathematical, historical, and algorithmic foundations of information theory as applied to 2D rasters and $N$-dimensional ($N$D) matrices: Hartley's logarithmic measure, Nyquist-Shannon sampling, Shannon's 1948 discrete/differential entropy and Source Coding Theorem, Kraft-McMillan prefix-code bounds, the Asymptotic Equipartition Property (AEP), Kolmogorov/Solomonoff/Chaitin algorithmic complexity and Rissanen's Minimum Description Length (MDL), Shannon's 1959 rate-distortion theory $R(D)$ (Gaussian, Laplacian, and Blahut-Arimoto bounds), high-rate scalar quantization gaps (Gish-Pierce space-filling and entropy-coding offsets), and distributed source coding (Slepian-Wolf lossless and Wyner-Ziv lossy with side information).

**Chapters & Appendices Fed:**
*   **Ch 1** (*Why Compression Works — From Everyday Intuition to Redundancy*): incompressible noise ceiling, redundancy decomposition (statistical, spatial, spectral, temporal).
*   **Ch 2** (*Information Theory from the Ground Up*): full derivation of Hartley, Nyquist-Shannon, $H(X)$, $H(Y|X)$, $I(X;Y)$, $D_{\mathrm{KL}}$, Kraft-McMillan, AEP, Kolmogorov/MDL `[*]`, $R(D)$ `[*]`, Slepian-Wolf / Wyner-Ziv.
*   **Ch 42** (*Approaching Information-Theoretic Limits and Physics-Informed Priors*): gap between practical codecs and $H(X)$ / $R(D)$ / Kolmogorov bounds across scientific corpora.
*   **Appendix A** (*Master Chronological Timeline Table*): verified dates and citations for 1924–1978 theoretical milestones.
*   **Appendix D** (*Mathematical Cheat Sheet & Key Derivations*): canonical equations, constants ($\frac{1}{2}\ln(2\pi e)$, $0.255$ bits/sample Gish-Pierce space-filling gap, $1.53\text{ dB}$ boundary), and derivations.

---

## 2. Key Questions

1.  **Why can no lossless compressor shrink uniformly random noise, and how does the pigeonhole principle formalize this?** (Connects counting $2^n$ bitstrings to Shannon's Source Coding Theorem and Kolmogorov incompressibility.)
2.  **How do discrete entropy $H(X)$, conditional entropy $H(X_t \mid X_{t-1}, \dots)$, and differential entropy $h(X)$ relate to real rasters?** (Why `float32` / `int16` grids have huge marginal entropy $H(X_i)$ yet low conditional entropy $H(X_i \mid \text{neighbors})$, motivating predictors + transforms.)
3.  **What is the exact gap between Shannon's $R(D)$ bound and practical scalar uniform quantization + entropy coding?** (Why scalar quantization incurs the classic $\frac{1}{2}\log_2(\frac{\pi e}{6}) \approx 0.2546\text{ bits/sample}$ or $1.533\text{ dB}$ Gish-Pierce space-filling penalty at high rates, and why vector/transform coding narrows it.)
4.  **How does Nyquist-Shannon sampling connect continuous physical fields (terrain, optics, radio/SAR) to discrete pixel/voxel grids and aliasing distortion?**
5.  **Where do Kolmogorov complexity $K(x)$ and MDL explain phenomena (like procedural CGI, fractals, or neural implicit representations) that Shannon's i.i.d. probabilistic entropy misses?**
6.  **How do Slepian-Wolf and Wyner-Ziv bounds explain multi-band remote sensing, multi-camera arrays, and side-information decoding without joint encoding?**

---

## 3. Primary Sources Catalog

Every primary reference below has been verified for exact title, authorship, publication venue, year, and direct clickable URL or DOI.

### 3.1 Foundational Sampling & Information Measure (1924–1949)

1.  **Nyquist, H. (1924).** "Certain Factors Affecting Telegraph Speed." *Bell System Technical Journal*, Vol. 3, No. 2, pp. 324–346. [doi:10.1002/j.1538-7305.1924.tb01361.x](https://doi.org/10.1002/j.1538-7305.1924.tb01361.x)
2.  **Hartley, R. V. L. (1928).** "Transmission of Information." *Bell System Technical Journal*, Vol. 7, No. 3, pp. 535–563. [doi:10.1002/j.1538-7305.1928.tb01236.x](https://doi.org/10.1002/j.1538-7305.1928.tb01236.x)
3.  **Nyquist, H. (1928).** "Certain Topics in Telegraph Transmission Theory." *Transactions of the American Institute of Electrical Engineers*, Vol. 47, No. 2, pp. 617–644. [doi:10.1109/T-AIEE.1928.5055024](https://doi.org/10.1109/T-AIEE.1928.5055024)
4.  **Shannon, C. E. (1948).** "A Mathematical Theory of Communication" (Parts I–II). *Bell System Technical Journal*, Vol. 27, No. 3, pp. 379–423. [doi:10.1002/j.1538-7305.1948.tb01338.x](https://doi.org/10.1002/j.1538-7305.1948.tb01338.x)
5.  **Shannon, C. E. (1948).** "A Mathematical Theory of Communication" (Parts III–V). *Bell System Technical Journal*, Vol. 27, No. 4, pp. 623–656. [doi:10.1002/j.1538-7305.1948.tb00917.x](https://doi.org/10.1002/j.1538-7305.1948.tb00917.x)
6.  **Shannon, C. E. (1949).** "Communication in the Presence of Noise." *Proceedings of the IRE*, Vol. 37, No. 1, pp. 10–21. [doi:10.1109/JRPROC.1949.232969](https://doi.org/10.1109/JRPROC.1949.232969)

### 3.2 Prefix Codes, Rate-Distortion & Quantization Bounds (1949–1976)

7.  **Kraft, L. G. (1949).** *A Device for Quantizing, Grouping, and Coding Amplitude-Modulated Pulses*. M.S. Thesis, Department of Electrical Engineering, Massachusetts Institute of Technology. [https://hdl.handle.net/1721.1/12390](https://hdl.handle.net/1721.1/12390)
8.  **McMillan, B. (1956).** "Two inequalities implied by unique decipherability." *IRE Transactions on Information Theory*, Vol. 2, No. 4, pp. 115–116. [doi:10.1109/TIT.1956.1056818](https://doi.org/10.1109/TIT.1956.1056818)
9.  **Shannon, C. E. (1959).** "Coding Theorems for a Discrete Source With a Fidelity Criterion." *IRE National Convention Record*, Part 4, pp. 142–163 (reprinted as Ch. 21 in *Claude E. Shannon: Collected Papers*, IEEE Press, 1993). [doi:10.1109/9780470544242.CH21](https://doi.org/10.1109/9780470544242.CH21)
10. **Gish, H., & Pierce, J. N. (1968).** "Asymptotically efficient quantizing." *IEEE Transactions on Information Theory*, Vol. 14, No. 5, pp. 676–683. [doi:10.1109/TIT.1968.1054193](https://doi.org/10.1109/TIT.1968.1054193)
11. **Berger, T. (1971).** *Rate Distortion Theory: A Mathematical Basis for Data Compression*. Prentice-Hall, Englewood Cliffs, NJ (ISBN 978-0-13-753103-5). [https://archive.org/details/ratedistortionth0000berg](https://archive.org/details/ratedistortionth0000berg)
12. **Blahut, R. E. (1972).** "Computation of channel capacity and rate-distortion functions." *IEEE Transactions on Information Theory*, Vol. 18, No. 4, pp. 460–473. [doi:10.1109/TIT.1972.1054855](https://doi.org/10.1109/TIT.1972.1054855)
13. **Slepian, D., & Wolf, J. K. (1973).** "Noiseless coding of correlated information sources." *IEEE Transactions on Information Theory*, Vol. 19, No. 4, pp. 471–480. [doi:10.1109/TIT.1973.1055037](https://doi.org/10.1109/TIT.1973.1055037)
14. **Wyner, A. D., & Ziv, J. (1976).** "The rate-distortion function for source coding with side information at the decoder." *IEEE Transactions on Information Theory*, Vol. 22, No. 1, pp. 1–10. [doi:10.1109/TIT.1976.1055508](https://doi.org/10.1109/TIT.1976.1055508)

### 3.3 Algorithmic Complexity, MDL & Comprehensive Textbooks (1964–2019)

15. **Solomonoff, R. J. (1964).** "A formal theory of inductive inference. Part I." *Information and Control*, Vol. 7, No. 1, pp. 1–22. [doi:10.1016/S0019-9958(64)90223-2](https://doi.org/10.1016/S0019-9958%2864%2990223-2)
16. **Kolmogorov, A. N. (1965 / trans. 1968).** "Three approaches to the quantitative definition of information." *Problemy Peredachi Informatsii*, Vol. 1, No. 1, pp. 3–11 (1965); English translation in *International Journal of Computer Mathematics*, Vol. 2, No. 1–4, pp. 157–168 (1968). [doi:10.1080/00207166808803030](https://doi.org/10.1080/00207166808803030)
17. **Chaitin, G. J. (1966).** "On the Length of Programs for Computing Finite Binary Sequences." *Journal of the ACM*, Vol. 13, No. 4, pp. 547–569. [doi:10.1145/321356.321363](https://doi.org/10.1145/321356.321363)
18. **Rissanen, J. (1978).** "Modeling by shortest data description." *Automatica*, Vol. 14, No. 5, pp. 465–471. [doi:10.1016/0005-1098(78)90005-5](https://doi.org/10.1016/0005-1098%2878%2990005-5)
19. **MacKay, D. J. C. (2003).** *Information Theory, Inference, and Learning Algorithms*. Cambridge University Press (ISBN 978-0-521-64298-9). [https://www.inference.org.uk/mackay/itila/](https://www.inference.org.uk/mackay/itila/)
20. **Cover, T. M., & Thomas, J. A. (2006).** *Elements of Information Theory* (2nd ed.). Wiley-Interscience. [doi:10.1002/047174882X](https://doi.org/10.1002/047174882X)
21. **Li, M., & Vitányi, P. M. B. (2019).** *An Introduction to Kolmogorov Complexity and Its Applications* (4th ed.). Springer. [doi:10.1007/978-3-030-11298-1](https://doi.org/10.1007/978-3-030-11298-1)

---

## 4. Exact Equations, Constants & Bit Layouts

### 4.1 Hartley Measure & Nyquist-Shannon Sampling
*   **Hartley Information (Hartley 1928):** For $n$ symbols chosen uniformly from an alphabet of size $s$:
    $$H_{\text{Hartley}} = n \log_b s = \log_b(s^n)$$
    Base $b=2$ gives **bits** (Shannon 1948, credited to J. W. Tukey); $b=10$ gives **hartleys** (bans); $b=e$ gives **nats**.
*   **Nyquist Rate & Shannon Sampling Reconstruction (Nyquist 1928; Shannon 1949):** A continuous signal $x(t)$ bandlimited to $|f| < B$ Hz is uniquely determined by uniform samples at interval $T_s = \frac{1}{2B}$ (rate $f_s = 2B$ samples/s):
    $$x(t) = \sum_{n=-\infty}^{\infty} x(n T_s)\,\operatorname{sinc}\!\left(\frac{t - n T_s}{T_s}\right), \qquad \operatorname{sinc}(u) \triangleq \frac{\sin(\pi u)}{\pi u}$$
    In 2D rasters with pixel pitch $\Delta x, \Delta y$, the Nyquist spatial frequencies are $f_{x,\text{Nyq}} = \frac{1}{2\Delta x}$ and $f_{y,\text{Nyq}} = \frac{1}{2\Delta y}$ cycles/unit length; un-antialiased content above $f_{\text{Nyq}}$ folds back as aliasing.

### 4.2 Shannon Entropy, Mutual Information & Divergence
*   **Discrete Shannon Entropy (Shannon 1948):** For discrete RV $X \in \mathcal{X}$ with PMF $p(x)$ (with $0\log_2 0 \triangleq 0$):
    $$H(X) = -\sum_{x \in \mathcal{X}} p(x) \log_2 p(x) \quad [\text{bits/symbol}]$$
    Bounded by $0 \le H(X) \le \log_2 |\mathcal{X}|$.
*   **Joint, Conditional & Chain Rule:**
    $$H(X, Y) = -\sum_{x,y} p(x,y) \log_2 p(x,y) = H(X) + H(Y \mid X)$$
    $$H(X_1, \dots, X_n) = \sum_{i=1}^n H(X_i \mid X_1, \dots, X_{i-1}) \le \sum_{i=1}^n H(X_i)$$
    *Compression takeaway:* Conditioning on spatial/spectral neighbors never increases entropy ($H(Y \mid X) \le H(Y)$).
*   **Entropy Rate of a Stationary Stochastic Process:**
    $$\mathcal{H}(\mathcal{X}) = \lim_{n \to \infty} \frac{1}{n} H(X_1, \dots, X_n) = \lim_{n \to \infty} H(X_n \mid X_1, \dots, X_{n-1})$$
*   **Kullback-Leibler (KL) Divergence & Cross-Entropy:** Using wrong code distribution $q(x)$ instead of true $p(x)$ costs exact excess bits $D_{\mathrm{KL}}(p \| q)$:
    $$H(p, q) = -\sum_x p(x)\log_2 q(x) = H(p) + D_{\mathrm{KL}}(p \| q), \qquad D_{\mathrm{KL}}(p \| q) = \sum_x p(x)\log_2 \frac{p(x)}{q(x)} \ge 0$$
*   **Mutual Information:**
    $$I(X; Y) = H(X) - H(X \mid Y) = H(Y) - H(Y \mid X) = D_{\mathrm{KL}}\!\big(p(x,y) \,\|\, p(x)p(y)\big) \ge 0$$
*   **Differential Entropy (Continuous RVs):**
    $$h(X) = -\int_{-\infty}^{\infty} f(x)\log_2 f(x)\,dx$$
    For $X \sim \mathcal{N}(\mu, \sigma^2)$:
    $$h(X) = \frac{1}{2}\log_2(2\pi e \sigma^2) \quad [\text{bits}]$$
    For a uniformly quantized continuous RV $X^\Delta = \lfloor X / \Delta \rceil \Delta$ with small step $\Delta$:
    $$H(X^\Delta) \approx h(X) - \log_2 \Delta$$
    *(Note: differential entropy can be negative, unlike discrete entropy, and depends on scaling: $h(aX) = h(X) + \log_2 |a|$.)*

### 4.3 Kraft-McMillan Inequality & Source Coding Theorem
*   **Kraft-McMillan Inequality (Kraft 1949; McMillan 1956):** Any uniquely decodable (and specifically any prefix-free) $D$-ary code over alphabet $|\mathcal{X}|$ with codeword lengths $\ell_1, \dots, \ell_m$ satisfies:
    $$\sum_{i=1}^{m} D^{-\ell_i} \le 1$$
    Conversely, for any integer lengths $\{\ell_i\}$ satisfying this inequality, a prefix-free code with those exact lengths exists.
*   **Shannon's Source Coding Theorem (1948):** For any uniquely decodable block/prefix code on i.i.d. $X$:
    $$H(X) \le \mathbb{E}[\ell(X)] < H(X) + 1$$
    Over blocks of length $n$: $\frac{H(X_1,\dots,X_n)}{n} \le \frac{\mathbb{E}[L_n]}{n} < \frac{H(X_1,\dots,X_n)}{n} + \frac{1}{n}$.
*   **Asymptotic Equipartition Property (AEP) & Typical Set:** For i.i.d. $X_1,\dots,X_n \sim p(x)$, $-\frac{1}{n}\log_2 p(X_1,\dots,X_n) \xrightarrow{P} H(X)$. The $\epsilon$-typical set $A_\epsilon^{(n)}$ satisfies $|A_\epsilon^{(n)}| \le 2^{n(H(X)+\epsilon)}$ and $\Pr(A_\epsilon^{(n)}) > 1 - \epsilon$ for large $n$.
*   **Pigeonhole Incompressibility Bound:** Among all $2^n$ binary strings of length $n$, at most $\sum_{k=0}^{n-c-1} 2^k = 2^{n-c} - 1$ distinct compressed bitstrings have length $< n - c$. Hence the fraction of $n$-bit strings compressible by **strictly more than** $c$ bits by *any* injective (lossless) code is strictly less than $2^{-c}$ (e.g., $< 2^{-10} \approx 0.098\%$ can shrink by $> 10$ bits, and $< 2^{-9} \approx 0.195\%$ by $\ge 10$ bits).

### 4.4 Algorithmic (Kolmogorov) Complexity & MDL
*   **Prefix Kolmogorov Complexity (Kolmogorov 1965; Chaitin 1966):** Given a universal prefix Turing machine $U$:
    $$K_U(x) = \min_{p:\, U(p)=x} |p|$$
    *Invariance Theorem:* For any two universal machines $U, V$, $|K_U(x) - K_V(x)| \le c_{UV}$ (a constant independent of $x$).
    *Uncomputability:* $K(x)$ is uncomputable (reducible to the Halting Problem), yet upper-bounded by any concrete compressor + decompressor binary!
    *Expected value link:* For computable distribution $p$, $\mathbb{E}_{p}[K(X)] \approx H(X)$ up to a constant depending on $p$'s program length.
*   **Two-Part Minimum Description Length (Rissanen 1978):**
    $$L_{\mathrm{MDL}}(x) = \min_{\theta \in \Theta} \big[ L(\theta) + L(x \mid \theta) \big]$$
    Explains why storing a tiny generator program (e.g., Mandelbrot fractal, procedural shader, or parametric DEM model) beats statistical pixel entropy coding.

### 4.5 Rate-Distortion Theory & High-Rate Quantization Bounds
*   **Rate-Distortion Function (Shannon 1959):** For source $X \sim p(x)$ and distortion $d(x, \hat{x}) \ge 0$:
    $$R(D) = \inf_{p(\hat{x}|x):\, \mathbb{E}[d(X,\hat{X})] \le D} I(X; \hat{X})$$
    $R(D)$ is non-increasing and convex in $D$. Computed numerically for finite alphabets via the **Blahut-Arimoto** alternating minimization algorithm (Blahut 1972).
*   **Gaussian Quadratic Rate-Distortion Bound (Shannon 1959; Cover & Thomas 2006):** For $X \sim \mathcal{N}(0, \sigma^2)$ under MSE distortion $D = \mathbb{E}[(X - \hat{X})^2]$:
    $$R(D) = \begin{cases} \frac{1}{2}\log_2\!\left(\frac{\sigma^2}{D}\right) & \text{for } 0 < D \le \sigma^2 \\ 0 & \text{for } D > \sigma^2 \end{cases} \quad \Longleftrightarrow \quad D(R) = \sigma^2 2^{-2R}$$
    In dB (SQNR): $10\log_{10}(\sigma^2 / D) = 20\log_{10}(2)\, R \approx 6.0206\, R\text{ dB}$.
*   **Gaussian Vector / Colored Source ("Reverse Water-Filling"):** For independent Gaussian components $X_k \sim \mathcal{N}(0, \sigma_k^2)$ ($k=1,\dots,N$):
    $$R(D) = \sum_{k=1}^N \frac{1}{2}\log_2\!\left(\frac{\sigma_k^2}{D_k}\right), \quad D_k = \min(\lambda, \sigma_k^2), \quad \sum_{k=1}^N D_k = D$$
    *(Directly underpins transform coding and JPEG/JP2K/ZFP bit allocation across frequency subbands!)*
*   **Laplacian Magnitude-Error Bound (Berger 1971):** For $f(x) = \frac{\lambda}{2}e^{-\lambda|x|}$ under $L_1$ distortion $D = \mathbb{E}[|X - \hat{X}|]$:
    $$R(D) = \max\!\left(0,\; -\log_2(\lambda D)\right)$$
*   **Shannon Lower Bound (SLB) for Difference Distortion:** For continuous $X$ under MSE:
    $$R(D) \ge h(X) - \frac{1}{2}\log_2(2\pi e D)$$
    At fixed $D$, equality holds iff $X = Z + \mathcal{N}(0, D)$ with $Z$ independent of the Gaussian noise; equality holds across *all* $D > 0$ iff $X$ is Gaussian (and is asymptotically tight as $D \to 0$ for smooth densities).
*   **Gish-Pierce High-Rate Scalar Quantization Gap (Gish & Pierce 1968):** As $D \to 0$ (high rate), optimal entropy-coded scalar quantization (uniform step $\Delta$ with $D \approx \Delta^2 / 12$) achieves rate:
    $$R_{\text{ECSQ}}(D) \approx h(X) - \frac{1}{2}\log_2(12 D) = R_{\mathrm{SLB}}(D) + \frac{1}{2}\log_2\!\left(\frac{\pi e}{6}\right)$$
    $$\text{Space-filling penalty} = \frac{1}{2}\log_2\!\left(\frac{\pi e}{6}\right) \approx 0.2546\text{ bits/sample} \quad (\approx 1.533\text{ dB SNR loss})$$
    High-dimensional vector quantization (or lattice VQ) closes this $0.255\text{ bits/sample}$ / $1.53\text{ dB}$ gap as dimension $d \to \infty$.

### 4.6 Distributed Source Coding (Slepian-Wolf & Wyner-Ziv)
*   **Slepian-Wolf Theorem (1973):** Two correlated lossless sources $(X, Y)$ encoded *independently* (without encoder communication) and decoded *jointly* can achieve any rate pair $(R_X, R_Y)$ satisfying:
    $$R_X \ge H(X \mid Y), \qquad R_Y \ge H(Y \mid X), \qquad R_X + R_Y \ge H(X, Y)$$
    Remarkably, no rate sum penalty is paid relative to joint encoding!
*   **Wyner-Ziv Theorem (1976):** Lossy coding of $X$ when correlated side information $Y$ is available *only at the decoder*. For jointly Gaussian $(X, Y)$ with MSE distortion, $R_{\mathrm{WZ}}(D) = R_{X|Y}(D) = \frac{1}{2}\log_2(\sigma_{X|Y}^2 / D)$ (zero loss relative to encoder also knowing $Y$); for general non-Gaussian sources, $R_{\mathrm{WZ}}(D) \ge R_{X|Y}(D)$.

---

## 5. Open Verification Items

*   None remaining in this dossier. All primary DOIs, publication venues, years, and equations above were verified against published references and `search_web` results.

---

## 6. Candidate Figures & Worked Examples

1.  **Figure 1.1 (`ch02`):** *Incompressibility Pigeonhole Diagram & Typical Set Concentration* — Visualizing $2^n$ bitstrings partitioned into compressible prefix sets ($< 2^{n-c}$) vs. incompressible majority, paired with an empirical plot of `ZSTD` compressed size on `uint8` uniform random noise vs. smooth gradient (`example_grid` panels).
2.  **Figure 1.2 (`ch02`, `ch42`):** *Gaussian $R(D)$ vs. High-Rate Uniform Scalar Quantizer vs. Practical Codecs* — Plotting $R(D) = \frac{1}{2}\log_2(\sigma^2/D)$, the $+0.2546\text{ bpp}$ Gish-Pierce scalar asymptote, and empirical points for `LERC_ZSTD`, `ZFP`, `JPEG XL`, and `HTJ2K` on a 2D correlated Gaussian random field.
3.  **Figure 1.3 (`ch02`):** *Reverse Water-Filling Diagram* — Showing 8 DCT/KLT subband variances $\sigma_k^2$ sliced by water-level $\lambda$, illustrating why zero bits are allocated to subbands below the noise floor.
4.  **Worked Example A (`ch02`, Layer 2):** Hand calculation of $H(X)$, $H(X_i \mid X_{i-1})$, and KL penalty $D_{\mathrm{KL}}(p\|q)$ for a 4-symbol raster (`{0, 1, 2, 3}` with $p = (0.5, 0.25, 0.125, 0.125)$ vs. uniform $q = (0.25, 0.25, 0.25, 0.25)$).
5.  **Worked Example B (`ch02`, Layer 2):** Computing the Nyquist spatial frequency limit on an `example_grid` chirp/zone-plate panel and demonstrating aliasing fold-back at $2\times$ subsampling without prefiltering.
6.  **Worked Example C (`ch02`, Layer 3 `[*]`):** 5-line Python Blahut-Arimoto solver computing $R(D)$ for a discrete 4-level source with quadratic distortion.
