# Research Dossier 1.2: Analog Compression & Pre-Digital Bandwidth Reduction

*   **Dossier ID:** `1.2`
*   **Status:** Drafted (Phase 1)
*   **Date:** 2026-12-13
*   **Owner:** `@res-theory`

---

## 1. Scope & Chapters Fed

This dossier establishes the historical and physical continuity between pre-digital / analog bandwidth-reduction techniques and modern digital compression: variable-length telegraphy (Morse/Vail and Baudot), optical halftoning and film grain, microphotography/microform storage, analog electromechanical and Group 1/2 facsimile (Bain, CCITT T.2/T.3), analog broadcast television bandwidth reduction (NTSC/PAL/SECAM 2:1 interlace, YIQ/YUV chroma bandwidth slicing, sub-Nyquist HDTV via NHK MUSE and European HD-MAC), nonlinear instantaneous and syllabic companding ($\mu$-law, A-law, Dolby NR), radar chirp pulse compression, optical Fourier spatial filtering (Abbe, VanderLugt), and the analog-to-digital bridge of compressed sensing and single-pixel imaging.

**Chapters & Appendices Fed:**
*   **Ch 3** (*Analog Compression and Pre-Digital Bandwidth Reduction*): entire chapter backbone, equations, and historical continuity.
*   **Appendix A** (*Master Chronological Timeline Table*): verified dates, patent IDs, and standard links from 1838–2008.
*   **Appendix D** (*Mathematical Cheat Sheet & Key Derivations*): $\mu$-law/A-law companding curves, YIQ/YUV matrices, chirp time-bandwidth product $TB$, and compressed sensing $\ell_1$ formulation.

---

## 2. Key Questions

1.  **How did Samuel Morse and Alfred Vail discover empirical entropy coding a century before Shannon?** (Assigning shortest dot/dash patterns to `E`, `T`, `A` using letter frequencies from Philadelphia type-case counts.)
2.  **Why is optical halftoning a spatial lossy-quantization + low-pass HVS perceptual coder?** (Trading spatial resolution for tonal dynamic range on 1-bit ink-on-paper media.)
3.  **How did NTSC, PAL, and SECAM achieve ~3:1 analog video bandwidth reduction (editorial estimate: $3 \times 4.2\text{ MHz} \to 4.2\text{ MHz}$ baseband, plus 2:1 interlace) without digital memory?** (2:1 spatial-temporal interlace, psychophysical YIQ/YUV luminance-chroma separation, frequency interleaving of color subcarrier at odd multiples of half line frequency, and asymmetric Q/I vestigial bandwidth.)
4.  **How did MUSE and HD-MAC squeeze ~30 MHz HDTV into ~8–12 MHz broadcast channels using purely analog/hybrid sub-Nyquist sampling?** (Quincunx/dot-interlace offset sampling across 4 fields + motion-adaptive temporal interpolation.)
5.  **How do $\mu$-law / A-law companding and Dolby NR reduce quantization noise / tape hiss using logarithmic dynamic-range warping?**
6.  **How do radar chirp pulse compression and Abbe/VanderLugt $4f$ optical spatial filtering perform linear transforms (matched filtering and 2D spatial Fourier transforms) natively in analog physics?**
7.  **How does compressed sensing invert the traditional "sample densely, then compress and discard" pipeline by acquiring compressed random projections directly in the analog sensor?**

---

## 3. Primary Sources Catalog

Every primary reference below carries a verified clickable URL, DOI, or patent link.

### 3.1 Telegraphy, Halftoning, Microform & Analog Facsimile (1840–1988)

1.  **Morse, S. F. B. (1840).** *Improvement in the Mode of Communicating Information by Signals by the Application of Electro-Magnetism* (U.S. Patent No. 1,647, granted June 20, 1840). [https://patents.google.com/patent/US1647A/en](https://patents.google.com/patent/US1647A/en)
2.  **ITU-R (2009).** *Recommendation ITU-R M.1677-1: International Morse Code* (codifying dot/dash timing ratios and character table). [https://www.itu.int/rec/R-REC-M.1677/en](https://www.itu.int/rec/R-REC-M.1677/en)
3.  **Bain, A. (1843 / 1848).** *Improvement in Copying Surfaces by Electricity* (U.S. Patent No. 5,957, issued December 5, 1848, corresponding to British Patent No. 9,745 of May 27, 1843). [https://patents.google.com/patent/US5957A/en](https://patents.google.com/patent/US5957A/en)
4.  **Dagron, R. (1859 / 1871).** French Patent No. 23,115 (June 21, 1859, microphotography / Stanhope viewer; INPI 19th-century French patent archive: [bases-brevets19e.inpi.fr](https://bases-brevets19e.inpi.fr/)) & Dagron, R. (1871), *La Poste par Pigeons Voyageurs: Souvenir du Siège de Paris* (Tours/Bordeaux: microform pigeon-post reduction). [https://www.gutenberg.org/ebooks/19588](https://www.gutenberg.org/ebooks/19588)
5.  **Ives, F. E. (1881).** *Method of Producing Impressions in Line or Stipple from Photographic Negatives* (U.S. Patent No. 237,664, granted February 8, 1881). [https://patents.google.com/patent/US237664A/en](https://patents.google.com/patent/US237664A/en)
6.  **Ives, F. E. (1881).** *Method of Producing Impressions in Line or Stipple from Photographic Negatives* (U.S. Patent No. 245,501, granted August 9, 1881). [https://patents.google.com/patent/US245501A/en](https://patents.google.com/patent/US245501A/en)
7.  **ITU-T (1988 [orig. 1968]).** *Recommendation T.2: Standardization of Group 1 Facsimile Apparatus for Document Transmission*. [https://www.itu.int/rec/T-REC-T.2/en](https://www.itu.int/rec/T-REC-T.2/en)
8.  **ITU-T (1988 [orig. 1976]).** *Recommendation T.3: Standardization of Group 2 Facsimile Apparatus for Document Transmission* (AM/PM-VSB 3-min page). [https://www.itu.int/rec/T-REC-T.3/en](https://www.itu.int/rec/T-REC-T.3/en)

### 3.2 Analog Television & Sub-Nyquist HDTV (1953–1998)

9.  **ITU-R (1998).** *Recommendation ITU-R BT.470-6: Conventional Analogue Television Systems* (NTSC System M, PAL Systems B/G/I, SECAM Systems L/K). [https://www.itu.int/rec/R-REC-BT.470/en](https://www.itu.int/rec/R-REC-BT.470/en)
10. **ITU-R (2005).** *Recommendation ITU-R BT.1700: Characteristics of Composite Video Signals for Conventional Analogue Television Systems*. [https://www.itu.int/rec/R-REC-BT.1700/en](https://www.itu.int/rec/R-REC-BT.1700/en)
11. **Ninomiya, Y., Ohtsuka, Y., Izumi, Y., Gohshi, S., & Iwadate, Y. (1987).** "An HDTV Broadcasting System Utilizing a Bandwidth Compression Technique-MUSE." *IEEE Transactions on Broadcasting*, Vol. BC-33, No. 4, pp. 130–160. [doi:10.1109/TBC.1987.266648](https://doi.org/10.1109/TBC.1987.266648)
12. **Haghiri, M. R., Vreeswijk, F. W. P., & Carey-Smith, C. M. (1990).** "HDMAC Coding for MAC Compatible Broadcasting of HDTV Signals." *IEEE Transactions on Broadcasting*, Vol. 36, No. 4, pp. 284–288. [doi:10.1109/11.64479](https://doi.org/10.1109/11.64479)

### 3.3 Nonlinear Companding & Noise Reduction (1957–1974)

13. **Smith, B. M. (1957).** "Instantaneous Companding of Quantized Signals." *Bell System Technical Journal*, Vol. 36, No. 3, pp. 653–709. [doi:10.1002/j.1538-7305.1957.tb03858.x](https://doi.org/10.1002/j.1538-7305.1957.tb03858.x)
14. **ITU-T (1988 [orig. 1972]).** *Recommendation G.711: Pulse Code Modulation (PCM) of Voice Frequencies* ($\mu$-law and A-law companding). [https://www.itu.int/rec/T-REC-G.711/en](https://www.itu.int/rec/T-REC-G.711/en)
15. **Dolby, R. M. (1967).** "An Audio Noise Reduction System." *Journal of the Audio Engineering Society*, Vol. 15, No. 4, pp. 383–388. [https://www.aes.org/e-lib/browse.cfm?elib=1083](https://www.aes.org/e-lib/browse.cfm?elib=1083)
16. **Dolby, R. M. (1971).** *Signal Compressors and Expanders* (U.S. Patent No. 3,631,365, granted Dec. 28, 1971). [https://patents.google.com/patent/US3631365A/en](https://patents.google.com/patent/US3631365A/en)
17. **Dolby, R. M. (1974).** *Noise Reduction Systems* (U.S. Patent No. 3,846,719, granted Nov. 5, 1974). [https://patents.google.com/patent/US3846719A/en](https://patents.google.com/patent/US3846719A/en)

### 3.4 Chirp Radar, Fourier Optics & Compressed Sensing (1873–2008)

18. **Abbe, E. (1873).** "Beiträge zur Theorie des Mikroskops und der mikroskopischen Wahrnehmung." *Archiv für mikroskopische Anatomie*, Vol. 9, pp. 413–468. [doi:10.1007/BF02956173](https://doi.org/10.1007/BF02956173)
19. **Woodward, P. M. (1953 / 1964).** *Probability and Information Theory, with Applications to Radar* (2nd ed., Pergamon Press). [doi:10.1016/C2013-0-05390-X](https://doi.org/10.1016/C2013-0-05390-X)
20. **Klauder, J. R., Price, A. C., Darlington, S., & Albersheim, W. J. (1960).** "The Theory and Design of Chirp Radars." *Bell System Technical Journal*, Vol. 39, No. 4, pp. 745–808. [doi:10.1002/j.1538-7305.1960.tb03942.x](https://doi.org/10.1002/j.1538-7305.1960.tb03942.x)
21. **VanderLugt, A. (1964).** "Signal Detection by Complex Spatial Filtering." *IEEE Transactions on Information Theory*, Vol. 10, No. 2, pp. 139–145. [doi:10.1109/TIT.1964.1053650](https://doi.org/10.1109/TIT.1964.1053650)
22. **Goodman, J. W. (2005 / 2017).** *Introduction to Fourier Optics* (3rd/4th ed.). [https://books.google.com/books/about/Introduction_to_Fourier_Optics.html?id=jMcsmwEACAAJ](https://books.google.com/books/about/Introduction_to_Fourier_Optics.html?id=jMcsmwEACAAJ)
23. **Candès, E. J., Romberg, J., & Tao, T. (2006).** "Robust Uncertainty Principles: Exact Signal Reconstruction from Highly Incomplete Frequency Information." *IEEE Transactions on Information Theory*, Vol. 52, No. 2, pp. 489–509. [doi:10.1109/TIT.2005.862083](https://doi.org/10.1109/TIT.2005.862083)
24. **Donoho, D. L. (2006).** "Compressed Sensing." *IEEE Transactions on Information Theory*, Vol. 52, No. 4, pp. 1289–1306. [doi:10.1109/TIT.2006.871582](https://doi.org/10.1109/TIT.2006.871582)
25. **Duarte, M. F., Davenport, M. A., Takhar, D., Laska, J. N., Sun, T., Kelly, K. F., & Baraniuk, R. G. (2008).** "Single-Pixel Imaging via Compressive Sampling." *IEEE Signal Processing Magazine*, Vol. 25, No. 2, pp. 83–91. [doi:10.1109/MSP.2007.914730](https://doi.org/10.1109/MSP.2007.914730)
26. **Candès, E. J. (2008).** "The restricted isometry property and its implications for compressed sensing." *Comptes Rendus Mathematique*, Vol. 346, No. 9–10, pp. 589–592. [doi:10.1016/j.crma.2008.03.014](https://doi.org/10.1016/j.crma.2008.03.014)

---

## 4. Exact Equations, Constants & Bit Layouts

### 4.1 Morse Code Timing Rules (ITU-R M.1677-1)
*   **Timing unit:** 1 dot = $1\tau$; 1 dash = $3\tau$.
*   **Inter-element gap (within character):** $1\tau$.
*   **Inter-character gap:** $3\tau$.
*   **Inter-word gap:** $7\tau$.
*   *Information-theoretic note:* Not prefix-free at the dot/dash symbol level without explicit $3\tau$ pauses (ternary code: dot, dash, delimiter); most frequent English letter `E` = `.` ($1\tau$), `T` = `-` ($3\tau$), `A` = `.-` ($5\tau$), vs. `Q` = `--.-` ($13\tau$).

### 4.2 Analog Broadcast Television (ITU-R BT.470 / BT.1700 & MUSE)
*   **NTSC System M (6 MHz RF channel, 4.2 MHz video baseband):**
    *   Lines/frame: $525$ ($486$ active), 2:1 interlace, field rate $59.94\text{ Hz}$ ($60 / 1.001$), line rate $f_H = 15{,}734.26\text{ Hz}$.
    *   Color subcarrier: $f_{\mathrm{sc}} = \frac{455}{2} f_H \approx 3.579545\text{ MHz}$ (odd half-line offset interleaves chroma harmonics cleanly between luma line harmonics).
    *   **NTSC YIQ Matrix** (gamma-corrected $R', G', B' \in [0, 1]$):
        $$\begin{bmatrix} Y' \\ I \\ Q \end{bmatrix} = \begin{bmatrix} 0.299 & 0.587 & 0.114 \\ 0.5959 & -0.2746 & -0.3213 \\ 0.2115 & -0.5227 & 0.3112 \end{bmatrix} \begin{bmatrix} R' \\ G' \\ B' \end{bmatrix}$$
    *   *Bandwidth allocation:* $Y' \approx 4.2\text{ MHz}$, $I \approx 1.3\text{ MHz}$ (orange–cyan axis, higher HVS acuity), $Q \approx 0.4\text{–}0.6\text{ MHz}$ (purple–green axis). Editorial composite bandwidth estimate: $3 \times 4.2\text{ MHz} = 12.6\text{ MHz} \to 4.2\text{ MHz}$ ($3\times$) plus $2:1$ interlace ($2\times$ spatial-temporal).
*   **PAL System B/G (625 lines, 25 Hz frame / 50 Hz field):** $f_{\mathrm{sc}} = 4.43361875\text{ MHz}$, $U = 0.492(B'-Y')$, $V = 0.877(R'-Y')$, alternating $V$-phase by $180^\circ$ every line to cancel hue errors.
*   **NHK MUSE (Ninomiya et al. 1987):** Compresses $1125$-line HDTV ($\sim 30\text{ MHz}$ uncompressed baseband) into **$8.1\text{ MHz}$** baseband for $27\text{ MHz}$ FM satellite transponder via **4-field sub-Nyquist offset sampling** (2:1 spatial quincunx $\times$ 2:1 frame-offset) + motion vector compensation + Time-Compressed Integration (TCI) chroma multiplexing.

### 4.3 Logarithmic Companding (ITU-T G.711 & Smith 1957)
For normalized input $x \in [-1, 1]$:
*   **$\mu$-law ($\mu = 255$):**
    $$F_\mu(x) = \operatorname{sgn}(x)\,\frac{\ln(1 + \mu |x|)}{\ln(1 + \mu)}, \qquad F_\mu^{-1}(y) = \operatorname{sgn}(y)\,\frac{(1 + \mu)^{|y|} - 1}{\mu}$$
    G.711 quantizes $F_\mu(x)$ to 8 bits (1 sign + 3 chord/exponent + 4 step/mantissa bits — an early floating-point-like log representation giving $\sim 14$-bit dynamic range in 8 bits).
*   **A-law ($A = 87.6$):**
    $$F_A(x) = \operatorname{sgn}(x)\begin{cases} \dfrac{A|x|}{1 + \ln A}, & 0 \le |x| < \frac{1}{A} \\[8pt] \dfrac{1 + \ln(A|x|)}{1 + \ln A}, & \frac{1}{A} \le |x| \le 1 \end{cases}$$

### 4.4 Radar Chirp Pulse Compression (Klauder et al. 1960)
A linear frequency-modulated (LFM) pulse of duration $T$ and swept bandwidth $B$:
$$s(t) = \operatorname{rect}\!\left(\frac{t}{T}\right) \exp\!\left(i \pi \frac{B}{T} t^2\right)$$
Passing $s(t)$ through its matched filter $h(t) = s^*(-t)$ yields a compressed $\operatorname{sinc}$ pulse of main-lobe width $\Delta t \approx 1/B$ and **pulse compression ratio** (time-bandwidth product):
$$\mathrm{PCR} = \frac{T}{\Delta t} = T B$$
Energy of a long, low-peak-power RF pulse ($T$) is compressed into a narrow range bin ($1/B$) without sacrificing range resolution — a physical analog transform-coding precursor; in spaceborne SAR, unfocused raw radar echoes are quantized onboard by `BAQ` first, and matched-filter range compression is applied **after** `BAQ` decoding in the ground SAR processor (Ch 18).

### 4.5 Optical $4f$ Fourier Filtering (Abbe 1873; VanderLugt 1964)
In a coherent $4f$ optical system with two identical converging lenses of focal length $f$:
*   Input transparency $g(x,y)$ at front focal plane of Lens 1 produces its exact continuous 2D spatial Fourier transform at the back focal plane (Fourier plane, distance $2f$):
    $$G(f_x, f_y) \propto \iint g(x,y)\exp\!\left[-i 2\pi \left(\frac{u}{\lambda f} x + \frac{v}{\lambda f} y\right)\right] dx\,dy, \quad f_x = \frac{u}{\lambda f},\; f_y = \frac{v}{\lambda f}$$
*   Inserting a physical pinhole, knife-edge, or holographic VanderLugt mask $H(f_x, f_y)$ in the Fourier plane performs zero-latency analog low-pass / high-pass / matched filtering before Lens 2 performs the inverse transform.

### 4.6 Compressed Sensing & Single-Pixel Camera (Candès et al. 2006, 2008; Donoho 2006; Duarte et al. 2008)
Rather than measuring $N$ pixels and discarding $N - m$ transform coefficients, acquire $m \ll N$ linear random projections $\mathbf{y} = \Phi \mathbf{x} \in \mathbb{R}^m$, where $\mathbf{x} = \Psi \boldsymbol{\alpha}$ is $k$-sparse ($|\operatorname{supp}(\boldsymbol{\alpha})| \le k$) in basis $\Psi$ (e.g., DCT or wavelets). When $\Theta = \Phi \Psi$ satisfies the **Restricted Isometry Property (RIP)** of order $2k$ with $\delta_{2k} < \sqrt{2}-1$ (achieved with high probability for $m = \mathcal{O}(k \log(N/k))$ random Gaussian/Bernoulli/Hadamard measurements), exact recovery holds via convex $\ell_1$ minimization (**Basis Pursuit**):
$$\min_{\boldsymbol{\alpha} \in \mathbb{R}^N} \|\boldsymbol{\alpha}\|_1 \quad \text{subject to} \quad \Phi \Psi \boldsymbol{\alpha} = \mathbf{y}$$

---

## 5. Open Verification Items

*   **Bain (1843) British Patent No. 9,745 & Dagron (1859) French Patent No. 23,115:** Verified via Bain's U.S. Patent No. 5,957 ([US5957A](https://patents.google.com/patent/US5957A/en); corresponding to British Patent No. 9,745 of May 27, 1843, *Improvements in Producing and Regulating Electric Currents and Improvements in Timepieces, and in Electric Printing, and Signal Telegraphs*) and Dagron's June 21, 1859 French Patent No. 23,115 ([INPI 19th-century patent archive](https://bases-brevets19e.inpi.fr/)) alongside Dagron's 1871 primary account ([Gutenberg #19588](https://www.gutenberg.org/ebooks/19588)).

---

## 6. Candidate Figures & Worked Examples

1.  **Figure 2.1 (`ch03`):** *Pre-Digital Entropy Coding: Morse Code Timing vs. English Letter Frequency* — Bar chart comparing Morse dot/dash duration ($\tau$) against $-\log_2 p(\text{letter})$ across the 26 letters.
2.  **Figure 2.2 (`ch03`):** *NTSC Analog Frequency Interleaving & YIQ Bandwidth Asymmetry* — Spectrum plot showing luminance line harmonics at $n f_H$, chrominance subcarrier at $f_{\mathrm{sc}} = 227.5 f_H$, and asymmetric $I$ ($1.3\text{ MHz}$) vs. $Q$ ($0.5\text{ MHz}$) sidebands.
3.  **Figure 2.3 (`ch03`):** *$\mu$-law ($255$) & A-law ($87.6$) Companding Curve + 8-bit Chord Layout* — Highlighting small-signal SNR boost vs. uniform 8-bit linear PCM.
4.  **Worked Example A (`ch03`, Layer 2):** Python simulation of LFM chirp pulse compression ($T B = 100$) showing raw dispersed pulse vs. matched-filter compressed range peak.
5.  **Worked Example B (`ch03`, Layer 2):** 2D FFT optical pinhole low-pass filter simulation alongside a compressed-sensing single-pixel reconstruction of a $64\times 64$ phantom from $m = 0.25 N$ Walsh-Hadamard measurements using $\ell_1$ recovery.
