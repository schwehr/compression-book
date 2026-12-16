# Research Dossier 1.22: Benchmark Corpus Catalog, `example_grid` Lineage, and Open Datasets (15 Categories)

* **Dossier ID**: 1.22 (`r-corpus-datasets.md`)
* **Status**: Phase 1 Draft — Primary Sources Linked & Verified
* **Owner**: `@res-forensics`
* **Date**: 2026-12-13

---

## 1. Scope & Chapters Fed

| Target Location | Title | Specific Sections / Artifacts Informed |
| :--- | :--- | :--- |
| **Chapter 24** | *Designing a Comprehensive Benchmark Corpus* (`ch24-benchmark-corpus-design.qmd`) | Pitfalls of Kodak/Lena-only testing; Kurt Schwehr's 83-panel `example_grid` architecture & compression extensions; taxonomy of all 15 domain categories (`REQ-BENCH-01`..`03`) |
| **Appendix C** | *Benchmark Corpus Catalog, Extended `example_grid` & Provenance* (`app-c-corpus-catalog.qmd`) | Exact panel map (Rows 0–16), domain dataset URLs, licenses, dimensions, dtypes, and provenance rules |
| **Phase 2 Corpus** | `bench/corpus/make_synthetic_grid.py`, `make_domain_datasets.py`, `fetch_open_samples.py`, `data/PROVENANCE.md` | Exact `example_grid` seeds/panel IDs and open/CC0/public-domain URLs + licenses (`D7`) |

---

## 2. Key Questions

1. **How Is Kurt Schwehr's `example_grid` Structured?** What are the exact dimensions, panel count (83 panels across 14 rows × 6 columns with 1 spare slot), master seed (`559677208`), guard bands (`100 px`), value limits (`±1000`), `NoData` contracts (`-9999` / `NaN`), and asset licenses?
2. **How Do We Extend `example_grid` for Compression (`Rows 14–16`)?** Which dtypes (`uint8`, `int16`, `float32`, `float64`, `complex64`, 3-band RGB, 8-band spectral, 3D cubes) and added diagnostic panels (polynomial predictor probes, IEEE-754 subnormals, prime-period stripes, Poisson/speckle/pink/red noise) stress predictors, transforms, and entropy coders?
3. **Which Verified Open / CC0 / Public-Domain Datasets Cover All 15 Categories?** For every real-world category in `PRD.md §5.2` (`REQ-BENCH-02`), what is the exact primary portal URL, license, typical dtype/shape, and whether it should be fetched openly (`fetch_open_samples.py`) or synthesized deterministically (`make_domain_datasets.py`)?

---

## 3. Primary Sources Catalog (100% Clickable Primary URLs / DOIs)

| ID | Dataset / Project / Portal | Provider / Author | License | Primary Link |
| :--- | :--- | :--- | :--- | :--- |
| **EG-Blog** | *Creating a synthetic test GeoTIFF image* | Kurt Schwehr | CC0 (machine-generated panels) | [Blog Post (Nov 2026)](https://schwehr.blogspot.com/2026/11/creating-synthetic-test-geotiff-image.html) |
| **EG-Repo** | `schwehr/gdal-autotest2/generate/example_grid` (`make_resample_grids.py`, `PRD.md`, `manifest.json`) | Kurt Schwehr | Open-source / CC0 panels | [GitHub `example_grid` Directory](https://github.com/schwehr/gdal-autotest2/tree/master/generate/example_grid) · [`make_resample_grids.py`](https://github.com/schwehr/gdal-autotest2/blob/master/generate/example_grid/make_resample_grids.py) · [`manifest.json`](https://github.com/schwehr/gdal-autotest2/blob/master/generate/example_grid/manifest.json) |
| **Kodak** | *Kodak Lossless True Color Image Suite* (24 reference 768×512 PNGs — historical baseline) | Eastman Kodak / Rich Franzen mirror | Free for research/non-commercial testing | [Kodak Image Suite](https://r0k.us/graphics/kodak/) |
| **Landsat** | *USGS/NASA Landsat Collection 2 on AWS Open Data* | USGS / NASA | **U.S. Public Domain** | [AWS Open Data: USGS Landsat](https://registry.opendata.aws/usgs-landsat/) |
| **Sentinel-2** | *Copernicus Sentinel-2 L1C/L2A on AWS Open Data* | ESA / Copernicus | **Copernicus Open License** (Free, Full & Open) | [AWS Open Data: Sentinel-2](https://registry.opendata.aws/sentinel-2/) |
| **AVIRIS-NG** | *NASA/JPL AVIRIS-NG Radiance & Reflectance* (~425 bands, 380–2510 nm at ~5 nm; classic AVIRIS = 224 bands) | NASA JPL / ORNL DAAC | **U.S. Public Domain** (NASA EOSDIS open data) | [ORNL DAAC / NASA Earthdata](https://daac.ornl.gov/) |
| **Cop-DEM** | *Copernicus DEM (GLO-30 COG) on AWS Open Data* | ESA / Copernicus | **Copernicus Open Data Policy** (Free, Full & Open) | [AWS Open Data: Copernicus DEM](https://registry.opendata.aws/copernicus-dem/) |
| **GEBCO** | *GEBCO Global Gridded Bathymetry* | GEBCO / IHO / IOC | **Public Domain & Free** (attribution, non-navigation) | [GEBCO Gridded Bathymetry](https://www.gebco.net/data_and_products/gridded_bathymetry_data/) |
| **SEG-F3** | *F3 Netherlands 3D Marine Seismic Benchmark* | dGB Earth Sciences / SEG Open Data | **CC BY-SA** | [SEG Wiki Open Data](https://wiki.seg.org/wiki/Open_data) |
| **MAST-JWST** | *STScI MAST Archive (JWST / HST FITS)* | NASA / STScI | **U.S. Public Domain** (attribution requested) | [MAST Portal](https://mast.stsci.edu/portal/Mashup/Clients/Mast/Portal.html) |
| **NAIP** | *USDA National Agriculture Imagery Program (NAIP) on AWS* | USDA FSA | **U.S. Public Domain** | [AWS Open Data: USDA NAIP](https://registry.opendata.aws/usda-naip/) |
| **Sentinel-1** | *Copernicus Sentinel-1 SAR (GRD on AWS Open Data; SLC & GRD via ASF DAAC)* | ESA / NASA ASF DAAC | **Copernicus Open Data Policy** (ESA/Element 84 AWS GRD bucket) / **CC BY 4.0** (NASA/ASF DAAC AWS SLC & GRD collections) | [AWS Open Data: Sentinel-1](https://registry.opendata.aws/sentinel-1/) · [AWS Open Data: NASA/ASF Sentinel-1A SLC](https://registry.opendata.aws/nasa-sentinel-1aslc/) · [ASF Sentinel-1](https://asf.alaska.edu/datasets/daac/sentinel-1/) |
| **GOES** | *NOAA GOES-R ABI (`GOES-16/18`) on AWS NODD* | NOAA NESDIS | **U.S. Public Domain** | [AWS Open Data: NOAA GOES](https://registry.opendata.aws/noaa-goes/) |
| **Blender** | *Blender Open Demo Files* (CGI renders) | Blender Foundation / Artists | **CC0 / CC BY** (per file) | [Blender Demo Files](https://www.blender.org/download/demo-files/) |
| **NationalMap** | *USGS The National Map / US Topo Downloader* | USGS | **U.S. Public Domain** (see collar notes for 2010–2016 roads) | [USGS National Map Downloader](https://apps.nationalmap.gov/downloader/) |
| **NOAA-ENC** | *NOAA Electronic Navigational Charts (ENCs)* | NOAA Office of Coast Survey | **Public Domain / CC0 1.0** | [NOAA ENC Portal](https://charts.noaa.gov/ENCs/ENCs.shtml) |
| **NLCD** | *Multi-Resolution Land Characteristics (NLCD) Land Cover* | USGS / MRLC | **U.S. Public Domain** | [MRLC Data Portal](https://www.mrlc.gov/data) |
| **OSM** | *OpenStreetMap Vector Data* (for rasterization) | OpenStreetMap Contributors | **ODbL 1.0** | [OpenStreetMap Copyright & License](https://www.openstreetmap.org/copyright) |
| **HYCOM** | *HYCOM Global 4D Ocean Reanalysis* | HYCOM Consortium (NOPP/NRL/COAPS) | **Unclassified Public Release** (Distribution Unlimited, attribution requested) | [HYCOM Data Server](https://www.hycom.org/dataserver) |
| **TCIA** | *The Cancer Imaging Archive (TCIA)* | NCI / FNLCR | **CC BY 3.0 / CC BY 4.0** (open collections) | [TCIA Portal](https://www.cancerimagingarchive.net/) |
| **OpenSlide** | *OpenSlide Whole-Slide Pathology Test Data* | OpenSlide Project | Freely redistributable test samples (per-vendor manifest) | [OpenSlide Demo Datasets](https://openslide.org/demo/) |

---

## 4. Exact `example_grid` Panel Map & 15-Category Corpus Mapping

### 4.1 Kurt Schwehr's `example_grid` Exact Baseline Specification

Extracted directly from [`make_resample_grids.py`](https://github.com/schwehr/gdal-autotest2/blob/master/generate/example_grid/make_resample_grids.py) and [`manifest.json`](https://github.com/schwehr/gdal-autotest2/blob/master/generate/example_grid/manifest.json):

* **Dimensions (`--full`)**: `6848 × 15840` px (raw `6844 × 15836` padded to a multiple of `32 = 2^5` for `5` overview levels; COG tile blocksize is `512`), `panel_px = 1024`, `guard_px = 100`, `margin_px = 100`, `columns = 6`, `rows = 14`, `panel_origin(r, c) = (100 + 1124·c, 100 + 1124·r)`.
* **Dimensions (`--small`)**: `panel_px = 256`, `2240 × 5088` px.
* **Master Seed**: `DEFAULT_SEED = 559677208` (per-panel `np.random.SeedSequence` / `panel_rng(seed, panel_id)`).
* **Value Range & NoData**: Valid pixels bounded to `[-1000, +1000]`; `NoData = -9999` (`int16`) and `NaN` (`float32`), restricted to Row 13 (`nodata`).
* **Asset Provenance**: Synthetic panels are **CC0**; `img_cat` uses `skimage.data.chelsea()` (CC0); `img_landsat` uses USGS Landsat 8 B8 chip over Grand Bahama (US Public Domain); text uses `Roboto-Bold.ttf` (Apache-2.0); `img_ee_logo` uses the Earth Engine logo (excluded or replaced with a clean CC0/Apache logo in public book redistributions!).

| Row | Family | 6 Panels (Cols 0–5, from `manifest.json` — 83 total panels) |
| :--- | :--- | :--- |
| **0** | `calibration` | `calib_constants`, `calib_full_pos`, `calib_rounding_int`, `calib_mode_ties`, `calib_impulse_pos`, `calib_impulse_neg` |
| **1** | `categorical` | `cat_voronoi_large`, `cat_voronoi_fine`, `cat_landcover_codes`, `cat_thin_features`, `cat_majority_dither`, `cat_edge_phase` |
| **2** | `lines` | `lines_horizontal`, `lines_vertical`, `lines_crosshatch`, `lines_widths`, `lines_angled`, `lines_crossing_diagonal` |
| **3** | `checkers` | `checker_fine`, `checker_coarse`, `stripes_vertical`, `stripes_horizontal`, `checker_offset`, `stripes_duty_cycle` |
| **4** | `frequency` | `freq_zone_plate`, `freq_chirp_xy`, `freq_siemens_star`, `freq_sine_gratings`, `freq_sine_gratings_oblique`, `freq_usaf1951` |
| **5** | `sparse` | `sparse_posts_square`, `sparse_holes_square`, `sparse_posts_disk`, `sparse_holes_disk`, `sparse_on_slope`, `sparse_dipoles` |
| **6** | `steps` | `step_horizontal`, `step_vertical`, `step_both`, `step_phase`, `step_bars`, `step_small` |
| **7** | `diagonal` | `diag_step_45`, `diag_step_5deg`, `diag_step_30_60`, `diag_diamond`, `diag_bars_45`, `diag_edge_antialiased` |
| **8** | `terrain` | `terrain_mountains`, `terrain_pits`, `terrain_ridges_valleys`, `terrain_saddle`, `terrain_monkey_saddle`, `terrain_peaks` |
| **9** | `terraces` | `terrace_cone`, `terrace_peaks`, `terrace_spiral`, `terrace_sinuous`, `terrace_fine`, `terrace_soft_vs_sharp` |
| **10** | `slopes` | `slope_x`, `slope_y`, `slope_diagonal`, `slope_gentle`, `slope_sawtooth`, `slope_cone_bowl` |
| **11** | `noise` | `noise_uniform`, `noise_biased`, `noise_gaussian`, `noise_perlin`, `noise_simplex`, `noise_salt_pepper` |
| **12** | `imagery` | `img_cat`, `img_text_google_binary`, `img_text_google_aa`, `img_ee_logo`, `img_landsat`, *(Col 5 spare slot)* |
| **13** | `nodata` | `nodata_holes_on_ramp`, `nodata_random_masks`, `nodata_lines_checker`, `nodata_step_gaps`, `nodata_coastline`, `nodata_categorical` |

**Compression Extensions (`Rows 14–16` in `bench/corpus/make_synthetic_grid.py`)**:
* **Row 14 (`predictors_float`)**: Separable / degree-$\le 1$ 2D surfaces and degree-$\le 2$ / pairwise-additive 3D polynomial surfaces (zero mixed-difference `Lorenzo` residual, contrasted with constant nonzero cross-terms $a_{12}xy$ / $a_{123}xyz$), IEEE-754 subnormals & multi-decade exponentials ($10^{-6}$..$10^6$), prime-period stripes, sparse-matrix islands.
* **Row 15 (`noise_extended`)**: Poisson shot noise, 1-look/4-look multiplicative Rayleigh/Gamma speckle, pink ($1/f$) noise, red/Brownian ($1/f^2$) noise, anisotropic 2D noise, correlated detector banding.
* **Row 16 / 3D Cubes (`cube_diagnostics`)**: `(64, 256, 256)` advected Gaussian vortices, sharp moving fronts, and classic-AVIRIS-style 224-band synthetic absorption spectra.

### 4.2 Mapping All 15 Domain Categories (`REQ-BENCH-02`)

| # | Domain Category | Source Mode (`fetch` vs. `synth`) | Primary Dataset / Generator | License | Target Shape & Dtypes (`--full`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | **Wide range of noise types** | `synth` (`make_domain_datasets.py`) | Uniform, Gaussian, Salt-and-Pepper, Poisson, Speckle (1/4-look), Perlin/fBm, Pink ($1/f$), Red ($1/f^2$), detector striping | **CC0** | `1024²` & `4096²` (`uint8`, `int16`, `float32`, `float64`) |
| **2** | **Single-band, multispectral & hyperspectral** | `fetch` | [Landsat 8/9](https://registry.opendata.aws/usgs-landsat/) (1/8 bands), [Sentinel-2](https://registry.opendata.aws/sentinel-2/) (13 bands), [AVIRIS-NG](https://daac.ornl.gov/) (425 bands; classic AVIRIS = 224) | **Public Domain** / **Copernicus Open** | `1024²×1`, `1024²×13`, `512²×425` (AVIRIS-NG) or `512²×224` (AVIRIS) (`uint16`, `float32`) |
| **3** | **Scientific & engineering data types** | `synth` + `fetch` | Synthetic multi-dtype suite + HYCOM/MAST slices | **CC0** / **PD** | `uint8`..`int64`, `float16`..`float64`, `complex64`/`complex128` |
| **4** | **Elevation models (DEMs)** | `fetch` | [Copernicus GLO-30](https://registry.opendata.aws/copernicus-dem/) & [GEBCO Bathymetry](https://www.gebco.net/data_and_products/gridded_bathymetry_data/) | **Copernicus Open** / **PD** | `2048²`–`8192²` (`int16`, `float32`) with coastline `NaN`s |
| **5** | **Geophysical data types** | `fetch` + `synth` | [SEG F3 Netherlands 3D](https://wiki.seg.org/wiki/Open_data) + synthetic wrapped InSAR phase $[-\pi,\pi)$ | **CC BY-SA** / **CC0** | `1024²`, `512³` (`float32`, `complex64`) |
| **6** | **Astronomical image types** | `fetch` | [STScI MAST JWST/HST FITS](https://mast.stsci.edu/portal/Mashup/Clients/Mast/Portal.html) | **U.S. Public Domain** | `2048²`, `512²×64` (`int16`, `int32`, `float32`) |
| **7** | **Orthogonal, oblique & Radar/SAR** | `fetch` + `synth` | [USDA NAIP](https://registry.opendata.aws/usda-naip/) (ortho), [Sentinel-1 GRD (AWS)](https://registry.opendata.aws/sentinel-1/) / [SLC & GRD (ASF)](https://asf.alaska.edu/datasets/daac/sentinel-1/) (SAR), synthetic oblique/chirp I/Q | **PD** / **Copernicus Open** / **CC BY 4.0** / **CC0** | `2048²`–`4096²` (`uint8` RGB, `complex64`, `float32`) |
| **8** | **Screenshots & computer screens** | `synth` | Deterministic headless terminal/code/dashboard/UI renders (Roboto/Noto fonts) | **CC0** / **Apache-2.0** | `1920×1080`, `3840×2160` (`uint8` RGB/RGBA) |
| **9** | **Rendered CGI** | `synth` (+ optional Blender) | Deterministic Gouraud, Phong, path-traced, radiosity, game HUD + [Blender Demo Files](https://www.blender.org/download/demo-files/) | **CC0** / **CC BY** | `1920×1080` (`uint8` sRGB + `float16`/`float32` linear OpenEXR) |
| **10** | **Image sequences (varying correlation)** | `fetch` + `synth` | [NOAA GOES ABI](https://registry.opendata.aws/noaa-goes/) loops + Navier-Stokes sequences ($\rho \in \{0.99, 0.8, 0.3, 0.0\}$) | **PD** / **CC0** | `64×512×512`–`256×1080p` (`uint8`, `float32`) |
| **11** | **Blueprints & CAD rendered plans** | `synth` | Parametric CAD mechanical/architectural drawings & dimension text | **CC0** | `4096²` (`1-bit bool`, `uint8`) |
| **12** | **Maps, charts, topo & weather maps** | `fetch` | [USGS US Topo](https://apps.nationalmap.gov/downloader/), [NOAA ENC](https://charts.noaa.gov/ENCs/ENCs.shtml), [NLCD](https://www.mrlc.gov/data) | **U.S. Public Domain** / **CC0** | `4096²` (`uint8` indexed/RGBA & categorical) |
| **13** | **Renderings of vector datasets** | `fetch` + `synth` | Rasterized [OpenStreetMap](https://www.openstreetmap.org/copyright) roads/buildings + synthetic vector networks | **ODbL 1.0** / **CC0** | `2048²`–`4096²` (`uint8` RGB/RGBA & mask) |
| **14** | **Flow fields & ocean models (HYCOM)** | `fetch` + `synth` | [HYCOM Global 4D Reanalysis](https://www.hycom.org/dataserver) ($u, v, T, S, \text{SSH}$) + Navier-Stokes turbulence | **Public Release** / **CC0** | `(32, 40, 512, 512)` `float32` with land `NaN` masks |
| **15** | **Medical images** | `fetch` | [TCIA](https://www.cancerimagingarchive.net/) (CT/MRI/X-ray) & [OpenSlide Demo WSI](https://openslide.org/demo/) | **CC BY 3.0/4.0** / **Open demo** | `2048²`–`16384²`, `512³` (`int16`, `uint16`, `uint8` RGB) |

---

## 5. Open Verification Items

1. **Exact Sample File URLs & SHA-256 Digests**: Phase 2 (`fetch_open_samples.py`) will pin concrete single-scene S3 keys / HTTP URLs (e.g., specific Sentinel-2 COG, Copernicus GLO-30 tile, MAST JWST FITS, TCIA DICOM series, HYCOM OPeNDAP/NetCDF slice) and record their exact SHA-256 digests in `data/PROVENANCE.md`.
2. **Logo Replacement for Public Book**: Confirm replacing `img_ee_logo` (Google internal-use asset in `example_grid`) with a CC0/Apache-2.0 synthetic vector emblem in `bench/corpus/make_synthetic_grid.py` so the entire book corpus is 100% cleanly redistributable (`D2`/`D7`).

---

## 6. Candidate Figures & Worked Examples

1. **Worked Example (Ch 24)**: Tracing how `make_synthetic_grid.py` preserves `example_grid` coordinate origins (`x0 = 100 + 1124·c`, `y0 = 100 + 1124·r`) and `SeedSequence` determinism across `--small` (`256 px`) and `--full` (`1024 px`) profiles.
2. **Candidate Figure (Ch 24 / App C)**: **Full 17-Row Diagnostic Grid Contact Sheet** (83 original `example_grid` panels + Rows 14–16 compression panels) rendered with the `example_grid` colormap (gray `[-1000, +1000]`, red overshoot, blue undershoot, magenta `NaN`).
3. **Candidate Figure (Ch 24)**: **15-Domain Spectral & Entropy Fingerprint Grid** — 15 domain thumbnails paired with each dataset's byte-level Shannon entropy, spatial lag-1 autocorrelation, and bit-plane entropy distribution.
