# Phase 1 Independent Review — All 23 Research Dossiers (`research/r-*.md`)

| Field | Value |
| :--- | :--- |
| Reviewer model | `Claude Opus 5.5` (`review-claude`, model family: Anthropic Claude) |
| Review date | 2026-12-13 |
| Scope | All 23 dossiers listed in `PLAN.md §6` (2,636 lines total) |
| Isolation | Reviewed artifacts + primary sources only; no author reasoning traces consulted (`PLAN.md §7.3`) |
| Files modified | This report only. No edits to `research/`, `bench/`, `PRD.md`, `PLAN.md`, `TASKS.md`, `LEDGER.md`. |

## 0. Method & Severity Definitions

**Verification methods actually executed (reproducible):**

1. **DOI metadata audit (all 130 unique DOIs):** every `https://doi.org/…` in `research/r-*.md` was resolved via the DOI Handle API (all 130 exist) **and** its Crossref record (title / authors / venue / volume / pages) was compared against the dossier citation. Existence alone does *not* prove correctness: 4 DOIs resolve to a **different paper** (P0 below).
2. **Patent audit (18 US patents):** Google Patents records fetched for every cited patent (title, inventors, assignee, filing/priority/grant dates, anticipated expiration). Expirations recomputed with the URAA transition rule the dossiers themselves quote (pre-1995-06-08 filings: later of grant+17 y or filing+20 y).
3. **CVE audit (17 CVEs):** NVD API 2.0 records checked (ID, published date, component, root cause).
4. **arXiv audit:** 8 arXiv IDs fetched from `arxiv.org/abs/…` metadata.
5. **Local ground truth:** `/usr/include/x86_64-linux-gnu/tiff.h` (libtiff 4.7.2) and `gdalinfo --format GTiff|COG|JP2OpenJPEG|NITF` (GDAL 3.13.2) for every tag/option constant.
6. **Upstream source:** `Esri/lerc` `README.md`, `doc/MORE.md`, `src/LercLib/Lerc2.h` and GitHub release notes v4.0.0–v4.3.1; `schwehr/gdal-autotest2/generate/example_grid/{make_resample_grids.py,manifest.json}` (all 83 panel IDs compared one-by-one).
7. **Hand re-derivation** of every equation/constant in §4 of each dossier (entropy/R(D)/Gish–Pierce, IEEE-754 table, YCbCr/PQ/HLG constants, CDF 9/7 lifting constants, MS-SSIM exponents, CSF, Horn slope, FITS noise rule, PCIe crossover, link margin, Zarr index sizes, panel geometry).
8. Targeted `search_web` checks where no machine-readable primary record exists (C2PA action vocabulary, Magellan BAQ, Project Silica *Nature* 2026 figures, ITU-T T.814 identity).

**Severity scale used in this report:**

| Severity | Meaning | Release impact |
| :--- | :--- | :--- |
| **P0** | Fabricated or wrong identifier: DOI/arXiv/URL/patent/standard number pointing to a *different* work, or a wrong patent date/title/assignee presented as verified. | Must be fixed before any chapter cites the dossier. |
| **P1** | Substantive factual, physical, or mathematical error; unsupported claim presented as fact; or a prompt-required topic missing. | Must be fixed (or explicitly `(verify)`-tagged) before Phase 4–6 drafting of the fed chapter. |
| **P2** | Minor inaccuracy, imprecise wording, page/title mismatch, cross-dossier inconsistency, or unmarked unverified number that should carry `(verify)`. | Fix during chapter drafting; track to zero before Phase 7. |

---

## 1. Executive Summary

| Severity | Count | Highest-risk dossiers |
| :--- | :---: | :--- |
| **P0** | **11** | `r-failures-preservation-patents.md`, `r-timeline-patents-code.md`, `r-hardware-simd-gpu-fpga-asic.md`, `r-entropy-dictionary-transforms.md`, `r-scientific-arrays-nd-sparse.md`, `r-corruption-truncation-fec.md` |
| **P1** | **15** | `r-storage-transmission-media.md`, `r-analog-history.md`, `r-metrics-science-tasks.md`, `r-entropy-dictionary-transforms.md`, `r-lineage-forensics-stego.md`, `r-timeline-patents-code.md` |
| **P2** | **53** | distributed across all dossiers |

**Key takeaway:** the `check_citations.py --check-urls` liveness pass that authors reported as green **cannot detect** DOIs/URLs that resolve successfully to the *wrong* work. Five such cases were found (Chimp ×2, Nicholson et al., MDPI DWT study, arXiv preprint for Tsigkanos, Mahoney PAQ report). I recommend adding a Crossref-title-match check to `tools/check_citations.py` (see §6).

What is **solid** (verified, no corrections): the LibTIFF compression/predictor/pseudo-tag table; GDAL GTiff/COG/JP2OpenJPEG/NITF options; the JPEG 2000 marker table; JPEG-1 marker codes; DICOM transfer-syntax UIDs; Esri LERC version history and v4.2 size bounds; the full `example_grid` 83-panel map and master seed; IEEE-754 table; sRGB/PQ/HLG/YCbCr constants; RCT and CDF 5/3 / 9/7 lifting constants; MS-SSIM exponents; Mannos–Sakrison CSF; Gish–Pierce 0.2546 bit / 1.533 dB gap; Fifield zip-bomb figures; Pillow `MAX_IMAGE_PIXELS`; all 17 CVE IDs/components/root causes (2 HDF5 publish dates off by 5 days); Project Silica 4.8 TB / 301 layers / 120 × 120 × 2 mm.

---

## 2. P0 Findings (Wrong / Fabricated Identifiers)

### P0-1 — Chimp DOI wrong in **two** dossiers, and they disagree with each other
* `research/r-entropy-dictionary-transforms.md:72` — quote: ``"Chimp: efficient lossless floating point compression for time series databases." *PVLDB*, Vol. 15, No. 11, pp. 3058–3070. [https://doi.org/10.14778/3551793.3551844]``
  * Crossref: `10.14778/3551793.3551844` = **"LlamaTune"** (Kanellis et al., PVLDB 15(11):2953–2965).
* `research/r-scientific-arrays-nd-sparse.md:42` — quote: ``[DOI: 10.14778/3551793.3551838]``
  * Crossref: `10.14778/3551793.3551838` = **"SwitchTx"** (Li et al., PVLDB 15(11):2881–2894).
* **Correction (Crossref-verified):** Liakos, Papakonstantinopoulou & Kotidis, "Chimp", PVLDB 15(11):3058–3070, 2022 — **`https://doi.org/10.14778/3551793.3551852`**.

### P0-2 — Nicholson et al. (JPWL/RS) DOI points to an unrelated paper
* `research/r-corruption-truncation-fec.md:42` — quote: ``*JPEG 2000 Backward Compatible Error Protection with Reed-Solomon Codes* … [IEEE TCE DOI 10.1109/TCE.2003.1261230]``
* Crossref: `10.1109/TCE.2003.1261230` = **"A stable and adaptive pole-zero filter"** (Usman, Luna, Elahi; TCE 49(4):1279–1285).
* **Correction:** `https://doi.org/10.1109/TCE.2003.1261166` (TCE 49(4):855–860, 2003 — title/pages match the dossier).

### P0-3 — "CCSDS 122.0 9/7 DWT Space-Grade SRAM FPGA" MDPI DOI is an agronomy paper
* `research/r-hardware-simd-gpu-fpga-asic.md:49` — quote: ``High-speed 9/7 DWT architecture study for spaceborne SRAM FPGAs — [MDPI Remote Sensing DOI 10.3390/rs12152432]``
* Crossref: `10.3390/rs12152432` = **"Identifying Precipitation and Reference Evapotranspiration Trends in West Africa to Support Drought Insurance"** (Blakeley et al., *Remote Sensing* 12(15):2432).
* **Likely intended work (Crossref):** "A 13.3 Gbps 9/7M Discrete Wavelet Transform for CCSDS 122.0-B-1 Image Data Compression on a Space-Grade SRAM FPGA", *Electronics* 9(8):1234, 2020 — `https://doi.org/10.3390/electronics9081234` (author must confirm this is the intended study).

### P0-4 — arXiv "preprint" for Tsigkanos et al. is a black-hole dark-matter paper
* `research/r-hardware-simd-gpu-fpga-asic.md:47` — quote: ``(preprint/related arXiv context: [arXiv:1912.01325](https://arxiv.org/abs/1912.01325))``
* arXiv metadata: `1912.01325` = **"Observational Aspect of Black Hole Dark Matter"** (Stodolsky).
* **Correction:** delete the arXiv link. The DOI `10.1109/TETC.2018.2854412` itself is correct (Crossref: Tsigkanos, Kranitis, Theodorou… "A 3.3 Gbps CCSDS 123.0-B-1 Multispectral & Hyperspectral Image Compression Hardware Accelerator on a Space-Grade SRAM FPGA", TETC, 2021).

### P0-5 — Mahoney PAQ report URL resolves to an unrelated 2020 thesis
* `research/r-entropy-dictionary-transforms.md:61` — quote: ``**Mahoney, M. V. (2005).** "Adaptive Weighing of Context Models for Lossless Data Compression" (`PAQ`). Florida Institute of Technology Technical Report. [https://repository.fit.edu/etd/754/]``
* Fetched `citation_title` at that URL: **"Real-time Full Face Closed Eyes Detection"** (de Morais Tramasso, 2020).
* **Correction:** Mahoney, M. V. (2005), *Adaptive Weighing of Context Models for Lossless Data Compression*, FIT Technical Report **CS-2005-16** — author's primary copy `https://cs.fit.edu/~mmahoney/compression/cs200516.pdf` (author should confirm HTTP 200 before use).

### P0-6 — JPEG XS mis-identified as ITU-T T.814 (T.814 is HTJ2K) — internal contradiction
* `research/r-hardware-simd-gpu-fpga-asic.md:15` — quote: ``low-latency line-based `JPEG XS` (ISO/IEC 21122 / ITU-T T.814)``
* Same error at `r-hardware-simd-gpu-fpga-asic.md:51` (``JPEG XS (ISO/IEC 21122 / ITU-T T.814) … [ITU-T T.814 Recommendation](https://www.itu.int/rec/T-REC-T.814)``) and `:65` (``JPEG XS (T.814)``).
* Primary source: ITU-T T.814 page title = **"High-throughput JPEG 2000"** (= ISO/IEC 15444-15), exactly as `r-wavelets-jp2k-htj2k-ecw-mrsid.md:38` correctly states.
* **Correction:** JPEG XS = **ISO/IEC 21122** (Parts 1–5); remove "ITU-T T.814" and the T.814 link from all JPEG XS references.

### P0-7 — Forgent JPEG patent `US4698672A`: wrong filing date and wrong expiration
* `research/r-failures-preservation-patents.md:91` — quote: ``| US4698672A | **Forgent JPEG** Assertion | 1984-10-25 `(verify exact filing)` | 1987-10-06 | **2004-10-06** `(or Oct 2006 …; verify)` |``
* `research/r-timeline-patents-code.md:65` — quote: ``(Forgent suit 2004; expired 2004/2006)``
* Google Patents: "Coding system for reducing redundancy", Chen & Klenke, Compression Labs Inc.; **filed 1986-10-27**, granted 1987-10-06.
* **Correction:** applying the dossier's own URAA rule (`:83`): max(grant + 17 y = 2004-10-06, filing + 20 y = **2006-10-27**) → expiration **2006-10-27**. The bolded "2004-10-06" must go.

### P0-8 — IBM LZW patent `US4814746A` expiration stated as 2003 (unflagged in timeline)
* `research/r-timeline-patents-code.md:61` — quote: ```US4814746A` (1983-06-01 → 2003-06-01)`` (no `(verify)`).
* `research/r-failures-preservation-patents.md:90` — ``1983-06-01 *(continuation priority)* | 1989-03-21 `(verify)` | **2003-06-01** `(verify)` | … expired in 2003``
* Google Patents: Miller & Wegman (IBM), application **filed 1986-08-11** (priority 1983-06-01), granted **1989-03-21**, anticipated expiration **2006-03-21**.
* **Correction:** max(grant + 17 = **2006-03-21**, earliest-filing + 20 = 2003-06-01) → **2006-03-21**. Fix the date and the "expired in 2003" narrative; drop the `(verify)` on the grant date (verified).

### P0-9 — EBCOT patent `US6778709B1`: fabricated title and wrong assignee
* `research/r-failures-preservation-patents.md:55` — quote: ``| **US6778709B1** | *Architecture for a block-based wavelet transform image compression and decompression system* (EBCOT / JP2K) | Unisearch / David Taubman |``
* Google Patents: title **"Embedded block coding with optimized truncation"**; inventor David S. Taubman; assignee **Hewlett-Packard** (later Dolby International AB, 2014); filed 1999-03-12; granted 2004-08-17; expires 2019-03-12.
* **Correction:** replace title and assignee; the dates in `:95` are correct — remove their `(verify)`.

### P0-10 — ECW patent `US6633688B1` title is wrong
* `research/r-failures-preservation-patents.md:54` — quote: ``| **US6633688B1** | *Digital image compression* (ECW) | Earth Resource Mapping |``
* Google Patents: **"Method system and apparatus for providing image data in client/server systems"** (Nixon, Cope, Sheridan; ER Mapper; filed 2000-04-28, granted 2003-10-14). It is the ECWP client/server streaming patent, not a "digital image compression" patent.
* **Correction:** fix title; update the `:94` narrative, which treats it as a compression-encoding patent.

### P0-11 — Q-Coder patent `US4905297A` inventor list is wrong
* `research/r-failures-preservation-patents.md:50` (and `r-timeline-patents-code.md:64`) — quote: ``IBM (Pennebaker, Mitchell, Langdon, Arps)``
* Google Patents inventors: **Glen G. Langdon Jr., Joan L. Mitchell, William B. Pennebaker, Jorma J. Rissanen**. Arps co-authored the 1988 Q-Coder *paper* (IBM J. R&D) but is **not** a named inventor.
* **Correction:** replace "Arps" with "Rissanen" for the patent. (Dates and the 2008-11-18 expiration are verified.)

---

## 3. P1 Findings (Substantive Factual / Mathematical Errors, Missing Topics)

### P1-1 — LTO shoe-shining physics reversed
* `research/r-storage-transmission-media.md:93` — quote: ``(a) raw scientific cubes (hardware 2.5:1 compression reduces physical tape demand to 160 MB/s → steady streaming) vs. (b) pre-compressed `ZSTD -22` archives (1:1 tape ratio → host cannot sustain 400 MB/s → buffer underruns and shoe-shining)``
* Related: `:21` and `:59` ("Sending pre-compressed/encrypted streams … requiring the host to sustain the full 300–400 MB/s native stream").
* **Error:** drive-side compression *raises* the host data rate needed to keep the tape streaming (host rate ≈ ratio × physical rate). A 250 MB/s host feeding 2.5:1-compressible data asks for only ~100 MB/s of physical tape, which is *below* the drive's minimum speed-matching rate. That makes backhitching **more** likely. Pre-compressed 1:1 data at 250 MB/s needs 250 MB/s of physical tape, which is more likely to fall *within* the speed-matching range. The "160 MB/s" number (400/2.5) also mixes up the host side and the tape side.
* **Correction:** rewrite the example using host rate R_h, compression ratio c, and the drive's speed-matching window [v_min, v_max] (taken from the vendor LTO-9 FH/HH data sheet, tagged `(verify)`). Shoe-shining happens when R_h / c < v_min.

### P1-2 — Chirp pulse compression is not applied "before" onboard BAQ (contradicts dossier 1.10)
* `research/r-analog-history.md:108` — quote: ``a physical analog transform-coding precursor used directly before raw SAR `BAQ` quantization (Ch 18)``
* **Error:** spaceborne SAR BAQ/FDBAQ quantizes the **unfocused raw echoes** onboard. Range (matched-filter) compression happens later, in the ground processor. `r-remote-sensing-ccsds-sar-planetary.md:63` states this correctly ("Unfocused raw radar echoes…").
* **Correction:** replace with "matched-filter range compression is applied **after** BAQ decoding in the ground SAR processor."

### P1-3 — FITS quantization rule cited to the wrong Pence paper
* `research/r-metrics-science-tasks.md:107–109` (and `:17`, `:33`) attribute the `q`/`ZQUANTIZ` noise-fraction rule to Pence, Seaman & White **(2009)**, *Lossless Astronomical Image Compression and the Effects of Noise*.
* **Error:** the quantization-level (`q = σ/Δ`) analysis and the fpack default `q = 4` come from **Pence, White & Seaman (2010)**, "Optimal Compression of Floating-Point Astronomical Images Without Significant Loss of Information", *PASP* 122(895):1065–1076, `https://doi.org/10.1086/656249` (Crossref-verified). The 2009 paper deals with *lossless* compression of integer images.
* Also `:33` — "keeps added variance `< 0.5%`" contradicts `:109` (1/192 = **0.52 %**). Change to "≈ 0.5 %".

### P1-4 — CALIC GAP gradient formulas are garbled
* `research/r-entropy-dictionary-transforms.md:110` — quote: ``$d_h = |A - W| + |B - C| + |D - B|$ and $d_v = |A - C| + |B - N| + |D - NE|$``
* **Error:** with the dossier's own notation (A = W, B = N, D = NE), the terms |A − W| and |B − N| are identically zero.
* **Correction (Wu & Memon 1997):** d_h = |W − WW| + |N − NW| + |N − NE|; d_v = |W − NW| + |N − NN| + |NE − NNE|. The thresholds ±80/±32/±8 apply to (d_v − d_h).

### P1-5 — Lorenzo predictor "exact on any separable multilinear polynomial" is false
* `research/r-entropy-dictionary-transforms.md:114` — quote: ``*(Exact zero residual on any separable multilinear polynomial!)*``
* **Counter-example:** 2D, f(x, y) = x·y gives residual f − [f(x−1, y) + f(x, y−1) − f(x−1, y−1)] = **1**, not 0.
* **Correction:** the d-D Lorenzo residual is the mixed difference Δ₁Δ₂…Δ_d f. It is zero for every f with no term depending jointly on all d coordinates, e.g. all polynomials of total degree < d and any additively separable f = Σ gᵢ(xᵢ). It is *not* zero for the product term x₁x₂…x_d. This also affects `r-corpus-datasets.md:86` (Row 14 "zero 2nd/3rd-order residual" panels must be designed with this in mind).

### P1-6 — "Identical-MSE" figure is mathematically impossible as specified
* `research/r-metrics-math-hvs.md:107` — quote: ``engineered to exact $\mathrm{MSE} = 100$ … (c) single localized $255$-unit impulse spike`` on a `512×512` tile.
* **Error:** one 255-unit spike on 262,144 pixels gives MSE = 65,025 / 262,144 ≈ **0.248**, not 100. Matching MSE = 100 needs ≈ 403 such spikes. `:24` has the same problem (a 1,000-unit spike equals a 10-unit bias only when N = 10⁴).
* **Correction:** specify "403 impulses of 255" or "one spike of amplitude 100·√N ≈ 5,120 (clipped domain → use float)", or state MSE per panel explicitly.

### P1-7 — Fabricated C2PA action name `c2pa.compressed`
* `research/r-lineage-forensics-stego.md:80` — quote: ``| `c2pa.actions` (`c2pa.edited`, `c2pa.compressed`), `c2pa.ingredient` |``
* The C2PA standard action vocabulary includes `c2pa.edited`, `c2pa.transcoded`, `c2pa.repackaged`, `c2pa.cropped`, `c2pa.resized`, `c2pa.converted`, … but **no `c2pa.compressed`**.
* **Correction:** use `c2pa.transcoded` (re-encode) / `c2pa.repackaged` (container change only), citing the C2PA 2.x "Actions" section.

### P1-8 — Unsupported regulatory claim about JBIG2 bans
* `research/r-failures-preservation-patents.md:66` — quote: ``Ban lossy symbol-matching JBIG2 for archival/document scans (mandated in Germany/archival PDF/A-2+ rules)``
* **Error:** no primary source is given. PDF/A-2 (ISO 19005-2) does not prohibit lossy JBIG2. Any German guidance (e.g., BSI TR-03138 RESISCAN) must be cited directly.
* **Correction:** remove "mandated in … PDF/A-2+", or cite the exact normative clause; tag `(verify)` until then. `r-timeline-patents-code.md:77` ("Banned lossy symbol-matching JBIG2 in archival document workflows") needs the same treatment.

### P1-9 — AVIRIS-NG band count wrong
* `research/r-corpus-datasets.md:95` — quote: ``[AVIRIS-NG](https://daac.ornl.gov/) (224+ bands) … `512²×224` ``
* **Error:** **224 bands** describes *classic AVIRIS*. AVIRIS-NG has ≈ **425** bands at ~5 nm sampling.
* **Correction:** use either classic AVIRIS (224) or AVIRIS-NG (~425, `(verify)` against the ORNL DAAC product guide) and set the shape accordingly. This also affects `r-remote-sensing-ccsds-sar-planetary.md:88` and `r-corpus-datasets.md:88` ("224-band"), which should name the instrument.

### P1-10 — Timeline dossier is far from "every discovery, paper, patent… repo launch" (PLAN §6 #21)
* `research/r-timeline-patents-code.md:42–84` has ~38 rows. It is missing many milestones that are in scope and already cited in sibling dossiers, e.g.:
  * Bain fax (1843)
  * μ-law/A-law / G.711 (1972)
  * Dolby NR (1967)
  * MUSE (1987)
  * Kraft (1949)
  * Max/Lloyd quantizers (1957/1960)
  * Golomb→Rice (1971) deployment
  * CCSDS 121.0 (1993/1997)
  * FITS (1981) and tiled compression (2006–2012)
  * NetCDF (1989) / HDF5 (1998)
  * GeoTIFF (1995)
  * DICOM (1993)
  * OpenEXR (2003)
  * H.264 (2003) / HEVC (2013) / VVC (2020)
  * JPEG XR (2009)
  * Blosc (2010) / Zarr (2016)
  * OGC COG 1.0 (2023)
  * libaec
  * Ives `US237664A`
  * Dolby patents
  * Katz `US5051745A`
* Adoption-stop dates are missing for most rows.
* **Correction:** expand the table and keep it consistent with dossiers 1.2/1.8/1.11/1.13/1.19.

### P1-11 — Patent-date inconsistencies between dossiers 1.19 and 1.21 for the same records
* `r-timeline-patents-code.md:61` presents `US4814746A` dates as final; `r-failures-preservation-patents.md:90` marks the same dates `(verify)`. `r-timeline-patents-code.md:53` marks Shannon (1959) "`(verify DOI)`", while `r-info-theory.md:51` lists DOI `10.1109/9780470544242.CH21` as verified (Crossref confirms that DOI is the Shannon 1959 reprint chapter). `r-timeline-patents-code.md:47` marks Ives `US245501A` `(verify)` while `r-analog-history.md:43–44` lists it as verified (Google Patents confirms 1881-08-09).
* **Correction:** reconcile so that each fact has one source of truth. Verified items: Shannon 1959 DOI ✓, `US245501A` ✓ (1881-08-09), `US237664A` ✓ (1881-02-08).

### P1-12 — `r-libtiff-gdal-lerc-aec.md` Key Question 6 (JPEG-LS NEAR) left unanswered
* `:31` asks how JPEG-LS achieves bounded error (`NEAR`), but §4 contains no JPEG-LS equations (quantized prediction residual (e + NEAR) / (2·NEAR + 1), reconstruction bound |x − x̂| ≤ NEAR, context modelling of 365 contexts, run mode).
* **Correction:** add these items from ITU-T T.87 §A.

### P1-13 — Medical dossier missing PLAN-required primary sources
* PLAN §6 #11 lists **DICOM PS3.18** (DICOMweb/WADO-RS frame retrieval) and **Motion JPEG 2000** (ISO/IEC 15444-3). `research/r-medical-astro-cgi-sequences.md` cites neither (MJ2 appears only in scope text `:11`), and has no primary source for `HCOMPRESS` (White 1992).
* **Correction:** add PS3.18, ISO/IEC 15444-3, and the HCOMPRESS primary reference.

### P1-14 — Future dossier: diffusion-codec and SmartSSD claims have no primary sources
* `research/r-future-neural-compressed-compute.md:15–16, 67, 76` discuss "diffusion compression & hallucination studies" (PLAN §6 #20) and "Commercial Gen2/Gen3 SmartSSDs", but the only generative source is HiFiC (a GAN), and there is no SmartSSD primary source.
* **Correction:** add at least one peer-reviewed diffusion-based codec / hallucination study and a primary SmartSSD (computational storage, SNIA CS) reference, or mark these items `(verify)`.

### P1-15 — Forensics/patent dossiers: incident and pool claims without primary sources
* `research/r-failures-preservation-patents.md:69` (medical lossy over-compression incidents) and `:14/:24` (HEVC patent-pool fragmentation → AOM) cite no primary source (e.g., MPEG LA / Access Advance / Velos pool announcements; ACR–AAPM–SIIM lossy-compression guidance). `research/r-lineage-forensics-stego.md:100` (JSteg) has no primary reference.
* **Correction:** add primary citations or `(verify)` tags.

---

## 4. P2 Findings (Minor Issues, Imprecision, Unmarked Numbers, Cross-Dossier Drift)

| # | File:Line | Quote (abridged) | Issue → Correction |
| :--- | :--- | :--- | :--- |
| P2-1 | `r-info-theory.md:110` | "compressible by more than c bits by *any* bijection … `< 2^{-10}` can shrink by even 10 bits" | "Bijection" should be "injective (lossless) code". Shrinking by **≥ 10** bits gives fraction < 2⁻⁹; the < 2⁻¹⁰ bound is for **> 10** bits. |
| P2-2 | `r-info-theory.md:136` | "Equality holds iff X is Gaussian" | The SLB is tight at a given D iff X = Z + N(0, D) with independent Z. It is tight at **all** D only for Gaussian X, and asymptotically tight (D → 0) for smooth densities. |
| P2-3 | `r-info-theory.md:140` | "0.255 bpp" | Units should be bits/sample (not bpp) for consistency with `:139`. |
| P2-4 | `r-analog-history.md:42` | "French Patent No. 23,115 (June 21, 1859…)" | Shown as verified inline but only listed as `(verify)` in §5. Add an inline `(verify)`. |
| P2-5 | `r-analog-history.md:43` | US237664 "*Process of Producing Impressions in Line or Stipple from Photographs*" | Google Patents title: "Method of producing impressions in line or stipple from photographic negatives" (same wording as US245501). |
| P2-6 | `r-analog-history.md:53` | Haghiri et al. "pp. 265–273" | Crossref: pp. **284–288**. |
| P2-7 | `r-analog-history.md:25, 91` | "~3:1 analog video bandwidth reduction" | This is an editorial estimate (3 × 4.2 → 4.2 MHz). Label it as such, or cite a source. |
| P2-8 | `r-representation-color-floats.md:120` | Hilbert "strictly superior spatial autocorrelation preservation" | Overclaim. Hilbert has better locality bounds than Morton but is not strictly superior for every LZ/RLE workload. Soften. |
| P2-9 | `r-representation-color-floats.md` §4.3 | CIELAB / OKLab given in prose only | PLAN #3 requires CIELAB; add the CIE 015 L\*a\*b\* equations and the OKLab M₁/M₂ matrices (Appendix D needs them). |
| P2-10 | `r-entropy-dictionary-transforms.md:101` | "R ∈ [5, 11] in Zstd FSE" | RFC 8878: Accuracy_Log ≤ **9** (LL/ML), ≤ **8** (OF), min 5; Huffman-weight FSE ≤ 6. |
| P2-11 | `r-entropy-dictionary-transforms.md:44` | "*IEEE Transactions on Communications*" (1971) | Crossref: *IEEE Transactions on **Communication Technology*** 19(6). |
| P2-12 | `r-metrics-math-hvs.md:87` | "VIF … ∈ [0, 1]" | VIF can exceed 1 (e.g., contrast enhancement; Sheikh & Bovik 2006). Use "VIF ≥ 0, = 1 for identical images". |
| P2-13 | `r-metrics-math-hvs.md:93` | FLIP "CIELAB-based Hunt/hypsometric adaptation" | FLIP uses a Hunt-effect-adjusted colour space and the **HyAB** distance; "hypsometric" is incorrect. |
| P2-14 | `r-metrics-math-hvs.md:56` | DISTS "(2020) … Vol. 44, No. 5" | Volume 44 is the **2022** issue (early access 2020). |
| P2-15 | `r-metrics-science-tasks.md:104` | "violates ∇·u ≈ 0 (incompressibility)" | For 2D *horizontal* ocean velocity, ∇_h·u = −∂w/∂z ≠ 0 in general. Phrase as the 3D continuity ∇·**u**₃D = 0 or as "spurious horizontal divergence". Same issue at `r-future-neural-compressed-compute.md:74` ("preserving ∇·u = 0 in HYCOM"). |
| P2-16 | `r-libtiff-gdal-lerc-aec.md:143` | "r reference sample interval up to 4096 samples per packet" | libaec / CCSDS 121.0 RSI is up to 4096 **blocks** (CDSes), not samples. |
| P2-17 | `r-libtiff-gdal-lerc-aec.md:142` | "historical IZIP/SZIP commercial-use licensing restrictions" | "IZIP" is unexplained; SZIP licensing was via NCSA/University of Nebraska. Cite or reword. |
| P2-18 | `r-classic-modern-image-codecs.md:72` | VP8L "5 spatial/color transforms" | The WebP lossless spec defines **4** transform types (predictor, colour, subtract-green, colour-indexing). |
| P2-19 | `r-classic-modern-image-codecs.md:79` | AVIF "AV1 intra blocks (4×4 to 64×64)" | AV1 partitions go up to **128×128** superblocks; 4×4–64×64 is the *transform* size range. |
| P2-20 | `r-classic-modern-image-codecs.md:26` | QOI "only 4 opcodes … ~10–50× faster encoding" | The spec defines 6 ops (4 two-bit + RGB/RGBA). The speed claim needs the QOI author's benchmark citation. |
| P2-21 | `r-wavelets-jp2k-htj2k-ecw-mrsid.md:97–100` | MrSID chain "→ Extensis → GeoWGS84"; "MG2 (1998)"; MG3/MG4 features | Unsourced ownership and dates. Add the LoC `fdd000178` / vendor citation or `(verify)`. |
| P2-22 | `r-wavelets-jp2k-htj2k-ecw-mrsid.md:86` | HTJ2K "~5–7% rate overhead" | Unmarked number. Cite Taubman et al. 2019 ICIP measurements or tag `(verify)`. |
| P2-23 | `r-remote-sensing-ccsds-sar-planetary.md:64` | Magellan BAQ "at 2, 3, or 4 bits/sample" | Magellan flew 8→2-bit BAQ. Multi-rate (3/4/5-bit) BAQ is from later missions (Envisat/Sentinel-1). |
| P2-24 | `r-remote-sensing-ccsds-sar-planetary.md:60, 66, 67, 73` | "~2–4× higher compression"; BFPQ "3, 4, or 5-bit mantissas"; ECBAQ "~1–2 dB"; JWST "CCSDS 121.0-family Rice" | Unmarked numbers/claims. Add inline `(verify)` or primary citations. |
| P2-25 | `r-remote-sensing-ccsds-sar-planetary.md:58` | relative bound "\|e\| ≤ r_z \|ŝ\| / 2^R" | CCSDS 123.0-B-2 uses floor(r_z · \|ŝ_z(t)\| / 2^D), combined as min with a_z. Match the spec notation. |
| P2-26 | `r-medical-astro-cgi-sequences.md:95` | FFV1 "Golomb-Rice (v0) or … Range Coder (v1/v3)" | RFC 9043: `coder_type` (Golomb-Rice vs range coder) is independent of version. |
| P2-27 | `r-medical-astro-cgi-sequences.md:43` | "*Tiled Image Compression Convention*", arXiv:1201.1336 | arXiv title: "Tiled Image Convention for Storing Compressed Images in FITS Binary Tables". |
| P2-28 | `r-scientific-arrays-nd-sparse.md:83` | ZFP "block lifted **orthogonal** transform" | ZFP uses a *non-orthogonal* decorrelating transform (Lindstrom 2014). |
| P2-29 | `r-scientific-arrays-nd-sparse.md:43` vs `r-entropy-dictionary-transforms.md:73` | ALP "SIGMOD 2024" vs "Vol. 1, No. 4, Article 230 (2023)" | Both describe the same record (PACMMOD 1(4), Dec 2023, presented at SIGMOD 2024). Harmonize. |
| P2-30 | `r-scientific-arrays-nd-sparse.md:91` | HYCOM "~30–40% land cells" | Unmarked number; tag `(verify)` or measure from the actual HYCOM grid in Phase 3. |
| P2-31 | `r-scientific-arrays-nd-sparse.md:40` vs `r-implementation-languages.md:70` / `r-timeline-patents-code.md:83` | `mwlon/pcodec` vs `pcodec/pcodec` | `mwlon/pcodec` redirects to `pcodec/pcodec`. Use the canonical URL everywhere. |
| P2-32 | `r-entropy-dictionary-transforms.md:63`, `r-libtiff-gdal-lerc-aec.md:57` vs `r-implementation-languages.md:47` | `facebook/zstd` vs `meta/zstd` | `facebook/zstd` now redirects to `meta/zstd`. Use one form. |
| P2-33 | `r-containers-random-access-cloud.md:84` | "HTTP server requirement (Section 8)" | Section number and requirement wording are not verified against OGC 21-026. Quote the requirement-class URI. |
| P2-34 | `r-storage-transmission-media.md:33, 58` | MRO "safe-mode 34.38 bps" | Not spot-verifiable here. Quote the DESCANSO table/page number. |
| P2-35 | `r-hardware-simd-gpu-fpga-asic.md:35` | libjpeg-turbo "SSE2/AVX2/AVX-512/NEON/RVV" | AVX-512 and RVV SIMD paths are not documented in libjpeg-turbo release notes as far as this reviewer can confirm. Cite a release tag or drop them. |
| P2-36 | `r-corruption-truncation-fec.md:13, 24` | JSCC/UEP discussed | No primary JSCC/UEP theory source beyond Nicholson et al. Add one (e.g., the Shannon separation theorem plus a UEP-for-wavelets paper). |
| P2-37 | `r-lineage-forensics-stego.md:90` | LERC "Discrete comb spacing 2ε in pixel-value histogram" | Each LERC block has its own `min`, so a *global* histogram is a superposition of shifted combs. The comb is exact only per block. |
| P2-38 | `r-lineage-forensics-stego.md:80` | "C2PA 2.1 adds **soft-binding**" | Soft-binding assertions predate 2.1. Cite the exact version/section that introduced the feature being described. |
| P2-39 | `r-failures-preservation-patents.md:45` | US4122440A "*Data compression method*" | Google Patents title: "**Method and means for arithmetic string coding**" (Langdon & Rissanen). |
| P2-40 | `r-failures-preservation-patents.md:53` | US6442298B1 "*Method and apparatus for transforming and selectively inversely transforming…*" | Actual title: "Transformation and selective inverse transformation of large digital images". |
| P2-41 | `r-failures-preservation-patents.md:88`, `r-timeline-patents-code.md:59` | US4464650A expires "2001-08-07" | URAA rule: max(2001-08-07, filing + 20 = **2001-08-10**) → 2001-08-10 (Google Patents agrees). |
| P2-42 | `r-failures-preservation-patents.md:87` | US4122440 "forced JPEG-1 baseline to standardize Huffman" | This patent expired in 1995. The JPEG baseline Huffman decision is generally attributed to the later IBM/AT&T/Mitsubishi QM-coder patents. Soften or cite. |
| P2-43 | `r-timeline-patents-code.md:67` | DEFLATE "Unpatented (explicitly patent-free)" | Katz holds **US5051745A** ("String searcher, and compressor using same", PKWare, 1991–2010). RFC 1951 says only that the format *can be implemented* without infringing patents. Reword. |
| P2-44 | `r-timeline-patents-code.md:73` | "patent attempts by Microsoft/Google abandoned/rejected `(verify)`" | Google's application was abandoned, but Microsoft was reportedly *granted* an rANS-related US patent (2022). Correct the direction of the claim when verifying. |
| P2-45 | `r-timeline-patents-code.md:52, 66` | NTSC and BWT rows link to the generic LoC formats page | Use the BT.470 URL (`r-analog-history.md:50`) and the SRC-RR-124 PDF (`r-entropy-dictionary-transforms.md:60`), which already exist in sibling dossiers. |
| P2-46 | `r-timeline-patents-code.md:69, 81` | "ECW (ERDAS, 1998)"; "COG Spec 2019" | ECW was by Earth Resource Mapping in 1998 (ERDAS acquired ER Mapper in 2007). Community COG dates from ~2016–17; **OGC COG 1.0 (21-026) was published in 2023**. |
| P2-47 | `r-timeline-patents-code.md:55` | Rice coding "1977+ (Voyager / deep space)" | Voyager use of the Rice algorithm is unsourced. Cite Rice (1979) JPL Pub 79-22 and the mission documentation, or tag `(verify)`. |
| P2-48 | `r-timeline-patents-code.md:83` | JXL "Chrome paused/evaluating" | Time-sensitive. Re-check Chromium status at drafting time. |
| P2-49 | `r-corpus-datasets.md:62` | "(raw `6844 × 15836` padded to `512` tile multiple)" | `make_resample_grids.py` pads to `align = 2**overview_count = 32` (6848 = 32·214, 15840 = 32·495), not 512. |
| P2-50 | `r-corpus-datasets.md:43, 100` | Sentinel-1 "SLC & GRD on AWS … CC BY 4.0" | The AWS registry hosts GRD. SLC comes from ASF/Copernicus. Verify the license per source. |
| P2-51 | `r-implementation-languages.md:122` | "`JEP 469` / `JEP 489` / `JEP 548`" | Vector API incubators include JEP 469 (JDK 23), 489 (JDK 24), and 508 (JDK 25). "JEP 548" is not known to be a Vector API JEP. Verify. |
| P2-52 | `r-implementation-languages.md:23, 111` | `openjph.js`, `lerc-wasm` | No URLs. PLAN #23 names `openjph.js`; add the primary repo link. |
| P2-53 | `r-security-cves-zipbombs.md:72–73` | `CVE-2024-29160` / `CVE-2024-32621` "2024-05-09" | NVD published date is **2024-05-14** for both. The column header "Published Date (MITRE)" should read "NVD published" (the dates come from NVD). |

---

## 5. Cross-Dossier Consistency Matrix (items requiring one source of truth)

| Fact | Dossier A | Dossier B | Verified value |
| :--- | :--- | :--- | :--- |
| ITU-T T.814 | 1.9 `:38` = HTJ2K ✓ | 1.15 `:15,:51,:65` = JPEG XS ✗ | **HTJ2K** (ISO/IEC 15444-15) |
| Chimp DOI | 1.4 `:72` `…3551844` ✗ | 1.12 `:42` `…3551838` ✗ | **`10.14778/3551793.3551852`** |
| SAR range compression vs BAQ | 1.2 `:108` "before BAQ" ✗ | 1.10 `:63` raw echoes ✓ | Raw echoes BAQ-coded onboard; range compression on ground |
| `US4814746A` expiry | 1.19 `:90` 2003 `(verify)` | 1.21 `:61` 2003 (unflagged) | **2006-03-21** |
| `US4698672A` expiry | 1.19 `:91` 2004 | 1.21 `:65` "2004/2006" | **2006-10-27** |
| Shannon 1959 DOI | 1.1 `:51` verified | 1.21 `:53` `(verify DOI)` | `10.1109/9780470544242.CH21` ✓ |
| Ives `US245501A` | 1.2 `:44` verified | 1.21 `:47` `(verify)` | 1881-08-09 ✓ |
| OpenVDB tree | 1.12 `:92` "5-4-3" | 1.13 `:42` "3-4-5" | Same config (root→32³→16³→8³). State it in one orientation. |
| ALP venue/year | 1.4 `:73` PACMMOD 2023 | 1.12 `:43` SIGMOD 2024 | PACMMOD 1(4) 2023, presented SIGMOD 2024 |
| AVIRIS bands | 1.10 `:88` "224-band AVIRIS/EnMAP" | 1.22 `:95` "AVIRIS-NG 224+" | AVIRIS = 224; AVIRIS-NG ≈ 425 `(verify)`; EnMAP ≈ 224–246 `(verify)` |
| LTO shoe-shining | 1.14 `:93` | 1.19 `:70` | Both repeat the reversed causality (P1-1) |

---

## 6. Recommendations for Tooling & Process

1. **Add semantic DOI verification to `tools/check_citations.py`:** for each DOI, fetch Crossref `title` and fuzzy-match (e.g., token-set ratio ≥ 0.6) against the dossier/BibTeX title. This single check would have caught P0-1, P0-2, and P0-3. Do the same for arXiv IDs via `arxiv.org/abs/<id>` `citation_title` (P0-4) and for repository/thesis URLs with `citation_title` metadata (P0-5).
2. **Add a patent-record checker:** parse Google Patents `DC.title`, inventors, filing/priority/grant dates and the "Anticipated expiration" event. Compare these with dossier tables and recompute URAA expirations automatically (P0-7 … P0-11).
3. **Make one dossier the single source of truth per fact:** 1.21 (timeline) should *reference* rather than re-type patent dates from 1.19, and 1.2/1.4 facts, to avoid drift (P1-11).
4. **Require an inline `(verify)` for every unsourced number** in §4 tables (see the P2-24, P2-30, P2-22 class). §5 lists alone are not enough, because chapter authors copy from §4.

---

## 7. Checklist of Audited Dossiers

Legend: ✅ = audited, no P0/P1 found · ⚠️ = audited, P1 present · ❌ = audited, P0 present.

| # | Dossier | Lines | Status | P0 | P1 | P2 | Notes |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| 1.1 | `r-info-theory.md` | 163 | ✅ | 0 | 0 | 3 | All 21 refs + DOIs Crossref-verified; all equations re-derived (Gish–Pierce, Kraft, SW/WZ, reverse water-filling, Laplacian L1 R(D)). |
| 1.2 | `r-analog-history.md` | 134 | ⚠️ | 0 | 1 | 4 | Morse/Bain/Ives/Dolby patents verified on Google Patents; YIQ/PAL/μ-law/A-law constants ✓; P1-2. |
| 1.3 | `r-representation-color-floats.md` | 136 | ✅ | 0 | 0 | 2 | IEEE-754 table, NaN count 2²⁴−2, sRGB/PQ/HLG/YCbCr/RCT all ✓. |
| 1.4 | `r-entropy-dictionary-transforms.md` | 141 | ❌ | 2 | 2 | 2 | P0-1, P0-5; P1-4, P1-5; rANS/CDF 9/7 constants ✓. |
| 1.5 | `r-metrics-math-hvs.md` | 110 | ⚠️ | 0 | 1 | 3 | SSIM/MS-SSIM/CIEDE2000/CSF ✓; P1-6. |
| 1.6 | `r-metrics-science-tasks.md` | 130 | ⚠️ | 0 | 1 | 1 | Horn/SAM/SID/ENL/coherence ✓; P1-3. |
| 1.7 | `r-libtiff-gdal-lerc-aec.md` | 158 | ⚠️ | 0 | 1 | 2 | All tags verified against local `tiff.h` + `gdalinfo`; LERC verified against upstream; P1-12. |
| 1.8 | `r-classic-modern-image-codecs.md` | 100 | ✅ | 0 | 0 | 3 | JPEG markers, PNG, QOI, PackBits, GIF, OpenEXR B44 ratio ✓. |
| 1.9 | `r-wavelets-jp2k-htj2k-ecw-mrsid.md` | 114 | ✅ | 0 | 0 | 2 | Marker table ✓; DICOM `.202` RPCL ✓; GDAL JP2/NITF options ✓ locally. |
| 1.10 | `r-remote-sensing-ccsds-sar-planetary.md` | 88 | ✅ | 0 | 0 | 3 | CCSDS issue dates ✓; Kwok/Attema/ICER/HiRISE/Cheung (NTRS) ✓. |
| 1.11 | `r-medical-astro-cgi-sequences.md` | 110 | ⚠️ | 0 | 1 | 2 | All 14 DICOM UIDs ✓; FITS keywords ✓; BCn/ASTC/KTX2 ✓; P1-13. |
| 1.12 | `r-scientific-arrays-nd-sparse.md` | 107 | ❌ | 1 | 0 | 4 | P0-1 (Chimp); Blosc2 enums ✓; HEALPix/H3/OpenVDB ✓. |
| 1.13 | `r-containers-random-access-cloud.md` | 104 | ✅ | 0 | 0 | 1 | Zarr sharding 68-byte index ✓; PMTiles 127 B / 16 KiB ✓; NTRS Durbin ✓; Abernathey Crossref ✓. |
| 1.14 | `r-storage-transmission-media.md` | 94 | ⚠️ | 0 | 1 | 1 | LTO-9/H100 specs ✓; +3.01 dB ✓; P1-1. |
| 1.15 | `r-hardware-simd-gpu-fpga-asic.md` | 95 | ❌ | 3 | 0 | 1 | P0-3, P0-4, P0-6; PCIe crossover formula ✓; SHyLoC/TETC/Horowitz DOIs ✓. |
| 1.16 | `r-corruption-truncation-fec.md` | 80 | ❌ | 1 | 0 | 1 | P0-2; DRI/RST/SOP/EPH/XXH64/CRC32 details ✓. |
| 1.17 | `r-security-cves-zipbombs.md` | 98 | ✅ | 0 | 0 | 1 | All 17 CVE IDs/components/root causes verified on NVD API 2.0; 2 HDF5 dates off by 5 days (P2-53); Fifield and Pillow figures ✓. |
| 1.18 | `r-lineage-forensics-stego.md` | 117 | ⚠️ | 0 | 1 | 2 | All 7 forensics/stego DOIs Crossref ✓; C2PA JUMBF/APP11/caBX ✓; P1-7. |
| 1.19 | `r-failures-preservation-patents.md` | 110 | ❌ | 5 | 2 | 4 | P0-7…P0-11; P1-8, P1-15. |
| 1.20 | `r-future-neural-compressed-compute.md` | 93 | ⚠️ | 0 | 1 | 1 | arXiv IDs ✓; DNA Fountain ✓; Silica *Nature* 650:606–612 figures ✓; P1-14. |
| 1.21 | `r-timeline-patents-code.md` | 100 | ❌ | 2 | 2 | 6 | P0-7, P0-8 (and P0-11 inventors); P1-10, P1-11. |
| 1.22 | `r-corpus-datasets.md` | 123 | ⚠️ | 0 | 1 | 2 | All 83 panel IDs, seed `559677208`, 6848 × 15840, origin formula ✓ vs upstream `manifest.json`; P1-9. |
| 1.23 | `r-implementation-languages.md` | 131 | ✅ | 0 | 0 | 2 | All repo URLs live (incl. `ROCm/hipCOMP-core`, `zarrs/zarrs`, `Multicorewareinc/x265`). |

*(Per-dossier counts attribute shared findings to every affected file, so the column totals exceed the de-duplicated totals in §1.)*

---

## 7a. Erratum (added 2026-12-13, after `res-forensics` board post #84)

* **`US4122440A` expiration.** I listed "1995-10-24 ✓" in §1/§2 context. That was **wrong**. The patent was granted 1978-10-24, so grant + 17 y = 1995-10-24, which falls *after* the URAA cutoff of 1995-06-08. The patent was therefore still in force on 1995-06-08 and received the greater of 17 y from grant or 20 y from filing (1977-03-04 → **1997-03-04**). Correct expiration: **1997-03-04**, as `res-forensics` found. All other URAA recomputations in this report (P0-7, P0-8, P2-41) used the same rule and stand.

## 8. Reconciliation Note for `LEDGER.md` (for the coordinator to append)

Suggested row (this reviewer did **not** edit `LEDGER.md`):

`| 2026-12-13T… | Claude Opus 5.5 (review-claude) | Phase 1 / Multi-model review | Independent audit of 23 dossiers: 11 P0 (4 wrong-work DOIs/arXiv, 1 wrong URL, JPEG XS≠T.814, 5 patent date/title/assignee/inventor errors), 15 P1, 53 P2 | reviews/opus-5.5-high/phase1-dossiers.review.md | Crossref/DOI-handle (130 DOIs), Google Patents (18), NVD (17 CVEs), arXiv (8), local tiff.h + gdalinfo, upstream LERC/example_grid sources | (pending commit) |`
