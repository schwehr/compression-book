# Fact-check review: batch09-ch42-44-appA-G

Reviewer scratch (fetched pages, patent PDFs, scripts): `/tmp/factcheck-batch09-ch42-44-appA-G/`.

## 1. Scope

Files reviewed and edited (with their paired `.bibtex`):

- `book/chapters/ch42-future-info-limits-physics.qmd`
- `book/chapters/ch43-neural-generative-compression.qmd`
- `book/chapters/ch44-compressed-domain-computing.qmd`
- `book/appendices/app-a-timeline.qmd`
- `book/appendices/app-g-standards-patents.qmd`

How thoroughly:

- **Appendix G**: all 27 table rows (17 standards, 10 patents) were checked against a primary record fetched in this pass. All 27 were confirmed or corrected; none is left unconfirmed.
- **Appendix A**: all 51 table rows were read and their patent numbers, patent dates, standard numbers, paper authors, venues, and years were checked (Google Patents records for all 20 patents; Crossref for every DOI; arXiv API for every arXiv entry; ITU, RFC Editor, OGC, W3C, CCSDS, FITS, jpeg.org, and Nature pages). About 20 rows are confirmed in every element. The other 31 rows contain at least one element that I accepted from general knowledge and did not confirm against a primary record, almost all in the "Adoption Start, Peak & Sunset" column. They are listed in section 4.
- **Chapters 42 to 44**: every benchmark number in chapter 42 was recomputed from `bench/results/`. All three companion scripts were run and their output compared with the prose. Formulas and worked arithmetic were recomputed. Every `.bibtex` entry with a DOI or arXiv ID was checked against Crossref or arXiv. Entries that are plain repository or organisation URLs (`ch44_lerc`, `ch44_pcodec`, `ch44_zarr3`, `ch44_cxl2025`, and the repository entries in Appendix A) were checked for the claims made about them where I fetched the page, but their `year` fields were not audited.
- Not done: I did not run the `code/chNN` pytest files (only the scripts), and I did not check URL reachability for every bib entry (`--check-urls` is prohibited).

## 2. Changes made

| file:line | Original claim | What was wrong | Evidence | New text |
| :--- | :--- | :--- | :--- | :--- |
| `app-g-standards-patents.qmd:43` | `US4905297A` filed 1988-11-18, expires **2008-11-18** | The patent is a continuation of Ser. No. 06/907,714 filed 1986-09-15. Under the rule the appendix itself states (and applies to `US4814746A`), the term is max(grant + 17 = 2007-02-27, parent filing + 20 = 2006-09-15) = 2007-02-27. | Certificate of correction in the patent PDF (`https://patentimages.storage.googleapis.com/51/60/59/99982f3da287be/US4905297.pdf`): "Related U.S. Application Data [63] Continuation of Ser. No. 06/907,714, Sept. 15, 1986, abandoned." Google Patents record lists priority 1986-09-15. | Filing cell now "1988-11-18 *(continuation; parent 1986-09-15)*", expiry **2007-02-27** |
| `app-g-standards-patents.qmd:51` | (none) | The table gave no reason why two rows do not follow "filing + 20". | Same as above, plus Google Patents record for `US4814746A` ("continuation of our earlier application Ser. No. 499,943, filed on June 1, 1983"). | New paragraph explaining both continuations and why Google Patents shows 2008-11-18 for `US4905297A` |
| `app-g-standards-patents.qmd:19` | `W3C PNG (3rd Ed.) / ISO/IEC 15948` with `cICP` + `APNG` | ISO/IEC 15948 is the second edition, which has neither `cICP` nor `APNG`. The third-edition page does not mention ISO/IEC 15948. | `https://www.w3.org/TR/png-3/` (W3C Recommendation 24 June 2025); `https://www.w3.org/TR/2003/REC-PNG-20031110/` ("ISO/IEC 15948:2003 (E)") | Row now separates 3rd Ed. (2025) from 2nd Ed. = `ISO/IEC 15948:2003`; new bib entry `app_g_png2` |
| `app-g-standards-patents.qmd:28` | `CCSDS 650.0-M-2 / ISO 14721` as the OAIS reference | M-2 is marked "CCSDS Historical Document"; M-3 (December 2024) is current. | `https://ccsds.org/Pubs/650x0m2.pdf`, `https://ccsds.org/Pubs/650x0m3.pdf` (document control table) | Row notes M-3 supersedes; new bib entry `app_g_oais3` |
| `app-g-standards-patents.bibtex` (`app_g_us6633688`) | Inventors "Nixon, Stuart and Cope, Michael and Sheridan, Simon" | Two of three names were invented. | `https://patents.google.com/patent/US6633688B1/en`: Stuart William Nixon, Simon John Cope, Mark John Sheridan | Corrected |
| `app-a-timeline.bibtex` (`app_a_us6633688b1`) | Inventors "Cope, Mark Andrew and Sheridan, Ian Robert" | Same patent, different wrong names. | Same record | Corrected |
| `app-a-timeline.qmd:41` | `US4905297A` exp 2008-11-18; "blocked ... until late 2008 expiry" | Same expiry error as Appendix G. | As above; IJG `change.log` ("Version 7 27-Jun-2009 ... Support arithmetic entropy encoding and decoding") | exp 2007-02-27; states that IJG `libjpeg` 7 added arithmetic coding on 2009-06-27 |
| `app-a-timeline.qmd:88` | "After `US4905297A` expired in late 2008" | Same | Same | "expired in February 2007" |
| `app-a-timeline.qmd:96` | "excluded ... until `US4905297A` expired in November 2008" | Same | Same | Rewritten around the June 2009 `libjpeg` 7 release and the February 2007 expiry |
| `app-a-timeline.qmd:50` | `libaec` (2015+) | First release was 2013. Row was also out of order (1997 sat between 1993 and 1994). | `libaec` `CHANGELOG.md`: "[0.1] - 2013-05-21 ... Initial release" | "first release 2013"; row moved to its chronological place |
| `app-a-timeline.qmd:66`, `:88` | "Project Silica 5D Borosilicate Glass"; "10,000-year borosilicate optical glass storage" | The paper never uses "5D". The headline density and capacity are for fused silica; borosilicate is the lower-cost extension. Lifetime is an extrapolation. | `https://www.nature.com/articles/s41586-025-10042-w` | "Project Silica Laser-Written Glass (fused silica and borosilicate ...)"; "projected lifetime above 10,000 years" |
| `app-a-timeline.qmd:58` | OAIS dated 2012, "Start 2012+" | 2012 is the second issue. First issue was January 2002. | M-3 document control table | Row names the 2002, 2012, and 2024 issues; "Start 2002+" |
| `app-a-timeline.qmd:18` | "Crossline Glass Halftone Screening" for the two 1881 Ives patents | Both patents are titled "Method of producing impressions in line or stipple from photographic negatives"; they are not crossline-screen patents. | Google Patents `US237664A`, `US245501A` | "Photomechanical Halftone Process ... line/stipple and dot patterns" |
| `app-a-timeline.qmd:27` | "Solomon W. Golomb, JPL" | Could not confirm a JPL affiliation for the 1966 paper (a search summary says USC; IEEE Xplore was not reachable). | Not confirmed | Affiliation removed |
| `app-a-timeline.qmd:32` | "Pasco, Rissanen, Langdon, IBM" | Reads as if Pasco was at IBM; his work was a Stanford PhD thesis. | Secondary only (search summary citing Stanford); see section 4 | "Rissanen and Langdon, IBM; Pasco, Stanford" |
| `app-a-timeline.qmd:39` | Row year "1987" for GIF87a / GIF89a | GIF89a is not a 1987 format. | Bib entry `app_a_gif89a` is itself dated 1990 | Row year "1987 / 1989" |
| `app-a-timeline.bibtex` (`app_a_fits_tile`) | Title "Tiled Image Compression Convention" | Wrong title | arXiv:1201.1336 | "Tiled Image Convention for Storing Compressed Images in FITS Binary Tables" |
| `app-a-timeline.bibtex` (`app_a_tthresh2019`) | year 2019 | Vol. 26(9) was issued in 2020. | Crossref for 10.1109/TVCG.2019.2904063 | year 2020 (key unchanged) |
| `ch42...qmd:55` | Landauer limit 2.85e-21 J/bit at 300 K | 1.380649e-23 x 300 x ln 2 = 2.871e-21. | Recomputed | 2.87e-21 |
| `ch42...qmd:59` | "all 15 corpus categories" | The benchmark has 16 domains, and line 218 of the same chapter says 16. | `bench_results.parquet`: `domain.nunique() == 16` | "all 16" |
| `ch42...qmd:89` | Row labelled "Medical CT / MRI 3D" with `tiff_jxl 2.60x`, `jpegls 2.56x`, `htj2k 0.20 bpp` | Every quoted number comes from the single 2D radiograph `med_xray_uint16` (n=1), not the CT or MRI volumes. | `ll[(codec=='tiff_jxl') & (domain=='15_medical_imaging')]` returns one row, `med_xray_uint16`, ratio 2.600, bpp 6.153; same for `jpegls` (2.558); `htj2k` median of 3 levels = 0.197 bpp, 54.68 dB | Label names the dataset and n |
| `ch42...qmd:188-191` | `D(P=0) = 2 D_MMSE`, "exact factor-of-two penalty" | Twice the MMSE is the cost of posterior sampling and an upper bound on the best perfect-realism distortion. It is not an equality. For the chapter's own Gaussian example the optimum is 0.40, not 0.72. | Blau and Michaeli 2019, Theorem 2 and the sentence "this bound is generally not tight" (arXiv:1901.07821); arXiv:1711.06077 ("never be more than a factor of 2") | Equation is now an inequality with posterior sampling as the equality case; one paragraph added; new bib entry `ch42_blau2019` |
| `ch42...qmd:175, 193, 196, 215, 227, 268` | Prose repeating the exact factor of two | Same | Same | Reworded to "up to" or to name posterior sampling |
| `ch42...qmd:193` | "a decades-old puzzle in neural ... image compression" | Generative neural codecs are not decades old. | n/a | "a recurring puzzle" |
| `ch42...qmd:236` | ECMWF "already deploy ... bitwise real-information rounding" operationally | The cited paper is an analysis of CAMS data, not a report of operational deployment. | Abstract of 10.1038/s43588-021-00156-2 (17x relative to 64-bit floats, 99% of real information, beyond 60x with 4D compression) | Rewritten to what the paper reports, labelled Literature-Synthesized |
| `ch42...qmd:143` | "restart diagnostics immediately fail [@ch42_baker2014]" | Overstates what the cited methodology paper shows. | Paper title and abstract | Softened |
| `ch42...qmd:226` | HYCOM correlations quoted without n | n is 6 pairs. | `hvs_science_correlations.csv` rows 303 and 307: rho -0.543 and -0.086, `n_pairs` = 6 | "n=6 pairs" added, marked indicative |
| `ch42...bibtex` (`ch42_klower2021`) | Four authors | Tim N. Palmer was missing. | Crossref | Added |
| `ch43...qmd:58` | COIN quantizes weights "to 16-bit or 8-bit" | The paper uses 16-bit and reports that 8-bit costs too much distortion. | arXiv:2103.03123 full text | Corrected |
| `ch43...qmd:100` | Perfect realism "doubles MSE" | Same factor-of-two issue as chapter 42 | As above | "by up to a factor of two and by exactly two under posterior sampling" |
| `ch43...qmd:128` | "0.313 bytes/sample (321 bytes total ... > 25x)" | The script reports 0.337 because it counts 24 bytes of scale factors; 8192 / 345 = 23.7. | `.venv/bin/python code/ch43/neural_vs_classical_demo.py`: "0.337 B/sample at int8" | 0.337, 345 bytes, about 23.7x |
| `ch43...qmd:147` | CompressAI "frequently pin older NumPy ABIs (`numpy < 2`)" | Current `pyproject.toml` requires `numpy >= 1.24.4` with no upper bound. | `https://raw.githubusercontent.com/InterDigitalInc/CompressAI/master/pyproject.toml` | Claim removed |
| `ch43...qmd:148` | JPEG AI "enforce deterministic integerized or strictly quantized lookup-table entropy prediction" | I could not confirm the mechanism. The JPEG page states the goal only. | `https://jpeg.org/jpegai/index.html` ("designed for reproducible reconstruction across diverse hardware and software environments") | Reworded to the stated design feature |
| `ch43...qmd:67` | "when 90% of camera streams feed downstream machine vision" | Unsourced statistic | n/a | "when most camera streams" |
| `ch43...bibtex` (`ch43_ladune2023`) | Four authors | Thomas Leguay was missing. | arXiv:2212.05458 | Added |
| `ch44...qmd:105-106`, `:6`, `:97`, `:189` | Silica writes "phase voxels" in a "borosilicate glass plate" across 301 layers for 4.8 TB at 1.59 Gbit/mm3; "surviving boiling, electromagnetic pulses, and flooding"; "LDPC/polar codes"; "5D" | 4.84 TB, 301 layers, 1.59 Gbit/mm3 are birefringent voxels in fused silica. Borosilicate phase voxels reach 2.02 TB, 258 layers, 0.678 Gbit/mm3. The paper says nothing about boiling, EMP, flooding, polar codes, or "5D", and says the lifetime estimate excludes mechanical stress and corrosion. | `https://www.nature.com/articles/s41586-025-10042-w` | Both regimes stated with their own numbers; unsupported claims removed |
| `ch44...qmd:114` | Silica "tens MB/s optical read [@ch44_silica2026]" | The paper says absolute read throughput "was not considered in this paper". | Same | "Read rate not reported"; write rate given |
| `ch44...qmd:102` | DNA Fountain "plus Reed-Solomon outer parity" | The Reed-Solomon code is 2 bytes inside each oligo, used to reject corrupted droplets. The fountain code is the outer code. | bioRxiv preprint 10.1101/074237 full text | Corrected; density wording separated from the 215 PB/g dilution result |
| `ch44...qmd:57` | COG 1.0 "requiring all IFDs and tile ... arrays to sit at the beginning of the file" | Tiling and overviews are requirements. IFD ordering is a `SHOULD`. | `https://docs.ogc.org/is/21-026/21-026.html` (Requirements 2, 3, 8; the IFD-order clause says "SHOULD follow the following order") | Reworded |
| `ch44...qmd:50, 52` | ZFP "reversible near-orthogonal" transform; per-block "byte budget" | The reversible transform is ZFP's separate lossless mode. Fixed rate is a bit budget. | `https://zfp.readthedocs.io/en/latest/algorithm.html` | Corrected |
| `ch44...qmd:16, 28, 186` | `ZFP` and `COG` IFDs described as carrying min/max headers | ZFP blocks and COG IFDs carry no per-block min/max. LERC carries `zMin`/`zMax` in the blob header. | `Lerc2.h` `HeaderInfo` (`zMin`, `zMax`); ZFP algorithm page | Reworded to say which format carries what |
| `ch44...qmd:40` | DCT truncation gives an "exact" 1/4 or 1/8 overview | It is a low-pass reduced-resolution image, not exact with respect to pixel averaging. | Follows from the transform definition | "low-pass-filtered", caveat added |
| `ch44...bibtex` (`ch44_snia2023`) | year 2023 | Version 1.0 is dated August 30, 2022. | Title page of the cited PDF | year 2022 (key unchanged) |

## 3. Additions

- `ch42` after the factor-of-two equation: the Gaussian counter-example (0.36 / 0.40 / 0.72) and the rate form R(D, 0) <= R(D/2, infinity). Source: arXiv:1901.07821; the 0.40 value is my own arithmetic, 2 - 2/sqrt(1.5625).
- `ch43:63`: JPEG AI publication status (Part 1 in 2025; Parts 2, 4, 5 in 2026; Part 3 published by ITU-T, ISO/IEC text at stage 60.00) and the note that version 1 targets human viewing. Source: `https://jpeg.org/jpegai/workplan.html` and `https://jpeg.org/jpegai/index.html`; new bib entry `ch43_jpegai_workplan`.
- `ch43:59`: COOL-CHIC's reported 629 parameters and 680 multiplications per decoded pixel. Source: arXiv:2212.05458 abstract.
- `ch44:105`: Silica write throughput (25.6 Mbit/s per beam; 18.4 and 65.9 Mbit/s for phase voxels). Source: the Nature paper.
- `ch44:117`: table caption now labels the storage-hierarchy figures Literature-Synthesized.
- `app-a` and `app-g`: OAIS M-3, PNG second edition, and IJG change log entries (`app_a_oais3`, `app_a_ijg_changelog`, `app_g_oais3`, `app_g_png2`).

## 4. Unverified

Doubtful or unsupported, left in place:

- `ch44` storage-hierarchy table (`:110-113`): DRAM, CXL, NVMe, and LTO latency and bandwidth figures, and the CXL "1.5x to 2.5x" memory-compression ratio (`:76`, `:111`), have no primary citation. The CXL entry points at a resource library, not a document that states these numbers. I labelled the table but did not source it.
- `ch42:12` and `:87`: "within roughly 5% to 20% of empirical conditional entropy estimates" is labelled Literature-Synthesized but has no citation.
- `ch42` table, column "Theoretical / Frontier Headroom": "~3x lossless" for CCSDS 123.0-B-2 and "3x to 8x" for coupled PDE priors are uncited.
- `ch42:227` column heading says Literature-Synthesized but the `SZ3` `3.76 bpp` (`8.5x`) cell under it is a measured number. The number is correct; the column placement is confusing.
- `ch43:57`: attributes the "spectral bias" finding to Sitzmann et al.; I did not check whether the SIREN paper uses that framing.
- `ch43` paradigm table: decoder MAC ranges for hyperprior VAEs (1e5 to 1e6) are uncited.
- `app-a:32`: Pasco at Stanford rests on a search summary, not a fetched primary.
- `app-a:32`: "Restricted until 1997--2008" is now loose, since the one Q-Coder patent the book tracks expired in 2007. Other IBM, AT&T, and Mitsubishi arithmetic-coding patents were not audited.
- `app-a:18`: the "1881--1893" span and the later crossline-screen history rest on secondary sources.
- `app-a`, 31 rows with an element not confirmed against a primary record (none looked wrong): Morse (1844 start, GMDSS 1999); Bain (British patent 9,745 date); NTSC (1953, 1954, 2009-06-12); Lloyd (1957 memo); Dolby (adoption dates, JAES entry); G.711 (1972 first edition); T.4 / T.6 (1980, 1984 first editions); FITS (1981); TIFF and `libtiff` (1986); MUSE (1989/1991 start, 2007 sunset); NetCDF (1989, 2008); DICOM (1993); CCSDS 121.0 (May 1997, "drafts from 1993"); BWT (`bzip2` 1996); GeoTIFF (1995); DEFLATE (`PKZIP`/`gzip`/`zlib` dates); MrSID/ECW (ERDAS 2007); HDF5 and GDAL (1998); JPEG 2000 (adoption claims); H.264 and OpenEXR (2003); JPEG XR (Edge); Kraft (thesis handle); Blosc, `libjpeg-turbo`, WebP (2010, 2020); Kriesel and BSI TR-03138; Zstd, LERC, Zarr v2 (2016); AV1/AVIF and AOMedia (2018, September 2015); QOI (line count); JPEG XL browser status; LZW (1994 licensing); ANS (2018 rejection, EFF page not fetched); Rice ("NASA/JPL public domain").
- `app-g:53`: the AOMedia licence page returned an empty response to my fetch, so the licence text was not read.

## 5. Cross-batch

- **`US4905297A` expiry**. `book/chapters/ch39-failures-preservation-patents.qmd:165`, `:178`, `:245` give 2008-11-18 and build a "1988--2016 Q-Coder lockout" narrative on it. `ch06-entropy-coding.qmd:163` and `ch16-wavelet-codecs.qmd:208` also cite the patent. They should be changed to 2007-02-27 to match Appendices A and G, or the appendices reverted if the author prefers the Google Patents date. See "needs a decision" in my reply.
- `book/appendices/app-h-glossary.qmd` cites `app_h_silica2026`; any "5D" or "borosilicate 4.8 TB" wording there, or in other chapters that mention Project Silica, has the same error fixed here.
- `BIBLIOGRAPHY.bib` must be regenerated (`tools/build_bibliography.py`) to pick up the new keys.
- `tools/check_citations.py --require-primary-links` also reports missing keys from other batches mid-edit: `app_b_ccsds122`, `app_b_icer`, `app_h_silica2026`.
- On my last run `tools/check_bench_consistency.py` reported one mismatch in another reviewer's file: `ch25-lossless-benchmarks.qmd`, `encode_s_iqr==0` count 2553 against expected 2273. My five files pass.

## 6. Checked and correct

- All benchmark numbers in chapter 42 other than those in section 2: `jpegls` 19.23x (n=15 lossless), `jxl_modular` 9.08x (n=22), `png_filter4` 40.48x (`uint8`, n=14), `webp_lossless` 99.90x (n=9) and 379.3x UI (n=2), `tiff_jxl` 5.41x ortho (n=2), `gtiff_zstd_9` 1.136x, `blosc2_zstd_bitshuffle` 1.523x, `pcodec` 1.737x (`float32`), `ffv1` 2.11x, `motion_jp2k` 2.09x, `sperr` 0.11 bpp / 44.8 dB (n=1), HYCOM 3.66x (`blosc2_zstd_noshuffle`), `gtiff_ccittfax4` 367.18x, `gtiff_zstd_22` 729.52x, `avif` 0.099 bpp / 48.72 dB (n=22), `jxl_vardct` 0.099 bpp / 43.28 dB (n=49), `sz3` 3.735 and 3.761 bpp, `sperr` 4.850 bpp, `bitround_zstd` 89.86 dB (`float32`, n=30), median L-infinity 21 and 47; run totals 50 datasets, 16 domains, 80 codecs, 3,736 rows, 62 lossless codecs, 1,750 rows, 28 lossy codecs, 1,231 rows. Source: pandas on `bench/results/`.
- Companion script output for chapters 42, 43 (Parts A and B), and 44 matches the prose exactly.
- Divergence-amplification derivation, MMSE and posterior variances, DCT DC-mean identity, hyperprior side-information arithmetic: recomputed, correct.
- Patents (Google Patents records): `US1647A`, `US5957A`, `US237664A`, `US245501A`, `US3631365A`, `US3846719A`, `US4122440A`, `US4464650A`, `US4558302A`, `US4698672A` (including the 2005 re-examination request), `US4701745A`, `US4814746A`, `US5016009A`, `US5051745A`, `US5710835A`, `US6201897B1`, `US6633688B1`, `US6778709B1` (including the 2014 assignment to Dolby International), `US11234023B2`: titles, inventors, filing and grant dates, and expirations as printed.
- Standards: T.81 (09/92), T.87 (06/98), T.800, T.814 (06/19), T.88, T.832 (03/09), H.264 (05/03), H.265 (04/13), H.266 (08/20), BT.470-6, T.840.1 (03/25) (ITU pages); RFC 1951, 2083, 8878, 9043 (RFC Editor); OGC 19-008r4 and 21-026; FITS 4.0; PNG third edition; JPEG XS Parts 1 to 5 and JPEG XL Parts 1 to 4 (jpeg.org workplans); DICOM PS3.5 HTJ2K transfer syntaxes; C2PA 2.1 (September 2024).
- Papers (Crossref or arXiv): every DOI and arXiv entry in the five `.bibtex` files other than those corrected above, including Blau and Michaeli 2018, Tishby et al. 2000, Ballé et al. 2018, Minnen et al. 2018 (first learned codec to beat BPG, per its abstract), Cheng et al. 2020, HiFiC (single-scale conditional patch discriminator, LPIPS loss), Yang and Mandt 2023 (X-parameterization), Erlich and Zielinski 2017 (215 PB/g), the Silica paper (volume 650, pages 606 to 612, 18 February 2026).
- SNIA model defines Computational Storage Drives and Functions; Zarr v3 sharding index defaults to the end of the shard; Pcodec format uses bins and 4-way interleaved tANS.
- Terminology: no "LiDAR" capitalisation in the batch; the one "hydrological" use (`ch43:100`, river routing on a DEM) is correct usage.
