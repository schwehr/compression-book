# Tasks: Compression for Raster Images and Multidimensional Matrices

*   **Document Status:** In Progress — `D1` Decided (**Quarto Book**); `D2`–`D10` defaults adopted (owner may override).
*   **Date:** 2026-12-13
*   **Design Artifacts:**
    *   [Product Requirements Document (`PRD.md`)](PRD.md)
    *   [Master Implementation & Editorial Plan (`PLAN.md`)](PLAN.md)
    *   Agent Governance (`AGENTS.md`, created in Phase 0)
    *   Execution Ledger (`LEDGER.md`, created in Phase 0)
*   **Gate:** Decisions **D1–D10** (`PRD.md §8.2`) adopted (`D1` Quarto decided; `D2`–`D10` defaults adopted). Check a box `[x]` only when the artifact exists on disk, passes its automated checker or test, and (for major milestones) is committed to git and logged in `LEDGER.md`.

**Tag Legend:** `[Q]` Owner decision · `[S]` Feasibility spike · `[T]` Tooling / scaffold · `[R]` Research dossier · `[B]` Benchmark software / run · `[C]` Companion code / figures · `[D]` Draft prose + `.bibtex` · `[V]` Verification / audit · `[M]` Multi-model LLM verification · `[G]` Git check-in + `LEDGER.md` log.

---

## Progress Overview

```mermaid
flowchart TD
    P0["Phase 0: Decisions, AGENTS.md, LEDGER.md, Spikes, Quarto & Tooling"] --> P1["Phase 1: 23 Research Dossiers (Linked Primary Refs)"]
    P0 --> P2["Phase 2: Corpus, Adapters, Lang Probe, Metrics & Probes"]
    P2 --> P3["Phase 3: Full Benchmark Runs & Figure Generation"]
    P1 --> P4["Phase 4: Draft Parts I-V (Ch 1-23 .qmd)"]
    P1 --> P5["Phase 5: Draft Parts VI-IX (Ch 24-39 .qmd)"]
    P3 --> P5
    P4 --> P6["Phase 6: Draft Parts X-XI (Ch 40-44 .qmd), FM & Appendices A-J"]
    P5 --> P6
    P6 --> P7["Phase 7: Multi-Model Audit, Link Check, Consistency & Quarto Build"]
```

| Phase | Description | Priority | PRD Requirements Covered | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Phase 0** | Decisions (`D1` Decided; `D2`–`D10`), `AGENTS.md`, `LEDGER.md`, Quarto scaffold & tooling | P0 | `REQ-PED-04`, `REQ-PED-05`, `REQ-PED-06`, `REQ-PED-07`, `REQ-PED-09`, `D1`–`D10` | ✅ Done |
| **Phase 1** | Primary-source research dossiers (`23` dossiers, 100% linked), link check & multi-model review | P0 | `REQ-CONT-02`..`21`, `REQ-PED-04`, `REQ-PED-09` | ✅ Done |
| **Phase 2** | Benchmark corpus (`example_grid` + 15 domains), adapters, `lang_compare`, metrics & probes | P0 | `REQ-BENCH-01`..`11`, `REQ-BENCH-11`, `REQ-BENCH-13` | ✅ Done |
| **Phase 3** | Empirical `--full` benchmark runs, cross-language runs, complexity census, figures & multi-model review | P0 | `REQ-BENCH-04`..`11`, `REQ-BENCH-11`, `REQ-BENCH-13`, `REQ-PED-03`, `REQ-PED-09` | ✅ Done |
| **Phase 4** | Book drafting: Parts I–V (Ch 1–23 `.qmd`) + tested companion code + multi-model review | P0 | `REQ-CONT-01`..`09`, `REQ-PED-01`, `REQ-PED-02`, `REQ-PED-09` | ✅ Done |
| **Phase 5** | Book drafting: Parts VI–IX (Ch 24–39 `.qmd`, incl. Ch 28 Languages) + empirical spotlights + multi-model review | P0 | `REQ-CONT-10`..`17`, `REQ-CONT-21`, `REQ-BENCH-12`, `REQ-BENCH-13`, `REQ-PED-01`, `REQ-PED-02`, `REQ-PED-09` | ⬜ Not Started |
| **Phase 6** | Book drafting: Parts X–XI (Ch 40–44 `.qmd`), Front Matter (`FM-1`–`FM-3`) & Appendices `A`–`J` + multi-model review | P0/P1 | `REQ-CONT-18`..`20`, `REQ-PED-01`, `REQ-PED-08`, `REQ-PED-09` | ⬜ Not Started |
| **Phase 7** | End-to-end verification, zero-`(verify)` & primary-link audit, final multi-model sign-off, `quarto render` HTML/PDF & git tag | P0 | `REQ-BENCH-12`, `REQ-PED-04`, `REQ-PED-05`, `REQ-PED-06`, `REQ-PED-07`, `REQ-PED-08`, `REQ-PED-09`, M3 Gate | ⬜ Not Started |

---

## Detailed Task Breakdown

### Phase 0: Decisions, Feasibility Spikes, `AGENTS.md`, Quarto Scaffold & Tooling

#### 0.1 Owner Decisions (`D1`–`D10`)
- [x] **0.1.1** `[Q]` Confirm **D1**: Publishing & build toolchain — **Decided: Quarto Book** (`_quarto.yml`, `.qmd`, HTML + LaTeX/Typst PDF via `quarto render`).
- [x] **0.1.2** `[Q]` Confirm **D2**: Licensing policy (CC-BY-4.0 prose/figures, CC0 synthetic grids, Apache-2.0 code). *Default adopted.*
- [x] **0.1.3** `[Q]` Confirm **D3**: First-edition release scope (Full 44 chapters + 10 appendices vs. Phased Core Edition). *Default adopted: Full 44 chapters + 10 appendices.*
- [x] **0.1.4** `[Q]` Confirm **D4**: Proprietary codec handling (`ECW`, `MrSID`, `Kakadu`) via literature synthesis + optional local SDK hook. *Default adopted.*
- [x] **0.1.5** `[Q]` Confirm **D5**: Hardware profiling scope (local x86-64 CPU + optional GPU measured; FPGA/ASIC/tape/SMR literature-synthesized). *Default adopted.*
- [x] **0.1.6** `[Q]` Confirm **D6**: Two-tier benchmark corpus budget (`--small` CI `< 500 MB`, `--full` `~10–25 GB` out-of-tree). *Default adopted.*
- [x] **0.1.7** `[Q]` Confirm **D7**: Real-world sample licensing (strictly CC0 / public domain / permissive open datasets with `data/PROVENANCE.md`). *Default adopted.*
- [x] **0.1.8** `[Q]` Confirm **D8**: CI enforcement of zero `(verify)` tokens and `check_bench_consistency.py`. *Default adopted.*
- [x] **0.1.9** `[Q]` Confirm **D9**: Inclusion of 1 reproducible neural baseline (`CompressAI`) in `--full` (P1). *Default adopted.*
- [x] **0.1.10** `[Q]` Confirm **D10**: Companion code languages (Python primary + targeted C/C++/Rust/Assembly/Go/Wasm educational & benchmark demos). *Default adopted.*

#### 0.2 Feasibility Spikes (Record in `LEDGER.md`)
- [x] **0.2.1** `[S]` Audit local GDAL & `libtiff` build capabilities (`LZW`, `DEFLATE`/`libdeflate`, `ZSTD`, `LZMA`, `LERC`, `LERC_DEFLATE`, `LERC_ZSTD`, `WEBP`, `JXL`, `JP2OpenJPEG`, `PIXARLOG`, `SGILOG`, `CCITT`, `PACKBITS`).
- [x] **0.2.2** `[S]` Verify Python/CLI availability and pinning for `libaec`/`szip`, `imagecodecs`, `openjph` (HTJ2K), `glymur`, `zfpy`, `SZ3`, `MGARD`, `SPERR`, `pcodec`, `blosc2`, `fpzip`, `pylibjpeg`/`pydicom`, `astropy` FITS, `zarr` v3, `hdf5plugin`.
- [x] **0.2.3** `[S]` Verify local availability of HVS quality tools (`Butteraugli`, `SSIMULACRA2`, `FLIP`, `VMAF`, `skimage`, `lpips`), `cloc`/`tokei`, `lizard`, `perf stat` permissions, GPU (`nvidia-smi`/`nvCOMP`/`cuSZ`), and **Quarto CLI** (`quarto check`, Pandoc, TinyTeX/Typst PDF export, Mermaid + `freeze: auto`).
- [x] **0.2.4** `[S]` Smoke-test extending `schwehr/gdal-autotest2/generate/example_grid` to `uint8`, `float64`, and 3D cube generation; record timing and peak RSS in `LEDGER.md`.
- [x] **0.2.5** `[S]` Audit cross-language compiler/runtime toolchains for Ch 28 / `lang_compare.py` (`gcc`/`clang`, `rustc`/`cargo`, `nasm`/`objdump`, `go`, `node`/`wasmtime`, optional `wuffs` / `gfortran` / `dotnet`).

#### 0.3 Repository Scaffold, `AGENTS.md`, Quarto Config & QA Tooling
- [x] **0.3.1** `[T]` Create top-level `AGENTS.md` (codifying `LEDGER.md` maintenance for all agent actions/decisions, atomic git check-ins, linked primary references, Quarto conventions, and multi-model checks), initialize `LEDGER.md`, configure `_quarto.yml` + `index.qmd`, create directory tree (`book/`, `research/`, `reviews/`, `bench/`, `code/`, `data/`, `figures/`, `tools/`, `tests/`, `.github/workflows/`), `pyproject.toml`, `requirements.txt`, `LICENSE`, `CITATION.cff`, `.gitignore`, and `README.md`.
- [x] **0.3.2** `[T]` Write `STYLE_GUIDE.md` encoding the 4-layer novice-to-expert pedagogy, Quarto `.qmd` chapter template (`PLAN.md §3.2`), Quarto callout blocks, `(verify)` rules, linked `.bibtex` rules, and Okabe-Ito / overshoot colormap standards.
- [x] **0.3.3** `[T]` Write `TABLE_OF_CONTENTS.md` expanding `PLAN.md §4` into section-by-section outlines for `FM-1`–`FM-3`, Ch 1–44, and Appendices `A`–`J`.
- [x] **0.3.4** `[T]` Implement `tools/check_book.py` (Quarto `.qmd` + YAML validation), `tools/check_xrefs.py` (`_quarto.yml` + `@sec-`/`@fig-`/`@tbl-`), `tools/check_citations.py` (enforcing 100% clickable primary reference URLs/DOIs + HTTP/DOI liveness checks), `tools/build_bibliography.py`, `tools/check_bench_consistency.py`, and `tools/generate_reviews.py`.
- [x] **0.3.5** `[T]` Configure `.github/workflows/ci.yml` to run ruff/lint, `pytest`, `--small` benchmark integration, book/citation/link checkers, and `quarto-dev/quarto-actions` (`quarto render`).
- [x] **0.3.6** `[G]` Check in Phase 0 scaffold (`AGENTS.md`, `LEDGER.md`, `_quarto.yml`, `STYLE_GUIDE.md`, `TABLE_OF_CONTENTS.md`, `tools/`, CI) to git and record the commit SHA in `LEDGER.md`.

---

### Phase 1: Primary-Source Research Dossiers (`research/r-*.md`)

Each dossier logs verified primary citations (specs, papers, source code, patents, CVEs), exact constants/equations, open `(verify)` items, and candidate figures.

- [x] **1.1** `[R]` `research/r-info-theory.md` — Hartley, Nyquist, Shannon (1948, 1959), Kraft-McMillan, AEP, Kolmogorov complexity, $R(D)$, Slepian-Wolf/Wyner-Ziv.
- [x] **1.2** `[R]` `research/r-analog-history.md` — Morse/telegraphy, optical halftoning, microform, CCITT T.2/T.3 analog fax, NTSC/PAL/SECAM/MUSE/HD-MAC, $\mu$-law/A-law/Dolby, chirp radar pulse compression, optical Fourier filtering, compressed sensing.
- [x] **1.3** `[R]` `research/r-representation-color-floats.md` — Quantization/dithering, IEEE-754 bit layouts, RGB/YCbCr/RCT/XYB/CIELAB/OKLab, alpha/NoData masks, `BSQ`/`BIL`/`BIP`, Morton & Hilbert curves.
- [x] **1.4** `[R]` `research/r-entropy-dictionary-transforms.md` — Huffman, Golomb-Rice, Arithmetic/MQ/CABAC, rANS/tANS/FSE, RLE/CCITT/JBIG/JBIG2, LZ77/78/LZW/LZMA, BWT, PPM, LZ4/Zstd, Paeth/MED/GAP/Lorenzo/XOR predictors, DFT/DCT/DWT lifting/KLT/Tucker.
- [x] **1.5** `[R]` `research/r-metrics-math-hvs.md` — $L_\infty$/MAE/RMSE/PSNR/ULP/PSD, HVS CSF/masking, $\Delta E_{2000}$, SSIM/MS-SSIM/FSIM/VIF, Butteraugli, SSIMULACRA2, FLIP, VMAF, LPIPS/DISTS, MOS/2AFC.
- [x] **1.6** `[R]` `research/r-metrics-science-tasks.md` — DEM slope/aspect/watershed topology, hyperspectral SAM/SID/unmixing, SAR ENL & InSAR phase coherence, HYCOM divergence/vorticity/KE conservation, astronomy photometry/astrometry, medical HU/ROC/AUC, ML inference drift.
- [x] **1.7** `[R]` `research/r-libtiff-gdal-lerc-aec.md` — Every `libtiff` and GDAL compression tag/option, `PREDICTOR=1/2/3`, `DISCARD_LSB`, `libdeflate`, `szip`/`libaec`, Esri `LERC` v1–v4 (`LERC_DEFLATE`/`LERC_ZSTD`), `JPEG-LS` (`LOCO-I`), `PIXARLOG`, `SGILOG`.
- [x] **1.8** `[R]` `research/r-classic-modern-image-codecs.md` — PackBits, CCITT Group 3/4, JBIG/JBIG2, GIF, PNG, WebP, QOI, JPEG-1, JPEG XR, JPEG XT, HEIF, AVIF, JPEG XL (`VarDCT` & `Modular`), OpenEXR (`PIZ`/`PXR24`/`B44`/`DWAA`/`DWAB`).
- [x] **1.9** `[R]` `research/r-wavelets-jp2k-htj2k-ecw-mrsid.md` — JPEG 2000 Parts 1/2/11/15 (HTJ2K/`OpenJPH`), EBCOT/FBCOT, progression orders, `OpenJPEG`/`Kakadu`/`Grok`, `ECW`, `MrSID` MG2–MG4, `NITF`/`NSIF`.
- [x] **1.10** `[R]` `research/r-remote-sensing-ccsds-sar-planetary.md` — `CCSDS 121.0`, `122.0`, `122.1`, `123.0` Issues 1 & 2; SAR `BAQ`, `FBAQ`/`FDBAQ` (Sentinel-1), `BFPQ` (NISAR), `ECBAQ`; Voyager, Galileo ICT, HiRISE LUT, Mars rover `ICER`, JWST Rice & up-the-ramp.
- [x] **1.11** `[R]` `research/r-medical-astro-cgi-sequences.md` — DICOM transfer syntaxes & WSI (`OME-TIFF`), FITS tiled compression (`RICE_1`/`GZIP_2`/`PLIO_1`/`HCOMPRESS_1`), GPU textures (`BC1`–`BC7`/`ETC2`/`ASTC`/Basis), screen content coding, `FFV1`/H.264/HEVC/AV1/VVC/Motion JP2K.
- [x] **1.12** `[R]` `research/r-scientific-arrays-nd-sparse.md` — `Blosc`/`Blosc2`, `Bitshuffle`, `FPZIP`, `FPC`, `Pcodec`, `Gorilla`/`Chimp`/`Alp`, `SZIP`, `ZFP`, `SZ2`/`SZ3`/`cuSZ`, `MGARD`, `SPERR`, `TTHRESH`, `BitRound`, `ISABELA`, `OpenVDB`/`NanoVDB`, HYCOM masked grids, `HEALPix`/`H3`/`S2`.
- [x] **1.13** `[R]` `research/r-containers-random-access-cloud.md` — HDF5, NetCDF-4, Zarr v2/v3 sharding, TileDB, GRIB2, COG, PMTiles, Kerchunk/VirtualiZarr, S3/GCS/Azure Blob HTTP range-read physics.
- [x] **1.14** `[R]` `research/r-storage-transmission-media.md` — Deep-space radio links, LTO-8/9 tape & shoe-shining, DRAM/HBM random access, HDD sectors & SMR shingled zones, NVMe SSD FTL/TBW endurance.
- [x] **1.15** `[R]` `research/r-hardware-simd-gpu-fpga-asic.md` — MMX/SSE2/AVX2/AVX-512/NEON/RVV codec kernels, Intel QAT, GPU `nvCOMP`/`cuSZ`/`ZFP-CUDA`/`nvJPEG2000`/`NVENC`, rad-hard FPGA CCSDS 122/123 cores, broadcast JP2K/JPEG XS & camera/SSD ASICs, `pJ/pixel` data.
- [x] **1.16** `[R]` `research/r-corruption-truncation-fec.md` — Bit-flip desynchronization, chunk loss, prefix truncation & slow-link progressive decoding, JPEG `RST`, JP2K `SOP`/`EPH`/`JPWL`, CRC vs. Reed-Solomon/LDPC/Fountain FEC, JSCC.
- [x] **1.17** `[R]` `research/r-security-cves-zipbombs.md` — Buffer/integer overflows, parser CVEs (`libtiff`, `libwebp`, `OpenJPEG`, `libpng`, `libjxl`, `GDAL`, `HDF5`), zipbombs/PNG/TIFF/JP2K/JBIG2 DoS, polyglots, `OSS-Fuzz`, `Wuffs`, Rust codecs, sandboxing.
- [x] **1.18** `[R]` `research/r-lineage-forensics-stego.md` — Explicit provenance (`EXIF`, `XMP`, `GeoTIFF`, `STAC`, `CF-NetCDF`, `DICOM`, `W3C PROV`, `C2PA`), blind lossy forensics (JPEG Q-tables, double compression, JP2K dead-zone, LERC/bitround combs), steganography (`LSB`, header/chunk, LZ/Huffman covert channels, `JSteg`/`F5`/`J-UNIWARD`), watermarking, steganalysis.
- [x] **1.19** `[R]` `research/r-failures-preservation-patents.md` — Xerox JBIG2 incident, scientific/medical/GIS lossy failures, damaged archive recovery, long-term format rot, OAIS/LoC/NARA preservation, patent wars (LZW/GIF, arithmetic coding, JPEG, HEVC, ECW/MrSID).
- [x] **1.20** `[R]` `research/r-future-neural-compressed-compute.md` — Shannon/Kolmogorov bounds, physics-informed/PDE priors, `CompressAI`, `COOL-CHIC`, `JPEG AI`, diffusion codecs & hallucination risk, compressed-domain analytics, SmartSSDs, CXL, DNA/glass storage.
- [x] **1.21** `[R]` `research/r-timeline-patents-code.md` — Master chronological verification dossier (1838–2026+) covering discoveries, inventions, publications, patent numbers & expirations, source code repos, and adoption start/stop lifespans (`Appendix A`).
- [x] **1.22** `[R]` `research/r-corpus-datasets.md` — Open/CC0/public-domain URLs, licenses, dimensions, dtypes, and citation metadata for all 15 domain categories + `example_grid` extensions (`Appendix C`, `data/PROVENANCE.md`).
- [x] **1.23** `[R]` `research/r-implementation-languages.md` — Primary repos & architecture/benchmark literature for C, C++, Rust, Assembly (x86-64/ARM64/RISC-V), Wuffs, Fortran (`ecCodes`), Go (`klauspost/compress`), Java/JVM, C#/.NET, Python/Cython/Numba/Julia, JS/TS/WebAssembly, CUDA/HIP/WGSL, and Verilog/SystemVerilog/VHDL/HLS (`Ch 28`, `Ch 32`, `Ch 36`, `App B`).
- [x] **1.24** `[V]` Run `tools/check_citations.py --require-primary-links --check-urls` across all 23 dossiers; verify 100% of primary papers, standards, patents, CVEs, and repos carry live clickable links.
- [x] **1.25** `[M]` Execute independent multi-model LLM verification (≥2 distinct model families) over all 23 dossiers for factual, historical, patent, CVE, and primary-link accuracy; archive reports in `reviews/` and reconcile findings in `LEDGER.md`.
- [x] **1.26** `[G]` Check in completed dossiers, link-check logs, and Phase 1 multi-model review records to git; record commit SHAs in `LEDGER.md`.

---

### Phase 2: Benchmark Corpus, Codec Adapters, Metrics & Probes (`bench/`)

- [x] **2.1** `[B]` Implement `bench/corpus/make_synthetic_grid.py`: extends `example_grid` 83 panels (Rows 0–13) + added quantization/noise/3D panels (Rows 14–16) across `uint8`, `int16`, `float32`, `float64`, `complex64`, 3-band RGB, 8-band spectral, and 3D cubes (`--small` `256 px` and `--full` `1024 px`).
- [x] **2.2** `[B]` Implement `bench/corpus/make_domain_datasets.py`: deterministic generators for synthetic noise suite, CGI variants (Gouraud, Phong, ray-traced, radiosity, synthetic game framebuffer), CAD/blueprints, rasterized vector networks, temporal turbulence sequences ($\rho \in \{0.99, 0.8, 0.3, 0.0\}$), and synthetic SAR I/Q chirps.
- [x] **2.3** `[B]` Implement `bench/corpus/fetch_open_samples.py` and `manifest.py`: checksum-verified downloaders for open datasets (Landsat/Sentinel-2, AVIRIS/EnMAP, Copernicus DEM & NOAA bathymetry, SEG-Y/InSAR, NASA FITS, Sentinel-1 SAR, screenshots, USGS topo/NOAA ENC/NLCD, HYCOM 4D ocean fields, TCIA/NIH medical X-ray/MRI/CT/WSI) + `data/PROVENANCE.md`.
- [x] **2.4** `[B]` Implement `bench/codecs/base.py` and `bench/codecs/tiff_gdal.py`: all `libtiff`/GDAL codecs, predictors `1/2/3`, `DISCARD_LSB`, `szip`/`libaec`, `LERC`/`LERC_DEFLATE`/`LERC_ZSTD`, `COG` driver.
- [x] **2.5** `[B]` Implement `bench/codecs/image_codecs.py`: `PackBits`, `CCITT3/4`, `JBIG`/`JBIG2`, `GIF`, `PNG`, `QOI`, `WebP`, `JPEG-1`, `JPEG-LS`, `JPEG XR`, `HEIF`, `AVIF`, `JPEG XL`, `OpenEXR`.
- [x] **2.6** `[B]` Implement `bench/codecs/wavelets_rs.py`: `OpenJPEG` (5/3 & 9/7, progression orders), `OpenJPH` (HTJ2K), `CCSDS 121.0`/`122.0`/`123.0`, `FITS` tiled codecs, and `BAQ`/`FDBAQ` SAR simulators.
- [x] **2.7** `[B]` Implement `bench/codecs/scientific_nd.py` & `containers.py`: `Blosc2`, `Bitshuffle`, `FPZIP`, `FPC`, `Pcodec`, `SZIP`, `ZFP`, `SZ3`, `MGARD`, `SPERR`, `TTHRESH`, `BitRound` across `HDF5`, `NetCDF-4`, `Zarr v2/v3` (sharded), `TileDB`, `GRIB2`.
- [x] **2.8** `[B]` Implement `bench/codecs/video_gpu_neural.py` (P1): `FFV1`, `x264`, `x265`, `SVT-AV1`, `Motion JP2K`, `BC1`–`BC7`/`ASTC`, optional `nvCOMP`/`cuSZ`, and `CompressAI` hyperprior baseline (`D9`).
- [x] **2.9** `[B]` Implement `bench/metrics/math_metrics.py`, `hvs_metrics.py`, `domain_metrics.py`, and `complexity.py` (`cloc`/`tokei`, `lizard`, ldd deps, spec page count).
- [x] **2.10** `[B]` Implement `bench/probes/random_access.py` (2D crops, 3D slices, 1D drills, overviews, local range-capable HTTP server), `corruption.py` (bit-flips, chunk drops, prefix truncation, partial decode), `forensics.py` (Q-table, double-JPEG, LERC/bitround comb detectors), and `lang_compare.py` (C, C++, Rust, Assembly-tuned, Go, Python, and WebAssembly cross-language comparison).
- [x] **2.11** `[B]` Implement `bench/harness/runner.py` & `profiler.py` (`--profile=small|full`, disk preflight, RSS/CPU/latency measurement, Parquet/CSV writers for all 6 output tables).
- [x] **2.12** `[V]` Write and pass `tests/test_corpus.py`, `test_codecs_roundtrip.py`, `test_metrics.py`, `test_probes.py`, and `test_bench_integration.py` (`--profile=small`).
- [x] **2.13** `[G]` Check in `bench/` subsystems and passing `tests/` suites atomically to git per subsystem; log commit SHAs in `LEDGER.md`.

---

### Phase 3: Empirical Benchmark Runs, Analysis & Figure Generation

- [x] **3.1** `[B]` Run `--profile=full` lossless & near-lossless benchmark across all datasets, dtypes, and thread counts (`1, 4`); verify `bench_results.parquet`.
- [x] **3.2** `[B]` Run `--profile=full` lossy rate-distortion sweeps across HVS and scientific task evaluators; verify `distortion_results.parquet` and HVS-vs-science correlation tables.
- [x] **3.3** `[B]` Run random-access subset, 3D slice, overview retrieval, and local HTTP range-request amplification suite; verify `random_access.parquet`.
- [x] **3.4** `[B]` Run corruption, missing-chunk, prefix-truncation, partial-decode, forensic detection, and `lang_compare.py` probe suites; verify `corruption_matrix.parquet` and `lang_comparison.parquet`.
- [x] **3.5** `[B]` Run `complexity.py` census across all benchmarked codec libraries; verify `complexity_census.csv`.
- [x] **3.6** `[C]` Write `figures/make_figures.py` and generate all publication SVG/PNG charts, RD frontiers, Pareto plots, language comparison charts, and `example_grid`-style overshoot/nodata contact sheets; update `figures/LICENSES.md`.
- [x] **3.7** `[V]` Verify SHA-256 corpus manifests, `--full` completeness (zero unflagged missing cells), and contact-sheet visual inspection.
- [x] **3.8** `[M]` Run independent multi-model LLM verification (≥2 distinct model families) on Phase 3 empirical tables, metric divergence interpretations, and generated figures; archive in `reviews/` and reconcile in `LEDGER.md`.
- [x] **3.9** `[G]` Check in Phase 3 summary Parquet/CSV results, `figures/make_figures.py`, generated figures, and `LEDGER.md` run records to git.

---

### Phase 4: Book Drafting — Parts I–V (Chapters 1–23)

Each task drafts `book/chapters/chNN-slug.qmd` + `chNN-slug.bibtex` (with 100% linked primary references) following `STYLE_GUIDE.md`, adds tested snippets to `code/chNN/`, and is committed atomically to git.

#### Part I: Foundations (`Ch 1`–`Ch 5`)
- [x] **4.1** `[D]` `[C]` Draft **Ch 1**: *Why Compression Works — From Everyday Intuition to Redundancy* (`ch01-why-compression-works.qmd`).
- [x] **4.2** `[D]` `[C]` Draft **Ch 2**: *Information Theory from the Ground Up* (`ch02-information-theory.qmd`).
- [x] **4.3** `[D]` `[C]` Draft **Ch 3**: *Analog Compression and Pre-Digital Bandwidth Reduction* (`ch03-analog-compression.qmd`).
- [x] **4.4** `[D]` `[C]` Draft **Ch 4**: *Digital Representation of Rasters and Multidimensional Matrices* (`ch04-digital-representation.qmd`).
- [x] **4.5** `[D]` `[C]` Draft **Ch 5**: *The Unified Four-Stage Compression Pipeline and Tradeoff Space* (`ch05-unified-pipeline.qmd`).

#### Part II: Core Building Blocks (`Ch 6`–`Ch 9`)
- [x] **4.6** `[D]` `[C]` Draft **Ch 6**: *Entropy Coding — Huffman, Golomb-Rice, Arithmetic, and ANS* (`ch06-entropy-coding.qmd`).
- [x] **4.7** `[D]` `[C]` Draft **Ch 7**: *Run-Length, Dictionary, and Context-Modeling Compressors* (`ch07-dictionary-context.qmd`).
- [x] **4.8** `[D]` `[C]` Draft **Ch 8**: *Decorrelating Predictors and Bit-Level Preconditioners* (`ch08-predictors-preconditioners.qmd`).
- [x] **4.9** `[D]` `[C]` Draft **Ch 9**: *Spatial, Spectral, and Multidimensional Transforms* (`ch09-transforms.qmd`).

#### Part III: Measuring Distortion (`Ch 10`–`Ch 12`)
- [x] **4.10** `[D]` `[C]` Draft **Ch 10**: *Mathematical, Statistical, and Numerical Error Metrics* (`ch10-math-error-metrics.qmd`).
- [x] **4.11** `[D]` `[C]` Draft **Ch 11**: *Perceptual Quality and the Human Visual System* (`ch11-perceptual-metrics.qmd`).
- [x] **4.12** `[D]` `[C]` Draft **Ch 12**: *Scientific, Engineering, and Downstream-Task Fidelity Metrics* (`ch12-scientific-metrics.qmd`).

#### Part IV: Major Raster Image Compression Algorithms in Use (`Ch 13`–`Ch 19`)
- [x] **4.13** `[D]` `[C]` Draft **Ch 13**: *Bi-Level, Document, Line-Art, and Palette Codecs* (`ch13-bilevel-palette-codecs.qmd`).
- [x] **4.14** `[D]` `[C]` Draft **Ch 14**: *The LibTIFF and GDAL Ecosystem — Lossless & General-Purpose Codecs* (`ch14-libtiff-gdal-codecs.qmd`).
- [x] **4.15** `[D]` `[C]` Draft **Ch 15**: *Block-Transform Classic and Modern Image Codecs* (`ch15-block-transform-codecs.qmd`).
- [x] **4.16** `[D]` `[C]` Draft **Ch 16**: *Wavelet Image Codecs — JPEG 2000, HTJ2K, ECW, and MrSID* (`ch16-wavelet-codecs.qmd`).
- [x] **4.17** `[D]` `[C]` Draft **Ch 17**: *Error-Bounded Raster Compression — LERC and Near-Lossless Schemes* (`ch17-lerc-near-lossless.qmd`).
- [x] **4.18** `[D]` `[C]` Draft **Ch 18**: *Remote Sensing, Spaceborne, and Planetary Compression Platforms* (`ch18-remote-sensing-spaceborne.qmd`).
- [x] **4.19** `[D]` `[C]` Draft **Ch 19**: *Specialized Raster Domains — Medical, Astronomy, CGI/GPU Textures, and Sequences* (`ch19-specialized-domains.qmd`).

#### Part V: Multidimensional Matrices & Scientific Arrays (`Ch 20`–`Ch 23`)
- [x] **4.20** `[D]` `[C]` Draft **Ch 20**: *Multidimensional Containers, Chunking, and Array Storage Systems* (`ch20-multidimensional-containers.qmd`).
- [x] **4.21** `[D]` `[C]` Draft **Ch 21**: *Lossless Scientific Array and Floating-Point Compressors* (`ch21-lossless-scientific-arrays.qmd`).
- [x] **4.22** `[D]` `[C]` Draft **Ch 22**: *Error-Bounded Lossy Scientific Compressors* (`ch22-lossy-scientific-arrays.qmd`).
- [x] **4.23** `[D]` `[C]` Draft **Ch 23**: *Sparse, Masked, Curvilinear, and Non-Euclidean Grids* (`ch23-sparse-masked-non-euclidean.qmd`).
- [x] **4.24** `[M]` `[G]` Run multi-model LLM verification (≥2 distinct model families) on Parts I–V (Ch 1–23), commit each completed chapter/part + review reconciliations to git, and log SHAs in `LEDGER.md`.

---

### Phase 5: Book Drafting — Parts VI–IX (Chapters 24–39)

All empirical chapters bind directly to Phase 3 `bench/results/` outputs and are verified by `tools/check_bench_consistency.py`.

#### Part VI: Empirical Benchmark Design, Evaluation & Language Impacts (`Ch 24`–`Ch 28`)
- [x] **5.1** `[D]` `[C]` Draft **Ch 24**: *Designing a Comprehensive Benchmark Corpus* (`ch24-benchmark-corpus-design.qmd`).
- [x] **5.2** `[D]` Draft **Ch 25**: *Lossless and Near-Lossless Benchmark Analysis* (`ch25-lossless-benchmarks.qmd`).
- [x] **5.3** `[D]` Draft **Ch 26**: *Lossy Benchmark Analysis — Human Perceptual vs. Scientific Fidelity* (`ch26-lossy-benchmarks.qmd`).
- [x] **5.4** `[D]` Draft **Ch 27**: *Code Complexity, Implementation Burden, and Ecosystem Footprint* (`ch27-code-complexity.qmd`).
- [x] **5.5** `[D]` `[C]` Draft **Ch 28**: *Programming Languages for Compression Libraries — C, C++, Rust, Assembly, and Beyond* (`ch28-implementation-languages.qmd`, backed by `r-implementation-languages.md` and `lang_comparison.parquet`).

#### Part VII: Random Access, Storage Media & Cloud-Native Reading (`Ch 29`–`Ch 31`)
- [x] **5.6** `[D]` `[C]` Draft **Ch 29**: *Arbitrary Subset Retrieval and Multi-Resolution Overviews* (`ch29-subsets-overviews.qmd`).
- [x] **5.7** `[D]` Draft **Ch 30**: *Impact of Transmission and Storage Media* (`ch30-transmission-storage-media.qmd`).
- [x] **5.8** `[D]` `[C]` Draft **Ch 31**: *Object Storage and Cloud-Optimized Architectures* (`ch31-cloud-object-storage.qmd`).

#### Part VIII: Hardware Implementation & Acceleration (`Ch 32`–`Ch 34`)
- [x] **5.9** `[D]` `[C]` Draft **Ch 32**: *CPU Microarchitecture, SIMD, and ISA Offloads* (`ch32-cpu-simd-offloads.qmd`).
- [x] **5.10** `[D]` Draft **Ch 33**: *GPU Massively Parallel Compression* (`ch33-gpu-compression.qmd`).
- [x] **5.11** `[D]` Draft **Ch 34**: *FPGAs, ASICs, and Spaceborne Radiation-Hardened Silicon* (`ch34-fpga-asic-silicon.qmd`).

#### Part IX: Resilience, Security, Provenance, Information Hiding & Failures (`Ch 35`–`Ch 39`)
- [x] **5.12** `[D]` `[C]` Draft **Ch 35**: *Data Corruption, Truncation, Partial Decoding, and Error Correction* (`ch35-corruption-truncation-fec.qmd`).
- [x] **5.13** `[D]` `[C]` Draft **Ch 36**: *Security Vulnerabilities, Parsers, and Decompression Bombs* (`ch36-security-vulnerabilities.qmd`).
- [x] **5.14** `[D]` `[C]` Draft **Ch 37**: *Lineage, Processing History, Chain of Custody, and Lossy Forensics* (`ch37-lineage-forensics.qmd`).
- [x] **5.15** `[D]` `[C]` Draft **Ch 38**: *Steganography, Watermarking, and Information Hiding Across Codecs* (`ch38-steganography-watermarking.qmd`).
- [x] **5.16** `[D]` `[C]` Draft **Ch 39**: *Real-World Disasters, Forensic Recovery, Digital Preservation, and Patent Wars* (`ch39-failures-preservation-patents.qmd`).
- [x] **5.17** `[M]` `[G]` Run multi-model LLM verification (≥2 distinct model families) on Parts VI–IX (Ch 24–39), commit each completed chapter/part + review reconciliations to git, and log SHAs in `LEDGER.md`.

---

### Phase 6: Book Drafting — Parts X–XI, Front Matter & Appendices A–J

#### Part X: Practical Selection, Economics & Playbooks (`Ch 40`–`Ch 41`)
- [x] **6.1** `[D]` Draft **Ch 40**: *Comprehensive Algorithm Selection Guide — When to Choose Every Codec* (`ch40-algorithm-selection-guide.qmd`).
- [x] **6.2** `[D]` `[C]` Draft **Ch 41**: *Economics, Energy, and Production Migration Playbooks* (`ch41-economics-migration.qmd`).

#### Part XI: The Frontier (`Ch 42`–`Ch 44`)
- [x] **6.3** `[D]` Draft **Ch 42**: *Approaching Information-Theoretic Limits and Physics-Informed Priors* (`ch42-future-info-limits-physics.qmd`).
- [x] **6.4** `[D]` `[C]` Draft **Ch 43**: *Learned, Neural, and Generative Compression — Promise and Scientific Peril* (`ch43-neural-generative-compression.qmd`).
- [x] **6.5** `[D]` Draft **Ch 44**: *Compressed-Domain Computing and Hardware-Software Co-Design* (`ch44-compressed-domain-computing.qmd`).

#### Front Matter (`FM-1`–`FM-3`)
- [x] **6.6** `[D]` Draft **FM-1** (*How to Use This Book*, `fm01-how-to-use.qmd`), **FM-2** (*Notation, Units & Bit-Ordering*, `fm02-notation.qmd`), and **FM-3** (*Visual Quick-Start Tour*, `fm03-quick-tour.qmd`) plus `index.qmd`.

#### Appendices (`A`–`J`)
- [x] **6.7** `[D]` Draft **Appendix A**: *Master Chronological Timeline Table* (`app-a-timeline.qmd`, 1838–2026+: discoveries, inventions, publications, patents/expirations, source code, start/stop adoption lifespans, 100% linked).
- [x] **6.8** `[D]` Draft **Appendix B**: *Complete Codec & Container Quick-Reference Specification Matrix* (`app-b-codec-matrix.qmd`).
- [x] **6.9** `[D]` Draft **Appendix C**: *Benchmark Corpus Catalog, Extended `example_grid` & Provenance* (`app-c-corpus-catalog.qmd`).
- [x] **6.10** `[D]` Draft **Appendix D**: *Mathematical Cheat Sheet & Key Derivations* (`app-d-math-cheatsheet.qmd`).
- [x] **6.11** `[D]` Draft **Appendix E**: *Printable Decision Trees & Domain Selection Playbooks* (`app-e-decision-trees.qmd`).
- [x] **6.12** `[D]` Draft **Appendix F**: *Security Vulnerability (CVE) Catalog & Safe-Decoding Checklist* (`app-f-security-cve-catalog.qmd`).
- [x] **6.13** `[D]` Draft **Appendix G**: *Standards, Specifications & Patent/IPR Directory* (`app-g-standards-patents.qmd`).
- [x] **6.14** `[D]` Draft **Appendix H**: *Glossary of Terms, Acronyms & Mathematical Notation* (`app-h-glossary.qmd`).
- [x] **6.15** `[D]` `[C]` Draft **Appendix I**: *Command-Line and Python Engineering Cookbook* (`app-i-cookbook.qmd`).
- [x] **6.16** `[D]` Draft **Appendix J**: *Annotated Bibliography & Curated Further Reading* (`app-j-bibliography.qmd`).
- [x] **6.17** `[M]` `[G]` Run multi-model LLM verification (≥2 distinct model families) on Parts X–XI, Front Matter, and Appendices A–J, commit completed files + reviews to git, and log SHAs in `LEDGER.md`.

---

### Phase 7: End-to-End Verification, Multi-Model Sign-Off & Quarto Publication Build

- [x] **7.1** `[V]` Run `tools/build_bibliography.py` and `tools/check_citations.py --require-primary-links --check-urls`: resolve every `(verify)` tag (`0` remaining), verify 100% BibTeX key parity, confirm **100% clickable primary reference URLs/DOIs**, and verify HTTP/DOI liveness.
- [x] **7.2** `[V]` Run `tools/check_bench_consistency.py`: confirm `0` discrepancies between `bench/results/` outputs and all manuscript tables/captions/prose.
- [x] **7.3** `[V]` Run `tools/check_book.py` and `tools/check_xrefs.py`: verify Quarto template compliance, word-count ranges, figure/code links, and `_quarto.yml` completeness.
- [x] **7.4** `[V]` Run full `pytest` suite (`tests/test_corpus.py`, `test_codecs_roundtrip.py`, `test_metrics.py`, `test_probes.py`, `test_bench_integration.py`, plus `tests/test_tools.py` & `code/ch*/test_*.py` companion/book integrity suites).
- [x] **7.5** `[M]` Conduct final cross-book multi-model LLM verification pass across ≥2–3 distinct model families (auditing mathematical accuracy, empirical alignment, primary links, and novice-to-expert coherence); archive in `reviews/` and record final reconciliation in `LEDGER.md`.
- [x] **7.6** `[V]` Conduct end-to-end novice-to-expert pedagogical read-through (Track A & Track E), verifying every term is defined on first use and cross-linked to `Appendix H`.
- [x] **7.7** `[V]` Audit `LICENSE`, `CITATION.cff`, `data/PROVENANCE.md`, and `figures/LICENSES.md` for complete IP/licensing compliance.
- [x] **7.8** `[V]` `[G]` Execute clean Quarto production builds (`quarto render` to HTML website and Print PDF), inspect rendered outputs, finalize `README.md`, create the v1.0 git commit & tag, and log the final entry in `LEDGER.md`.
