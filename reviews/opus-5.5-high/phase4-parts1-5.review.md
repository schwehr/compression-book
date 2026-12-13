# Phase 4 Independent Review — Parts I–V (`ch01`–`ch23`) — Task `4.24 [M]`

| Field | Value |
| :--- | :--- |
| Reviewer model | `Claude Opus 5.5` (`review-claude`), assisted by 5 read-only helpers on the same model family (`p4rev-1` … `p4rev-5`). Each helper covered one chapter slice; `review-claude` integrated and spot-verified the results. |
| Review date | 2026-12-13 |
| Scope | `book/chapters/ch01`–`ch23` `.qmd` + paired `.bibtex` + `code/ch01`–`code/ch23/` |
| Isolation | Did **not** read `reviews/gemini-4-neon-high/`. Primary sources only (ITU-T/ISO/CCSDS/RFC text, upstream source, local GDAL 3.13.2 / libtiff 4.7.2 / `.venv` packages, Crossref, NVD, Google Patents). |
| Files modified | This report only. No edits to `ch01`–`ch23`, `code/`, `TASKS.md`, `LEDGER.md`, or git. |
| Snapshot note | Line numbers refer to the chapter files as of ~10:17–10:30 local (after an author-side Unicode cleanup at 10:17). If chapters were edited since, re-locate findings by the quoted text. |

## 0. Method (reproducible)

1. **Automated gates (run by `review-claude`):**
   * `tools.check_book.check_chapter_file()` on all 23 chapters → **0 errors**. The checker does *not* catch any of the defects below.
   * `.venv/bin/pytest -q code/ch01 … code/ch23` → **all 50 tests pass**.
2. **Bibliography identity audit:** every DOI in the 23 `.bibtex` files (63 DOI-bearing entries out of 312 entries) was resolved on Crossref and its title fuzzy-matched against the BibTeX title. **63/63 resolve to the cited work.** The 7 low-similarity hits were truncated Crossref titles ("Gorilla", "Chimp", "VDB", "cuSZ"). arXiv `1311.2540` and `1905.12322` match. Patents cited in ch03 (US1647, US5957, US237664, US3631365) exist with the stated grant dates. The Phase-1 wrong-work DOIs (Chimp, Nicholson, MDPI, arXiv 1912.01325) do **not** appear in ch01–ch23.
3. **pdflatex Unicode test (definitive):** each non-ASCII glyph that appears outside `$…$` was compiled with `scrbook + T1 + inputenc[utf8] + textcomp` (the engine `_quarto.yml` configures; no `\newunicodechar` / `header-includes` exist).
   * **Fail:** `↔ ₁ ₂ ∞ μ(U+03BC) ≤`
   * **OK:** `→ × ± ° ³ — – é è`
4. **Per-chapter deep review (helpers, then integrated here):** every worked example, equation, constant, marker, tag, and table value was re-derived by hand or with throw-away Python. Every companion script was run and its output compared number by number against the prose. GDAL/libtiff behaviour was checked by actually writing files. Upstream code was read for LERC (`Lerc2.cpp/.h`), zfp (`encode.c`, `revencode.c`), libaec (`encode.c`), OpenJPH (`ojph_block_decoder32.cpp`), FPC (`fpc.c`), and c-blosc2 (`delta.c`).
5. **Spot re-verification by `review-claude` of helper P0 claims:**
   * BWT of `"ABABABABCABABABC"` = `CCBBBBBAAAAAAABB` (primary 0) ✓
   * zfp `fwd_lift(100,104,108,112)` = `(106,−4,0,0)` ✓
   * Adam7 pass 7 column step = 1 ✓
   * `ulp_f32(1024) = 2^-13` ✓
   * `365·40·2048·4096·4 B = 0.49 TB` ✓
   * B44 = 16 + 6 + 15·6 = 112 bits ✓
   * CCSDS/libaec residual mapping 0, −1, +1 → 0, 1, 2 ✓
   * Lerc2 constant-block test `⌊range/(2ε)+0.5⌋ = 0 ⇔ range < ε` ✓
   * separable-AR(1) Left+Top predictor variance 0.0512σ² ✓

Severity scale (per coordinator brief #51): **P0** = factual / math / spec error or code–prose mismatch. **P1** = substantive technical gap, clarity error, or pdflatex blocker. **P2** = minor polish / cross-ref / typo.

---

## 1. Executive Summary

| Severity | Count | Most affected |
| :--- | :---: | :--- |
| **P0** | **52** | ch08 (7), ch07 (4), ch01 (4), ch13 (4), ch15 (4) |
| **P1** | **78** | ch07, ch06, ch14, ch17 (5–6 each); 9 drafting-artifact locations; 7 pdflatex blocker sites |
| **P2** | **≈197** | All chapters (details in Appendices A–E) |

**Overall assessment:** structure, citation hygiene, and code reproducibility are strong.
* All tests pass. Every table number that a script prints matches the prose (except the cases listed as P0/P1).
* Every DOI resolves to the right paper.

However, Parts I–V are **not ready for release**:

1. **52 P0 technical errors.** Several are in the "Bits on the Wire" / worked-example core that readers will copy: the BWT string, the `PREDICTOR=3` deltas, the zfp lifting trace, the B44 layout, the JPEG zig-zag runs, the Adam7 table, and the CCSDS Rice mapping.
2. **Phase-1 fixes did not propagate into chapters drafted beforehand.** At least 14 known Phase-1 errors reappear: ZFP "orthogonal", the Lorenzo bilinear claim, VP8L "5 transforms", LTO shoe-shining, Zstd FSE `2^11`, AV1 64×64, QOI 10–50×, the DISTS year, ∇·u ≈ 0, the libaec RSI unit, Magellan 3-bit, the FFV1 coder/version link, the ALP year, and the Ives patent title.
3. **LLM "thinking-aloud" drafting artifacts were left in published prose at 9 locations** ("Wait: …", "? Wait—check", "Actually …").
4. **The PDF build will fail.** 7 chapters contain glyphs that pdflatex rejects (verified by compiling).
5. **`DISCARD_LSB` is described as truncation in 3 chapters (ch08, ch14, ch17).** Local GDAL 3.13.2 **rounds to nearest**, so the stated error bounds and bias claims are wrong.

---

## 2. Cross-Cutting Findings (counted once each in the totals)

### X-1 (P1) — LLM drafting / self-correction artifacts in prose
| File:line | Quote (abridged) | Fix |
| :--- | :--- | :--- |
| `ch01:127` | "(Wait: strictly less than $n-c$, … or at most $n-c$ lengths …)" | "The number of strings of length strictly less than $n-c$ is:" |
| `ch07:58` | "Wait: what about the notorious `LZW` `KwKwK` edge case? … wait, on `\"ABABA\"` …" | Rewrite with `ABABABA` → `[65,66,256,258]` (see Appendix B, ch07 P1) |
| `ch07:258` | "(`2 MiB/row`? Wait: `2,048` bytes/row vs. …)" | Remove the aside; restate the exercise numerically |
| `ch08:80` | "$= \mathbf{18}$? Wait—check $f(2,2)=…$" | State the result once: residual $= a_{12} = 1$ |
| `ch08:174` | "Wait: compare `PREDICTOR=3` against `Blosc2` …" | "Compare `PREDICTOR=3` with …" |
| `ch13:76` | "(`a1 = 151`, matching `b2`? Actually next opposite-color transition …)" | "(`a1 = 151`; the next reference change to white is `b1 = 151`)" |
| `ch22:108` | "Wait: notice how **causal feedback** works …" | "Note how causal feedback works …" |
| `ch23:50` | "Wait: why does iterative Laplace smoothing work …" | "Why does iterative Laplace smoothing work …" |
| `ch23:131` | "($8 \times 16 \times 32 = 4096^3$? Wait—check bit shifts …)" | "$2^{3+4+5} = 4096$ voxels per axis ($4096^3$ per root child)" |

Recommendation: add a `check_book.py` rule that rejects `\bWait[:—]`, `? Actually`, `Hmm`, and `Let me` in prose.

### X-2 (P1) — pdflatex blockers (compile-verified)
| File:line | Glyph | Fix |
| :--- | :---: | :--- |
| `ch06:69` | `₂` | `$0.010011_2$` |
| `ch07:214` | `↔` | `$\leftrightarrow$` |
| `ch09:140–146` (10×) | `₁ ₂` | `$LL_1$`, `$HL_2$`, … |
| `ch11:109` | `∞` | `$(-\infty, 100]$` |
| `ch12:15` | `μ` (U+03BC) | `$\mu$m` or `\textmu` |
| `ch13:45, 46, 47, 69` | `₂` | `0b…` or `$…_2$` |
| `ch20:179` | `≤` | `$\le 16$ KiB` |

`→` (ch18:191, ch20:185, ch21:201) compiles under textcomp and is **not** a blocker. Alternative global fix: add `\usepackage{newunicodechar}` declarations to the PDF header in `_quarto.yml`.

### X-3 (P0 root cause; locations counted in §3) — Phase-1 dossier corrections not propagated
The chapters were drafted before or in parallel with the Phase-1 fixes (#45/#50/#55). Re-sync each chapter against the reconciled dossiers and both Phase-1 reviews. Locations found:

| Inherited error | Chapter locations |
| :--- | :--- |
| ZFP "orthogonal" | ch05:37, ch05:80, ch22:6, ch22:166 |
| Lorenzo "cancels bilinear" | ch08:70, ch08:80 |
| VP8L "5 transforms" | ch13:142, ch13:218 |
| LTO shoe-shining reversed | ch01:186 |
| Zstd FSE $M = 2^{11}$ | ch02:226 |
| AV1 4×4..64×64 | ch15:90 |
| QOI "4-op", 10–50× | ch13:17, ch13:23 |
| DISTS 2020 / vol. 44 | ch11 `.bibtex` |
| ∇·u ≈ 0 for 2D horizontal flow | ch12:111 |
| libaec RSI "samples" | ch14:147 |
| Magellan "3-bit" BAQ | ch18:63 |
| FFV1 coder tied to version | ch19:192 |
| ALP year 2024 | ch08 / ch21 `.bibtex` |
| Ives US237664 title / halftone-screen description | ch03:70, ch03 `.bibtex` |
| Rice 1971 journal name | ch06 `.bibtex` |
| BWT URL → LoC index page | ch07 `.bibtex` |

### X-4 (P0 root cause) — GDAL `DISCARD_LSB` rounds, it does not truncate
* Verified by round-tripping with GDAL 3.13.2: float32 `k=11` gives 50.6 % of values rounded up and max relative error $1.21\times10^{-4} \le 2^{-(24-k)}$; uint16 `k=4` gives max error 8; uint8 `k=2` gives max error 2.
* Wrong in **ch08:185** ("max error ≤ 3"), **ch14:135** ("truncation … bias up to $2^k-1$ ULPs"), and **ch17:180** ("truncates toward zero"; bound 2× loose).
* Fix: "rounds to the nearest retained value; error ≤ $2^{k-1}$ (integers) / ≤ $2^{-(24-k)}$ relative (float32)".

### X-5 (P2) — Structural / build hygiene
* No chapter uses the STYLE_GUIDE `{#sec-chNN-theory}` anchor for N.3. Headings carry manual "N.x" numbers while `_quarto.yml` sets `number-sections: true`, so the rendered output will be double-numbered. Decide one convention (amend STYLE_GUIDE or the headings).
* ch01–ch23 are still commented out in `_quarto.yml` (AGENTS §4.1 requires registration).
* Duplicate BibTeX keys for the same work: `museth2013openvdb` (ch20) vs `museth2013vdb` (ch23), both DOI `10.1145/2487228.2487235`.
* Key-prefix conventions are mixed: some chapters use `chNN_*`, others bare keys (e.g., ch20–ch23). This risks future merge conflicts.
* Abstracts below 120 words: ch04 (~115), ch05 (~104), ch21 (114).
* Key Takeaways with fewer than 5 bullets: ch17, ch19.
* 35+ `(verify)` tokens remain (mostly Benchmark Spotlight placeholders). This is expected before Phase 3; some are now resolvable (ch16:178/189 OpenJPEG ≥ 2.5.0 decode-only HTJ2K; ch16:231 `PLT=YES` option exists).

---

## 3. Consolidated P0 Findings (all 52)

| # | File:line | Quote (abridged) | Problem → Correct value / fix | Evidence |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `ch01:125–134` | "shrink by **at least** $c$ bits … $< 2^{-c}$ … even 10 bits" | Bound mismatch. "At least $c$" ⇒ $< 2^{1-c}$; "more than $c$" ⇒ $< 2^{-c}$. Reword (also L210). | $\sum_{k=0}^{n-c}2^k = 2^{n-c+1}-1$ |
| 2 | `ch01:232` (Ex 7) | "predicting from both `Left` and `Top` … $(1-\rho_h^2)(1-\rho_v^2)\sigma^2$" | That variance needs **TopLeft** too. Left+Top only gives $(1-\rho^2)/(1+\rho^2) = 0.0512\sigma^2$ at ρ = 0.95. | Wiener solution, Σ = [[1,ρ²],[ρ²,1]] |
| 3 | `ch01:44` | "$1024\times1024$ … same 4-byte description … $262{,}144\times$" | 1024 does not fit the 1-byte dimension fields. 6 B ⇒ ≈174,763×. | Arithmetic |
| 4 | `ch01:171–175` | `const_zero`, `checker_1px`, `aviris_224`, `noise_gauss_f32` … | Panel / dataset IDs do not exist in `bench/corpus/`. Use the real IDs (`checker_fine`, `noise_uniform`, `noise_gaussian_float32`, `spectral_hyperspectral_224band_float32`, …). | `grep` in `bench/corpus/*.py` |
| 5 | `ch02:226` | "($M = 2^{11}$ in `Zstd` FSE)" | RFC 8878 max accuracy log: 9 (LL/ML), 8 (OF), 6 (Huffman weights). 11 is the max Huffman code length. | RFC 8878 §4.1 |
| 6 | `ch04:205` | "`-3.4028235e+38` (`FLT_MIN` …)" | That value is −FLT_MAX. FLT_MIN = 1.1755e−38. | `np.finfo(np.float32)` |
| 7 | `ch04:152` | "`OKLab` the preferred … in … (`SSIMULACRA2`, `CSS Color 4`)" | SSIMULACRA2 uses **XYB**. CSS Color 4 is not a metric. | ssimulacra2 source |
| 8 | `ch04:39` | "$0.570795\times8{,}388{,}608 = 4{,}788{,}175.67…$" | = **4,788,175.503…** (the rounding outcome is unchanged). | Python |
| 9 | `ch05:37, 80` | "lifted **orthogonal** transform"; ZFP under "Orthogonal Energy Compaction" | ZFP's transform is **non-orthogonal** (inherited). | zfp `encode.c` comment |
| 10 | `ch05:97` | "Canonical Huffman (`JPEG`, `DEFLATE`, `QOI`/…)" | QOI has no entropy coder (contradicts ch05:234). | QOI spec |
| 11 | `ch05:220` | "`use_predictor=False` is strictly Pareto-dominated … identical `RMSE` at substantially higher `bpp`" | Code–prose mismatch: at q = 4, False = 1.685 bpp vs True = 1.693 bpp. | Sweep of `run_toy_four_stage` |
| 12 | `ch06:186` | "`ryg_rans` … used in `JPEG XL` and `AV1`/`Pcodec` variants" | AV1 uses a multi-symbol range coder; Pcodec uses **tANS** (the chapter's own L190/L212/L215 say so). | Internal contradiction |
| 13 | `ch07:63–64` | "`BWT = \"CCABBBBBBBBAAAAA\"`" | Correct BWT = **`CCBBBBBAAAAAAABB`** (primary 0). The MTF list printed belongs to the correct string. | Rotation sort (re-verified) |
| 14 | `ch07:186` | "`Offset_Value = offset - 3` for new offsets `> 3`" | Sign inverted: offset = Offset_Value − 3, i.e. **Offset_Value = offset + 3**. | RFC 8878 §3.1.1.5 |
| 15 | `ch07:181` | "scanline spans `32,768` bytes—already exceeding `DEFLATE`'s … window" | Distance 32,768 is reachable (codes 29: 24,577–32,768). Use a 65,536 B row. | RFC 1951 |
| 16 | `ch07:170, 104` | "levels `3..9` (`greedy`/`lazy`/`lazy2`) … `16..22` (`btlazy2`/…)" | zstd 1.5.7: L1–2 fast, 3–4 dfast, 5 greedy, 6–7 lazy, 8–12 lazy2, 13–15 btlazy2, 16–17 btopt, 18 btultra, 19–22 btultra2. | `zstd --show-default-cparams` |
| 17 | `ch08:60–64, 172` | "Plane 1 deltas `[0x68,0x00]` … **within each plane**" | libtiff differences across the whole shuffled row: **`41 00 27 00 98 01 ff 42`**. The chapter's own code agrees. | GDAL DEFLATE+PRED=3 strip dump |
| 18 | `ch08:70` | "2D `Lorenzo` … cancels bilinear polynomials exactly" | Leaves residual $a_{12}$ on $rc$; the chapter's own trace shows 1 (inherited). | Hand check |
| 19 | `ch08:80` | "3D `Lorenzo` cancels all … multilinear cross-terms … $r^2+c^2$ leaves constant second-difference residuals" | 2D Lorenzo is **exact** on $r^2+c^2$ (separable). 3D leaves $a_{123}$ on $ijk$. | NumPy |
| 20 | `ch08:300` (Ex 5) | "Prove … all three of `Paeth`, `MED`, … Lorenzo yield exact zero … on planar ramps" | False for Paeth (always returns A/B/C) and for MED when the gradients share sign. | Script predictors on ramps |
| 21 | `ch08:180` | "`TIFF PIXARLOG` (`Tag 32908`) and `SGILOG` … before `PREDICTOR=2` … `DEFLATE`" | PixarLog = Compression **32909** (32908 = PIXARFILM). SGILog uses its own RLE, not Predictor+Deflate. | `tiff.h` |
| 22 | `ch08:225` | "or just `W` in fast hardware column-oriented mode" | CCSDS 123 column-oriented local sum uses **4·N** (sample above). | CCSDS 123.0-B-2 §4.4 |
| 23 | `ch08:185` | "`DISCARD_LSB=2` … max error ≤ 3" | GDAL rounds: max error **2**. Also applies to float mantissas (X-4). | GDAL round-trip |
| 24 | `ch09:110` | "dropping $X_3$ … Gibbs overshoot (`±17` units!)" | Actual errors [−9.32, +22.5, −22.5, +9.32]: overshoot ±9.3, max 22.5. 20,200 is energy, not variance. | `scipy.fft` ortho DCT |
| 25 | `ch09:17` | "orthogonal transform (`DCT`, `FFT`, `KLT`, `CDF 5/3`) preserves … energy" | CDF 5/3 is biorthogonal and not energy-preserving. The FFT is energy-preserving only when unitary. | Filter-bank theory |
| 26 | `ch10:62` | "`1000.1` sits in a different binary binade relative to $1000.0$" | Same binade [512, 1024). The 1.95× comes from position within the binade (1000/512). | float32 bit diff 1638 vs 839 |
| 27 | `ch10:146` | "quiet/signaling `NaN` … (`0x7FC00000`..`0x7FFFFFFF` …)" | That range is quiet NaNs only. All NaNs: `0x7F800001`..`0x7FFFFFFF` (+ sign mirror). | IEEE 754-2019 §6.2.1 |
| 28 | `ch13:131` | "Pass 7 `(1,2,0,2)` (… `1/2` of pixels)" | Pass 7 = **(1,2,0,1)**. | PNG Adam7 table |
| 29 | `ch13:124` | "Paeth … tracking smooth linear gradients exactly ($x-p=0$!)" | Paeth outputs a/b/c, never p. Oblique planes leave a residual. | Hand calc |
| 30 | `ch13:142, 218` | "cascade of up to five reversible image transforms" | VP8L defines **four** transforms (inherited). | WebP lossless spec §4 |
| 31 | `ch13:166` | "CompuServe's 1987 `GIF89a`" | 1987 = GIF87a; GIF89a = 1989 (ch13:100 is correct). | Spec |
| 32 | `ch14:138, 38, 230` | "`libtiff` rejects or misbehaves on `PREDICTOR=2` for IEEE floats"; "fails completely on floats" | Accepted and lossless, 22 % smaller than PRED=1 (worse than PRED=3). | GDAL: 50,635 / 39,309 / 31,598 B |
| 33 | `ch14:135` | "`DISCARD_LSB` uses truncation … bias up to $2^k-1$ ULPs" | Rounds to nearest (X-4). | GDAL round-trip |
| 34 | `ch14:232` (Ex 3) | "why `GDAL` defaults to creating a `BigTIFF` when `BIGTIFF=IF_NEEDED`" | With compression, IF_NEEDED writes **classic** TIFF. | 50000² ZSTD → `II*\0` |
| 35 | `ch15:30` | "giving `[-68, +127]`" | Block max 228 ⇒ **[−68, +100]**. | Arithmetic |
| 36 | `ch15:34` | "`(skip 3, -2), (skip 3, -1), EOB`" | Zig-zag positions 7–8 are zero ⇒ **(skip 2, −1)**. | T.81 zig-zag |
| 37 | `ch15:36` | "`Q < 50` multiplies steps by `5000 / Q`" | Factor = (5000/Q)/100 = 50/Q (Ex 4 is correct). | IJG scaling |
| 38 | `ch15:139` | "one `16`-bit base value + `14` `6`-bit shifted differences" | B44 = 16-bit t[0] + 6-bit shift + **15** × 6-bit = 112 bits. | OpenEXR `pack()` |
| 39 | `ch16:205` | "`NPJE` — *National Imagery Transmission Format Standard JPEG 2000 Profile*" | NPJE = **NSIF Preferred JPEG 2000 Encoding** (BIIF BPJ2K01). | BPJ2K01 |
| 40 | `ch17:148` | "`ulp(1024.0)` is $2^{-14}$" | float32 ulp(1024) = **$2^{-13}$** (matches the script's `max_ulp`). | `np.spacing` |
| 41 | `ch17:91` | "Constant block ($z_{\max}-z_{\min} \le 2\cdot$MaxZError …)" | Lerc2 constant iff **range < MaxZError** (stores zMin). | `Lerc2.cpp:1607` |
| 42 | `ch17:180` | "`DISCARD_LSB` truncates toward zero" | Rounds to nearest; bound $2^{-(24-k)}$ (X-4). | GDAL round-trip |
| 43 | `ch18:85` | "(`0, +1, -1, +2, -2` → `0,1,2,3,4`)" | CCSDS 121 / libaec: **0, −1, +1, −2, +2** → 0, 1, 2, 3, 4 (the chapter's own code agrees). | libaec `encode.c:239–249` |
| 44 | `ch18:91` | "quotient … in unary (`k` zeros + `1`)" | FS codeword for quotient m = **m** zeros + 1. | CCSDS 121.0-B-3 §5.1 |
| 45 | `ch19:220, 169` | "`KTX2` wraps `UASTC` or `ETC1S` … inside `Zstandard` (scheme 2)" | ETC1S → **BasisLZ (scheme 1)**; UASTC → optional Zstd (2). | KTX 2.0 spec |
| 46 | `ch21:137` | "leading zero bytes $z\in\{0..7\}$ (3 bits)" | The FPC 3-bit code covers lengths {0,1,2,3,5,6,7,8}; z = 4 is coded as 3. | `fpc.c` |
| 47 | `ch21:228` | "over 8 million … NaN (`0x7FC00001`..`0x7FFFFFFF`)" | That range = 4,194,303. Total float32 NaNs = **16,777,214**. | Arithmetic |
| 48 | `ch22:6` | "4×4×4 lifted orthogonal block transform" | Non-orthogonal (inherited). | zfp source |
| 49 | `ch22:166` | "$4^d$ block lifted orthogonal transform" | Same. | zfp source |
| 50 | `ch22:70–71` | Lifting trace "$x_0 \leftarrow x_0 + x_3$ (`212`) … `x_3 -= x_1 >> 1` … bit-exact `reversible`" | The real `fwd_lift` has `>>=1` steps. The ramp → **(106, −4, 0, 0)**. This transform is lossy; reversible mode uses `rev_fwd_lift`. | zfp `encode.c`, `revencode.c` (re-verified) |
| 51 | `ch23:74` | "`1.26765e30` (`NetCDF` default `_FillValue`)" | netCDF `NC_FILL_FLOAT` = **9.96921e36**. 1.26765e30 = 2¹⁰⁰ (HYCOM void). | `netcdf.h:71` |
| 52 | `ch23:243` | "`(365, 40, 2048, 4096)` `float32` … `~12.2 TB` raw" | = **0.49 TB** per variable. | Arithmetic (re-verified) |

---

## 4. Consolidated P1 Findings (78)

Grouped by chapter, one line each. Full quotes, evidence, and concrete fixes are in Appendices A–E. X-1 (9 locations) and X-2 (7 sites) are counted in these totals.

* **ch01:**
  * L127 drafting artifact (X-1).
  * L205 "drops dramatically" vs script 275→241 B (−12 %).
  * L186 LTO shoe-shining reversed (inherited).
* **ch02:**
  * L67–71 the symmetric Markov chain has a uniform stationary law: compare 0.6275 with 2.00 bits, not 1.75.
  * L20 Tukey coined the *word* "bit", not base 2.
  * L161 the 1964–66 papers define plain C(x); prefix K is Levin/Chaitin 1974–75.
  * L197 the 0.254-bit gap is not closable by decorrelating transforms (only VQ/lattice/TCQ).
* **ch03:**
  * L70 US 237,664 (1881) describes a gelatine relief plate, not a crossline screen.
* **ch05:**
  * L213 the Pareto demo is degenerate (1 frontier point; bpp rises with coarser q).
  * L61–63 `PREDICTOR=3` trace runs per row; plane-2 deltas are not zero.
  * L22 "only stage that discards" contradicts L34/L74/L105.
  * L59 ">5×" is impossible with an 8-B float64 anchor (≤3.6×).
* **ch06:**
  * L95 Huffman bound: "≤ H+1" fails for p_max > 0.914; Gallager's bound needs p_max < ½ and a citation.
  * L105 weight = Max_Number_of_Bits + 1 − ℓ.
  * L157 RICE_1 fs mapping is self-contradictory.
  * L161 libjpeg arithmetic coding shipped in v7 (2009), not "late 2008".
  * L69 `₂` (X-2).
* **ch07:**
  * L58 KwKwK example is wrong (X-1).
  * L180 the demo is row-constant (easy case) vs the narrative "trap".
  * L214 Xerox incident cited to T.88; `↔` (X-2).
  * L92/118/205 uncited numbers.
  * `.bibtex` BWT URL is the LoC index page.
  * L126 TIFF/GIF width-switch criterion (next code 511 vs 512).
* **ch08:**
  * L128 MED edge roles reversed.
  * L94 GAP vs MED gap is a column-0 boundary artifact in the demo.
  * L89 "~128" not printed (actual 143.75).
  * L171 PREDICTOR=2 on floats is bit-exact.
  * `.bibtex` `ccsds123` URL is the homepage.
  * L80 and L174 drafting artifacts (X-1).
* **ch09:**
  * L97 "[29, 57, 75, 90]" is not an HEVC/H.264 matrix row.
  * L120/153 the factorization theorem is Daubechies & Sweldens 1998 (doi 10.1007/BF02476026).
  * L140–146 subscripts (X-2).
* **ch11:**
  * L109 `∞` (X-2).
  * L61 ppd direction reversed (phone ≈ 79 ppd > billboard ≈ 17 ppd).
* **ch12:**
  * L15 `μ` (X-2).
  * L68 LERC step = 2·MAX_Z_ERROR, so MAX_Z_ERROR = 0.05 m leaves ≈15 % sinks.
* **ch13:**
  * L17 QOI speeds are 20–50× encode, 3–4× decode (inherited).
  * L76 "Actually" artifact (X-1).
  * L45–47, 69 `₂` (X-2).
* **ch14:**
  * L15 BigTIFF failure case garbled.
  * L100/104 zstd strategy map.
  * L104 Deflate(8) / Predictor 3 come from the *Photoshop* TIFF Tech Notes (2002/2005).
  * L126 Radiance is LBNL/Ward, not SGI.
  * L202 `GDAL_TIFF_OVR_BLOCKSIZE` is not a security cap.
* **ch15:**
  * L88 JPEG XR applies POT before PCT.
  * L89 VP8 probabilities are per-frame, not per-symbol.
  * L90 AV1 128×128 (inherited).
  * L163 CVE-2024-11403 / 11498 mis-described.
* **ch16:**
  * L167–171 HT cleanup segment layout (MagSgn ∥ MEL→ … ←VLC; `Scup` signalled).
  * L161 HT code-blocks are only partially embedded (limited SNR scalability).
* **ch17:**
  * L165/181 JXL supports float32.
  * L99 per-band masks vs per-depth noData conflated.
  * L56 NumBits must use ⌊N+0.5⌋.
  * L115 slope numbers inconsistent.
  * L215 LERC history (2010 / Lerc2 2014).
* **ch18:**
  * L87 k_max = 2^id_len − 3 and heuristic search.
  * L111 relative bound must use the predicted sample.
  * L63–66/140 FDBAQ phase error 0.187 rad is worse than BAQ's 0.147 rad but is omitted.
  * L93 code double-preprocesses (`aec_encode` default flags include `AEC_DATA_PREPROCESS`); quoted 6,029/4,351 B are affected.
* **ch19:**
  * L36–42/210 FITS sizes are whole-file (headers + 2880-B padding); heap gains are 23.6 %/29.6 %, not 11.1 %/25 %.
  * L192 FFV1 coder_type independent of version (inherited).
  * L193 DCP uses MXF-wrapped J2K (SMPTE ST 429-4), not MJ2.
  * L183 BC6H endpoints are 6–16 bits.
* **ch20:**
  * L179 `≤` (X-2).
  * L166 chunk-sizing sentence is self-contradictory.
* **ch21:**
  * L221 HDF5 2.0 cache defaults are 8 MiB / 8191 (h5py confirms).
  * L159 Parquet has no Pcodec encoding.
  * L228 ZFP reversible mode is integer-only.
* **ch22:**
  * L115–116 (−1, 9, 9, −1)/16 is Lagrange cubic, not a natural spline.
  * L108 drafting artifact (X-1).
* **ch23:**
  * L103 bitmap vs CSR advantage is 1/p (3.2–12.8×), not 32×.
  * L24/225 density threshold contradicts p* = 1/32.
  * L121 VDB tile = 128³ child.
  * L144 MODIS overlap vs VIIRS bow-tie deletion conflated.
  * L50, L131 drafting artifacts (X-1).

---

## 5. What Was Verified Correct (highlights)

* **Every companion-script number quoted in tables** matches script output: ch10 MSE-illusion table, ch12 D8 sinks, ch13 QOI byte trace, ch14 PREDICTOR=3 hex and TIFF sizes, ch15 JXL transcode and OpenEXR, ch17 LERC sweep, ch19 sequence crossover, ch20 chunk amplification, ch21 18-cell table, ch22 30-cell table, ch23 inpainting table. The exceptions are listed in §3/§4.
* **Normative constants verified against primary sources:**
  * Huffman/Golomb/rANS traces (ch06).
  * DEFLATE/zstd magic numbers and window formulas (ch07).
  * libtiff Compression/Predictor/pseudo-tag values (ch08, ch14, ch17), checked against `tiff.h`.
  * GDAL GTiff/COG/JP2OpenJPEG/NITF options, checked with `gdalinfo`.
  * JPEG 2000 marker codes, 5/3 and 9/7 lifting constants, RCT/ICT (ch09, ch16).
  * DICOM transfer-syntax UIDs, checked with pydicom (ch16, ch17, ch19).
  * FITS tiled-compression keywords (ch19).
  * BCn/ASTC block sizes (ch19).
  * PMTiles / Zarr sharding byte math (ch20).
  * IEEE-754 hex dissections (ch04, ch10, ch21).
  * SSIM hand calculation (ch11).
  * Horn/SAM/SID/ENL/NDVI (ch12).
  * LERC worked example vs Esri `MORE.md` (ch17).
  * CCSDS in-loop quantization example (ch18).
* **Citations:** 0 missing keys and 0 unused keys (except ch01 `hartley1928`). 100 % of entries carry `doi`/`url`. **63/63 DOIs resolve to the cited works.**

---

## 6. Recommendations

1. **Re-sync chapters with reconciled Phase-1 dossiers** (X-3) before any further drafting that depends on them. Add a `tools/check_book.py` deny-list for the known-bad strings: `orthogonal` near `ZFP`, `five transforms`, `2^{11}` near `FSE`, `GIF89a` near `1987`, `Wait:`.
2. **Add a pdflatex smoke render** (or a `newunicodechar` header) to CI. `check_book.py` currently passes files that cannot compile.
3. **Fix `DISCARD_LSB` semantics** consistently in ch08/ch14/ch17 and in any appendix/cookbook that copies them.
4. **For every "Bits on the Wire" trace, require a companion test that asserts the exact bytes printed in the prose.** The BWT, PREDICTOR=3 deltas, zfp lift, B44 layout, and zig-zag RLE errors would all have been caught that way.
5. **Re-review is required after fixes** for ch07, ch08, ch13, ch15, ch22 (highest P0 density).

---

## 7. Per-Chapter Checklist

| Ch | P0 | P1 | Tests | DOIs ✓ | pdflatex | Notes |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| ch01 | 4 | 3 | ✓ | ✓ | ✓ | Fake panel IDs; pigeonhole factor 2 |
| ch02 | 1 | 4 | ✓ | ✓ | ✓ | FSE 2^11 |
| ch03 | 0 | 1 | ✓ | ✓ (patents ✓) | ✓ | Ives 1881 description |
| ch04 | 3 | 0 | ✓ | ✓ | ✓ | FLT_MIN; SSIMULACRA2 space |
| ch05 | 3 | 4 | ✓ | ✓ | ✓ | Degenerate Pareto demo |
| ch06 | 1 | 5 | ✓ | ✓ | ✗ (`₂`) | rANS users |
| ch07 | 4 | 6 | ✓ | ✓ | ✗ (`↔`) | BWT, zstd offset sign/levels |
| ch08 | 7 | 6 | ✓ | ✓ | ✓ | PRED=3 deltas, Lorenzo, PixarLog |
| ch09 | 2 | 3 | ✓ | ✓ | ✗ (`₁₂`) | Gibbs ±17; 5/3 orthogonal |
| ch10 | 2 | 0 | ✓ | ✓ | ✓ | Binade; NaN ranges |
| ch11 | 0 | 2 | ✓ | ✓ | ✗ (`∞`) | ppd direction |
| ch12 | 0 | 2 | ✓ | ✓ | ✗ (`μ`) | LERC step |
| ch13 | 4 | 3 | ✓ | ✓ | ✗ (`₂`) | Adam7, Paeth, VP8L, GIF89a |
| ch14 | 3 | 5 | ✓ | ✓ | ✓ | PRED=2 floats, DISCARD_LSB, BigTIFF |
| ch15 | 4 | 4 | ✓ | ✓ | ✓ | JPEG trace; B44 |
| ch16 | 1 | 2 | ✓ | ✓ | ✓ | NPJE; HT segment layout |
| ch17 | 3 | 5 | ✓ | ✓ | ✓ | ulp, constant block, DISCARD_LSB |
| ch18 | 2 | 4 | ✓ | ✓ | ✓ | Rice mapping/unary; libaec flags |
| ch19 | 1 | 4 | ✓ | ✓ | ✓ | KTX2 BasisLZ; FITS sizes |
| ch20 | 0 | 2 | ✓ | ✓ | ✗ (`≤`) | — |
| ch21 | 2 | 3 | ✓ | ✓ | ✓ | FPC code; NaN count |
| ch22 | 3 | 2 | ✓ | ✓ | ✓ | ZFP orthogonal ×2; lift trace |
| ch23 | 2 | 6 | ✓ | ✓ | ✓ | netCDF fill; 12.2 TB |

*(The P1 column includes X-1 and X-2 locations.)*

---

## Appendices A–E — Detailed Per-Chapter Findings (helper reports, integrated)

The appendices below are the full per-chapter tables produced by the helper reviewers. Each row has the exact quote, problem, concrete fix, and evidence command or source. `review-claude` spot-re-verified the P0 items marked in §0.5. Where §3/§4 re-categorize a helper finding (drafting artifacts raised from P2 to P1; `→` dropped as a blocker because it compiles), the main body governs.


---

## Appendix A — Phase 4 review: ch01–ch05 (Part I), reviewer p4rev-1

Scope: `book/chapters/ch0[1-5]-*.qmd` + paired `.bibtex` + `code/ch0[1-5]/`. Line numbers refer to the files as of mtime 2026-12-13 10:17 local. I snapshotted the files to `/tmp/p4rev-p4rev-1/snap/` and confirmed they had not changed when I finished.
Scratch evidence is in `/tmp/p4rev-p4rev-1/` (`crossref.txt`, `rfc8878.txt`, `US237664A.html`, `tex/`).

Totals: **P0 = 11, P1 = 12, P2 = 51**

Notes on scope:
- Someone edited the files at 10:17 while I was reviewing. Before that edit, `≈` (ch02:90), `τ` (ch03:64,155) and `Δ` (ch04:77) appeared outside math, and pdflatex fails on all three (tested with scrbook + inputenc utf8). The current files contain only `— – × è é É ³` outside math, and all of those compile under pdflatex (tested). No pdflatex unicode blockers remain.
- I found no inherited Phase-1 errors for Chimp, JPEG XS, Lorenzo, Pence, CALIC or the patent dates, because none of those topics appear in ch01–05. Two Phase-1 errors were inherited: **ZFP "orthogonal"** (ch05) and **LTO shoe-shining logic** (ch01). Both are listed below.

---

### ch01 — Why Compression Works  (P0 4 · P1 3 · P2 11)

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch01:125–134 | "what fraction of all $n$-bit files can any lossless compressor shrink by **at least $c$** bits?" … "$\Pr(\lvert C(x)\rvert < n-c) < 2^{-c}$" … "can be shrunk by even 10 bits" | The question and the bound do not match by a factor of 2. $\lvert C(x)\rvert<n-c$ means a saving of **≥ c+1** bits. "At least c bits" means $\lvert C\rvert\le n-c$, which has $2^{n-c+1}-1$ outputs and a bound of $<2^{1-c}$. For c=10 the bound is about 0.2%, not under 0.1%. | Reword L125, L134 and L210 as "by **more than** c bits", or keep "at least c" and change the bound to $2^{1-c}$ (c=10 gives < 1/512). | hand count $\sum_{k=0}^{n-c}2^k=2^{n-c+1}-1$ |
| P0 | ch01:232 (Ex. 7) | "the conditional variance of predicting from both `Left` and `Top` neighbors is $(1-\rho_h^2)(1-\rho_v^2)\sigma^2$" | Wrong for a separable AR(1)×AR(1) field. That value needs **TopLeft** as well (the planar predictor). With Left+Top only, the variance is $1-2\rho^2/(1+\rho^2)$. At ρ=0.95 that is **0.0512σ²**, against 0.0095σ² with the 3-neighbour predictor. | Change to "from `Left`, `Top` **and `TopLeft`**". Optionally also ask the reader to derive the Left+Top-only value. | `.venv/bin/python`: Σ=[[1,ρ²],[ρ²,1]], b=[ρ,ρ] gives 1−bᵀΣ⁻¹b = 0.05125; the 3-neighbour version gives 0.0095 |
| P0 | ch01:44 | "on a $1024 \times 1024$ checkerboard … the exact same 4-byte description achieves a **$262{,}144\times$** compression ratio" | The 4-byte description stores the dimensions `8, 8` in one byte each. A value of 1024 does not fit in one byte, so the "same 4-byte description" cannot describe 1024×1024. | Use 2-byte dimensions: 1 flag + 1 seed + 2×2 dims = 6 B, giving 1,048,576/6 ≈ **174,763×**. Alternatively, store the dimensions as log2 exponents. | arithmetic |
| P0 | ch01:171–175 | "`const_zero`, `const_255`", "`checker_1px`", "`spectral_8band`, `aviris_224`", "`noise_uniform_u8`, `noise_gauss_f32`" | These panel/dataset IDs do not exist in `bench/corpus/`, so they are wrong identifiers. Only `lines_crosshatch`, `terrain_peaks` and `poly_cubic` exist. | Use real IDs, e.g. `checker_fine`, `noise_uniform`, `noise_gaussian` (make_synthetic_grid.py) and `noise_uniform_uint8`, `noise_gaussian_float32`, `spectral_sentinel2_13band_uint16`, `spectral_hyperspectral_224band_float32` (make_domain_datasets.py). Also find the real name of the constant panel. | `grep -l <id> bench/corpus/*.py` returns no hits for these 7 |
| P1 | ch01:127 | "The total number of binary strings of length at most $n - c - 1$ (Wait: strictly less than $n - c$, i.e. lengths $0$ through $n - c - 1$, or at most $n - c$ lengths $0$ through $n - c$):" | A leftover drafting/"thinking" fragment in published prose. | Replace with: "The number of binary strings of length strictly less than $n-c$ (lengths $0$ through $n-c-1$) is:" | read |
| P1 | ch01:205 | "Inspect how `smooth_ramp` drops dramatically after horizontal differencing" | Mismatch with the script output: 275 B → 241 B is only −12%. The ramp slope is 255/126, so the diffs alternate between 2 and 3 instead of being constant. | Say "drops modestly (275 B → 241 B)", or use an integer slope (e.g. `2*(xx+yy)`) and re-quote the numbers. | `.venv/bin/python code/ch01/demo_redundancy.py`: `smooth_ramp zlib=275 B`, `ramp+horiz_diff zlib=241 B` |
| P1 | ch01:186 | "Writing already-compressed random-looking bitstreams onto tape defeats the drive's hardware compressor and can trigger **shoe-shining** … if host throughput falls below streaming speed" | The logic is backwards; this was already flagged in Phase-1 (#41, r-storage:93). Incompressible data streams at the **native** rate, which is the lowest host rate the drive needs. Compressible data raises the required host rate, so it is the case more likely to cause shoe-shining. | Say that pre-compressed data gains nothing from drive compression (capacity falls back to native), and that shoe-shining comes from host throughput below the drive's minimum speed-matched rate, which compressible data makes *more* likely. | Phase-1 review #41 P1; r-storage:21 states native 300–400 vs 750–1000 MB/s compressed |
| P2 | ch01:12 | "Ten words replace sixty-four" | The quoted instruction has 11 words. | Change to "Eleven words". | count |
| P2 | ch01:65 | "Every pixel differs from its neighbors, so naive RLE again fails" | Anti-diagonal neighbours are equal, since $x[r,c]=x[r-1,c+1]$. | Change to "…from its **horizontal** neighbors". | table L54–63 |
| P2 | ch01:120 | "distinct **non-empty** compressed outputs … (lengths $0, 1, \dots$)" | Contradiction: length 0 is the empty string. | Delete "non-empty". | read |
| P2 | ch01:210 | "by any **bijective** lossless algorithm" | A lossless compressor has to be injective, not bijective. L137 already says so. | Change to "injective". | L137 |
| P2 | ch01:211 | "simple coding achieves $100\times$–$1000\times$ gains" | The chapter does not demonstrate this: the 8×8 examples show 16×, and the demo ramp gets 14.9×. | Say "orders-of-magnitude gains on idealized patterns". | demo output |
| P2 | ch01:89 | "often $98\%$–$99.9\%$ correlated … routinely yields $2\times$–$4\times$ better"; "(such as AVIRIS or EnMAP) samples … at $10\text{ nm}$" | Specific numbers with no citation. EnMAP's VNIR sampling is about 6.5 nm. | Cite a source or add (verify). Restrict the 10 nm claim to AVIRIS. | no [@] on line |
| P2 | ch01:93 | "90%–99% of the scene stays static" | Uncited. | Cite a source or soften. | — |
| P2 | ch01:159 | "formalized by Rissanen's Minimum Description Length principle" | No citation, although `rissanen1978` is in the ch02 bib. | Add `[@rissanen1978]` and copy the entry into the ch01 bib. | — |
| P2 | ch01:162 | "In 1838–1840, Samuel Morse and Alfred Vail …" | No citation. | Add `[@morse1840]` (US 1,647, issued 1840-06-20, which I confirmed on Google Patents). | patents.google.com/patent/US1647A |
| P2 | ch01:193 | "a $42\text{ KB}$ file expanding to $4.5\text{ PB}$" | No citation. | Add a primary source (e.g. Fifield 2019, USENIX WOOT). | — |
| P2 | ch01.bibtex:12 | `@article{hartley1928,` | Entry is never cited in ch01. | Remove it or cite it. | key-parity script |

### ch02 — Information Theory  (P0 1 · P1 4 · P2 8)

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch02:226 | "($M = 2^{11}$ in `Zstd` FSE [@collet2021], …)" | Contradicts RFC 8878. The maximum FSE accuracy log is **9** (LL/ML), **8** (offsets) and **6** (Huffman weights). 11 is the maximum *Huffman code length*. | Change to "$M\le 2^{9}$ (LL/ML) / $2^{8}$ (OF) in Zstd FSE". | RFC 8878 text (`/tmp/p4rev-p4rev-1/rfc8878.txt` L922–925 "maximum allowed accuracy log … is 9 … offset … is 8"; L1653 "maximum accuracy log is 6"; L1540 "maximum code length to 11 bits") |
| P1 | ch02:67–71 | "each class repeats itself … with probability 0.90 and changes to any other class with probability $1/30$ … from $1.75\text{ bpp}$ down to $0.63\text{ bpp}$—nearly a $3\times$ improvement" | This symmetric (doubly stochastic) chain has a **uniform** stationary marginal, so H=2.00 bits, not 1.75. The comparison mixes two different sources. | Compare 0.6275 with **2.00** bits (3.19×), or build a chain whose stationary law is (½,¼,⅛,⅛). Delete "remain skewed or uniform". | doubly-stochastic P has uniform π; 0.13680+0.49069 = 0.6275 |
| P1 | ch02:20 | "Choosing base $b = 2$ (a choice Claude Shannon credited to John W. Tukey in 1948 …)" | Shannon credits Tukey with the **word "bit"**, not with choosing base 2. | Change to "…called **bits**, a word Shannon credited to J. W. Tukey [@shannon1948]". | Shannon 1948 p.380 |
| P1 | ch02:161 | "Independently formulated by Ray Solomonoff …, Andrei Kolmogorov …, and Gregory Chaitin …, the **prefix Kolmogorov complexity** $K_U(x)$" | The 1964–66 papers define **plain** complexity C(x). Prefix complexity K(x) came from Levin (1974) and Chaitin (1975). | Say "algorithmic (plain) complexity…; the prefix variant K is due to Levin/Chaitin (1974–75)". Cite Chaitin 1975 JACM (doi 10.1145/321892.321894, please confirm) or [@li2019] ch. 3. | Li & Vitányi ch. 3 history |
| P1 | ch02:197 | "Closing that final quarter-bit requires vector/lattice quantization (or transforms that turn non-Gaussian spatial structure into uncorrelated components)." | The parenthetical is wrong. The 0.254-bit space-filling loss of scalar cells survives any decorrelating transform; only VQ, lattice or TCQ recover it. The gap also holds for any smooth density at high rate (relative to the SLB), not just Gaussian sources. | Delete the parenthetical and say "for any smooth density at high rate". | Gish–Pierce 1968; Cover & Thomas §10 |
| P2 | ch02:14 | "Four (`4` bits: is it $\ge 8$? $\ge 4$? odd?)" | Only three questions are listed, and "≥4" is ambiguous after "≥8". | List four halving questions. | — |
| P2 | ch02:58 | "assigns 2-bit codes (`-\log_2 q(x) = 2`)" | LaTeX inside a code span renders as literal text. | Change to `$-\log_2 q(x) = 2$`. | read |
| P2 | ch02:90 | "`2.8 bpp` ($2.85\times$)" … "which is strictly bounded by the *entropy rate*" | 8/2.8 = 2.857, which rounds to 2.86×. The conditional entropy is bounded **below** by the entropy rate, and the sentence is ambiguous on that. The 7.2/2.8 figures are illustrative and uncited. | Use "2.86×" and "bounded below by". Label the numbers as an illustrative example. | arithmetic |
| P2 | ch02:153 | "capturing $\Pr(A_\epsilon^{(n)}) > 1 - \epsilon$" | Missing the qualifier "for sufficiently large n". | Add it. | Cover & Thomas Thm 3.1.2 |
| P2 | ch02:168 | "$\mathbb{E}_{X \sim p}[K(X)] = H(X) + \mathcal{O}(1)$" | The constant depends on p (up to K(p)). | Write $H\le \mathbb{E}K \le H+K(p)+O(1)$. | Li & Vitányi Thm 8.1.1 |
| P2 | ch02:182 | "Blahut-Arimoto … [@blahut1972]" | Arimoto 1972 is not cited. | Add Arimoto, IEEE TIT 18(1):14–20 (1972). | — |
| P2 | ch01/ch02 .bibtex | `@article{kolmogorov1965, … year = {1968}, … doi = {10.1080/00207166808803030}` | The key says 1965, but the entry is the 1968 reprint. The original is Probl. Peredachi Inf. 1(1), 1965. | Rename the key, or add a note on the original. | Crossref: Int. J. Comput. Math. 1968 |
| P2 | ch01/ch02/ch05 .bibtex | `shannon1959 … journal = {IRE National Convention Record} … doi = {10.1109/9780470544242.CH21}` | The DOI is the 2009 *Collected Papers* reprint (Crossref year 2009). | Use `@incollection`, or add `note = {Reprinted in Collected Papers}`. | `/tmp/p4rev-p4rev-1/crossref.txt` |

### ch03 — Analog Compression  (P0 0 · P1 1 · P2 8)

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P1 | ch03:70 | "Patented by Frederic E. Ives in 1881 [@ives1881] (U.S. Patents 237,664 and 245,501), **optical halftoning** projects a continuous photograph through a fine crossline glass screen" | US 237,664 (issued 1881-02-08) describes a **gelatine relief plate** (Woodburytype-style), inked and impressed with a patterned surface. It does not mention a screen. The crossline glass screen came later (I did not check primary dates; it is usually credited to Ives c.1885–86 and to Levy 1893). | Describe the 1881 method accurately, and attribute the crossline screen separately with a citation or (verify). | Google Patents US237664A full text: "The gelatine relief-plate is then inked…"; no "screen" or "cross" (`/tmp/p4rev-p4rev-1/US237664A.html`) |
| P2 | ch03.bibtex `ives1881` | `title = {Process of Producing Impressions in Line or Stipple from Photographs …}` | The actual patent title is "Method of producing impressions in line or stipple from photographic negatives". | Fix the title. | Google Patents `<title>` |
| P2 | ch03:72 | "nature's own blue-noise dithered quantizer" | Film grain is random, clumped (Poisson-like) noise. Blue noise means suppressed low frequencies (my reasoning; I did not check a primary source). | Change to "stochastic (white-noise-like) dithered quantizer". | Ulichney 1987 definition |
| P2 | ch03:12 | "you would need $12.6\text{ MHz}$—triple the available channel" | The channel is 6 MHz, so this is 2.1×. 12.6 MHz is triple the 4.2 MHz video bandwidth. | Change to "triple the available video bandwidth". | L10 |
| P2 | ch03:40 | "an exact analog precursor to frequency-domain transform coding and `4:2:0`" | Overclaim. | Change "exact" to "conceptual". | — |
| P2 | ch03:50 | "without losing a single joule of signal-to-noise ratio" | Unit error: SNR is dimensionless. | Change to "without losing signal energy". | — |
| P2 | ch03:58 | "Vail visited a Philadelphia printing house and counted lead type pieces" | Specific anecdote with no citation; it is only in the dossier (r-analog L23). | Cite a source or add (verify). | grep research/r-analog* |
| P2 | ch03:92 | "SECAM (`YDbDr`, alternating FM chroma lines) all … interleaved the color subcarrier inside luma spectral gaps" | SECAM uses FM subcarriers (4.25/4.406 MHz) and does not use NTSC/PAL-style frequency interleaving. | Change to "NTSC and PAL interleaved…; SECAM used line-alternating FM subcarriers". | BT.470 |
| P2 | ch03:101,185; code/ch03:34 | "standardized in ITU-T Recommendation G.711 … $F_\mu(x)$"; docstring "ITU-T G.711 continuous mu-law" | G.711 specifies an 8-segment piecewise-linear approximation (tables), not the continuous formula. | Say "the continuous μ-law that G.711's segment tables approximate". | G.711 tables 1–2 |

### ch04 — Digital Representation  (P0 3 · P1 0 · P2 10)

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch04:205 | "`-3.4028235e+38` (`FLT_MIN` float sentinel)" | Wrong identifier. This value is **−FLT_MAX**. `FLT_MIN` = 1.17549435e−38. | Change to "(`-FLT_MAX` / `np.finfo(np.float32).min`)". | `np.finfo(np.float32).tiny` = 1.1754944e−38, `.max` = 3.4028235e+38 |
| P0 | ch04:152 | "making `OKLab` the preferred perceptual color space in modern quality metrics (`SSIMULACRA2`, `CSS Color 4`)" | SSIMULACRA 2 uses **XYB** (v1 used CIELAB). CSS Color 4 is not a quality metric. | Change to "OKLab is used for interpolation/gamut mapping in CSS Color 4; SSIMULACRA 2 operates in XYB". | Cloudinary ssimulacra2 README / libjxl `tools/ssimulacra2.cc` (XYB rescaled to 0..1) |
| P0 | ch04:39 | "$0.570795 \times 8{,}388{,}608 = 4{,}788{,}175.67\dots$" | Arithmetic error: the product is **4,788,175.503…** It still rounds to 4,788,176, so the encoding is unaffected. | Change to "4,788,175.50…". | python: `0.570795*2**23 = 4788175.50336` |
| P2 | ch04:179 | "Hilbert traversal consistently yields lower 1D conditional entropy than row-major or Morton order" | Uncited overclaim. The dossier was softened (#45, P2-8) but the chapter was not. | Change to "often", or cite a source, or point to Ex. 5. | board #45 |
| P2 | ch04:141 | "so 10-bit integers produce zero banding" | Overclaim: PQ is below the Barten threshold at 12 bits; 10 bits is near the threshold. | Change to "near-invisible at 10 bits (below threshold at 12)", and cite BT.2390. | — |
| P2 | ch04:114 | "byte-plane shuffling (`PREDICTOR=3`, `Blosc2 SHUFFLE`) places byte 0 (sign + 7 exponent bits) in stream 0" | True for TIFF PREDICTOR=3, which is MSB-first. Blosc on little-endian puts the **LSB** byte in stream 0, and so does the chapter's own demo (code/ch04 L58). | Add that qualification. | code/ch04 L58 |
| P2 | ch04:155 | "Porter and Duff … proved in 1984 that alpha-blended compositing and spatial resampling (mipmaps, COG overviews, wavelet filtering) require premultiplied alpha" | Porter–Duff covers compositing only. | Change to "introduced premultiplied alpha for compositing; the same argument extends to filtering". | paper scope |
| P2 | ch04:152 | "relative to a D65 reference white point" | CIELAB uses a specified reference white (D65 or D50). | Change to "a reference white (commonly D65/D50)". | CIE 015:2018 |
| P2 | ch04:199 | "awkward 24-bit stride shuffles in … 128-bit NEON registers" | NEON's `vld3`/`vst3` de-interleave 3-channel data natively. | Limit the claim to x86 SIMD. | Arm ISA |
| P2 | ch04:91 | "Gish and Pierce proved in 1968 …" | No citation; `gish1968` is not in the ch04 bib. | Add `[@gish1968]`. | key parity |
| P2 | ch04:96 | "Floyd-Steinberg Error Diffusion (1976) … [@ulichney1987]" | Cites a secondary source. | Add Floyd & Steinberg 1976, Proc. SID 17(2):75–77. | — |
| P2 | ch04:243 (Ex. 7) | "compare it against a uniform 2-level quantizer with step $\Delta = 2 y_1$" | Degenerate: it is the same quantizer. | Compare with a fixed Δ (e.g. 1/λ), or use L=4. | — |
| P2 | ch04:6 | the abstract | About 115 words, below the STYLE_GUIDE minimum of 120. | Extend it. | `wc -w` = 117 including the lead-in |

### ch05 — Unified Pipeline  (P0 3 · P1 4 · P2 11)

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch05:37, ch05:80 | "$4 \times 4 \times 4$ lifted **orthogonal** transform"; "**Orthogonal** Energy Compaction: … `ZFP`'s fast integer-lifted … transform" | Inherited Phase-1 error: ZFP's transform is **non-orthogonal**. | Change to "non-orthogonal lifted block transform", and move ZFP out of the "Orthogonal" bullet. | brief / Phase-1 review; Lindstrom 2014 |
| P0 | ch05:97 | "Canonical Huffman (`JPEG`, `DEFLATE`, `QOI`/`WebP` `VP8L`)" | QOI has **no entropy coder**; it uses byte-aligned RGB/RGBA/INDEX/DIFF/LUMA/RUN ops, as ch05:234 itself lists. | Remove QOI from the list. | QOI spec; ch05:234 |
| P0 | ch05:220 | "every configuration with `use_predictor=False` is strictly Pareto-dominated by its `use_predictor=True` twin: identical `RMSE` at substantially higher `bpp`!" | Mismatch with the code output: at q=4.0, **False is 1.685 bpp and True is 1.693 bpp**, so the False twin is not dominated. | Fix the demo (next row) and re-verify, or reword. | one-off sweep of `run_toy_four_stage` (128×128 DEM from `main()`) |
| P1 | ch05:213 + code/ch05 | "sweep quantizer steps … compute the exact non-dominated **Pareto frontier**" | The demo is degenerate. Output: "12 pipeline configs; **1** sit on the Pareto frontier". With the predictor on, bpp *rises* as the step gets coarser (q=0.125: 1.048 → q=2: 1.737). That is an artifact of the int32 payload on a separable DEM. Also "1 sit" is ungrammatical. | Pack zigzag residuals as int16/uint8, add noise or use a non-separable DEM, print the full table, and check the frontier has more than 1 point. | `.venv/bin/python code/ch05/demo_pipeline_pareto.py` + full sweep: F: 12.205/9.442/6.290/3.675/2.488/1.685; T: 1.048/1.110/1.191/1.406/1.737/1.693 bpp |
| P1 | ch05:61–63 | "collapsing to `0x41` followed by fifteen `0x00` deltas!" … "`ZSTD` matches the long runs of `0x00` bytes across the top two byte planes" | TIFF PREDICTOR=3 runs per row, giving `41 00 00 00` per row (four heads, 12 zeros). The second-plane deltas are `0x06/0x07` (row 0: `df 06 06 07`), not zeros. | Correct the trace: MSB plane → 0x41 + three 0x00 per row; plane 2 → small near-constant deltas; planes 3–4 → repeating 0x66/0x67 patterns that LZ77 can match. | one-off: per-row big-endian planes + mod-256 delta |
| P1 | ch05:22 | "the **only** stage that permanently discards information!" | Contradicts L34 (4:2:0 in Stage 1), L74 (BitRound in Stage 1) and L105. | Change to "the stage designed to discard…; Stage-1 subsampling/BitRound are quantizers in disguise", or move those items. | L34/L74/L105 |
| P1 | ch05:59 | "$80\text{ bits} = 10\text{ bytes}$ of payload plus a small block header—achieving $>5\times$ reduction even on 16 floats" | Beating 5× needs < 12.8 B in total, but L56 stores $x_{\min}$ as a float64 (8 B), so the total is ≥ 18 B, i.e. ≤ 3.6×. | Change to "6.4× on payload; ≈3.6× with the anchor; real LERC headers dominate at this size". | arithmetic L56/L59 |
| P2 | ch05:16 | "move quantization *before* prediction (`JPEG-LS NEAR` quantizes residuals inside the prediction loop…)" | Wrong wording: NEAR quantizes inside the loop, after prediction. | Change to "inside the prediction loop". | T.87 |
| P2 | ch05:35 | "Tier-2 `PCRD-opt`" | PCRD-opt is non-normative encoder rate control. Tier-2 is packet coding. | Change to "Tier-2 packet coding (+ encoder PCRD-opt)". | T.800 |
| P2 | ch05:88 | "(`BC7`, `ASTC`) fit endpoint palettes per $4\times 4$ block" | ASTC footprints range from 4×4 to 12×12. | Qualify per codec. | ASTC spec |
| P2 | ch05:98 | "`tANS`/`FSE` in `ZSTD`, `JPEG XL`, `Pcodec`" | JPEG XL uses rANS. | Split the list accordingly. | ISO/IEC 18181-1 |
| P2 | ch05:164 | "traces out the entire convex envelope of Shannon's $R(D)$ curve" | The sweep traces the codec's **operational** R–D hull. | Reword. | — |
| P2 | ch05:213 | "(`Predictor -> Identity -> Uniform Quantizer -> zlib`)" | The code quantizes first, then predicts on q (L26–34). | Change to "Quantizer → predictor on integers → zlib (closed-loop)". | code/ch05 L26–34 |
| P2 | ch05:138 | "~300 lines of division-free C run $10\times$–$50\times$ faster" | No citation. | Cite the qoi benchmark, or add (verify). | — |
| P2 | ch05:116, 208 | "`libaom`/AV1 $> 200{,}000\text{ LOC}$"; "$10\times$–$500\times$ larger codebases than … (`QOI`, `LERC`)" | Uncited. | Add a bench:query on `complexity_census.csv`, or add (verify). | — |
| P2 | ch05:129 | "Streaming `CCSDS 121/122/123` (3-line rolling buffer)" | CCSDS 122.0's DWT needs multi-row strip buffers. | Change to "small line/strip buffers". | CCSDS 122.0-B |
| P2 | ch05:177 | "PCRD-opt … [@itu_t800_jp2k]" | PCRD-opt originates in Taubman 2000 (IEEE TIP 9(7)). | Add that citation. | — |
| P2 | ch05:6 | the abstract | About 104 words, below the minimum of 120. | Extend it. | `wc -w` = 106 including the lead-in |

### Cross-chapter (P2 3)

| Sev | where | problem | fix | evidence |
|---|---|---|---|---|
| P2 | ch01–05 headings | None of the chapters has the `{#sec-chNN-theory}` anchor. All headings carry manual "N.1" numbers while `_quarto.yml` sets `number-sections: true`, so sections will render double-numbered. | Add or rename the anchors. Drop the manual numbers or turn off numbering (this needs a STYLE_GUIDE decision). | `grep -c sec-ch0.-theory` = 0 ×5 |
| P2 | `_quarto.yml` L22–28 | ch01–05 are still commented out (AGENTS §4.1). | Coordinator: register them. | read |
| P2 | Try-It links | The `../../code/chNN/*.py` links all resolve on disk, but there is no `resources:` entry in `_quarto.yml` (not rendered, so the HTML link target is unverified). | Add `resources`, or use the repo URL. | grep |

---

### What I checked and found correct

- **Scripts and tests:** all 5 scripts run, and `.venv/bin/pytest -q code/ch01..ch05` gives 10 passed. Numbers that match:
  - ch04: hex values `0x40490fd0`, `0x80000000`, `0x000116c2`, `0x7fc00000` and the RCT (210,185,92) → (168,−93,25) → round trip match the prose exactly.
  - ch02: H=1.75, D_KL=0.25, H(p,q)=2.00 match.
  - ch03: TB=256; 128/40 = 3.2×; relative error 2.85e−15.
  - ch01: uniform_noise 4107 ≥ 4096 B.
- **ch01:** 117,440,512 B = 112 MiB and 1.342 GB; 12 B = 1.5 bpp = 5.33×; 128 B RLE; ramp table, 15 distinct values and planar $\hat x[2,3]=80$; $H(0.05)=0.2864$; float32 2–30 °C exponents 128..131; $\sum 2^k=2^n-1$; 1/1024 < 0.001; RFC 1951 STORED and RFC 8878 Raw_Block.
- **ch02:**
  - Basic results: 12.5% savings; KL arithmetic; conditional H = 0.6275; Gaussian h; $h(aX)$; $H(X^\Delta)$.
  - Proofs: McMillan sketch; $E\ell-H=D_{KL}+\log(1/Z)$.
  - Rate-distortion: Gaussian R(D); 6.0206 dB/bit; reverse water-filling; Laplacian–MAE R(D); Gish–Pierce 0.25461 b and 1.5329 dB.
  - Exercises: Ex. 6 is solvable (λ=0.5833, band 4 gets 0 bits); p=(.97,.01,.01,.01) gives H=0.242.
- **ch03:**
  - NTSC: YIQ rows sum to 0; 31% and 12%; f_sc = 227.5 f_H = 3,579,545 Hz with f_H = 15,734.27 Hz.
  - Radar: 15 km and 15 m range resolution; PCR 1000; sinc sidelobe 13.26 dB.
  - Morse: durations E1, T3, I3, A5, Q/J/Y 13 τ; 576×/2304×.
  - Formulas and exercises: μ-law and A-law formulas and inverse; Ex. 7 r = 2.53 mm, and 20 lp/mm is exactly Nyquist for 25 µm.
  - Patents: US1647 (1840-06-20) and US5957 (1848-12-05) confirmed on Google Patents.
- **ch04:**
  - Formulas: IEEE-754 cases; NaN count 2²⁴−2; −2490.75 m example; dead-zone 2Δ; Lloyd–Max derivatives; Floyd–Steinberg kernel.
  - Float formats: fp16 65504 and 2⁻¹⁰; bf16 3.39e38; fp32 3.40e38; fp64 1.80e308; ULP(1e6) = 2⁻⁴.
  - Color and lattices: hexagonal 13.4%; sRGB constants; HLG a; K_R/K_B for BT.601/709/2020; XYB bias 0.00379307.
  - Layouts and tags: Morton (1,1)→3 and 4→(2,0) with a √2 jump; BSQ/BIL/BIP orders; TIFF tags GDAL_NODATA = 42113 and PREDICTOR 317/3 per `/usr/include/x86_64-linux-gnu/tiff.h`.
- **ch05:**
  - Worked example: LERC q = 0..18 fits in 5 bits, float32 reconstruction error is 0.0; all MSB bytes are 0x41 (exponent 130).
  - Theory: ZFP fixed-rate 2 bpv; Pareto definition; KKT slope equalization; convex-hull caveat.
  - Exercises: Ex. 6 R₁=2.5, R₂=1.5; Ex. 2 has B dominated.
- **Citations:** 0 missing keys. Every entry has a doi or url. `merge_bibliography` reports 0 conflicts. All **34 DOIs** were checked on Crossref (≤1 req/s) and every title matches the cited work.
- **pdflatex:** the current files contain no unsafe unicode outside math (`— – × è é É ³` compile, tested). All 5 chapters have all three exercise tiers.

---

## Appendix B — Phase 4 review — p4rev-2 — ch06, ch07, ch08, ch09 (Part II)

Reviewer: p4rev-2 (read-only). Scratch: /tmp/p4rev-p4rev-2/. Toolchain: `.venv/bin/python`, GDAL 3.13.2 (osgeo), zstd CLI 1.5.7, imagecodecs 2026.11.11, `/usr/include/x86_64-linux-gnu/tiff.h`, RFC 8878 text (rfc-editor.org), Crossref API, Google Patents.


**Totals: P0 = 14, P1 = 19, P2 = 35**

Global: `.venv/bin/pytest -q code/ch06 code/ch07 code/ch08 code/ch09` → 9 passed. All four demo scripts run cleanly. All `[@key]` resolve to their paired `.bibtex` (zero missing/extra keys in all 4 chapters). All 27 DOIs resolve on Crossref to the cited title (no wrong-paper DOI). All 18 non-DOI URLs return HTTP 200.

---

### ch06-entropy-coding.qmd (P0=1, P1=5, P2=9)

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch06…qmd:186 | "`ryg_rans` [@ch06_giesen2014rans], used in `JPEG XL` and `AV1`/`Pcodec` variants" | AV1 has no rANS; it uses the Daala-derived multi-symbol range coder (the chapter says so itself at L212). Pcodec uses **tANS**, not rANS (chapter's own L190, L215). | "…used in `JPEG XL`, `nvCOMP` and `Draco`" (matches the L214 table). Drop AV1 and Pcodec. | Chapter L190, L212, L214, L215 contradict L186 |
| P1 | ch06…qmd:95 | "$H(X) \le \mathbb{E}[\ell(X)] < H(X) + p_{\max} + 0.086 \le H(X) + 1$" | The final "≤ H+1" fails whenever p_max > 0.914 (the chapter's own 99%/1% example at L18 gives p_max+0.086 = 1.076). Gallager's p_max+0.086 bound is stated for p_max < 1/2. The bound is also uncited. | Write $H \le E[\ell] < H+1$, then add: "Gallager (1978) tightens the redundancy to $\le p_{\max}+0.086$ for $p_{\max}<1/2$." Add a bib entry, doi 10.1109/TIT.1978.1055959. | Arithmetic check; Crossref 10.1109/TIT.1978.1055959 = "Variations on a theme by Huffman" |
| P1 | ch06…qmd:105 | "it stores weights $w_s = 12 - \ell_s$ (or $0$ if absent)" | RFC 8878 §4.2.1 gives `Number_of_Bits = Max_Number_of_Bits + 1 - Weight`, so the weight is Max_Number_of_Bits+1−ℓ. "12−ℓ" only holds when the maximum depth is 11. | $w_s = \text{Max\_Number\_of\_Bits} + 1 - \ell_s$ (Max_Number_of_Bits ≤ 11, derived from the weights) | rfc8878.txt lines 1544–1586 |
| P1 | ch06…qmd:157 | "`fs = 1..max` selects Rice parameter $k = fs - 1$, and `fs = max` signals an incompressible raw block" | Contradicts itself: `max` is both a Rice selector and the raw escape. | Give one consistent mapping: code 0 = all-zero block, code k+1 = Rice k for k < fsmax, code fsmax+1 = raw (fsmax = 6/14/25 for 1/2/4-byte pixels). Verify against cfitsio `ricecomp.c`. | Internal contradiction (I did not have cfitsio source locally; take the mapping values from ricecomp.c) |
| P1 | ch06…qmd:161 | "kept arithmetic coding *optional* in `JPEG-1` (1992) and blocked it in `libjpeg` until late 2008" | "late 2008" has no citation. IJG first shipped arithmetic coding in libjpeg release 7 (June 2009). The two patent numbers are correct but uncited. | Change to "until IJG libjpeg v7 (2009) (verify)". Add bib entries for US4122440A (issued 1978-10-24) and US4905297A (issued 1990-02-27). | Google Patents DC.date "issue": US4122440 1978-10-24; US4905297 1990-02-27 |
| P1 | ch06…qmd:69 | "`19/64` = `0.010011₂`" | U+2082 (SUBSCRIPT TWO) has no pdflatex mapping, and `_quarto.yml` (pdf-engine: pdflatex) has no header-includes, so the PDF build fails. | `$0.010011_2$` | Unicode scan; `_quarto.yml` L128 |
| P2 | ch06…qmd:36 | "across three classic coders, matching `code/ch06/entropy_coders_demo.py`" | The script has no arithmetic or range coder, despite its docstring claiming "Range/Arithmetic". Step 3 (L60–69) is not verified by any code. | Add a small integer interval-narrowing function plus a test, or reword to "Huffman, Golomb-Rice and rANS steps match the script". | `cat code/ch06/entropy_coders_demo.py` |
| P2 | ch06…qmd:254 | "on a 64-symbol stream `\"AAAAAAA...\"` … (`~0.54` bits/sym)" | An all-'A' stream costs 0.192 b/sym (final state 4995, 1 byte). 0.54 needs a 56A/8B mix (measured 0.5434 b/sym, entropy 0.5436). That figure also ignores the final-state flush: with a 16-bit flush the cost is 0.75 b/sym. | "…on a 64-symbol stream with 56 'A' and 8 'B' (`~0.54` b/sym before flushing the final state)" | `rans_encode(list(('A'*7+'B')*8),{'A':7,'B':1},3)` → state 1759, 4 bytes |
| P2 | ch06…qmd:112 | "Solomon Golomb [@ch06_golomb1966] proved that for parameter θ, the optimal prefix code…" | Golomb 1966 treats the θ^M = 1/2 case. Optimality for every θ was proved by Gallager & Van Voorhis (1975). The sentence also says "two-sided Laplacian" and then gives the one-sided $(1-\theta)\theta^n$. | Cite Gallager & Van Voorhis 1975 (doi 10.1109/TIT.1975.1055357). Say the geometric law applies to the zigzag-mapped $n$. | Crossref 10.1109/TIT.1975.1055357 = "Optimal source codes for geometrically distributed integer alphabets" |
| P2 | ch06…qmd:150 | "(integer `A in [0x8000, 0xFFFF)`)" | The range is half-open at the wrong place: A can equal 0xFFFF. | `0x8000 ≤ A ≤ 0xFFFF` | T.800 Annex C (MQ register is 16 bits) |
| P2 | ch06…qmd:156–158 | "Golomb-Rice Block Headers in Astronomical `FITS RICE_1`" callout | A Golomb-Rice callout sits inside §6.5 (Arithmetic/MQ/CABAC). | Move it to §6.4 | — |
| P2 | ch06…qmd:122 | "emit `LIMIT` unary ones as an escape flag followed by the raw `bpp`-bit binary integer" | JPEG-LS (T.87 A.5.3) actually emits LIMIT−qbpp−1 unary bits, then qbpp bits of (MErrval−1). | Add "(simplified; JPEG-LS uses LIMIT−qbpp−1 …)" | T.87 A.5.3 (verify) |
| P2 | ch06…qmd:101 | "**Package-Merge** algorithm (Larmore & Hirschberg)" | Specific algorithm attribution with no citation | Add a bib entry (Larmore & Hirschberg 1990, JACM) | — |
| P2 | ch06….bibtex:28 | "journal = {IEEE Transactions on Communications}" (rice1971) | Crossref container title is "IEEE Transactions on Communication Technology" | Fix the journal name | Crossref 10.1109/TCOM.1971.1090789 |
| P2 | ch06…qmd:90,206 | `## 6.3 … {#sec-ch06-huffman}`, `## 6.7 Comparative Entropy Coder Summary` | STYLE_GUIDE skeleton requires an N.3 `{#sec-ch06-theory}` anchor. §6.7 has no anchor at all. | Add `{#sec-ch06-theory}` (or document the deviation) and an anchor for 6.7 | STYLE_GUIDE.md §2 |

**Verified correct (ch06):**
- H = 1.75 b/day; H(0.99/0.01) = 0.0808; 1/0.0808 = 12.4×; −log2 0.99 = 0.0145.
- Canonical Huffman codes 0/10/11, 6 bits.
- Zigzag and Rice k=2 bitstring `0000010100111010` (16 b) matches the script.
- Arithmetic interval [304,320) and 19/64 = 0.010011b.
- rANS states 512 → 2052 → 4104 → 16422, the LIFO decode, and log2(16422/256) = 6.003; all match the script output.
- rANS renormalization bound x ≥ (bL/M)·F_s.
- FSE step = M/2 + M/8 + 3 (odd).
- RFC 8878 accuracy-log maxima 9/9/8, Huffman-weights FSE max 6, Huffman max 11 bits.
- DEFLATE 15-bit and JPEG 16-bit code-length caps.
- CCSDS second-extension formula and 0.5 b/sample.
- JPEG-LS k rule.
- MQ 47 states and 0xFF bit-stuffing.
- CABAC α ≈ 0.949 and 64×4 rangeTabLPS.
- CVE-2023-4863 is the libwebp Huffman overflow.

---

### ch07-dictionary-context.qmd (P0=4, P1=6, P2=10)

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch07…qmd:63–64 | "`BWT = \"CCABBBBBBBBAAAAA\"` (`primary_idx = 0` …)" and "transforms `\"CCABBBBBBBBAAAAA\"` into `[67, 0, 67, 0, …]`" | The BWT string is wrong. The script's rotation sort gives **`CCBBBBBAAAAAAABB`** with primary 0. The printed MTF list belongs to that true string; MTF of the quoted string would begin `[67,0,66,…]`. | Replace both occurrences with `CCBBBBBAAAAAAABB`, and update "grouped all B's and all A's" to "B×5, A×7, B×2 runs". | `sorted(range(16), key=lambda i: s[i:]+s[:i])` → `b'CCBBBBBAAAAAAABB' 0` |
| P0 | ch07…qmd:186 | "(`Offset_Value = offset - 3` for new offsets `> 3`)" | The sign is inverted. RFC 8878: "if Offset_Value > 3, then the offset is Offset_Value − 3", i.e. Offset_Value = offset + 3. The same callout says "pays for offset = 4096 + 3", which contradicts the parenthetical. | "(`offset = Offset_Value − 3`, i.e. `Offset_Value = offset + 3`, for `Offset_Value > 3`)" | rfc8878.txt L1066, L1196 |
| P0 | ch07…qmd:181 | "a single scanline spans `32,768` bytes—already exceeding `DEFLATE`'s entire `32 KiB` window … *cannot see* its vertical neighbor" | 32,768 B equals the window, and RFC 1951 distances run 1..32,768 inclusive, so (r−1,c) is exactly reachable. | Use a `16384 × 16384` float32 DEM (65,536 B/row), or say "8192-wide float32 sits exactly at the window limit". | RFC 1951 distance code 29 = 24,577–32,768 (the chapter's own L110) |
| P0 | ch07…qmd:170 (also :104) | "level `1` (`fast`/`dfast` …) through levels `3..9` (`greedy`/`lazy`/`lazy2`) up to levels `16..22` (`btlazy2`/`btopt`/`btultra2`)"; L104 "`Zstd -3..9`, **lazy matching**" | Wrong level→strategy mapping. Levels 3–4 are dfast, which does no lazy matching. btlazy2 is levels 13–15. | L1–2 fast; L3–4 dfast; L5 greedy; L6–7 lazy; L8–12 lazy2; L13–15 btlazy2; L16–17 btopt; L18 btultra; L19–22 btultra2. At L104 use "Zstd −5..12". | `zstd --ultra -N --show-default-cparams` (v1.5.7) for N = 1…22 |
| P1 | ch07…qmd:58 (+ :254) | "Suppose the encoder reads `\"ABABA\"` starting with `256=\"AB\"`: it emits `256` …, adds `257=\"ABA\"` … wait, on `\"ABABA\"` …" | Draft text, self-correcting ("Wait…wait"), and wrong. Starting fresh, 257="BA". Input "ABABA" never triggers KwKwK (encoder emits [65,66,256,65]). Exercise 4 (L254) repeats "e.g., ABABA". The chapter's own S already triggers KwKwK at table step 5: 258 is emitted right after being created. | Rewrite using "ABABABA" → [65,66,256,258], where 258 = "ABA" = "AB"+"A". Point out that step 5 of the S table hits the same case. Fix Exercise 4. | `lzw_encode_trace(b'ABABA')` = [65,66,256,65]; `b'ABABABA'` = [65,66,256,258] |
| P1 | ch07…qmd:180 vs :19 | "on a clean `128 × 128` vertical linear ramp … raw `Zstd` emits `232` bytes … Why do naive 1D sliding windows struggle so severely" | The demo data are row-constant (row r = byte r × 128), which the Intuition Check (L19) calls "easy for LZ77". The code comment says "Transpose (vertical strips)" but nothing is transposed. On the actual "trap" layout (transposed) zstd gives 148 B raw and 27 B with a Left filter. The numbers 232/23 match the code, but the narrative does not. | Either transpose `grad_2d` in the code (and requote 148 → 27 B), or reword §7.6.2 to say the demo shows predictor gain on the easy layout. Also fix the code comment. | imagecodecs zstd L3: rowconst 232, transposed 148, transposed+left 27 |
| P1 | ch07…qmd:214 | "silently swaps numerals (`6` ↔ `8`) … [@ch07_itut_t88]" | The Xerox incident is cited to the normative spec, which cannot evidence a vendor incident. The line also contains U+2194 "↔" outside math, which breaks pdflatex. | Cite Kriesel (2013) or the Xerox advisory. Use `$\leftrightarrow$`. | Unicode scan (U+2194 L214) |
| P1 | ch07…qmd:92, 118, 205 | "typically shrinks … by `15%–30%` compared to `Group 3`"; "`libdeflate` achieves `2×–3×` higher throughput"; "less than `1%` compression penalty" | Specific quantitative claims with no citation and no `(verify)` | Add sources or `(verify)` | AGENTS.md §1 |
| P1 | ch07….bibtex:95 | `url = {https://www.loc.gov/preservation/digital/formats/}` (burrows1994bwt) | A generic LOC index page, not the primary SRC-124 report | Link the DEC SRC Research Report 124 PDF directly (HP Labs/Compaq tech-report archive) | URL opens the LOC format index |
| P1 | ch07…qmd:126 | "grow from 9 to 10 bits on the `511`th insertion (`EarlyChange=1`, used by `TIFF`) or the `512`th (`GIF`)" | Insertion counts are wrong: TIFF entries start at 258 (256 = Clear, 257 = EOI). The real criterion is the next code/table index reaching 511 (TIFF, one code early) versus 512 (GIF). `EarlyChange` is the PDF LZWDecode parameter name. The encoder/decoder lag in the prior sentence is not why TIFF switches early. | "TIFF switches width when the next free code reaches 511 (one early; PDF calls this EarlyChange=1); GIF switches at 512." | TIFF 6.0 §13 (verify wording) |
| P2 | ch07…qmd:176 | "**pre-trained dictionary** (`<= 112 KiB` default)" | The default is 112,640 B = 110 KiB | "≤ 112,640 B (110 KiB)" | `zstd --help`: "--maxdict … [Default: 112640]" |
| P2 | ch07…qmd:92 | "(`COMPRESSION=CCITTFAX4`)" | The GDAL creation option is `COMPRESS=CCITTFAX4` (TIFF Compression = 4) | Fix the option name | `gdalinfo --format GTiff` |
| P2 | ch07…qmd:169 | "optional varint length extensions" | LZ4 extends lengths with additive 255-saturating bytes, not varints | "optional 255-saturating extra length bytes" | LZ4 block format |
| P2 | ch07…qmd:139,159 | "`900 KiB`", "`100–900 KiB`" | bzip2 block sizes are 100,000-byte units | "100–900 kB" | — |
| P2 | ch07…qmd:258 | "(`2 MiB/row`? Wait: `2,048` bytes/row vs. …)" | Draft text left in an exercise | Remove the "? Wait:" aside | — |
| P2 | ch07…qmd:218 | "`offset == 0` in `LZ77` causes infinite self-copy loops" | A length-bounded copy is not infinite; offset 0 reads the not-yet-written current byte | "…reads uninitialized output; reject offset 0" | — |
| P2 | ch07…qmd:119 | "a literal context model conditioned on the previous byte's upper bits (`lc`, `lp`, `pb`)" | Only `lc` is previous-byte high bits. `lp` is literal position bits; `pb` is position bits for match/length states. | Split the three meanings | LZMA SDK |
| P2 | ch07…qmd:100 | "In 1977 and 1978, … proved that two simple dictionary mechanisms are **asymptotically optimal** for any stationary ergodic source" | LZ78 (1978) proved this. LZ77's optimality for stationary ergodic sources came later (Wyner & Ziv, 1994). | Qualify the claim | (verify) |
| P2 | ch07…qmd:98–165 | No `{#sec-ch07-theory}` anchor | STYLE_GUIDE skeleton deviation | Add the anchor or document the deviation | STYLE_GUIDE §2 |

**Verified correct (ch07):**
- LZ77 tokens `(0,0,A),(0,0,B),(2,6,C),(7,7,None)`.
- LZW table and output `[65,66,256,258,66,67,259,256,67]`, traced by hand and matching the script.
- MTF output and its count of 12 zeros.
- BANANA rotations, F/L columns, primary 3.
- PackBits ranges and 1/128 = 0.78%.
- T.4 pass code 0001, horizontal 001, V-mode 1–7 bits, K = 2/4; JBIG1 10-pixel template.
- DEFLATE length/distance code examples (257, 265, 285; 0, 4, 29); stored-block 5 B/64 KiB = 0.008%; HLIT/HDIST/HCLEN counts.
- US4558302 issued 1985-12-10 (Google Patents).
- zstd magic `28 B5 2F FD` and Window_Descriptor formula; Block_Maximum_Size of 128 KiB applies to both compressed and decompressed sizes (RFC 8878 §3.1.1.2.4).
- 232/23-byte demo numbers.
- bzip2 RLE1 4..255 runs; PPMC escape u/(n+u); PAQ stretch and weight update; DEFLATE 1032× ceiling.
- All ch07 DOIs (Ziv 1977/1978, Storer 1982, Welch 1984, Cleary 1984) resolve to the correct titles.

---

### ch08-predictors-preconditioners.qmd (P0=7, P1=5, P2=9)

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch08…qmd:60–64 (+ :172) | "Subtract the preceding byte across the flattened row: Plane 1 deltas: `[0x68, 0x00]` … Plane 2 deltas: `[0x00, 0x01]` … Plane 3 deltas: `[0x00, 0x42]`"; L172 "computes horizontal byte differences (`mod 256`) **within each plane**" | The deltas shown restart in every plane. libtiff, and the chapter's own `tiff_predictor3_encode`, difference across the entire shuffled row (stride = SamplesPerPixel). The true output is `[0x41,0x00, 0x27,0x00, 0x98,0x01, 0xFF,0x42]`. | Requote the deltas as `[0x41,0x00]`, `[0x27,0x00]`, `[0x98,0x01]`, `[0xFF,0x42]`. At L172, replace "within each plane" with "across the whole byte-shuffled row". | GDAL 3.13.2 GTiff DEFLATE+PREDICTOR=3 strip, zlib-decompressed → `41 00 27 00 98 01 ff 42`; `tiff_predictor3_encode` gives the same bytes |
| P0 | ch08…qmd:70 (+ :80) | "verify why the 2D `Lorenzo` predictor … cancels bilinear polynomials exactly" | Contradicted by the chapter's own result two lines later (residual = 1 = a₁₂) and by L162. This is the known Phase-1 error ("Lorenzo is not exact on x·y") carried into the chapter. | "…cancels constant, linear and separable terms exactly and leaves the constant residual a₁₂ on the bilinear term rc" | Hand check: 19 − (14+15−11) = 1 |
| P0 | ch08…qmd:80 | "**3D `Lorenzo`** cancels all 2D/3D multilinear cross-terms in 3D, and quadratic curvature $r^2 + c^2$ leaves constant second-difference residuals!" | (a) 2D Lorenzo gives **zero** residual on r²+c², which is separable g(r)+h(c), as L162 itself states. (b) 3D Lorenzo leaves a₁₂₃ on ijk (L162), so it does not cancel "all 3D multilinear" terms. The step title promises a "Quadratic Bowl" trace that never appears. | "…pure quadratics r²+c² cancel exactly (separable); 3D Lorenzo cancels every term missing at least one axis and leaves a₁₂₃ on ijk." Add the bowl trace or drop it from the title. | numpy: Lorenzo residual on r²+c² = {0} |
| P0 | ch08…qmd:300 | "Prove that on any 2D discrete planar ramp … **all three** of `Paeth`, `MED`, and 2D `Lorenzo` yield exact zero prediction error" | False. Paeth always returns one of A/B/C, so its error is min(\|α\|,\|β\|,\|α+β\|) ≠ 0. MED returns A+B−C only when α and β have opposite signs. | "Prove that 2D Lorenzo is exact on planar ramps; show when MED is exact (sign(α) ≠ sign(β)) and that Paeth is never exact unless α or β = 0." | Script predictors on 10+r+c: Paeth residual {1}, MED {1}; on 50+2r−3c: MED {0}, Paeth {−1} |
| P0 | ch08…qmd:180 | "`TIFF PIXARLOG` (`Tag 32908`) and `SGILOG` (`Tag 34676`) convert … *before* applying `PREDICTOR=2` horizontal differencing and `DEFLATE`" | These are Compression tag values, not tags. PixarLog is **32909** (32908 is PIXARFILM). SGILog uses its own RLE, not Predictor+DEFLATE. PixarLog uses internal differencing + zlib. "11-bit log" describes PixarLog only (LogL is 16-bit). | "`Compression=32909` (PixarLog: 11-bit log + internal delta + zlib) and `Compression=34676/34677` (SGILog/SGILog24: LogL/LogLuv + RLE or packing)" | tiff.h L203–211: `COMPRESSION_PIXARFILM 32908`, `COMPRESSION_PIXARLOG 32909 /* Pixar companded 11bit ZIP */`, `COMPRESSION_SGILOG 34676 /* SGI Log Luminance RLE */` |
| P0 | ch08…qmd:225 | "or just `W` in fast hardware column-oriented mode" | The CCSDS 123 column-oriented local sum uses the sample **above** (4·s_{z,y−1,x}; W only on the first row). That is where the name comes from. | "or 4·N in column-oriented mode" | CCSDS 123.0-B-2 §4.4 local-sum definition |
| P0 | ch08…qmd:185 | "Setting `DISCARD_LSB=2` zeroes the bottom 2 least-significant bits … max error $\le 3$ units"; "for `uint8`, `uint16`, and `int16` rasters" | GDAL rounds to nearest before masking: 0..255 maps to [0,0,4,4,4,4,8,…], max error **2**. It also supports float32 (mantissa bits). | "rounds to the nearest multiple of 2ⁿ (max error 2ⁿ⁻¹ = 2 for n = 2); also applies to float mantissas" | GDAL 3.13.2: uint8 and uint16 DISCARD_LSB=2 max error 2; float32 DISCARD_LSB=12 leaves the low 12 mantissa bits zero |
| P1 | ch08…qmd:128 | "switches seamlessly between horizontal edges (`B`), vertical edges (`A`)" | Reversed. The chapter's own Step 1 vertical edge gave N=B. LOCO-I: MED "tends to pick b where a vertical edge exists left of the current location, a for a horizontal edge above". | "…picks `B` at vertical edges, `A` at horizontal edges…" | L41–45 worked example; Weinberger et al. 2000 §II |
| P1 | ch08…qmd:94 (+ :89, :243) | "`MED`'s exact integer edge switching … avoids `GAP`'s floating-point rounding drift" | The 3.16 vs 0.78 gap is mostly a boundary artifact in `predict_gap_calic`. At c=0, w1=ww=0 forces diff>80, so the prediction is 0 and column 0's mean \|res\| is 122.5. Excluding column 0: GAP 1.26, MED 0.75. | Replicate N for W at c=0 in the code and requote, or explain the boundary effect | /tmp one-off on the script terrain: gap col0 122.47, gap excl. col0 1.265, med excl. col0 0.748 |
| P1 | ch08…qmd:89 | "Mean absolute residual … Raw (No Predictor) `~128`" | The script does not print this number. Actual mean \|x\| (x̂=0) = 143.75. | Use `143.75` (and add it to the script output) | `terrain.mean()` = 143.75 |
| P1 | ch08…qmd:171 | "it is **not** intended for raw `float32`/`float64` because floating-point subtraction is non-exact and fails bit-exact integer wraparound" | libtiff PREDICTOR=2 does integer differencing on raw 32/64-bit words, which is bit-exact. The real issue is poor compression of IEEE bit patterns. | "…allowed and lossless on floats (integer differencing of bit patterns) but compresses poorly; use PREDICTOR=3" | GDAL GTiff float32 DEFLATE+PREDICTOR=2 round trip: bit-exact True |
| P1 | ch08….bibtex:123 | `url = {https://ccsds.org/}` (ccsds123) | Homepage, not the primary document (violates the AGENTS.md §1.3 primary-link rule) | Link the CCSDS 123.0-B-2 Blue Book PDF directly (https://ccsds.org/Pubs/123x0b2….pdf) | URL is the homepage |
| P2 | ch08…qmd:80, 174 | "$= \mathbf{18}$? Wait—check …"; "Wait: compare `PREDICTOR=3` …" | Draft text | Remove | — |
| P2 | ch08…qmd:149,153 | "### 8.3.5 … `WebP` Lossless (`VP8L`) 13-Mode Tile Prediction" vs "one of **14 directional spatial predictors**" | Heading says 13, text says 14 (modes 0–13 = 14). Section numbers skip 8.3.4 and 8.4.1. No citation for the WebP lossless spec. | "14-Mode"; renumber; cite RFC 9649 | — |
| P2 | ch08…qmd:14 | "Cutting average prediction error $b$ in half—say from `32` down to `2`" | 32→2 is a 16× cut, not "in half" | "Cutting $b$ by 16× (32 → 2)…" | — |
| P2 | ch08…qmd:146 | "and `x[-1, -1]` to `0` (`c=0`) or `x[r-1, 0]` (`r>1`)" | Garbled. The NW neighbor of (r,0) is the previous line's Ra = x[r−2,0]. | Fix the notation | T.87 A.2.1 (verify) |
| P2 | ch08…qmd:257 | "with signed C `int8` or `int16` arithmetic triggers undefined behavior (UB)" | int8/int16 operands promote to int, so there is no overflow UB. The narrowing conversion is implementation-defined. | Reword | C11 6.3.1.1, 6.3.1.3 |
| P2 | ch08…qmd:216 | "Earlier `NCO` *bit-grooming* alternated masking…" | No citation | Cite Zender 2016 (GMD) | — |
| P2 | ch08….bibtex:100 | `year = {2024}` (afroozeh2024alp) | Crossref issued date is 2023-12-08 (PACMMOD 1(4)) | year = 2023 (or keep the key and note SIGMOD'24) | Crossref 10.1145/3626717 |
| P2 | ch08…qmd:98 | No `{#sec-ch08-theory}` anchor | Skeleton deviation | Add the anchor or document the deviation | STYLE_GUIDE §2 |

**Verified correct (ch08):**
- Paeth, MED and GAP hand traces at the step edge (dh = 90, dv = 0, N chosen). The GAP gradients match the correct CALIC form; |NE−N| ≡ |N−NE|.
- float32 bytes `41680000`/`41680142`.
- Lorenzo 3×3 matrix values and residual 1.
- L162 Lorenzo polynomial statements.
- Laplacian log2(2e) = 2.44.
- Table values 7.47 / 2.42 (3.09×), 0.78 / 3.16, 7,446 / 5,104 (31.5%), all matching the script.
- MED ≡ median proof; LOCO-I gradients D1 = d−b, D2 = b−c, D3 = c−a; 365 contexts; CALIC thresholds 80/32/8 and blend formula; PNG boundary rule.
- Predictor tag 317 (tiff.h).
- NLCD 11−95 → 172.
- Chimp DOI 10.14778/3551793.3551852 resolves to "Chimp" (PVLDB 15).
- Gorilla, ALP, BitRound, Ibarria, SZ3, CALIC and LOCO-I DOIs are correct.
- CCSDS 123 quantizer step 2m+1 and P ≤ 15.

---

### ch09-transforms.qmd (P0=2, P1=3, P2=7)

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch09…qmd:110 | "Because $X_3^2 = 1{,}186.1$ holds nearly **`6%`** of total variance (`20,200`), dropping $X_3$ immediately creates visible Gibbs overshoot (`±17` units!)" | Dropping X₃ gives errors [−9.32, +22.5, −22.5, +9.32] and reconstruction [0.68, 32.5, 77.5, 109.32]: overshoot ±9.3 beyond the plateaus, max deviation 22.5. There is no ±17. Also, 20,200 is total **energy**; the variance about the mean is 8,100. | "…holds 5.9% of total energy (20,200); dropping it overshoots both plateaus by ±9.3 (max error ±22.5)" | scipy `dct/idct(norm='ortho')` on [10,10,100,100] with X[3]=0 |
| P0 | ch09…qmd:17 | "An invertible orthogonal transform (`DCT`, `FFT`, `KLT`, `CDF 5/3`) preserves … total signal energy (Parseval's theorem)" | CDF 5/3 is biorthogonal, not orthogonal, and does not preserve energy (same class of error as the known "ZFP is non-orthogonal" issue). The FFT preserves energy only with unitary normalization. | Remove CDF 5/3 from the list (or say "orthonormal DCT/unitary DFT/KLT; biorthogonal wavelets approximately") | Biorthogonal 5/3 analysis filters are not norm-preserving |
| P1 | ch09…qmd:97 | "**dyadic integer butterfly matrices** (e.g., `[29, 57, 75, 90]` scaled by $2^{-7}$ …)" | Not a row of any HEVC/H.264 matrix I recognize. HEVC: 4-pt DCT {64,83,36}; 4-pt DST-VII {29,55,74,84}; 8-pt odd {89,75,50,18}; 16-pt odd {90,87,80,70,57,43,25,9}. | Use "{64, 83, 36} (HEVC 4-point DCT, ×2⁻⁷ normalization) or {29,55,74,84} (DST-VII)" | H.265 §8.6.4.2 transMatrix (from memory; verify against the spec) |
| P1 | ch09…qmd:120, 153 | "Wim Sweldens [@ch09_sweldens1998lifting] proved that *any* finite-length biorthogonal wavelet filter bank factors…"; "Sweldens … and Calderbank-Daubechies-Sweldens-Yeo … proved via the Euclidean algorithm" | Misattributed. The factorization theorem is Daubechies & Sweldens 1998, J. Fourier Anal. Appl. 4(3):247–269. Sweldens' SIAM paper is the lifting construction; Calderbank et al. cover integer-to-integer maps. | Add bib `ch09_daubechies1998factoring` (doi 10.1007/BF02476026) and cite it at both lines | Crossref 10.1007/BF02476026 = "Factoring wavelet transforms into lifting steps" (1998, 4, 247–269) |
| P1 | ch09…qmd:140–146 | "**`LL₁`** …", "`LL₂, HL₂, LH₂, HH₂`", "`LL_L` through `LL₁`" | U+2081/U+2082 subscripts (10 occurrences) have no pdflatex mapping, so the PDF build breaks | `$LL_1$` etc. | Unicode scan; `_quarto.yml` pdflatex with no header-includes |
| P2 | ch09…qmd:105 | "$X_2 = \frac{1}{2}(10 - 12 - 14 + 16)\cos\frac{\pi}{4}$" | Extra cos(π/4) factor. Orthonormal X₂ = ½(x₀−x₁−x₂+x₃). (The value 0 is unaffected.) | Drop cos(π/4) or use √½·cos(π/4) | Hand derivation from eq-ch09-dct2 |
| P2 | ch09…qmd:107 | "capture **`99.985%`**" | 695.8996/696 = 99.9856%, which rounds to 99.986% | `99.986%` | scipy dct: 0.99985560 |
| P2 | ch09…qmd:211 | "Every 2D/3D transform in @sec-ch09-spectral-tensor (`DCT`, `DWT`, `ZFP`, `MGARD`)" | DCT and DWT are in §9.3/§9.4, not §9.5 | Reference @sec-ch09-dft-dct, @sec-ch09-wavelets-lifting and @sec-ch09-spectral-tensor | — |
| P2 | ch09…qmd:222 | "when an encoder's floating-point `DCT` differed slightly from a decoder's integer `IDCT`" | Drift comes from a mismatch between the encoder's reconstruction **IDCT** and the decoder's IDCT | Reword | IEEE 1180 scope |
| P2 | ch09…qmd:185 | "Optimal stationary `AR(1)` compaction" | The DCT is only asymptotically KLT-equivalent as ρ→1 (as L86 correctly says) | "Near-KLT for AR(1), ρ→1" | — |
| P2 | ch09…qmd:95 | "**11 multiplications and 29 additions** … **5 multiplications and 29 additions**" | Values are correct but have no LLM 1989 / AAN 1988 citations | Add bib entries | — |
| P2 | ch09…qmd:69 | No `{#sec-ch09-theory}` anchor | Skeleton deviation | Add the anchor or document the deviation | STYLE_GUIDE §2 |

**Verified correct (ch09):**
- CDF 5/3 lifting by hand: d = [0,−41,0,2], s = [10,4,90,105], exact inverse. WSS boundary conventions s₄ = s₃ and d₋₁ = d₀ match T.800 and the script.
- DCT-II 8-point coefficients match the script.
- 4-point DCT values 26 / −4.46 / 0 / −0.32 and 110 / −83.15 / 0 / 34.44; X₃² = 1186.1.
- KLT 99.74% and DCT 56.19% match the script.
- KLT 2×2 eigenvalues 1±ρ, 99% and 50×.
- CDF 9/7 lifting constants α, β, γ, δ and K = 1.230174 (T.800 value).
- HL = vertical edges.
- COG overview overhead 33%.
- 8×8 direct-DCT count of 1,024 multiplications.
- Try-It quadratic: 5/3 interior d = −1 (constant).
- All ch09 DOIs (Cooley-Tukey, Ahmed 1974, Hotelling 1933, Sweldens 1998, Calderbank 1998, Lindstrom 2014, Ainsworth 2019, De Lathauwer 2000, TTHRESH 2020) resolve to the correct titles.
- ch09 does not repeat the "ZFP orthogonal" error (L177 and L188 claim only shifts/adds).

---

## Appendix C — Phase 4 review — p4rev-3 — ch10–ch15

Reviewer: p4rev-3 (read-only). Scope: `book/chapters/ch10..ch15-*.qmd`, paired `.bibtex`, `code/ch10..ch15/`.
Scratch: `/tmp/p4rev-p4rev-3/`. All scripts were run with `.venv/bin/python` from the repo root. `.venv/bin/pytest -q code/ch10 … code/ch15` gives 13 passed.

**Totals: P0 = 13, P1 = 16, P2 = 47**

Cross-cutting notes, not counted:
- `tools/check_book.py` reports all six chapters as "Unregistered .qmd file not active in _quarto.yml". Their entries are commented out at `_quarto.yml:39-47`. This looks like a deliberate drafting state. AGENTS.md §4.1 requires registration before release.
- The six chapters contain 35 `(verify)` tokens in total, mostly in Benchmark Spotlight tables. That is expected before Phase 3 and Phase 7.
- I checked all 32 DOIs in the six `.bibtex` files against Crossref (1 req/s). **Every DOI resolves to the cited title.** No P0 DOI mismatches. Key parity is clean: every `[@key]` resolves, and there are no unused entries.
- Known Phase-1 errors carried into the chapters: P2-14 (DISTS), P2-15 (∇·u), P2-16 (libaec RSI), P2-18 (VP8L 5 transforms), P2-19 (AV1 64×64), P2-20 (QOI "4-op", 10–50×). They are marked "(inherited)" below. The Chimp, ZFP, JPEG XS, Lorenzo, CALIC and patent-date items from the brief do not occur in this slice. Pence 2010 (doi 10.1086/656249) is correctly used for the FITS q-rule.
- pdflatex: `_quarto.yml` has no `\newunicodechar` or header-includes. × ± ° – — é è map through utf8.def/textcomp and are safe. ∞ (U+221E), μ (U+03BC) and ₂ (U+2082) are **not** mapped and will stop pdflatex.

---

### ch10 — Mathematical, Statistical, and Numerical Error Metrics

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch10-math-error-metrics.qmd:62 | "nearly twice as large because `1000.1` sits in a different binary binade relative to $1000.0$ than $1.0001$ does relative to $1.0$" | False. 1000.0 and 1000.1 are both in the same binade [512, 1024). The ratio is 1638 vs 839 ≈ 1.95 because 1000/512 = 1.953: 1000 sits near the **top** of its binade, so its relative ULP spacing is about 1.95× finer than at 1.0, which sits at the bottom of its binade. | "…because relative ULP spacing varies by up to 2× within a binade: 1000 ≈ 1.95·2^9 sits near the top of [512, 1024), while 1.0 sits at the bottom of [1, 2)." | python: `np.float32(1000.1).view(uint32)-np.float32(1000.0).view(uint32)` = 1638; 1000/512 = 1.953 |
| P0 | ch10:146 | "IEEE-754 quiet/signaling `NaN` bit patterns (`0x7FC00000`..`0x7FFFFFFF` and `0xFFC00000`..`0xFFFFFFFF`)" | These ranges contain only the **quiet** NaNs. Signaling NaNs are 0x7F800001..0x7FBFFFFF (and the 0xFF8… mirror). | "NaN patterns: `0x7F800001`..`0x7FFFFFFF` and `0xFF800001`..`0xFFFFFFFF` (quiet NaNs: fraction MSB = 1, i.e. `0x7FC00000`..)" | IEEE 754-2019 §3.4/§6.2.1 (exp all-ones, fraction ≠ 0; quiet bit = fraction MSB) |
| P2 | ch10:10 | "`31.6 cm` too low at a single point … both surveys produce the exact same Mean Squared Error ($\mathrm{MSE} = 1\text{ cm}^2$)" | 31.6²/1000 = 0.99856, which is not exactly 1. | "√1000 ≈ 31.62 cm", or replace "exact" with "≈". | python |
| P2 | ch10:21 | "`` `$L_\infty$` ignores the average completely``" | Math inside a code span renders literally as `$L_\infty$`. | Drop the backticks. | source |
| P2 | ch10:62 | "(the exact same `10^{-4}` *relative* perturbation!)" | A LaTeX exponent inside a code span renders as the literal text `10^{-4}`. | `$10^{-4}$` | source |
| P2 | ch10:116 | "`CCSDS 123.0-B-2` … and `SZ3` … distinguish absolute error bounds …, value-range relative bounds …, and pointwise relative bounds" | CCSDS 123.0-B-2 defines only absolute and (sample-magnitude) relative limits. It has no value-range-relative mode, but the sentence credits both standards with all three. | Separate CCSDS (absolute / sample-relative) from SZ3 (ABS / value-range REL / …). | CCSDS 123.0-B-2 §4.8.2 |
| P2 | code/ch10/math_metrics_demo.py:1, :51-58 | docstring "…ULP error, and PSD roll-off."; `def to_ordered(...)` … `_ = to_ordered` | No PSD is computed. `to_ordered` is dead code kept alive by a placeholder assignment. | Fix the docstring and delete `to_ordered`. | source; script output |

**Verified correct (ch10):**
- Table tbl-ch10-mse-illusion matches script output exactly: MSE 100, PSNR 28.13, MAE 10/10/0.16, L∞ 10/10/640, Bias +10/0/+0.16.
- 640²/4096 = 100. The checkerboard sign matches the code.
- 1.0f = 0x3F800000 = 1,065,353,216. 0x3F800347 = 1,065,354,055 gives 839 ULP. 1000→1000.1 = 1638 ULP. ±0 = 0. 0x80000000 = 2,147,483,648.
- MAE ≤ RMSE ≤ L∞ ≤ √N·RMSE. 20·log10(65535/4095) = 24.08.
- 2⁻¹²⁶ ≈ 1.175e-38. 8,388,607 subnormals, spaced 2⁻¹⁴⁹ ≈ 1.401e-45.
- k = 10 gives 14 bits ≈ 4.21 digits, with round-to-nearest ULP ≤ 512.
- 32768² float32 = 4 GiB, so the float64 pair = 16 GiB.
- The Ex 6 norm chain is correct.
- 0.001 % / 10,000 % relative-error example.
- All DOIs match Crossref.

---

### ch11 — Perceptual Quality and the HVS

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P1 | ch11-perceptual-metrics.qmd:109 | "`` `(-∞, 100]` ``" | Raw U+221E is not mapped by utf8.def, so pdflatex errors. | `$(-\infty, 100]$` | non-ASCII scan; no newunicodechar in `_quarto.yml` |
| P1 | ch11:61 | "a phone held at `25 cm` maps `1` pixel to fewer cycles/degree than a billboard at `10 m`, so a compression artifact invisible on a mobile feed can look glaring…" | Direction reversed. Using the chapter's own ppd formula (L133): a 0.055 mm pixel at 250 mm gives ≈ 79 ppd, while a ~10 mm billboard pixel at 10 m gives ≈ 17 ppd. Pixel-scale artifacts sit at **more** cpd on the phone, which is why they hide there. | "…maps a 1-pixel feature to **more** cycles/degree (higher ppd) than a billboard or a zoomed desktop view, so…" | 250/(57.296·0.055) = 79.3; 10000/(57.296·10) = 17.5 |
| P2 | ch11:10 | "**13.7 dB better**" | 40.172 − 26.547 = 13.63 dB. 13.7 comes from subtracting the rounded values. | "13.6 dB" | python |
| P2 | ch11:78 | "saves `33%–50%` … via `4:2:0`" | 4:2:0 saves exactly 50 %. 33 % is the 4:2:2 figure. ch15:80 already says 50 %. | "33 % (4:2:2) or 50 % (4:2:0)" | arithmetic |
| P2 | ch11:92 | "$\alpha_5 = \beta_j = \gamma_j \in \{0.0448, …, 0.1333\}$" | α appears only at j = 5 (α₅ = 0.1333). The weights themselves are correct. | "$\beta_j=\gamma_j=(0.0448,…,0.1333)$, $\alpha_5=0.1333$" | Wang 2003 |
| P2 | ch11:92 | "by $\lfloor \min(H, W) / 256 \rfloor$" | Wang's reference `ssim.m` uses `f = max(1, round(min(M,N)/256))`, i.e. round. | round(·) | Wang ssim.m |
| P2 | ch11:100 | "Notice two remarkable properties" | The text then lists three. | "three" | text |
| P2 | ch11:138 | "`VMAF` (2017)" | VMAF was released publicly in June 2016. 2017 is the date of the cited paper. | "VMAF (2016)" | Netflix TechBlog, Jun 2016 |
| P2 | ch11:138 | "codec developers tuned quantization tables by maximizing `PSNR`" | Uncited. The T.81 Annex K example tables came from visibility-threshold experiments. | Soften the claim, or cite a source. | T.81 Annex K |
| P2 | ch11:156 | "`15–30%` extra CPU encode time for `15–25%` bitrate savings" | Specific numbers with no citation. | Cite, or add `(verify)`. | no [@key] |
| P2 | ch11:52 | "dilutes the `1`-pixel red stroke by 50–75%" | A 1-row stroke inside 2×2 averaging gives 50 % dilution. The measured drop is 235→124 (47 %). | "≈ 50 % (measured 235 → 124)" | code/ch11 output |
| P2 | ch11-perceptual-metrics.bibtex:120-128 | `year = {2020}, volume = {44}, number = {5}` | (inherited P2-14) Vol. 44(5) is the 2022 issue. Crossref lists no volume for the 2020 early-access record. | `year = {2022}`, or remove volume/number. | Crossref 10.1109/TPAMI.2020.3045810 |

**Verified correct (ch11):**
- SSIM hand calc: μ, σ² = 1200 (N−1), C1 = 6.5025, C2 = 58.5225, C3 = 29.26125, l = 0.96415, s(inv) = −0.95239. Matches the script.
- PSNR 20.17 / 26.55 / 40.17.
- 4:2:0 demo values (5.0, 234, 188.0, 124) match the code. The stroke is 48 px = 1.17 %.
- Mannos–Sakrison formula, with a numeric peak at 7.89 cpd.
- SSIM window and constants, C3 = C2/2 reduction. MS-SSIM weights. CIEDE2000 form. XYB definition.
- ppd = 45.25 / 95.2. Φ⁻¹(0.75) = 0.6745.
- All 11 DOIs match Crossref titles.

---

### ch12 — Scientific, Engineering, and Downstream-Task Metrics

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P1 | ch12-scientific-metrics.qmd:15 | "`` `1.0–2.5 μm` ``" | Greek mu U+03BC is not mapped by utf8.def, so pdflatex errors. | `$1.0$–$2.5\,\mu$m` | non-ASCII scan |
| P1 | ch12:68 | "`LERC` with a tight vertical error tolerance (`MAX_Z_ERROR = 0.01 m` or `0.05 m`) … keeping step size below the hydraulic slope drop per pixel (`0.05 m`) preserves continuous drainage" | LERC step = 2·MAX_Z_ERROR, so 0.05 m gives a 0.10 m step, which is above the drop. On the chapter's own DEM a 0.1 m step leaves **15.3 % sinks**; 0 % needs a step ≤ 0.05 m. L179 already uses the correct 2ε relation. | "(`MAX_Z_ERROR = 0.01 m`, step 0.02 m) …; `MAX_Z_ERROR = 0.05 m` (step 0.1 m) still leaves ≈ 15 % sinks" | `/tmp`: D8 on `round(dem/step)*step` gives step 0.2 → 50 %, 0.1 → 15.3 %, 0.05 → 0 % |
| P2 | ch12:6 | "`Pence-Seaman-White` noise floor" | The author order of Pence 2010 is Pence, White, Seaman (L115 and the bibtex have it right). | "`Pence-White-Seaman`" | Crossref 10.1086/656249 |
| P2 | ch12:204 | "compute the maximum step factor $q$ required" | Larger q means a finer step, so the requirement is a **minimum** q (q ≥ 6.46). | "minimum $q$" | √(1+1/(12q²)) ≤ 1.001 ⇒ q ≥ 6.455 |
| P2 | ch12:118 | "lossless `RICE_1` compression ratio leaps from `~1.1×` … to `~4×–6×`" | The overall pipeline is lossy after quantization. The ratios are uncited. | "RICE_1 ratio of the quantized integers…", plus a citation or `(verify)`. | text |
| P2 | ch12:111 | "incompressible flow ($\nabla \cdot \mathbf{u} \approx 0$)" for 2D $\mathbf{u}=(u,v)$ | (inherited P2-15) ∇ₕ·u = −∂w/∂z, which is generally ≠ 0. | "spurious horizontal divergence" | Phase-1 P2-15 |
| P2 | ch12:17 | "invents nonexistent class `42` (evergreen forest)" | Class 42 exists in NLCD. | "invents class `42` where none exists" | NLCD legend |
| P2 | ch12:106 | "excluding land `NaN` masks, as in `HYCOM` [@ch12_bleck2002; @ch12_baker2014]" | Baker 2014 is about CESM climate output, not HYCOM masks. | Cite Baker for the ensemble methodology only. | Crossref title |
| P2 | ch12:78 | "typically demands mean $\mathrm{SAM} < 0.02\text{ rad}$" | Threshold with no citation. | Add a citation or `(verify)`. | no [@key] |

**Verified correct (ch12):**
- 0.5 % grade; diagonal 0.00707. RMSE 0.288. Sinks 0 % → 90.8 % = 178/196, matching the code.
- NDVI 0.7143 / 0.7000 / 0.5714. ΔNDVI −0.0143 / −0.1429 (10.0×). SAM 0.546° / 5.793° (10.6×).
- Horn and aspect (ESRI convention), TPI, D8.
- SID, ENL, coherence, CRB.
- FITS 1/192 = 0.52 % variance (0.26 % σ). Ex 5 Δ = 1.25.
- CT window: 8 HU = 10 %. DICOM (0028,2110). Spearman formula.
- All 17 DOIs match Crossref.

---

### ch13 — Bi-Level, Document, Line-Art, and Palette Codecs

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch13-bilevel-palette-codecs.qmd:131 | "Pass 7 `(1,2,0,2)` (… `1/2` of pixels)" | Adam7 pass 7 has column step **1**: (1,2,0,1). With step 2 the pass covers 1/4 of pixels, which contradicts the stated 1/2, and pixels are left uncovered. | "Pass 7 `(1,2,0,1)`" | PNG spec Adam7 table (col_inc 1 for pass 7) |
| P0 | ch13:124 | "tracking smooth linear gradients exactly ($x - p = 0$!)" | Paeth outputs a, b or c, never p. On the plane x = 10r + 5c, p is exact but Paeth picks a, leaving residual 5. Paeth is exact only for purely horizontal or vertical ramps. | "…exact on purely horizontal/vertical ramps; oblique planes leave a residual equal to the smaller gradient component" | hand calc: a = x−5, b = x−10, c = x−15 → p = x, d_a = 5 is min |
| P0 | ch13:142 (also :218) | "applies a cascade of up to five reversible image transforms"; "via 5 coupled spatial/color/palette transforms" | (inherited P2-18) VP8L defines **four** transform types. LZ77 + cache + Huffman is entropy coding. | "up to four transforms, followed by 2D-LZ77/cache/Huffman" | WebP Lossless spec §4 |
| P0 | ch13:166 | "CompuServe's 1987 `GIF89a` used `LZW`" | GIF87a is from 1987 and GIF89a from 1989 (L100 is correct). | "1987 `GIF87a` (revised 1989 as GIF89a)" | ch13_gif89a |
| P1 | ch13:17 | "for `10×–50×` faster encoding and decoding!" | (inherited P2-20) QOI's own benchmark gives 20–50× faster **encoding** and 3–4× faster **decoding** vs libpng. Uncited, and it contradicts L171/L218. | "20–50× faster encoding, 3–4× faster decoding [@ch13_szablewski_qoi]". Harmonize the size penalty (L17 "few percent", L171 "5–15 %", L218 "~10 %"). | qoiformat.org; Phase-1 P2-20 |
| P1 | ch13:76 | "(`a1 = 151`, matching `b2`? Actually next opposite-color transition on reference row is `b1 = 151`)" | Leftover drafting self-correction. | "(`a1 = 151`; with `a0 = 101` now black, the next reference change to white is `b1 = 151`)" | text |
| P1 | ch13:45, 46, 47, 69 | "`11₂`", "`01110110₂`", "`11111110₂`", "`000000000001₂`" | U+2082 is not mapped by utf8.def, so pdflatex errors (10 occurrences). | `0b…` or `$…_2$` | non-ASCII scan |
| P2 | ch13:23 | "Hand-Tracing `QOI` 4-Op Byte Tags" | (inherited P2-20) QOI has six ops, and the trace uses all six. | "QOI Opcodes" | QOI spec |
| P2 | ch13:204 | "in ~95 lines of Python" | `qoi_trace.py` is 125 lines. | "~125" | `wc -l` |
| P2 | code/ch13/qoi_trace.py:1 | "…and PNG filter comparison." | No PNG filter code in the script. | Fix the docstring. | source |
| P2 | ch13:236 | "an infinite family of distinct opaque RGB colors" | uint8 RGB is finite (≈ 2¹⁸ per slot). | "a large family" | arithmetic |
| P2 | ch13:80 | "`2` pixels above-left/above on the current line" | The 2 current-line pixels are to the left. | "2 pixels to the left on the current line" | T.82 template |
| P2 | ch13:15 vs :81 vs :87 | "`3×–5×`" / "another `2×–4×`" / "`2×–3×`" | Three inconsistent, uncited JBIG2-vs-G4 ratios. | Use one cited figure. | text |
| P2 | ch13:100 | "`` `Clear = 2^{min_code_size}` ``" | LaTeX inside a code span renders literally. | Use math mode. | source |

**Verified correct (ch13):**
- QOI trace byte by byte (hashes 13/11/24; DIFF 0x76; RUN 0xC1/0xC0; LUMA AB 75; INDEX 0D; RGBA ff c8 32 0a 80; pixel-7 hash 24 ≠ pixel 4). 15 + 14 + 8 = 37 B, matching the script.
- 62-run cap; 200 px = 3×FD + CD.
- PackBits rules/32773. T.4/T.6 codes, changing elements, EOL/EOFB. G4 trace VR(1) + V(0) = 4 bits.
- JBIG2 templates 16/13/10. GIF LZW widths/Clear/EOI/LSB-first/255-B.
- PNG signature, filters, Paeth tie order. Adam7 passes 1–6 and fractions.
- VP8L 0x2F, 14 predictors, bundling, 120-entry distance map, cache hash, 5 prefix codes.
- WebP 16383 cap. 40 GB bomb.
- CVE-2021-30860 / CVE-2023-4863 components. TIFFTAG_WEBP_LOSSLESS_EXACT = 65571.

---

### ch14 — LibTIFF and GDAL Ecosystem

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch14-libtiff-gdal-codecs.qmd:138 (also :38, :230) | "(`libtiff` rejects or misbehaves on `PREDICTOR=2` for IEEE floats…)"; ":38 (which fails completely on floats)" | False. libtiff/GDAL accept PREDICTOR=2 on float32 (integer differencing of the bit patterns). It is lossless, and 22 % smaller than PREDICTOR=1 on the chapter's own terrain. | "lossless but suboptimal; prefer PREDICTOR=3" | GDAL 3.13.2 DEFLATE 128² terrain: pred1 50,635 B, pred2 39,309 B (exact round trip), pred3 31,598 B |
| P0 | ch14:135 | "`DISCARD_LSB` uses truncation (not round-to-nearest-even), introducing a slight negative/toward-zero magnitude bias of up to $2^k - 1$ ULPs" | False for GDAL 3.13.2: it **rounds**. float32 with k = 8 gives a bit-pattern delta of −127..+128. uint16 with k = 4 gives −7..+8. | "GDAL rounds to nearest (error ≤ 2ᵏ⁻¹)…" | `/tmp` GDAL test |
| P0 | ch14:232 | "Explain why `GDAL` defaults to creating a `BigTIFF` (`version=43`) when `BIGTIFF=IF_NEEDED` is left unchanged." | Wrong premise. With compression, IF_NEEDED writes **classic** TIFF ("no effect when using a compression"). | Re-pose the question around the classic-TIFF risk and `IF_SAFER`/`YES`. | 50000² uint16 ZSTD → `II*\0`; NONE → `II+\0` |
| P1 | ch14:15 | "if raw size exceeds `4 GiB` even though compressed output would fit below `4 GiB`, `BIGTIFF=IF_SAFER` or `YES` prevents cryptic write failures" | Garbled. The failure case is compressed output **exceeding** 4 GiB while IF_NEEDED, ignored under compression, writes classic TIFF. | Rewrite as in the P0 above. | same test |
| P1 | ch14:100, :104 | "Levels `19..22` enable optimal parsing (`ZSTD_btopt`/`btultra2`)"; "eight … tiers … `fast` (`1–2`) through `lazy2` (`6–15`) up to `btultra2` (`19–22`)" | zstd defaults: 1–2 fast, 3–4 dfast, 5 greedy, 6–7 lazy, 8–12 lazy2, 13–15 btlazy2, 16–17 btopt, 18 btultra, 19–22 btultra2. That is nine strategies, and optimal parsing starts at 16. | Correct the mapping. | `zstd --show-default-cparams -N` |
| P1 | ch14:104 | "Adobe issued PageMaker TIFF Technical Notes introducing `ADOBE_DEFLATE` (`Tag 8`) and `PREDICTOR=3`" | Deflate (8) is in the Adobe *Photoshop* TIFF Technical Notes (2002). Predictor 3 is in *Photoshop TIFF Technical Note 3* (2005). | Correct the attribution and add citations. | web search (chriscox.org TN3, Adobe 2002 notes) |
| P1 | ch14:126 | "for SGI's Radiance renderer" | Radiance is Greg Ward's LBNL system, not SGI's. | "developed at SGI … for HDR images (e.g., Radiance output)" | Larson 1998 JGT |
| P1 | ch14:202 | "enforce `GDAL_TIFF_OVR_BLOCKSIZE` / memory caps on untrusted uploads" | That option sets the block size of generated overviews. It is not a security cap. | Name real limits (cache, dimension, sandbox). | GDAL config-option docs |
| P2 | ch14:147 | "packets of $r$ blocks up to `4,096` samples"; "`<= 4,096` samples" | (inherited P2-16) The RSI is up to 4096 **blocks**. | "blocks" | CCSDS 121.0-B-3 |
| P2 | ch14:28 | "default `1` or `8 KiB`-worth of rows" | The spec default is 2³²−1 (one strip). Writers target about 8 KiB. | Fix. | TIFF 6.0 |
| P2 | ch14:70, :94 | "the complete `TIFFTAG_COMPRESSION (259)` registry" | Leaves out 32771, 32766, 32809, 32908, IT8*, T85/T43, and others. | "principal values" | tiff.h |
| P2 | ch14:104 | "early TIFF writers incremented dictionary bit-width one entry early (`EarlyChange=1`)" | Backwards: standard TIFF LZW is early-change. Old-style writers were not. A ZSTD non-sequitur follows. | Rephrase and move the ZSTD text. | TIFF 6.0 §13 |
| P2 | ch14:104 | "`libtiff 4.0.10+` added … `LERC (34887)`, and `JXL (50002)`" | LERC arrived in 4.3.0. The JXL codec lives in GDAL's internal libtiff. | Split the versions. | libtiff releases; tiff.h |
| P2 | ch14:82, :99 | "PKZIP-era … early PKZIP drafts" | Uncited history. tiff.h says only "legacy tag". | "legacy pre-registration tag" | tiff.h:205 |
| P2 | ch14:100 | "FSE (`tANS`) for match offsets/lengths/literals" | FSE codes literal **lengths**. Literals use Huffman. | Fix. | RFC 8878 §3.1.1.3 |
| P2 | ch14:22 | "`8\text{ B}`" | LaTeX inside a code span. | "8 B" | source |
| P2 | ch14:202 | "`CVE-2023-40745`, `CVE-2023-6228` … in … `LZW`, and strip/tile offset calculations" | Both CVEs are in the **tiffcp** tool. | Map each CVE to its component. | NVD |
| P2 | ch14:203 | "`PROCESSING` / `AREA_OR_POINT` metadata" | AREA_OR_POINT is pixel registration, not precision lineage. | Drop it. | GDAL docs |

**Verified correct (ch14):**
- PREDICTOR=3 trace (hex bytes, planes, diff vector, 7 zeros) matches the script.
- TIFF sizes 49,788 / 30,421 / 32,435 (38.9 %) match the script.
- Header/IFD layouts. LONG8/SLONG8/IFD8 = 16/17/18.
- Every tag number in tbl-ch14-tiff-tags and the LERC/PixarLog/WebP pseudo-tags match tiff.h.
- GDAL defaults/ranges (ZLEVEL 1–12/6, ZSTD 1–22/9, LZMA 0–9/6, PREDICTOR 1). COG LZW/512/min 128/INTERLEAVE TILE/PREDICTOR values.
- 3F7FFFFF→3F800000 byte deltas. SGILOG formula and 0.27 % step.
- JPEG-LS MED/gradients/(3,7,21)/365/mapping/k/NEAR. DICOM .80/.81.
- 5.0 GB. Two DOIs match Crossref.

---

### ch15 — Block-Transform Classic and Modern Image Codecs

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch15-block-transform-codecs.qmd:30 | "giving `[-68, +127]`" | The block max is 228, so the shifted range is **[−68, +100]**. | `[-68, +100]` | 60 + 112 + 56 = 228 |
| P0 | ch15:34 | "`(skip 3, -2), (skip 3, -1), EOB`" | Zig-zag positions 7 and 8 are zero, 9 = (3,0) = −1. The run is **2**. | "(skip 2, −1)" | T.81 zig-zag; script 4×4 output |
| P0 | ch15:36 | "`Q < 50` multiplies steps by `5000 / Q`" | Missing ÷100: the factor is 50/Q. Ex 4 (L200) is correct. | "`(5000/Q)/100`" | IJG scaling; ch15:200 |
| P0 | ch15:139 | "one `16`-bit base value + `14` `6`-bit shifted differences" | 16 + 84 = 100 bits ≠ 112. The actual layout is 16-bit t[0] + 6-bit shift + **15** 6-bit differences = 112 bits = 14 B. | Fix the layout. | OpenEXR B44 `pack()` |
| P1 | ch15:88 | "`4×4` Photo Core Transform applied first, followed optionally by a `4×4` Photo Overlap Transform" | Order reversed. The encoder applies the optional POT before the PCT at each of the two stages. | "optional POT pre-filter, then PCT (two stages)" | ITU-T T.832 |
| P1 | ch15:89 | "(updating context probabilities cleanly per symbol)" | VP8 probabilities are static within a frame and updated only through the frame header. | "per-frame header-signalled probabilities" | RFC 6386 §7, §13 |
| P1 | ch15:90 | "`4×4` up to `64×64` with recursive split/T-split" | (inherited P2-19) AV1 superblocks go up to 128×128. | "up to 128×128" | AV1 spec |
| P1 | ch15:163 | "Out-of-bounds reads/writes in `JPEG XL` modular tree decoding (`CVE-2024-11403`, `CVE-2024-11498`)" | 11403 is an OOB in the JPEG decoder used for JPEG recompression. 11498 is stack exhaustion (DoS). Neither is in modular tree decoding. | Describe each one correctly. | cve.org / NVD |
| P2 | ch15:125 | "ten built-in compression strategies" | The table lists 12 (including HTJ2K256/32). | "twelve" | table |
| P2 | ch15:34 | "grows monotonically" | Q[0,1] = 11 < 16, and Q[7,5] = 100 < Q[6,5] = 121. | "broadly increases" | Annex K |
| P2 | ch15:34 | "all `48` remaining coefficients outside those `5` non-zeros" | 59 zeros in total, of which 48 are outside the 4×4 sub-block. | Clarify. | script nnz 5/64 |
| P2 | ch15:6, :97, :117, :186 | "`~18%–22%`" / "`~20%`" / "`~16%–22%`" | Inconsistent and uncited (the demo measures 18.5 %). | Use one cited figure. | text |
| P2 | ch15:65 | "`SOF3` … Huffman/arithmetic" | Arithmetic lossless is SOF11. | Fix. | T.81 Table B.1 |
| P2 | ch15:157 | "roughly `6×–12×` the decoded RGB pixel count" | 16-bit coefficients use 3–6 B/px, i.e. 1–2× the RGB buffer. | Fix. | arithmetic |
| P2 | ch15:40 | "`JPEG-1`'s fixed 1992 Huffman tables" | DHT tables are per file (L72 says so). | Fix. | T.81 |
| P2 | ch15:100 | "a single tile maxes out at `4096 × 2304` … so giant `16k × 16k` … require multi-tile `grid` items" | The grid requirement comes from level/profile picture-size caps, not the per-tile cap. | Attribute it correctly. | AV1 Annex A |

**Verified correct (ch15):**
- Quantized 4×4, 5/64 non-zero, RMSE 1.57 match the script.
- JXL 4,151 → 3,384 B (−18.5 %), bit-exact.
- PIZ 7,166 B with L∞ 0. PXR24 735 B with L∞ 0.00775, which matches 8 dropped mantissa bits at 1000.
- DCT normalization. Marker codes. Lossless predictors. DICOM .57/.70. JFIF YCbCr. MCUs.
- YCoCg-R. VP8 modes. AV1 56 angles and tile limits.
- B44 43.75 % / B44A 3 B. DWA 45. JPEGTABLESMODE default 1. Ex 7: 1024/4096.

---

## Appendix D — Phase 4 review — p4rev-4 (ch16, ch17, ch18, ch19)

Reviewer: p4rev-4 (read-only). Scratch: /tmp/p4rev-p4rev-4/. All four scripts were run with `.venv/bin/python`, and `.venv/bin/pytest -q code/ch16 code/ch17 code/ch18 code/ch19` passes (10 passed). Citation-key parity between each qmd and its paired .bibtex is exact in all four chapters (no missing keys, no unused keys). Every DOI below resolves on Crossref to the cited title.

**Totals: P0 = 7, P1 = 16, P2 = 33**

---

### ch16-wavelet-codecs.qmd

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch16:205 | "`NPJE` — *National Imagery Transmission Format Standard JPEG 2000 Profile*" | The acronym is expanded wrongly. NPJE stands for **NSIF Preferred JPEG 2000 Encoding**, from the BIIF profile BPJ2K01. Its sibling profile is EPJE (Exploitation Preferred JPEG 2000 Encoding). | Replace with "`NPJE` (*NSIF Preferred JPEG 2000 Encoding*, BIIF profile `BPJ2K01.x`)". Optionally mention EPJE as well. | NGA/DGIWG BPJ2K01 via web search. `gdalinfo --format NITF` lists PROFILE=NPJE/NPJE_VISUALLY_LOSSLESS/NPJE_NUMERICALLY_LOSSLESS and J2KLRA. |
| P1 | ch16:167-171 | "MEL stream (forward-growing)… Why grow `MagSgn`/`MEL` forward from the start of the byte segment and `VLC` backward… without… signaling explicit stream split offsets" | The HT cleanup segment is laid out as `MagSgn` (forward from byte 0) followed by a suffix of length `Scup`. Inside that suffix, MEL grows forward from offset `Lcup−Scup` and VLC grows backward from `Lcup−2`. `Scup` is signalled explicitly in the last two bytes of the segment. So MEL does not start at the beginning of the segment, and one split length *is* signalled (in the segment, not in the packet header). | Describe the layout as MagSgn ∥ [MEL→ … ←VLC], and say that a 12-bit `Scup` suffix length in the final 2 bytes locates the MEL/VLC region. | OpenJPH `src/core/coding/ojph_block_decoder32.cpp:817` `scup = (coded_data[lcup-1] << 4) + (coded_data[lcup-2] & 0xF)`. `mel_init`: `melp->data = bbuf + lcup - scup`. `rev_init`: `vlcp->data = data + lcup - 2`. |
| P1 | ch16:161 | "**HTJ2K keeps the entire Part 1 machinery unchanged**—same… `PCRD-opt` layers, progression orders…" | This overstates the case. The HT block coder is not fully embedded: each code-block has one cleanup pass plus at most 2 refinement passes. Fine-grained quality (SNR) scalability and multi-layer truncation are therefore largely given up. That is the trade-off the JPEG HTJ2K white paper describes. | Add: "except that HT code-blocks are only partially embedded (Cleanup + ≤2 refinement passes), so quality-layer scalability is limited; transcode to Part 1 when SNR scalability is needed." | JPEG.org HTJ2K white paper and htj2k.com, via web search ("not fully embedded… quality scalability largely sacrificed"). Taubman et al. 2019 ICIP (doi 10.1109/ICIP.2019.8803774 verified). |
| P2 | ch16:178, 189 | "`OpenJPEG 2.5+` (partial/full HT decode `(verify)`…" / "HTJ2K decoding support added in recent releases `(verify)`" | The `(verify)` can now be resolved: HTJ2K **decoding** was added in OpenJPEG **2.5.0 (May 2022)**. OpenJPEG still has no HT encoder. | "OpenJPEG ≥ 2.5.0 (decode only)". Remove `(verify)`. | uclouvain/openjpeg NEWS.md, 2.5.0 section: "Decoder: add support for high throughput (HTJ2K) decoding #1381". Local imagecodecs bundles openjpeg 2.5.4. |
| P2 | ch16:231 | "`-co PLT=YES` … `(verify exact PLT creation option name in GDAL JP2OpenJPEG 3.13)`" | The option name is correct, so the `(verify)` can be removed. `TLM=YES` also exists. | Remove the `(verify)`. Optionally add `-co TLM=YES`. | `gdalinfo --format JP2OpenJPEG`: `PLT` boolean, `TLM` boolean, `REVERSIBLE`, `QUALITY`, `PROGRESSION` (default LRCP), `BLOCKXSIZE` default 1024. |
| P2 | ch16:137 | "a 32-bit interval register `C`, a 16-bit interval width `A`" | `C` is the code (lower-bound) register. `A` holds the interval. | Change to "a 32-bit code register `C` and a 16-bit interval register `A`". | ITU-T T.800 Annex C (MQ coder: A = interval, C = code register). |
| P2 | ch16:241 | "`CVE-2020-27845` (out-of-bounds read in packet iterators `opj_pi_next_rlcp`/`rpcl`/`lrcp` in `pi.c` prior to `2.4.0`)" | The cited NVD entry says only "flaw in src/lib/openjp2/pi.c… prior to 2.4.0… untrusted input to openjpeg's **conversion/encoding** functionality". It does not name these functions. The sentence also frames this CVE as a *decoder* bug. | Either cite a source that names the functions (e.g. the Red Hat bugzilla or the upstream fix commit), or reword to "OOB read in `pi.c` reachable via the conversion/encoding path". | NVD API `cves/2.0?cveId=CVE-2020-27845` description. CVE-2021-3575 matches NVD exactly (`color.c:379:42`, `sycc420_to_rgb`). |
| P2 | ch16:215, 220 | "a $256 \times 256$ `uint8` linear gradient tile" / "synthetic noiseless gradient" | The code generates `((xx + 2*yy) % 256)`. That is a sawtooth with 255→0 wrap edges, not a linear ramp. The wrap edges affect the J2K-vs-HT gap the text goes on to explain. | Describe it as "a wrapping (mod-256) diagonal ramp with sharp wrap edges", or change the input. | code/ch16/wavelet_lifting_and_htj2k.py:110-112. |
| P2 | ch16:217-218 | "encoding in `7.42 ms`… `2.84 ms` ($2.6\times$ faster)… `0.48 ms` ($3.0\times$ faster)" | Byte counts reproduce exactly (3,451 / 6,331). Timings do not: my run gave 8.81 / 1.50 / 2.99 / 0.50 ms. | Mark timings as approximate single-run values, or report a median over N runs. | `.venv/bin/python code/ch16/wavelet_lifting_and_htj2k.py`. |
| P2 | ch16:208 | "patent families covering arithmetic coding and `EBCOT` expired (`2008`–`2019`, `Appendix G`)" | This is a specific date range with no citation. | Add patent citations, or mark `(verify)`. | — |

**Verified correct (ch16):**
- 5/3 lifting trace: d=[0,2,2,−2] and s=[10,16,21,13]. The boundary extension s0[4]=x[6]=13 and d[−1]=d[0] matches whole-sample symmetric extension. The k=2 inverse is correct, and the script reproduces it exactly.
- RCT forward/inverse. ICT matrix coefficients. 9/7 lifting constants α, β, γ, δ, K. Dead-zone width 2Δ.
- Code-block bound 2^xcb·2^ycb ≤ 4096. The count of 19 MQ contexts.
- All marker codes (SOC FF4F, EOC FFD9, CAP FF50, CPF FF59, SIZ FF51, COD/COC FF52/53, QCD/QCC FF5C/5D, TLM FF55, PLT FF58, SOT FF90, SOD FF93, SOP FF91, EPH FF92).
- DICOM .202 = HTJ2K RPCL (checked with pydicom).
- NITF IC codes NC/C3/M3/C4/C8 (`gdalinfo --format NITF`). JPWL = T.810 / 15444-11.
- Exercise 1 numbers: 16,777,216 coefficients; 1/4+1/16 ≈ 31%. The "99.6%" figure is right for a 16×-per-axis thumbnail.
- DOIs 10.1109/83.847830 and 10.1109/ICIP.2019.8803774 (authors Taubman, Naman, Mathew; pp. 1079-1083).

---

### ch17-lerc-near-lossless.qmd

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch17:148 | "a single 32-bit float Unit in the Last Place (`ulp(1024.0)`) is $2^{-14} \approx 0.00006104$!" | ulp(1024.0) in float32 is 2^(10−23) = **2^-13 ≈ 1.2207e-4**. 2^-14 is the ulp on [512, 1024). The script's own `max_ulp` is 0.0001220703125, which matches the observed L∞ of 0.000122. | Change to "ulp(1024.0) = $2^{-13} \approx 1.22\times10^{-4}$ (and $2^{-14}$ for values in [512, 1024))". | `np.spacing(np.float32(1024))` = 1.2207e-4. The script prints `'max_ulp': 0.0001220703125`. |
| P0 | ch17:91 | "**Constant block ($z_{\max} - z_{\min} \le 2 \cdot \text{MaxZError}$, or $z_{\max} == z_{\min}$):** Stores a single constant value (`z_min`, or midpoint)" | The condition is wrong. Lerc2 encodes a block as constant iff `(unsigned)((zMax−zMin)/(2·MaxZError) + 0.5) == 0`, i.e. **zMax − zMin < MaxZError**, and it stores zMin. Storing zMin under the prose condition (range up to 2ε) would break the ±ε guarantee. | Change to "($z_{\max}-z_{\min} < \text{MaxZError}$, or $z_{\max}=z_{\min}$): stores `z_min` only". | Esri/lerc `src/LercLib/Lerc2.cpp:1607` (const-block test). `Lerc2.h:337-341` `ComputeMaxVal = (zMax−zMin)/(2·maxZError)`. |
| P0 | ch17:180 | "`DISCARD_LSB` truncates toward zero (creating a slight negative bias on positive values unless round-to-nearest-even is applied externally)" | GDAL rounds to nearest; it does not truncate. On float32 with k=11, 50.6% of values were rounded **up**, the mean signed relative error was +7.8e-7, and the max relative error was 1.21e-4 ≤ 2^-(24−k). On uint16 with k=4, the max absolute error was 8 = 2^(k−1). The stated bound 2^-(23−k) (line 179) is valid but 2× loose. | Say that GDAL rounds to the nearest retained value, and tighten eq-ch17-discard-lsb to $2^{-(24-k)}$ (1.22e-4 for k=11). Delete the bias sentence. | Local GDAL 3.13.2 round-trip, `COMPRESS=ZSTD,PREDICTOR=3,DISCARD_LSB=11` (/tmp/p4rev-p4rev-4/dl.tif). The low 11 bits are all zero after decode. |
| P1 | ch17:165 (also 181) | "Integer up to `32`-bit / `float16` (`uint8`/`uint16` primary)" | JPEG XL also supports float32: there is a lossless float32 Modular path, and GDAL's JPEGXL driver accepts Float32. | Change the dtype cell to "integer ≤ 24/32-bit, float16, **float32**". Soften the "float32 support… narrower" remark at line 181. | imagecodecs `jpegxl_encode(float32, lossless=True)` round-trips bit-exactly (libjxl 0.13.0). `gdalinfo --format JPEGXL`: "Creation Datatypes: Byte UInt16 Float32". |
| P1 | ch17:99 | "`v4` stores **one shared spatial validity mask** when all bands share invalid pixels, and `v6` (`lerc_encode_4D()`) allows a 2D mask *per depth slice*" | This conflates **bands** with **depth**. The shared-vs-per-band mask is the C-API `nMasks` = 0/1/nBands choice. The 4D functions added in C-API 4.0 (Lerc2 v6) do not add a per-depth-slice mask. They add per-band **noData values** so that valid and invalid values can be mixed along nDepth at the same pixel. | Rewrite: "masks are per band (`nMasks` ∈ {0, 1, nBands}). `lerc_encode_4D` (v6) adds per-band `noDataValues` to represent mixed valid/invalid values along `nDepth`." | `Lerc_c_api.h:134` (nMasks comment) and `:272-286` ("support… mix of valid and invalid values at the same pixel… noData value is mapped below the range"). `Lerc2.h` HeaderInfo `noDataVal`, `noDataValOrig` (v6). |
| P1 | ch17:56 | "$\text{NumBits} = \left\lceil \log_2\left(\lfloor N_{\text{steps}} \rfloor + 1\right) \right\rceil$" | The formula is off by one in general. Indices use round-half-up (eq-ch17-quant), so the maximum index is ⌊N+0.5⌋, which can be ⌊N⌋+1. Lerc computes `maxElem = (unsigned)(N + 0.5)` and uses the bits needed for maxElem. Example: N = 4095.6 gives 13 bits in Lerc but 12 by the prose formula. The worked example happens to be unaffected (12 and 5 bits). | Use $\lceil\log_2(\lfloor N+0.5\rfloor+1)\rceil$. | `Lerc2.h:440` `maxElem = (unsigned int)(maxVal + 0.5)`. MORE.md reports the bit count directly as ceil(log2(2929)). |
| P1 | ch17:115 | "a smooth DEM slope rises steadily from `100.0 m` to `120.0 m` across an $8 \times 8$ block at `MaxZError = 0.01 m`. Every pixel along a row steps up by roughly `16` quantized units (`0, 16, 32, 48, ...`)" | The numbers are inconsistent. A 20 m range at a 0.02 m step is 1000 levels (10 bits, which fits "10 or 11 bits"). But 16 units per pixel is 0.32 m/px, i.e. only about 2.2 m across 8 pixels. | Use ~143 units/px (20 m over 7 intervals). Alternatively, keep 16 units/px and change the rise to ~2.3 m (≈7–8 bits). | Hand arithmetic: 20/0.02 = 1000; 16·0.02·7 = 2.24 m. |
| P1 | ch17:215 | "Esri introduced `LERC` in 2012–2015" | The primary source gives different dates: Lerc "started in 2010", and Lerc2 was "re-implemented from scratch in 2014". | Change to "Esri began LERC in 2010 (Lerc1) and re-implemented it as Lerc2 in 2014; open-sourced under Apache-2.0". | Esri/lerc doc/MORE.md, "History" section. |
| P2 | ch17:10 | "to seven decimal digits (`1222.2943 m`)" | 1222.2943 has 4 decimal places and 8 significant digits, which float32 cannot represent (ulp = 1.22e-4; float32(1222.2943) = 1222.29431152). | Change to "to about seven significant digits". | numpy float32. |
| P2 | ch17:33, 44 vs 35-40 | "4 invalid ocean `NoData` pixels marked `-9999.0`" (matrix shows `NaN`) | Prose (−9999), matrix (NaN), and code (0.0 placeholders + mask) disagree. | Pick one sentinel, and say the mask is what matters. | code/ch17/lerc_worked_example.py:72-78. |
| P2 | ch17:86 | "automatically expanding to $16 \times 16$ when the bit budget falls below `1 bpp`" | The header comment says < 1 bpp. The code tests < 1.5 bpp plus byte-count conditions, and keeps 16×16 only if the result is smaller. | Say "tries 16×16 when the 8×8 bit rate is low (≈1–1.5 bpp) and keeps it if smaller". | `Lerc2.h` v1 comment. `Lerc2.cpp:335-355`. |
| P2 | ch17:90 | "**All-invalid block:** Zero data bytes emitted" | The encoder still writes a 1-byte block header. | Change to "a 1-byte block header, no data". | `Lerc2.h:423-424` (`if (numValidPixel == 0 ...) return 1;`). |
| P2 | ch17:86 | "`Lerc_c_api.h` supports eight scalar data types (`enum DataType`)" | The `dt_*` enum is defined in `Lerc_types.h`, not `Lerc_c_api.h`. | Cite `Lerc_types.h`. | `Lerc_types.h:22-30`. |
| P2 | ch17:92-93 | "($N_{\text{steps}} < 2^{30}$)" / "($N_{\text{steps}} \ge 2^{30}$…)" | The 2^30−1 limit applies only to int32/uint32/float/double. Char, byte, short and ushort use 2^15−1. | Add "(2^15−1 for 8/16-bit types)". | `Lerc2.h:686-703` `GetMaxValToQuantize`. |
| P2 | ch17:148 | "IEEE-754 float rounding adds up to $\sim 1\text{ ULP}(|x|)$ on top of `MaxZError`" | Rounding the reconstruction to float32 adds at most 0.5 ULP. The observed excesses are 2.2e-5 (tol 1e-4) and 1.0e-5 (tol 0.01), both < 0.5·1.22e-4. | Change to "≤ 0.5 ULP". | Script output (`observed_linf` vs `max_ulp`). |
| P2 | ch17:258-263 | Key Takeaways (4 bullets) | STYLE_GUIDE asks for 5–8 bullets. | Add one bullet, e.g. the float32-ULP trap. | STYLE_GUIDE §2. |
| P2 | ch17.bibtex `ch17_zstd_rfc8878` | `year = {2018}` | RFC 8878 was published in Feb **2021**. RFC 8478 is the 2018 one. | Set year = 2021. | rfc-editor.org RFC 8878. |

**Verified correct (ch17):**
- Worked-example numbers: Δz = 58.5782, N = 2928.91, 12 bits, n = 310 (error −0.0057), clamp at n = 2929, 144 bits/18 B, N = 29.2891 → 5 bits, n = 3 (error −0.2057). The values match Esri MORE.md, and the script L∞ values (0.005737, 0.894287) match.
- All 10 values in tbl-ch17-sweep match script output exactly: LERC 4.3.0; bpp 29.60/17.51/11.54/8.35/5.33 and 24.67/17.52/11.54/7.83/3.77; L∞ 0/0.000122/0.010010/0.099976/1.000000.
- Derived percentages: 16.7%, 2.77×, 8.50×, 29.4%.
- 500 steps → 9 bits. 512²/8 = 32 KiB.
- TIFF tags: COMPRESSION_LERC 34887, 50674, 65565/65566/65567, and ADD_COMPRESSION 0/1/2 (`/usr/include/x86_64-linux-gnu/tiff.h`).
- COG BLOCKSIZE default 512. MAX_Z_ERROR and MAX_Z_ERROR_OVERVIEW exist in both GTiff and COG (gdalinfo).
- Lerc2 v1–v5 history bullets match the `Lerc2.h` comments. Fletcher-32 is used (`Lerc2.cpp:1051-1063`).
- The 4.2 size caps (2 GB/band in, 2 GB/band out, 4 GB total) match `Lerc_c_api.h:83-85`.
- Huffman gain of 10–30% matches MORE.md.
- JPEG-LS NEAR quantizer and the trace (102 → 103), and the MED formula.
- DICOM 1.2.840.10008.1.2.4.81 (pydicom).
- DOI 10.1109/83.855427.

---

### ch18-remote-sensing-spaceborne.qmd

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch18:85 | "mapped from signed prediction residual $\delta_i$ into a non-negative integer (`0, +1, -1, +2, -2, ...` $\to$ `0, 1, 2, 3, 4, ...`)" | The order is reversed. CCSDS 121.0 and libaec map δ ≥ 0 → 2δ and δ < 0 → 2|δ|−1, so the sequence is **0, −1, +1, −2, +2 → 0, 1, 2, 3, 4**. The chapter's own companion code also uses even = non-negative. | Swap the sign order. Also mention the θ-based fold when |δ| exceeds headroom. | libaec `src/encode.c:239-249` (`d = 2*D` if rising, `2*D-1` if falling). code/ch18/ccsds123_and_baq.py (`mapped_res = 2*q if q >= 0 else -2*q-1`). |
| P0 | ch18:91 | "encodes the quotient $\lfloor x / 2^k \rfloor$ in unary (`k` zeros + `1` stop bit)" | The unary (fundamental-sequence) codeword for quotient m is **m zeros followed by a 1**, not k zeros. | Change to "($\lfloor x/2^k\rfloor$ zeros followed by a `1`)". | CCSDS 121.0-B-3 §5.1 FS codeword. libaec `encode.c` FS emission. |
| P1 | ch18:87 | "tests all split parameters $k \in \{0, 1, \dots, n-2\}$ in parallel" | The upper limit is wrong: k_max = 2^id_len − 3, which is 5, 13 and 29 for 8-, 16- and 32-bit samples (i.e. n−3 for those widths). Also, libaec does not test all k in parallel; it searches heuristically around the previous k. | Change to "$k \le 2^{\text{id\_len}}-3$ (5/13/29 for 8/16/32-bit)", and "selects the best option per block". | libaec `src/encode.c:865` `state->kmax = (1U << state->id_len) - 3`, and the search loop at `:369`. |
| P1 | ch18:111 (also 239) | "**relative** error limits $|s_z(y,x) - \hat{s}_z(y,x)| \le \lfloor r_z |\hat{s}_z(y,x)| / 2^D \rfloor$" | There is a notation clash. In this chapter $\hat{s}$ means the **reconstructed** sample (lines 31-50). The 123.0-B-2 relative limit uses the **predicted** sample value (which the standard writes as ŝ). A bound stated in terms of the reconstructed value would be circular, because the decoder needs m_z(t) before it can reconstruct. | Use the chapter's predicted symbol: $\lfloor r_z|\tilde{s}_z(t)|/2^D\rfloor$, with $m_z=\min(a_z,\cdot)$ when both limits apply. | CCSDS 123.0-B-2 §4.8.2 (maximum error from predicted sample value). Decoder-causality argument. |
| P1 | ch18:63-66, 140 | "mean phase error = `0.147 rad`" (BAQ only) … "preserving high-RCS targets and interferometric phase coherence" | This is selective reporting. The same script run gives FDBAQ a **mean phase error of 0.187 rad, worse than BAQ's 0.147**, but the prose quotes only the BAQ figure and then claims FDBAQ helps phase. | Quote both values (0.147 vs 0.187 rad). Explain that phase degrades on the 2-bit low-SNR blocks, or restrict the phase claim to high-RCS blocks. | `code/ch18/ccsds123_and_baq.py` output: `'FDBAQ_2_4bit': {... 'mean_phase_err_rad': 0.18716}`. |
| P1 | ch18:93 vs code | "`libaec` disables its internal preprocessor (`flags = AEC_DATA_PREPROCESS` off)" | The companion code feeds already-mapped residuals to `imagecodecs.aec_encode` with **default flags**, and that default includes AEC_DATA_PREPROCESS (=8). libaec therefore applies a second unit-delay prediction plus mapping, contrary to the prose. The quoted 6,029 / 4,351 B therefore come from double preprocessing. On the Try-It cube, flags=0 changes the sizes from 5,626→6,170 B (tol 0) and 4,083→4,003 B (tol 2). | Pass `flags=0` in code/ch18 line 80 and re-quote the numbers, or document that preprocessing is left on. | `aec_encode(arange, blocksize=16, rsi=128)` gives the same size as `flags=8` (1,668 B) vs flags=0 (6,273 B). Monkeypatched rerun in /tmp. |
| P1 | ch18:191 | "(`HiRISE` 14→8-bit)" | Raw U+2192 (→) in body text breaks pdflatex: inputenc has no mapping for it, and _quarto.yml declares no newunicodechar. | Change to `14-to-8-bit` or `$14\to 8$-bit`. | Unicode scan of ch16-19 found only —, –, ×, ±, è (all inputenc-safe) plus this →. `_quarto.yml:128` pdf-engine: pdflatex. |
| P2 | ch18:63 | "**Fixed 3-bit `BAQ` (`Magellan` style)**" | Magellan's BAQ was an (8,2) scheme: 8-bit samples quantized to **2 bits**. | Change to "fixed 3-bit BAQ (Magellan used 2-bit)" or "classic BAQ". | Kwok & Johnson 1989, doi 10.1109/36.29557 (verified). |
| P2 | ch18:105 | "PRISMA, Emit, SBG/CHIME" | The mission acronym is EMIT. | Change to `EMIT`. | — |
| P2 | ch18:187 | "Both `CCSDS 121.0` (…), `CCSDS 122.0` (…), and `ICER`" | "Both" is used with three items. | Drop "Both". | — |
| P2 | ch18:89 | "achieving compression ratios far below `1 bit/sample`" | This mixes up ratio and bit rate. | Change to "bit rates far below 1 bit/sample". | — |
| P2 | ch18:203-208 | Try-It cube `(1000+300 sin cos)*(1+0.08 zz)` | The snippet builds a different cube from the one in `__main__` that produced the quoted 6,029 / 4,351 B. Running the snippet prints 4,083 B, not 4,351. | Use the `__main__` cube in the snippet, or note that the output differs. | code/ch18 `__main__` lines 159-162. Rerun in /tmp. |
| P2 | ch18:123-125 | "Because $\operatorname{sign}(e_z)$ is just `+1`, `0`, or `-1`" | 123.0 uses sgn⁺ (±1 only; 0 maps to +1). The update also has a ½ factor and a +1 rounding term inside the floor. | Say "sgn⁺(e) ∈ {±1}" and note that eq-ch18-lms is simplified. | CCSDS 123.0-B-2 weight-update equation. |
| P2 | ch18:121 | "every causal neighbor used in the predictor is the **quantizer-reconstructed** sample value $s'_{z}(y,x)$" | In Issue 2 the predictor uses **sample representatives** s″, which are blended with the prediction by the φ/ψ/Θ parameters. They equal the reconstructed bin centre only for particular parameter choices. | Change to "sample representatives s″ (derived from the reconstructed value)". | CCSDS 123.0-B-2 §4.9 (sample representative). |
| P2 | ch18:78, 99 | "(`POT` …, `5/3` IWT, or `KLT`)" / "lossy (`KLT` + float DWT)" | Not confirmed: I could not download the Blue Book PDF (the CCSDS URL returned HTML). Secondary sources list the 122.1-B-1 spectral transforms as Identity, IWT (CDF 5/3) and POT. KLT may only be reachable through the arbitrary-affine option. | Check against the 122.1-B-1 PDF and name the normative transform options exactly. | Web search summary. Not verified. |

**Verified correct (ch18):**
- Worked in-loop example (e=10→q=2→1150; e=3→q=1→1322).
- Script outputs 6,029 B / 2.72×, 4,351 B / 3.77×, and 27.8%.
- SAR figures: 14.50 / 14.49 dB, 0.147 rad, 2.75 b/s (8.3%), 18.75 dB (+4.25), 19.81 dB (+5.32).
- +3.01 dB for 2:1.
- MRO facts: 100 W X-band TWTA, 34.38 bps emergency rate, 400 million km maximum range (DESCANSO PDF lines 1070-1074, 1834, 2685).
- J ∈ {8, 16, 32, 64}. AEC_DATA_PREPROCESS flag name.
- 122.0: 3-level 9/7 integer/float DWT, BPE, SegByteLimit.
- BIL = y→z→x and BIP = y→x→z.
- Issue 1 (2012) is lossless ≤16-bit; Issue 2 (2019) goes to 32-bit and adds the hybrid coder.
- Crossref titles/authors for Kwok 1989, Attema 2010, McEwen 2007, Rauscher 2007, Barrios 2020 and Tsigkanos (TETC 9(1):90-103, 2021).

---

### ch19-specialized-domains.qmd

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch19:220 (also 169) | "`KTX2` wraps `UASTC` or `ETC1S` supercompressed blocks inside `Zstandard` (`supercompressionScheme = 2`)" | In KTX2, ETC1S uses **BasisLZ (supercompressionScheme = 1)**. Zstandard (scheme 2) is used with UASTC. Line 169 ("supercompressed with `LZ`/`Zstd`") repeats the ambiguity. | Change to "ETC1S → BasisLZ (scheme 1); UASTC → optional Zstandard (scheme 2)". | Khronos KTX 2.0 spec, supercompressionScheme enum: 0 none, 1 BasisLZ, 2 Zstandard, 3 ZLIB. |
| P1 | ch19:36-42, 210 | "`RICE_1`: `17,280 B` (`1.90×`)… byte-plane shuffling (`GZIP_2`) beats standard `GZIP_1` by `11.1%`… `RICE_1` shrinks the payload `25%` further" | These are **whole-file FITS sizes**: primary HDU, BINTABLE headers and 2880-B block padding. All are multiples of 2880. The actual compressed heaps are RICE_1 10,109 B (3.24×), GZIP_2 14,351 B (2.28×) and GZIP_1 18,783 B (1.74×). The true gains are 23.6% and 29.6%, not 11.1% and 25%. | Report the heap (PCOUNT) or tile payload bytes, or label the figures as "file size incl. headers/padding". | astropy reopen with `disable_image_compression=True`: PCOUNT = 10109 / 18783 / 14351. Code uses `len(buf.getvalue())` (specialized_domains_demo.py:47-50). |
| P1 | ch19:192 | "Golomb-Rice (`v0`) or context-adaptive **Range Coder** (`v1`/`v3`)" | In RFC 9043 the entropy coder (`coder_type` 0 = Golomb-Rice, 1/2 = range coder) is independent of the version (0, 1, 3). | Change to "Golomb-Rice or range coder (selectable via `coder_type` in any version)". | RFC 9043 §4 (Parameters: coder_type). |
| P1 | ch19:193 | "`Motion JPEG 2000` (`MJ2`)… prized in digital cinema (`DCP`)" | DCPs carry JPEG 2000 codestreams in **MXF** (SMPTE ST 429-4), not in the MJ2 / ISO-BMFF container. | Change to "DCI/DCP uses MXF-wrapped JPEG 2000 (SMPTE ST 429-4); MJ2 (ISO/IEC 15444-3) is used in archival workflows". | SMPTE ST 429-4. ISO/IEC 15444-3. |
| P1 | ch19:183 | "Endpoints are stored as quantized `10–16`-bit integer" | BC6H base-endpoint precision ranges from **6 to 16 bits** depending on mode (e.g. the 6.6.6.6 two-region mode uses 6-bit endpoints with no deltas). | Change to "6–16-bit". | Khronos Data Format spec, BC6H mode table (and Microsoft BC6H format docs). |
| P2 | ch19:160 | "Mandatory baseline on OpenGL ES 3.0 / mobile Vulkan" | Correct for GLES 3.0. Vulkan requires at least one of textureCompressionBC, ETC2 or ASTC_LDR, so ETC2 is not mandatory. | Change to "mandatory in OpenGL ES 3.0; common on mobile Vulkan". | Vulkan spec, Feature Requirements. |
| P2 | ch19:61 | "confirms this exact crossover empirically" | The sweep samples ρ ∈ {0.99, 0.8, 0.3, 0}, so it brackets ρ = 0.5 but does not locate it. | Change to "brackets", or add ρ = 0.4/0.5/0.6 rows. | code/ch19 sweep. |
| P2 | ch19:52-53, 211 | "**`RMSE = 2.34`**… **`RMSE = 37.86`**" | Both values reproduce. However, the encoder picks endpoints by luminance min/max, not by least-squares or PCA as production BC1 encoders do. The 37.86 figure is therefore encoder-dependent, not intrinsic to BC1. | Label it "naive min/max-luminance endpoint encoder". | specialized_domains_demo.py:84-87. |
| P2 | ch19:110 | "Medical CT slices store raw unsigned integers… `8-bit` perceptual `JPEG` (`4:2:0`)" | CT pixel data is commonly signed (PixelRepresentation = 1). Chroma subsampling does not apply to grayscale CT. | Change to "raw (often signed) integers"; drop "4:2:0". | DICOM PS3.3 Pixel Representation. |
| P2 | ch19:134 vs 142 | "bottom `15–18` bits encode pure… noise" vs "discards roughly 20 bits of random floating-point mantissa entropy" | The two figures contradict each other. | Use one figure. | — |
| P2 | ch19:201 | "**Closed GOP Interval (`-g`):**… (`~5%–15%`)" | `-g` sets the GOP length; closed GOP is a separate flag. The 5–15% figure has no citation. | Rename to "Keyframe interval (`-g`)" and cite the figure or mark it `(verify)`. | ffmpeg docs. |
| P2 | ch19:262-267 | Key Takeaways (4 bullets) | STYLE_GUIDE asks for 5–8 bullets. | Add one bullet, e.g. KTX2 / DICOM UID choice. | STYLE_GUIDE §2. |
| P2 | ch19.bibtex `ch19_pence2010fits` | `title = {Optimal Compression of Astronomical Images}` | The title is truncated. Crossref gives "Optimal Compression of Floating-Point Astronomical Images Without Significant Loss of Information". The DOI 10.1086/656249 itself is correct. | Use the full title. | Crossref api/works/10.1086/656249. |

**Verified correct (ch19):**
- All 15 DICOM transfer-syntax UIDs and names in tbl-ch19-dicom (pydicom `UID.name`).
- Tags (0002,0010) and (7FE0,0010).
- FITS keywords: ZBITPIX values, ZTILE default row-by-row, RICE BLOCKSIZE 32 / BYTEPIX 4, GZIP_1/GZIP_2/PLIO_1/HCOMPRESS_1/NOCOMPRESS, ZQUANTIZ values.
- Subtractive-dither formulas (match the CFITSIO convention with u = R − 0.5).
- √(1+1/192) = 1.0026.
- BC1 layout and palette. 6:1 ratio. 48 B → 8 B.
- BC1/3/4/5/6H/7 block sizes and bpp. 14 ASTC 2D footprints. 12×12 = 0.89 bpp.
- BISE 3^5 = 243 ≤ 256 and 5^3 = 125 ≤ 128.
- AR(1) variance 2σ²(1−ρ) and the ρ > 0.5 threshold.
- tbl-ch19-seq-crossover values: 7.06/6.92/4.56 … 7.05/6.92/7.52 and the percentages −34%, −5.8%, +5.9%, +8.7%.
- 100k² RGB ≈ 30 GB. 98,304 B raw.
- Pence 2009 and 2010 DOIs and author orders (Crossref).
- KTX2 UASTC + Zstd = scheme 2.

---

### Cross-chapter

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P2 | ch16:108, ch17:80, ch18:70, ch19:74 | `## 16.3 … {#sec-ch16-jp2k}` etc. | None of the four chapters uses the STYLE_GUIDE skeleton heading "N.3 Deep Technical & Algorithmic Foundations [*] {#sec-chNN-theory}". ch18 §18.3 and ch19 §19.3 have no `[*]`; ch19's only `[*]` is on a subsection (19.4.1). | Either accept custom N.3 anchors in STYLE_GUIDE, or add `{#sec-chNN-theory}` and `[*]` to the advanced N.3 section. | STYLE_GUIDE.md:36. |

**Inherited Phase-1 errors:** none of the listed known errors appears in ch16-19 (Chimp DOI, ZFP orthogonality, JPEG XS numbering, Lorenzo exactness, the Pence 2010 DOI, CALIC GAP gradients, patent dates). The Pence 2010 DOI 10.1086/656249 is used correctly.

---

## Appendix E — Phase 4 review: ch20–ch23 (Part V), reviewer p4rev-5

Scope: `book/chapters/ch20..ch23*.qmd` + paired `.bibtex` + `code/ch20..ch23/`. Read-only. Scratch in `/tmp/p4rev-p4rev-5/`.
Environment: Python 3.13.18, zarr 3.4.1, imagecodecs 2026.11.11, blosc2 4.17.0, pcodec 1.1.0, h5py/HDF5 2.0.0, GDAL 3.13.2, /usr/bin/pdflatex.

**Totals: P0 = 7, P1 = 10, P2 = 34**

---

### ch20 — Multidimensional Containers

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P1 | ch20-multidimensional-containers.qmd:179 | `` `≤16 KiB` root `` | U+2264 `≤` in a table code span. pdflatex fails with `Unicode character ≤ (U+2264)` (`_quarto.yml` sets `pdf-engine: pdflatex` and defines no unicode mapping). | Change to `` `<=16 KiB` `` or `$\le 16$ KiB`. | Minimal T1/utf8 `.tex` → `! LaTeX Error: Unicode character ≤ (U+2264)`. `→ ³ × ° ±` compile cleanly. |
| P1 | ch20…qmd:166 | "Never align chunks smaller than worker memory budgets or larger than `~10%` of per-worker RAM" | Doesn't make sense: every chunk is smaller than the worker memory budget. | "Keep each decompressed chunk well below worker RAM (≲10 % per chunk), since each active thread allocates its own output buffer." | Reading |
| P2 | ch20…qmd:135 | "$(10, 256, 256)$ chunks generates roughly $1.5 \times 10^7$ separate S3 objects" | The chunk count uses ceilings: 10000·⌈10000/256⌉² = 10000·40² = **1.6×10⁷**. | Change to "roughly $1.6\times10^7$". | Hand calculation |
| P2 | ch20…qmd:77 | "(`2×` to `1.7×` smaller than raw `16,384` bytes after Zstd on sequential indices)" | Unclear wording. Measured 16384/9619 = **1.70×**. The data is `np.arange` ramp values. | "(1.70× smaller than the raw 16,384-byte shard; `np.arange` ramp data)". | Ran `chunk_amplification_demo.py` |
| P2 | ch20…qmd:95 | "Each filter stores a 32-bit `filter_mask` bitfield per chunk" | The mask belongs to the chunk, not to each filter: each chunk record has one 32-bit mask, one bit per filter. | "Each chunk record stores one 32-bit `filter_mask` (bit *i* set = filter *i* skipped)". | HDF5 file format spec (chunk record) |
| P2 | ch20…qmd:150 | "R-tree over sorted Morton/Hilbert cell orders" | TileDB has no Morton order. Its layouts are ROW_MAJOR, COL_MAJOR, GLOBAL_ORDER, UNORDERED and HILBERT. | "…over row-major, column-major, or Hilbert cell orders". | `curl …/TileDB/main/tiledb/sm/enums/layout.h` |
| P2 | ch20…qmd:98 | "Classical NetCDF-3 (1989) … In 2008, NetCDF-4"; title "From HDF4 to NetCDF-4" | Dates have no citation. 1989 is the date of the classic *format*, not "NetCDF-3". The note never discusses HDF4. | Cite Unidata history. Write "classic netCDF format (1989)". Retitle. | AGENTS §1 |
| P2 | ch20…qmd:193 | "Table @tbl-ch20-amp-demo summarizes" | Renders as "Table Table N". | Drop the word "Table". | Quarto xref behaviour |
| P2 | ch20…qmd:191 (also ch21:211, ch22:177, ch23:181) | "…Zarr v3 sharded arrays (verify).*" | `(verify)` tokens remain; Phase 7 requires zero. | Track for Phase 3/7. | `grep -n "(verify)"` |
| P2 | ch20…qmd:85,174 (pattern in ch21–23) | `## 20.3 … {#sec-ch20-hdf5-netcdf-grib2}`; `## 20.5 Comparative Architecture Summary` (no anchor) | No `{#sec-chNN-theory}` section as the STYLE_GUIDE skeleton requires. The comparison sections (20.5/21.6/22.6) have no `#sec-` anchor. Headings carry literal "20.x" numbers while `number-sections: true` is set, so numbering may render twice. | Add `{#sec-chNN-theory}` (or amend the style guide) and anchors on every numbered `##`. Check numbering in the rendered output. | STYLE_GUIDE §2; `_quarto.yml` |
| P2 | ch20.bibtex:100 | `Robinson, Nathaniel H.` | Crossref lists "Niall H. Robinson". | Change to `Robinson, Niall H.` | `api.crossref.org/works/10.1109/MCSE.2021.3059437` |
| P2 | ch20.bibtex:73 / ch23.bibtex | `museth2013openvdb` and `museth2013vdb`, same DOI 10.1145/2487228.2487235 | Two keys for the same work; merged `BIBLIOGRAPHY.bib` will list it twice. | Use one key in both chapters. | `.bibtex` comparison |

**Verified correct (ch20):**
- Arithmetic: 365·40·720·1440·4 = 60,549,120,000 B (56.39 GiB). Map slice 4.15 MB; 365 maps = 1.51 GB (1,036,800×). 720·1440 = 1,036,800.
- All Part A chunk counts and amplifications (1/64/262,144/4,096) match the script exactly.
- Shard index 8·16+4 = 132 B. `index_location` default "end". Empty sentinel 2⁶⁴−1.
- Script output matches the prose: shard 9,619 B, first offset 0, nbytes 1207, zarr 3.4.1/Py 3.13.
- HDF5 signature `89 48 44 46 0d 0a 1a 0a`.
- GRIB2: sections 0–8 with the GRIB/7777 magics; templates 5.0/5.2/5.3/5.40/5.41/5.42.
- PMTiles 127 B header, 16 KiB root. OGC 21-026. OpenVDB extents.
- pytest passes. Both DOIs resolve to the correct titles.

---

### ch21 — Lossless Scientific Arrays

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch21-lossless-scientific-arrays.qmd:137 | "counts the number of leading **zero bytes** $z \in \{0..7\}$ (3 bits …), and emits the remaining $8 - z$ non-zero bytes" | Wrong FPC code space. The 3-bit code covers residual lengths {0,1,2,3,5,6,7,8} bytes. A count of exactly 4 leading zero bytes cannot be encoded (it is coded as 3). A count of 8 (exact prediction) **can** be encoded. | "…z ∈ {0..8}, stored in 3 bits by disallowing z = 4 (coded as 3); emits 8 − z residual bytes". | Burtscher reference `fpc.c` L100–122 (`bcode` cases; `out += bcode + (bcode>>2)`) |
| P0 | ch21…qmd:228 | "over 8 million distinct `float32` `NaN` bit patterns (`0x7FC00001`..`0x7FFFFFFF`, …" | The range given holds only 4,194,303 patterns. There are 2·(2²³−1) = 16,777,214 float32 NaNs in total (8,388,607 per sign). | "16,777,214 NaN patterns (positive: `0x7F800001`..`0x7FFFFFFF`)". | python arithmetic |
| P1 | ch21…qmd:221 | "`rdcc_nbytes = 1 MiB` and `521` hash slots" | Version-dependent. Installed HDF5 2.0.0 defaults to **8 MiB / 8191**, so the 4 MiB thrash example doesn't happen with current defaults. | "HDF5 ≤1.14: 1 MiB/521; HDF5 2.0: 8 MiB/8191". Reword the example around chunks larger than the cache. | `H5Ppublic.h` docs; `h5py get_cache()` → `(0, 8191, 8388608, 0.75)` |
| P1 | ch21…qmd:159 | "first-class native support in **Zarr v3** … and **Parquet/Vortex**" | The Parquet format defines no Pcodec encoding or codec (Vortex does). | "…Zarr v3 (`numcodecs.zarr3.PCodec`) and Vortex". | Parquet format encodings list |
| P1 | ch21…qmd:228 | "Codecs that operate purely in floating-point arithmetic (`ZFP` reversible mode …)" | ZFP reversible mode is integer-only: reinterpreted bits plus a separate integer `rev_fwd_lift` transform. | Remove ZFP from that example (still advise NaN/−0.0 tests). | `LLNL/zfp src/template/revencode.c` |
| P2 | ch21…qmd:253 | "outperform shuffle+LZ by $3\times\text{--}6\times$ on smooth continuous and decimal-origin" | The chapter's own decimal result is 169.56/92.63 = **1.83×**. FPZIP was not measured. | "~5× smooth, ~1.8× decimal (vs SHUFFLE+ZSTD)". | Script output |
| P2 | ch21…qmd:6 | "$1.05\times\text{--}1.3\times$ ratios" | zlib reaches 1.48× on the smooth field in the chapter's own table. | Change to "≈1.1×–1.5×". | Script output |
| P2 | ch21…qmd:20–26 | "Every third and fourth byte in the stream looks random" | In little-endian memory (line 45) the noisy bytes are byte 0 and byte 1. The equation lists B3 first, which is big-endian order. | Use $B_0B_1B_2B_3$ order and say "first two bytes of each word". | Lines 45–46 |
| P2 | ch21…qmd:49 | "between repeated `0x68, 0x41` high bytes" | Byte 2 takes 14 distinct values (0x61–0x6E) over the wave; only 0x41 is constant. | Reword. | python `np.unique` |
| P2 | ch21…qmd:89 | "`DELTA` stores elementwise differences relative to the first block" | Blosc DELTA uses XOR against the reference block. | Change to "XOR-delta". | `c-blosc2/blosc/delta.c` (`src[i] ^ dref[i]`) |
| P2 | ch21…qmd:93 | "fixed-size **superchunk blocks**" | Wrong term: super-chunk = a container of chunks; chunks are split into blocks. | Change to "blocks within each chunk". | Blosc2 terminology |
| P2 | ch21…qmd:221 | "`Pcodec` page (`256`-element batches)" | 256 is the batch size; the page (many batches) is the random-access unit. | Reword. | pco format docs |
| P2 | ch21…qmd:158 | "**SPDP** (…)" | No citation. | Cite Claggett/Azimi/Burtscher, DCC 2018, with DOI. | AGENTS §1 |
| P2 | ch21…qmd:6 | Abstract | 114 words by `wc -w`; requirement is 120–180. | Extend. | `wc -w` |
| P2 | ch21.bibtex afroozeh2024alp | `year = {2024}` | Crossref: PACMMOD 1(4), published 2023-12-08. | Change to 2023. | Crossref 10.1145/3626717 |

**Verified correct (ch21):**
- All 18 table cells and the derived ratios (5.25×, 15.8×, 26.58–29.63 bpv, Try-It values) match the script exactly.
- Hex patterns: 14.5 = 0x41680000; 14.500307 = 0x41680142; top 12 bits `0x416` with zero entropy.
- float64 byte-6/7 split. 100.0/100.25 hex.
- FPZIP mapping trace.
- 3D Lorenzo residual = ΔΔΔu, exact on pairwise terms. The 2D x·y Phase-1 error was not inherited.
- Gorilla 1/36/57 bits with the `01100`/`101100` fields.
- ALP 14.52 = 0x402d0a3d70a3d70a (1452·0.01 gives identical bits).
- Blosc2 filter IDs 1–4. `filter=` silently falls back to SHUFFLE (tested: 39,914 B identical).
- hdf5plugin IDs 32001/32026. SZIP EC = 4/NN = 32/max ppb = 32.
- pcodec 1.1.0 has Dict/FloatQuant/Conv1.
- Chimp DOI 10.14778/3551793.3551852 is correct. All 6 DOIs resolve to the correct titles.

---

### ch22 — Lossy Scientific Arrays

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch22-lossy-scientific-arrays.qmd:6 | "4×4×4 lifted orthogonal block transform" | The ZFP transform is **non-orthogonal**. This Phase-1 error was inherited. | Change to "lifted non-orthogonal (near-DCT)". | zfp `src/template/encode.c` `fwd_lift` comment "non-orthogonal transform" |
| P0 | ch22…qmd:166 | "$4^d$ block lifted orthogonal transform + negabinary bit-planes" | Same error, in the comparison table. | Same fix. | Same |
| P0 | ch22…qmd:70–71 | "$x_0 \leftarrow x_0 + x_3$ (`212`) … final lifting rotation on $(x_3, x_1)$ (`x_3 -= x_1 >> 1`, etc.) … leaving … `x_2` and `x_1` near zero! Every step uses exact reversible … explaining why ZFP achieves bit-exact `reversible` lossless coding" | Does not follow zfp's `fwd_lift` (`x+=w; x>>=1; w-=x; z+=y; z>>=1; y-=z; x+=z; x>>=1; z-=x; w+=y; w>>=1; y-=w; w+=y>>1; y-=w>>1;`). Four errors:<br>(a) The `>>=1` steps are missing.<br>(b) The final step is `w+=y>>1; y-=w>>1`.<br>(c) The ramp [100,104,108,112] → **(106, −4, 0, 0)**: x₁ is the *linear* term; x₂ and x₃ are the ~0 terms.<br>(d) `>>=1` drops bits, so this transform is NOT reversible. Reversible mode uses `rev_fwd_lift` (high-order Lorenzo). | Rewrite the trace with the true steps and values. Matrix check: 1/16·[4 4 4 4; 5 1 −1 −5; −4 4 4 −4; −2 6 −6 2]. | `encode.c` L29–56; `revencode.c`; hand calculation |
| P1 | ch22…qmd:115–116 | "via 1D natural cubic splines" with $(-1,9,9,-1)/16$ | The formula is correct, but those weights are the 4-point Lagrange cubic interpolant, not a natural spline. | Change to "4-point cubic (Lagrange) interpolation". | Derivation |
| P2 | ch22…qmd:51, 80 | "plus ZFP's `16`-byte header"; "$\text{header} + b\cdot(64\cdot\text{rate}/8)$" | `write_header=False` gives 16,384 B. The header is 96 bits (12 B) plus a 4 B word flush. Blocks start at bit 96. | "16 B of header+padding"; offsets in bits: $96 + 64\,b\cdot\text{rate}$. | `zfpy … write_header=False` → 16384 |
| P2 | ch22…qmd:29 | "`~10.5` peak-to-peak" | Measured range −0.494…10.372 = **10.87**. | Change to "~10.9". | python |
| P2 | ch22…qmd:139 | "Li, Lindstrom, and Clyne at NCAR" | Lindstrom is at LLNL. | "(NCAR and LLNL)". | Affiliations |
| P2 | ch22…qmd:133 | "Cauchy-Schwarz dual-norm bound" | This is the dual-norm inequality, not Cauchy–Schwarz. | Rename. | Math |
| P2 | ch22…qmd:158 | "stores the tiny permutation index map" | The permutation costs about log₂W bits per value and dominates ISABELA's storage. | Reword. | Lakshminarasimhan 2011 |
| P2 | ch22.bibtex:43 | `Hickman, Megan Hickman … Cappello, Franck and Tao, Dingwen` | Crossref author list: Tian; Di; Zhao; Rivera; **Fulp, Megan Hickman**; Underwood; Jin; **Liang**; **Calhoun**; Tao; Cappello. | Replace with the Crossref list. | Crossref 10.1145/3410463.3414624 |

**Verified correct (ch22):**
- All 30 table numbers match the script exactly.
- Derived values: 5.4×, 14× RMSE, 2.45×, 32 B/block, 2⁻¹³ relative and 2⁻¹⁰ at e = 3.
- Uniform error variance ε²/3. Negabinary ±1/±2. NBMASK 0xAAAAAAAA. Reversible mode since 0.5.5.
- SZ quantiser bound.
- pandoc parses the `|x|` inside math in the table correctly.
- All 10 DOIs resolve to the correct titles. pytest passes.

---

### ch23 — Sparse, Masked, Non-Euclidean

| Sev | file:line | exact quote | problem | concrete fix | evidence |
|---|---|---|---|---|---|
| P0 | ch23-sparse-masked-non-euclidean.qmd:74 | "`1.26765e30` (`NetCDF` default `_FillValue`)" | Wrong value. netCDF `NC_FILL_FLOAT` = **9.9692099683868690e+36**. 1.26765e30 = 2¹⁰⁰ is the HYCOM data-void value. | "1.26765e30 (2¹⁰⁰, HYCOM data void) or 9.96921e36 (netCDF default)". For 9.97e36, e_max ≈ 122. | `/usr/include/netcdf.h:71`; `2.0**100` |
| P0 | ch23…qmd:243 | "`(365, 40, 2048, 4096)` `float32` ocean model (`~12.2 TB` raw)" | Arithmetic: 365·40·2048·4096·4 = **0.49 TB** per variable; 1.97 TB for the 5-variable set (line 82). | Correct the figure. | python 4.899e11 B |
| P1 | ch23…qmd:103 | "`1 bit` overhead per cell … beating `CSR`'s `32-bit` … column index per active element by $32\times$" | Compares per-cell with per-active-element costs. At density p the bitmap costs 1/p bits per active element, so the advantage at 10–40 % is **3.2–12.8×**. | Reword with 1/p. | Hand calculation |
| P1 | ch23…qmd:24, 225 | "$<5\text{--}10\%$ active"; "Below ~5–10% Density" | Contradicts the chapter's own p* = 1/32 = 3.125 % (eq-ch23-sparse-breakeven) and the 0.5–1 % compressed threshold (line 112). | Change to "≲3 % (≈1 % with compressed bitmaps)". | Lines 110–112 |
| P1 | ch23…qmd:121 | "wholly constant or empty $32^3 \cdot (16\cdot 8)^3$ subvolumes terminate immediately" | An upper-node tile replaces one child = (16·8)³ = 128³ voxels. 32³·128³ is the whole node. | Change to "$128^3$ child subvolumes stored as tiles". | VDB 5-4-3 geometry |
| P1 | ch23…qmd:144 | "(MODIS, VIIRS) … write periodic bands of `bow-tie deletion` fill values (`65535` or `NaN`)" | MODIS has bow-tie overlap but no on-board deletion; deletion is VIIRS-only and uses a dedicated SDR fill code. | Separate MODIS overlap from VIIRS deletion; cite the VIIRS SDR guide. | Instrument design |
| P2 | ch23…qmd:118 | "**$274.8\text{ GB}$**" | 4096³·4 = 274.88e9, which rounds to **274.9 GB**. | Fix rounding. | python |
| P2 | ch23…qmd:131 | "$8 \times 16 \times 32 = 4096^3$? Wait—check bit shifts" | Leftover drafting chatter; mixes per-axis and volume. | "2^(3+4+5) = 4096 per axis (4096³ voxels)". | Reading |
| P2 | ch23…qmd:65 | "`LERC` … 1-bit validity mask alongside each block's numeric values" | Lerc2 writes one RLE mask per band/image (`WriteMask` on `m_bitMask`), not per block. | Reword. | `Esri/lerc Lerc2.cpp` L921–947 |
| P2 | ch23…qmd:17 | "over `50%` of the global ocean volume at $4{,}000\text{ m}$ depth is seafloor topography" | Unclear (volume vs area) and uncited. | Rephrase and cite, or drop. | AGENTS §1 |
| P2 | ch23…qmd:64, 85 | "`60%–80%` of horizontal tiles…"; "saves roughly `35%–45%`" | Uncited specific percentages. | Cite, mark `(verify)`, or measure. | AGENTS §1 |
| P2 | ch23…qmd:32, 35, 183 | "`18.0 °C ± 4.0 °C`"; ratio 14.23× | Measured SST range is 14.27–21.73 (±3.73). Mask: 512 B packed / 84 B zlib-9 / 77 B zstd-19, so "<100 B" is OK. Including the 77 B mask, the ratio is 13.34×. | "±3.7 °C"; add the ratio with the mask included. | python |
| P2 | ch23…qmd:146 | "Regional climate models (WRF, CORDEX) place a rotated North Pole" | WRF's standard regional projections are Lambert/Mercator/polar-stereographic. Rotated pole is typical of COSMO-CLM/RCA. CORDEX is a framework. | Reword. | WRF projections |
| P2 | ch23…qmd:197 | "`valid_mask` attribute" | Not a CF attribute. | Use a mask variable with `flag_values`/`flag_meanings` via `ancillary_variables`. | CF conventions |

**Verified correct (ch23):**
- Table: 1,672/9.80×/0.000999 and 1,151/14.23×/0.000996; 31.2 % reduction.
- Land fraction 42.6 %. Ocean cells bit-identical after inpainting. Inpainted values within the ocean range.
- 1.97 TB. Mask 41.94 MB (~0.0002 %).
- COO/CSR/bitmap costs and p* = 1/32. 1/cos 89° = 57.3.
- VDB 4 KiB/512 B/64 B masks, shifts 3/4/5. (100,200,300) and (100,200,301) fall in the same leaf (37).
- HEALPix 12·N_side² and the nested (y₁x₁y₀x₀) examples.
- `example_grid` row 13 `nodata_coastline` exists (`bench/corpus/make_synthetic_grid.py:1643`).
- All 6 DOIs resolve to the correct titles. pytest passes.

---

### Cross-cutting
- `.venv/bin/pytest -q code/ch20..ch23`: 8 passed.
- Citation keys match the paired `.bibtex` in all 4 chapters: no missing or unused keys.
- 21 DOIs checked on Crossref: none resolves to a different paper.
- Non-ASCII scan: the only pdflatex blocker is `≤` at ch20:179 (others tested OK).
- Phase-1 known errors:
  - ZFP "orthogonal" inherited (ch22:6, 166).
  - Chimp DOI, 3D Lorenzo: OK.
  - JPEG XS, CALIC, FITS q-rule and patent dates: not present in these chapters.
