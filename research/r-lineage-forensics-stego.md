# Research Dossier 1.18: Lineage, Provenance, Blind Lossy Forensics, and Steganography

* **Dossier ID**: 1.18 (`r-lineage-forensics-stego.md`)
* **Status**: Phase 1 Draft — Primary Sources Linked & Verified
* **Owner**: `@res-forensics`
* **Date**: 2026-12-13

---

## 1. Scope & Chapters Fed

| Target Location | Title | Specific Sections / Artifacts Informed |
| :--- | :--- | :--- |
| **Chapter 37** | *Lineage, Processing History, Chain of Custody, and Lossy Forensics* (`ch37-lineage-forensics.qmd`) | Explicit provenance standards (`EXIF`, `XMP`, `GeoTIFF`/`GDAL`, `STAC`, `CF-NetCDF`, `DICOM`, `W3C PROV`, `C2PA`); metadata stripping hazards under recompression; blind lossy forensics (`DQT` extraction, double-JPEG DCT histogram periodicity, JPEG ghosts, JP2K dead-zone footprints, `LERC`/`BitRound` quantization combs, IEEE-754 mantissa truncation) |
| **Chapter 38** | *Steganography, Watermarking, and Information Hiding Across Codecs* (`ch38-steganography-watermarking.qmd`) | Spatial LSB capacity & fragility; container/chunk/padding covert channels (`PNG` ancillary chunks, `TIFF` private tags, `ZIP` slack); lossless entropy covert channels (Huffman canonical order, LZ77 match choice); transform-domain steganography (`JSteg`, `F5`, `J-UNIWARD`); robust vs. fragile watermarking; statistical steganalysis ($\chi^2$, RS, SRM) |
| **Phase 2 Probe** | `bench/probes/forensics.py` & `REQ-BENCH-10` | Automated Q-table extraction, double-JPEG periodicity score, `LERC`/`BitRound` quantization comb detection, metadata round-trip tests |

---

## 2. Key Questions

1. **Explicit Lineage Survival**: Which metadata channels (`EXIF`, `XMP`, `GeoTIFF` GDAL metadata, `STAC`, `CF-NetCDF`, `DICOM`, `C2PA`) preserve processing history across lossless vs. lossy transcodes, and where do standard tools silently strip or invalidate cryptographic signatures?
2. **Geo-Registration & Pixel-Is-Area Traps**: How do `AREA_OR_POINT` (`Area` vs. `Point`) and `GDAL_METADATA` tags prevent silent half-pixel spatial shifts when rasters are reprojected, overviewed, or transcoded?
3. **Blind Lossy Provenance**: Given *only* raw decoded pixels (or a re-saved file with stripped headers), how can an analyst prove prior lossy compression (`JPEG`, `JPEG 2000`, `LERC`, `BitRound`, float truncation) and estimate historical quality parameters?
4. **Steganographic Capacity vs. Transcoding Fragility**: What is the theoretical and practical hidden-channel capacity across spatial, container-metadata, entropy-coder, and transform-domain codecs, and how completely do `JPEG`, `WebP`, `JXL`, and `LERC` destroy spatial or entropy-level payloads?
5. **Dual Forensic & Scientific Utility**: How do forensic detectors (quantization combs, DCT periodograms) double as data-quality QA checks preventing re-compressed or truncated scientific arrays from entering precision pipelines?

---

## 3. Primary Sources Catalog (100% Clickable Primary URLs / DOIs)

### 3.1 Explicit Provenance & Metadata Standards

| ID | Standard / Document | Organization / Authors | Year | Primary Link |
| :--- | :--- | :--- | :--- | :--- |
| **C2PA** | *Content Credentials — C2PA Technical Specification (v1.0–v2.x)* | Coalition for Content Provenance and Authenticity | 2022–2025 | [C2PA Specifications Portal](https://spec.c2pa.org/specifications/) · [C2PA v1.0](https://spec.c2pa.org/specifications/specifications/1.0/specs/C2PA_Specification.html) · [C2PA v2.1](https://spec.c2pa.org/specifications/specifications/2.1/specs/C2PA_Specification.html) · [c2pa-org/specifications (GitHub)](https://github.com/c2pa-org/specifications) |
| **EXIF 3.0** | *Exchangeable Image File Format for Digital Still Cameras: Exif Version 3.0 (CIPA DC-008-2023 / JEITA CP-3451F)* | Camera & Imaging Products Association (CIPA) / JEITA | 2023 | [CIPA DC-008-2023 English Specification](https://www.cipa.jp/std/documents/download_e.html?DC-008-Translation-2023-E) |
| **XMP** | *Extensible Metadata Platform (XMP) Specification / ISO 16684-1* | Adobe / ISO TC 171 | 2019 | [Adobe XMP Docs (GitHub)](https://github.com/adobe/xmp-docs) · [ISO 16684-1:2019](https://www.iso.org/standard/75163.html) |
| **GeoTIFF** | *OGC GeoTIFF Standard v1.1 (`OGC 19-008r4`)* | Open Geospatial Consortium (OGC) | 2019 | [OGC 19-008r4 HTML Spec](https://docs.ogc.org/is/19-008r4/19-008r4.html) |
| **GDAL GTiff** | *GDAL GeoTIFF Driver Documentation (`AREA_OR_POINT`, `GDAL_METADATA`)* | OSGeo / GDAL | Ongoing | [GDAL GTiff Driver Docs](https://gdal.org/en/stable/drivers/raster/gtiff.html) |
| **STAC** | *SpatioTemporal Asset Catalog (STAC) Specification (v1.1.0)* | Radiant Earth / STAC Community | 2024 | [STAC Spec Portal](https://stacspec.org/en) · [radiantearth/stac-spec (GitHub)](https://github.com/radiantearth/stac-spec) |
| **CF-NetCDF** | *Climate and Forecast (CF) Metadata Conventions (`history` global attribute)* | CF Community | Ongoing | [CF Conventions Portal](https://cfconventions.org/) |
| **DICOM** | *DICOM PS3.15: Security and System Management Profiles (Audit Trail & De-identification)* | NEMA / MITA | Current | [DICOM PS3.15 Standard](https://dicom.nema.org/medical/dicom/current/output/chtml/part15/PS3.15.html) |
| **W3C PROV** | *PROV-DM: The PROV Data Model* | W3C Provenance Working Group | 2013 | [W3C PROV-DM Recommendation](https://www.w3.org/TR/prov-dm/) |
| **PNG Spec** | *PNG (Portable Network Graphics) Specification (RFC 2083 / ISO 15948)* | W3C / IETF | 1997 / 2003 | [RFC 2083](https://datatracker.ietf.org/doc/html/rfc2083) |

### 3.2 Blind Lossy Forensics Literature

| ID | Paper / Reference | Authors & Venue | Year | Primary Link (DOI / URL) |
| :--- | :--- | :--- | :--- | :--- |
| **PF04** | *Statistical Tools for Digital Forensics* | Alin C. Popescu, Hany Farid (*Information Hiding Workshop*, LNCS 3200) | 2004 | [https://doi.org/10.1007/978-3-540-30114-1_10](https://doi.org/10.1007/978-3-540-30114-1_10) |
| **LF03** | *Estimation of Primary Quantization Matrix in Double Compressed JPEG Images* | Jan Lukáš, Jessica Fridrich (*DFRWS*) | 2003 | [DFRWS Archive](https://www.dfrws.org/) (DFRWS 2003 Proceedings) |
| **Far09** | *Exposing Digital Forgeries from JPEG Ghosts* | Hany Farid (*IEEE Trans. Information Forensics and Security*, 4(1), 154–160) | 2009 | [https://doi.org/10.1109/TIFS.2008.2012215](https://doi.org/10.1109/TIFS.2008.2012215) |
| **LERC** | *Esri LERC (Limited Error Raster Compression) Spec & Source* | Esri | 2016–2024 | [Esri/lerc (GitHub)](https://github.com/Esri/lerc) |

### 3.3 Steganography, Watermarking & Steganalysis Literature

| ID | Paper / Tool | Authors & Venue | Year | Primary Link (DOI / URL) |
| :--- | :--- | :--- | :--- | :--- |
| **FGD01** | *Reliable Detection of LSB Steganography in Color and Grayscale Images* (RS Steganalysis) | Jessica Fridrich, Miroslav Goljan, Rui Du (*ACM MM&Sec* / *IEEE MultiMedia* 8(4)) | 2001 | [https://doi.org/10.1109/93.959097](https://doi.org/10.1109/93.959097) · [https://doi.org/10.1145/1232454.1232466](https://doi.org/10.1145/1232454.1232466) |
| **Wes01** | *F5—A Steganographic Algorithm: High Capacity Despite Better Steganalysis* | Andreas Westfeld (*Information Hiding Workshop*, LNCS 2137) | 2001 | [https://doi.org/10.1007/3-540-45496-9_21](https://doi.org/10.1007/3-540-45496-9_21) |
| **PH03** | *Hide and Seek: An Introduction to Steganography* | Niels Provos, Peter Honeyman (*IEEE Security & Privacy*, 1(3), 32–44) | 2003 | [https://doi.org/10.1109/MSECP.2003.1203220](https://doi.org/10.1109/MSECP.2003.1203220) |
| **FK12** | *Rich Models for Steganalysis of Digital Images* (SRM) | Jessica Fridrich, Jan Kodovský (*IEEE TIFS*, 7(3), 868–882) | 2012 | [https://doi.org/10.1109/TIFS.2012.2190402](https://doi.org/10.1109/TIFS.2012.2190402) |
| **HFD14** | *Universal Distortion Function for Steganography in an Arbitrary Domain* (UNIWARD / J-UNIWARD) | Vojtěch Holub, Jessica Fridrich, Tomáš Denemark (*EURASIP J. Inf. Security*, 2014:1) | 2014 | [https://doi.org/10.1186/1687-417X-2014-1](https://doi.org/10.1186/1687-417X-2014-1) |

---

## 4. Exact Specifications, Forensics Signatures & Covert-Channel Matrix

### 4.1 Explicit Provenance & Lineage Matrix

| Mechanism / Standard | Storage Location in File / Dataset | Cryptographic Integrity? | Behavior on Lossless Transcode | Behavior on Lossy Re-encode / Social Upload | Key Geospatial / Scientific Fields |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **EXIF (`CIPA DC-008-2023`)** | JPEG `APP1` marker (`Exif\0\0` TIFF IFD) or TIFF IFD tags | No (mutable plaintext) | Often copied if tool preserves `APP1` | Frequently stripped by web/CDN/social pipelines | `Software`, `DateTimeOriginal`, `GPSInfo` |
| **XMP (`ISO 16684-1`)** | RDF/XML packet in JPEG `APP1`, PNG `iTXt`, TIFF tag `700` | No (unless paired with C2PA) | Usually preserved by GDAL/ExifTool/ImageMagick | Stripped by aggressive optimizers; `xmpMM:History` records edit chain if kept | `xmpMM:History`, `xmp:CreatorTool`, `crs:*` |
| **GeoTIFF / GDAL Tags** | GeoTIFF GeoKeys (`OGC 19-008r4`); TIFF tag `42112` (`GDAL_METADATA`) | No | Preserved by `gdal_translate` unless `-co PROFILE=BASELINE` | Lost if converted to plain PNG/JPEG without `.aux.xml` sidecar | `GTRasterTypeGeoKey` (`AREA_OR_POINT`: `Area` vs `Point`), `STATISTICS_*`, `OVR_*` |
| **CF-NetCDF** | NetCDF global attribute `:history` (newline-delimited timestamped CLI log) | No | Appended by NCO (`ncatted`, `ncks`), CDO, `xarray` workflows | Lost on export to raw GeoTIFF/PNG unless mapped | `:history`, `:source`, `:institution`, `:Conventions` |
| **STAC (`v1.1.0`)** | External JSON Item / Collection linked via `assets` & `processing` extension | Optional checksums (`file:checksum` multihash) | Tracks derived asset lineage via `derived_from` link relation | Detects mismatch if `file:checksum` (SHA-256) is recorded | `processing:lineage`, `proj:epsg`, `eo:bands`, `raster:bands` |
| **DICOM (`PS3.15`)** | Structured DICOM tags + ATNA audit trail messages | Optional DICOM Digital Signatures (`SOP` MAC) | Preserved across lossless Transfer Syntaxes | Signature invalidated on any pixel/header re-encode unless re-signed | `DerivationDescription`, `LossyImageCompression` (`0028,2110`), `LossyImageCompressionRatio` |
| **C2PA (`v1.0`–`v2.1+`)** | `JUMBF` box in JPEG `APP11` / PNG `caBX` / ISOBMFF `uuid` + optional `c2pa.soft-binding` assertions | **Yes** (X.509 cert chain + SHA-256/512 hard asset hash + assertions) | **Hard binding breaks** if pixel payload bytes change, unless a new signed manifest links parent ingredient | Metadata stripped in legacy pipelines; `c2pa.soft-binding` assertions (present since [C2PA v1.0](https://spec.c2pa.org/specifications/specifications/1.0/specs/C2PA_Specification.html) and expanded with standardized Soft Binding Resolution APIs in [C2PA v2.1](https://spec.c2pa.org/specifications/specifications/2.1/specs/C2PA_Specification.html)) enable watermark/perceptual-hash manifest lookup | `c2pa.actions` (`c2pa.edited`, `c2pa.transcoded`, `c2pa.repackaged`), `c2pa.ingredient`, `c2pa.soft-binding` |

### 4.2 Blind Lossy Forensic Signatures (No Metadata Required)

| Forensic Target | Mathematical / Bit-Level Mechanism | Observable Signature | Primary References |
| :--- | :--- | :--- | :--- |
| **Single JPEG `DQT` Recovery** | Quantized DCT block coefficients $C_k = \text{round}(D_k / q_k) \cdot q_k$ produce discrete spikes at integer multiples of step $q_k$ in the 64 spatial frequencies | Periodogram / GCD / histogram peak spacing of blockwise $8\times 8$ DCT coefficients recovers original $q_k$ even after lossless transcoding (e.g., JPEG → PNG) | [Far09](https://doi.org/10.1109/TIFS.2008.2012215), [PF04](https://doi.org/10.1007/978-3-540-30114-1_10) |
| **Double JPEG Compression** | Re-quantizing with step $q_2$ after prior $q_1$: $C^{(2)} = \text{round}(\text{round}(D / q_1) \cdot q_1 / q_2)$ | Periodic missing bins and comb teeth in DCT histograms when $q_1$ and $q_2$ are non-multiples (aligned $8\times 8$ grid); weakens or shifts if cropped off-$8\times 8$ grid | [PF04](https://doi.org/10.1007/978-3-540-30114-1_10), [LF03](https://www.dfrws.org/) |
| **JPEG Ghosts (Splicing)** | Recompress suspect image at candidate qualities $Q \in [50, 99]$; compute local MSE difference $d(x,y,Q) = \| I - \text{JPEG}_Q(I) \|^2$ | A spliced region originally saved at $Q_1 \ne Q_{\text{bg}}$ exhibits a distinct local minimum difference at $Q = Q_1$ | [Far09](https://doi.org/10.1109/TIFS.2008.2012215) |
| **JPEG 2000 Dead-Zone** | Wavelet subband dead-zone uniform scalar quantizer creates widened zero-bin $[-T, +T]$ and step spacing $\Delta$ | Characteristic gap around $0$ and periodic peaks at $\pm k \Delta$ in CDF 9/7 DWT detail subband histograms | *Analytic consequence of [ISO/IEC 15444-1](https://www.itu.int/rec/T-REC-T.800/en) scalar dead-zone quantization*; measured in `bench/probes/forensics.py` (`Chapter 37`) |
| **LERC Quantization Comb** | Uniform scalar quantization per block $b$: $x_q = \text{round}((x - x_{\min,b}) / (2 \epsilon)) \cdot 2\epsilon + x_{\min,b}$ with `MAX_Z_ERROR` $=\epsilon$ | Exact discrete comb spacing $2\epsilon$ holds **per LERC block** (around each block's own offset $x_{\min,b}$); a global raster histogram is a superposition of shifted combs unless adjacent blocks share $x_{\min,b}$ modulo $2\epsilon$, paired with exact quantization plateaus inside $8\times 8$ LERC blocks | [Esri/lerc](https://github.com/Esri/lerc) |
| **Float Bit-Grooming / `BitRound` / `DISCARD_LSB`** | Zeroing (or round-to-nearest-even of) $k$ trailing IEEE-754 mantissa bits | Exact trailing zero bitmask across `float32`/`float64` arrays (`(view(uint32) & ((1<<k)-1)) == 0`), detectable via bit-plane frequency popcount | *IEEE-754 mantissa bit layout*; measured via `detect_mantissa_truncation()` in `bench/probes/forensics.py` (`Chapter 37`) |

### 4.3 Steganography & Covert Channel Taxonomy Across Codecs

| Codec / Domain | Embedding Channel | Representative Method | Nominal Capacity | Fragility Under Transcoding | Primary Detection Vector |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Raw / PNG / Lossless TIFF** | Spatial LSB replacement / matching | 1-bit LSB (`LSB` / `LSBM`) | Up to $1\text{ bit/channel/pixel}$ (practical safe payload $\ll 0.1$ bpp) | **Total loss** under any lossy re-encode (`JPEG`, `WebP`, `LERC`); survives lossless PNG/TIFF/ZSTD | $\chi^2$ Pairs of Values, RS Steganalysis ([FGD01](https://doi.org/10.1109/93.959097)), SRM ([FK12](https://doi.org/10.1109/TIFS.2012.2190402)) |
| **Container Metadata & Chunks** | Ancillary PNG chunks (`tEXt`/`zTXt`/custom), TIFF private tags (`>32768`), ZIP/IFD slack bytes | Structural slack / chunk injection | Arbitrary (bounded by file-size suspicion) | **Stripped** by metadata sanitizers or pixel-only re-encoders | Structural parser inspection (`pngcheck`, `tiffdump`, `exiftool`) |
| **Lossless Entropy Stage** | Non-canonical Huffman code permutations; LZ77 length/distance tie-breaking | Entropy-coder side channel | Low ($\sim 0.001\text{--}0.05$ bpp depending on tie density) | **Destroyed** on any re-compression even to another lossless codec | Canonical Huffman / encoder-fingerprint audit |
| **JPEG (`DCT`) Domain** | Quantized non-zero AC DCT coefficients (`±1` / LSBs) | **JSteg** (Derek Upham 1993, sequential LSB, documented in [PH03](https://doi.org/10.1109/MSECP.2003.1203220)), **F5** (matrix embedding + shrinkage, [Wes01](https://doi.org/10.1007/3-540-45496-9_21)), **J-UNIWARD** (STC + directional wavelet cost, [HFD14](https://doi.org/10.1186/1687-417X-2014-1)) | $\sim 0.05\text{--}0.4$ bits per non-zero AC DCT coefficient (`bpnzac`) | **Destroyed** by JPEG recompression at different $Q$, cropping off-$8\times 8$, or transcoding to AVIF/JXL | Calibration attacks, DCT rich models (JRM/SRM, [FK12](https://doi.org/10.1109/TIFS.2012.2190402)) |
| **Wavelet / Transform Watermarking** | Mid-frequency DWT / spread-spectrum coefficients | Robust copyright / C2PA soft-binding watermarks | Very low (e.g., 64–256 bits per image) | **Designed to survive** moderate JPEG/resize/print-scan | Correlation detector against secret key / spread sequence |

---

## 5. Reconciled Verification Notes

1. **`LF03` Reference:** Indexed via the [DFRWS Archive](https://www.dfrws.org/) alongside DOI-linked [PF04](https://doi.org/10.1007/978-3-540-30114-1_10) and [Far09](https://doi.org/10.1109/TIFS.2008.2012215) in `Chapter 37`.
2. **Empirical Detection Calibration (`bench/results/forensics_summary.json`, `Chapter 37`):** Phase 3 forensic sweeps (`86` records) confirmed `36/36` (`100%`) JPEG `DQT` parameter recovery, `0/17` quantization-comb false positives on continuous float arrays (plus clean separation of `lerc` `MAX_Z_ERROR=0.25` in `code/ch37/forensics_lineage_demo.py`), and explicit `min_tz == 0` sensitivity caveats on un-truncated float streams.

---

## 6. Candidate Figures & Worked Examples

1. **Worked Example (Ch 37)**: Step-by-step numerical trace of double JPEG quantization on an $8\times 8$ block ($q_1 = 3$, $q_2 = 5$), showing which integer bins become empty ("missing bins") vs. doubled in the histogram.
2. **Worked Example (Ch 37)**: Inspecting `AREA_OR_POINT=Area` vs. `Point` and `GDAL_METADATA` via `gdalinfo`/`tiffdump`, plus running `forensics.py` on a `LERC` (`MAX_Z_ERROR=0.5`) vs. `BitRound` (`keepbits=12`) float32 DEM.
3. **Candidate Figure (Ch 37)**: 4-panel forensic diagnostic figure — (a) pristine vs. double-JPEG DCT histogram comb, (b) Farid "JPEG Ghost" spliced region local MSE dip, (c) `LERC` quantization comb in elevation histogram, (d) IEEE-754 mantissa bit-plane occupancy heatmap before/after `BitRound`.
4. **Candidate Figure (Ch 38)**: Survival matrix heatmap showing hidden-bit survival (%) of spatial LSB, PNG `tEXt` chunk, and F5/J-UNIWARD under lossless (`PNG`, `TIFF+ZSTD`), near-lossless (`LERC`, `JPEG-LS`), and lossy (`JPEG Q=90`, `WebP`, `JXL`, `AVIF`) transcoding.
