# Research Dossier 1.19: Real-World Disasters, Recovery, Digital Preservation, and Patent Wars

* **Dossier ID**: 1.19 (`r-failures-preservation-patents.md`)
* **Status**: Phase 1 Draft — Primary Sources Linked & Verified
* **Owner**: `@res-forensics`
* **Date**: 2026-12-13

---

## 1. Scope & Chapters Fed

| Target Location | Title | Specific Sections / Artifacts Informed |
| :--- | :--- | :--- |
| **Chapter 39** | *Real-World Disasters, Forensic Recovery, Digital Preservation, and Patent Wars* (`ch39-failures-preservation-patents.qmd`) | Xerox WorkCentre JBIG2 symbol-substitution disaster (2013); medical/GIS/science lossy corruption pitfalls; forensic carving and header/table reconstruction of damaged TIFF/PNG/JPEG/HDF5 rasters; format obsolescence; OAIS (`ISO 14721`), Library of Congress RFS, and NARA preservation policy; LZW/GIF, arithmetic coding, Forgent JPEG, JPEG 2000, ECW/MrSID, and HEVC/AV1 patent histories |
| **Appendix G** | *Standards, Specifications & Patent/IPR Directory* (`app-g-standards-patents.qmd`) | Canonical table of compression patent families, filing/grant/expiration dates, and licensing regimes |

---

## 2. Key Questions

1. **Semantic Corruption from Lossy Pattern Matching**: Why did Xerox WorkCentre scanners alter digits (`6` ↔ `8`) in 2013, and what algorithmic guardrails in JBIG2 (lossless refinement vs. unverified symbol substitution) prevent semantic alteration?
2. **Damaged-File Forensic Recovery**: When headers, Huffman/quantization tables, or TIFF IFDs are truncated or overwritten, what structural invariants (SOI/DQT/SOS markers, PNG chunk CRCs, TIFF IFD chaining, Zarr/HDF5 chunk indices) allow partial or full pixel recovery?
3. **Long-Term Preservation & Format Rot**: How do OAIS (`ISO 14721`), the Library of Congress Recommended Formats Statement (RFS), and NARA classify raster/matrix compression codecs for 50–100+ year archival survival?
4. **Patent Wars & Ecosystem Outcomes**: How did software patents—Unisys LZW (`US4558302A`), IBM arithmetic coding (`US4122440A`, `US4905297A`), Forgent JPEG (`US4698672A`), MrSID (`US5710835A`), ECW (`US6201897B1`), Taubman EBCOT (`US6778709B1`), and HEVC pool fragmentation—directly trigger PNG, DEFLATE/Zstd, JPEG 2000's web failure, and the Alliance for Open Media (`AV1`)?

---

## 3. Primary Sources Catalog (100% Clickable Primary URLs / DOIs)

### 3.1 Compression Failures & Preservation Standards

| ID | Document / Report | Organization / Author | Year | Primary Link |
| :--- | :--- | :--- | :--- | :--- |
| **Kri13** | *Xerox Scanners/WorkCentres Randomly Alter Numbers in Scanned Documents* | David Kriesel | 2013 | [Kriesel 2013 Investigation Report](https://www.dkriesel.com/en/blog/2013/0802_xerox-workcentres_are_switching_written_numbers_when_scanning) |
| **JBIG2** | *ISO/IEC 14492 / ITU-T T.88: Lossy/Lossless Coding of Bi-level Images* | ISO/IEC / ITU-T | 2000 / 2019 | [ITU-T T.88 Recommendation](https://www.itu.int/rec/T-REC-T.88) |
| **PDFA-2** | *PDF/A-2 (`ISO 19005-2:2011`) — LoC Sustainability Format Description* & **BSI TR-03138** (`TR-RESISCAN` §4.2.6 Safeguard `A.SC.12` prohibition on symbol coding / pattern matching & substitution) | Library of Congress / ISO / German BSI | 2011–Current | [LoC PDF/A-2 (`fdd000319`)](https://www.loc.gov/preservation/digital/formats/fdd/fdd000319.shtml) · [Kriesel 2013 Report](https://www.dkriesel.com/en/blog/2013/0802_xerox-workcentres_are_switching_written_numbers_when_scanning) · [BSI Portal](https://www.bsi.bund.de/) |
| **ACR-MED** | *ACR–AAPM–SIIM Technical Standard for Electronic Practice of Medical Imaging* | ACR / AAPM / SIIM | Current | [ACR Practice Parameters & Technical Standards](https://www.acr.org/Clinical-Resources/Clinical-Tools-and-Reference/Practice-Parameters-and-Technical-Standards) |
| **LTO-9** | *LTO Ultrium Generation 9 Format Specifications* (400 MB/s FH native, 1,000 MB/s at 2.5:1) | LTO Program (HPE / IBM / Quantum) | 2020 | [LTO-9 Specifications](https://www.lto.org/lto-9/) |
| **OAIS** | *Reference Model for an Open Archival Information System (OAIS) — CCSDS 650.0-M-2 / ISO 14721:2012* | CCSDS / ISO | 2012 | [CCSDS 650.0-M-2 PDF](https://ccsds.org/Pubs/650x0m2.pdf) · [ISO 14721:2012](https://www.iso.org/standard/57284.html) |
| **LoC-RFS** | *Library of Congress Recommended Formats Statement (RFS)* | Library of Congress | Annual | [LoC Recommended Formats Statement](https://www.loc.gov/preservation/resources/rfs/) |
| **LoC-SDF** | *Sustainability of Digital Formats: Planning for Library of Congress Collections* | Library of Congress | Ongoing | [LoC Digital Formats Catalog](https://www.loc.gov/preservation/digital/formats/) |
| **NARA** | *NARA Digital Preservation Framework* | U.S. National Archives and Records Administration | Ongoing | [NARA Digital Preservation Portal](https://www.archives.gov/preservation/digital-preservation) · [usnationalarchives/digital-preservation (GitHub)](https://github.com/usnationalarchives/digital-preservation) |

### 3.2 Primary Patent Records & Royalty-Free Licensing Charters

| ID | Patent / Charter | Assignee / Inventor | Primary Link (Google Patents / Charter) |
| :--- | :--- | :--- | :--- |
| **US4122440A** | *Method and means for arithmetic string coding* (Arithmetic coding) | IBM (Langdon, Rissanen) | [US4122440A (Google Patents)](https://patents.google.com/patent/US4122440A/en) |
| **US4464650A** | *Apparatus and method for compressing data signals and restoring the compressed data signals* (LZ78) | Sperry Corp. (Eastman, Lempel, Ziv, Cohn) | [US4464650A (Google Patents)](https://patents.google.com/patent/US4464650A/en) |
| **US4558302A** | *High speed data compression and decompression apparatus and method* (LZW) | Sperry Corp. / Unisys (Terry Welch) | [US4558302A (Google Patents)](https://patents.google.com/patent/US4558302A/en) |
| **US4814746A** | *Data compression method* (IBM LZ78/LZW variant) | IBM (Miller, Wegman) | [US4814746A (Google Patents)](https://patents.google.com/patent/US4814746A/en) |
| **US4698672A** | *Coding system for reducing redundancy* (Forgent JPEG assertion) | Compression Labs / Forgent Networks (Chen, Klenke) | [US4698672A (Google Patents)](https://patents.google.com/patent/US4698672A/en) |
| **US4905297A** | *Arithmetic coding encoder and decoder system* (IBM Q-Coder) | IBM (Langdon, Mitchell, Pennebaker, Rissanen) | [US4905297A (Google Patents)](https://patents.google.com/patent/US4905297A/en) |
| **US5710835A** | *Storage and retrieval of large digital images* (MrSID) | Univ. of California / LizardTech (Jonathan N. Bradley) | [US5710835A (Google Patents)](https://patents.google.com/patent/US5710835A/en) |
| **US6201897B1** | *Transformation and selective inverse transformation of large digital images* (ECW) | Earth Resource Mapping (Stuart William Nixon) | [US6201897B1 (Google Patents)](https://patents.google.com/patent/US6201897B1/en) |
| **US6442298B1** | *Transformation and selective inverse transformation of large digital images* (ECW) | Earth Resource Mapping | [US6442298B1 (Google Patents)](https://patents.google.com/patent/US6442298B1/en) |
| **US6633688B1** | *Method system and apparatus for providing image data in client/server systems* (ECWP streaming) | Earth Resource Mapping (Nixon, Cope, Sheridan) | [US6633688B1 (Google Patents)](https://patents.google.com/patent/US6633688B1/en) |
| **US6778709B1** | *Embedded block coding with optimized truncation* (EBCOT / JP2K) | Hewlett-Packard (later Dolby Int'l AB; David S. Taubman) | [US6778709B1 (Google Patents)](https://patents.google.com/patent/US6778709B1/en) |
| **HEVC-Pools** | *HEVC / VVC Patent Pool Licensing Fragments* (MPEG LA / Via Licensing Alliance & Access Advance) | Access Advance / Via Licensing Alliance | [Access Advance](https://accessadvance.com/) · [Via Licensing Alliance](https://www.via-la.com/) |
| **AOM-Lic** | *Alliance for Open Media Patent License 1.0* (Royalty-free AV1 / AVIF commitment, founded Sept 2015) | Alliance for Open Media | [AOMedia About](https://aomedia.org/about/) · [AOMedia Patent License 1.0](https://aomedia.org/license/) |

---

## 4. Exact Incident, Preservation & Patent Tables

### 4.1 Real-World Compression Failure & Misuse Case Studies

| Incident / Failure Mode | Root Technical Cause | Impact & Domain | Mitigation / Lesson |
| :--- | :--- | :--- | :--- |
| **Xerox WorkCentre JBIG2 Bug (2013)** ([Kri13](https://www.dkriesel.com/en/blog/2013/0802_xerox-workcentres_are_switching_written_numbers_when_scanning)) | Lossy JBIG2 symbol-matching dictionary reused an existing glyph bitmap for a similar-looking character (`6` ↔ `8`, `5` ↔ `3`) without lossless refinement residual coding | Architectural plans, financial invoices, and medical forms altered silently while remaining visually crisp and legible | Prohibit lossy pattern matching & substitution (`JBIG2` symbol coding) in archival/legal replacement scanning (per German `BSI TR-03138 TR-RESISCAN` §4.2.6 Safeguard `A.SC.12`; note `ISO 19005-2` [PDF/A-2](https://www.loc.gov/preservation/digital/formats/fdd/fdd000319.shtml) itself permits JBIG2); require lossless JBIG2 refinement or `CCITT4` / `PNG` / `JXL Modular` |
| **JPEG `4:2:0` on Categorical & Text Rasters** | Chroma subsampling averages 2×2 chrominance blocks while 8×8 DCT ringing perturbs sharp boundaries | GIS land-cover codes, UI screenshots, and CAD schematics suffer color bleed and invented intermediate values | Never apply `4:2:0` or perceptual DCT to indexed/categorical rasters; use `PNG`, `WebP lossless`, `JXL Modular`, or `TIFF+DEFLATE/ZSTD` |
| **`NoData` Sentinel Bleed in Lossy Wavelets / Resampling** | Treating `-9999` as a numeric elevation next to `0..1000` coastline creates a `10000`-unit step edge | Wavelet ringing and cubic resampling corrupt valid coastal pixels (`example_grid` Row 13 `nodata_coastline` lesson) | Separate alpha/validity bitmask (`GDAL` mask band, `LERC` bitmask, `NaN`-aware codecs) from numeric transform values |
| **DICOM / Medical Lossy Over-Compression** | Aggressive JPEG/JP2K lossy compression smooths subtle microcalcifications or shifts Hounsfield Units (HU) | Diagnostic sensitivity loss and quantitative radiomics drift ([ACR–AAPM–SIIM Standards](https://www.acr.org/Clinical-Resources/Clinical-Tools-and-Reference/Practice-Parameters-and-Technical-Standards)) | Follow clinical validation limits (e.g., lossless mandatory for digital mammography) and enforce lossless transfer syntaxes (`JPEG-LS`, `JP2K 5/3`, `HTJ2K` lossless) for primary quantitative archives |
| **Host-Side Bandwidth Starvation & LTO Tape Shoe-Shining** | Drive-side hardware compression (`c ≈ 2.5:1`) *multiplies* the required host feed rate ($R_{\text{host}} \ge c \cdot R_{\min,\text{native}}$; on IBM LTO-9 FH with `180–400 MB/s` Data Rate Matching window — HH drives step lower to ~`101–300 MB/s` — $2.5 \times 180 = 450\text{ MB/s}$). A `250 MB/s` NAS feeding 2.5:1-compressible raw cubes delivers only $250/2.5 = 100\text{ MB/s} < 180\text{ MB/s}$ to the physical head, whereas pre-compressed `1:1` data delivers `250 MB/s` squarely inside the window (unless inline single-threaded host CPU compression bottlenecks $R_{\text{host}} < 180\text{ MB/s}$) | Tape drive **shoe-shining** (repeated stop/rewind/reposition), accelerating mechanical wear and latency ([LTO-9](https://www.lto.org/lto-9/)) | Spool via fast NVMe staging buffers (`≥ c · R_min,native`), parallelize host software codecs (`zstd -T0`), or match LTO speed-matching window |

### 4.2 Digital Preservation Format Guidance (LoC RFS & NARA)

| Domain | Preferred Archival Compression (LoC / NARA) | Acceptable / Conditional | Avoid for Long-Term Preservation | Primary Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **Still Raster / Photographs** | Uncompressed TIFF (`NONE`), PNG (`DEFLATE`), JPEG 2000 Part 1 Lossless (5/3) | TIFF `LZW` / `DEFLATE`, JPEG-LS lossless, JPEG-1 (only if acquisition-native) | Proprietary wavelet SDKs (`ECW`, `MrSID`), lossy JBIG2, undocumented private codecs | Open ISO/ITU/RFC specifications, multiple independent decoders, bit-exact auditability ([LoC-RFS](https://www.loc.gov/preservation/resources/rfs/), [NARA](https://github.com/usnationalarchives/digital-preservation)) |
| **Geospatial Rasters** | GeoTIFF (`NONE`, `DEFLATE`, `LZW`), COG with lossless `DEFLATE` (note [NARA's Geospatial Plan](https://github.com/usnationalarchives/digital-preservation/blob/master/Digital_Preservation_Record_Categories/NARA_PreservationActionPlan_Geospatial.md) lists GeoTIFF `1.8.2` as preferred without yet distinguishing `ZSTD` as a separate preservation profile) | COG `ZSTD` (widely adopted operationally), JPEG 2000 Part 1 (NITF/JP2), `LERC` (when explicit error bound documented) | `ECW`, `MrSID` (vendor-locked proprietary formats; flagged in LoC Sustainability factors) | Vendor-independent spatial metadata (`OGC 19-008r4`), transparent decoding ([LoC-SDF](https://www.loc.gov/preservation/digital/formats/)) |
| **Bi-Level Scanned Documents** | TIFF `CCITT Group 4` (`T.6`), lossless `JBIG2` (with no lossy symbol substitution) | `PNG` 1-bit (`DEFLATE`) | Lossy symbol-matching `JBIG2` | Eliminates semantic glyph substitution ([Kri13](https://www.dkriesel.com/en/blog/2013/0802_xerox-workcentres_are_switching_written_numbers_when_scanning)) |
| **Scientific Arrays** | `HDF5` / `NetCDF-4` (CF-compliant) with `DEFLATE` / `SZIP` (`libaec`) | `Zarr v2/v3` (emerging archival adoption), `FITS` (`RICE_1` / `GZIP_2`) | Lossy without documented $\epsilon$-bound and scientific QA manifest | Self-describing dimensions, units, CF `:history`, open reference libraries |

### 4.3 Major Compression Patent Families & Expirations

*(US expiration rule note: Utility patents filed before June 8, 1995 expire 17 years from grant or 20 years from earliest effective filing date, whichever is later; patents filed on/after June 8, 1995 expire 20 years from earliest filing date, subject to any statutory Patent Term Adjustments.)*

| Patent ID | Technology / Codec | Filing Date | Grant Date | Expiration Date (US) | Historical Impact & Outcome |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [US4122440A](https://patents.google.com/patent/US4122440A/en) | Arithmetic Coding (IBM) | 1977-03-04 | 1978-10-24 | **1997-03-04** | Early arithmetic coding patent (`max(grant+17=1995-10-24, filing+20=1997-03-04)` under URAA); combined with later IBM/AT&T/Mitsubishi QM-coder patents (`US4905297A`), deterred JPEG-1 baseline and free-software arithmetic coding adoption |
| [US4464650A](https://patents.google.com/patent/US4464650A/en) | LZ78 Dictionary (Sperry) | 1981-08-10 | 1984-08-07 | **2001-08-10** | Restricted early dictionary implementations; spurred LZ77/DEFLATE (`RFC 1951`) development |
| [US4558302A](https://patents.google.com/patent/US4558302A/en) | **LZW** (Sperry / Unisys) | 1983-06-20 | 1985-12-10 | **2003-06-20** | Unisys 1994–1995 royalty enforcement on **GIF** ignited the "Burn All GIFs" movement and directly birthed **PNG** (1995–1997) |
| [US4814746A](https://patents.google.com/patent/US4814746A/en) | IBM LZ78/LZW Variant | 1986-08-11 *(priority 1983-06-01)* | 1989-03-21 | **2006-03-21** | Parallel IBM LZW claim overlapping Unisys; under URAA (`max(grant+17=2006-03-21, priority+20=2003-06-01)`), expired in **2006-03-21** |
| [US4698672A](https://patents.google.com/patent/US4698672A/en) | **Forgent JPEG** Assertion | 1986-10-27 | 1987-10-06 | **2006-10-27** | Forgent sued 31 tech firms in 2004 over baseline JPEG; under URAA (`max(grant+17=2004-10-06, filing+20=2006-10-27)`), expired **2006-10-27** after re-exam/settlements |
| [US4905297A](https://patents.google.com/patent/US4905297A/en) | **IBM Q-Coder** (Arithmetic) | 1988-11-18 (continuation of an application filed 1986-09-15) | 1990-02-27 | **2007-02-27** | `max(grant+17=2007-02-27, parent filing+20=2006-09-15)`; one of the arithmetic-coder patents that kept free `libjpeg` builds on Huffman coding (arithmetic coding arrived in IJG `libjpeg` 7, June 2009) |
| [US5710835A](https://patents.google.com/patent/US5710835A/en) | **MrSID** Wavelet Tiling | 1995-11-14 | 1998-01-20 | **2015-11-14** | Locked geospatial multi-resolution wavelets into LizardTech's proprietary SDK |
| [US6201897B1](https://patents.google.com/patent/US6201897B1/en) | **ECW** Selective Inverse Wavelet | 1998-11-09 | 2001-03-13 | **2018-11-09** | Coupled with wavelet patent `US6442298B1` and ECWP client/server streaming patent `US6633688B1`, prevented clean open-source GDAL ECW deployment |
| [US6778709B1](https://patents.google.com/patent/US6778709B1/en) | **EBCOT** (JPEG 2000) | 1999-03-12 | 2004-08-17 | **2019-03-12** | Assigned originally to Hewlett-Packard (later Dolby); although Part 1 contributors offered RF terms, fear of submarine/Part 2 patents stalled JP2K web adoption until expiry; HTJ2K (`ISO 15444-15`) emerged right in 2019 |

---

## 5. Open Verification Items

1. **NARA `ZSTD` Guidance (Verified):** Inspected [`NARA_PreservationActionPlan_Geospatial.md`](https://github.com/usnationalarchives/digital-preservation/blob/master/Digital_Preservation_Record_Categories/NARA_PreservationActionPlan_Geospatial.md) and [`NARA_PreservationActionPlan_DigitalStillImage.md`](https://github.com/usnationalarchives/digital-preservation/blob/master/Digital_Preservation_Record_Categories/NARA_PreservationActionPlan_DigitalStillImage.md) in `usnationalarchives/digital-preservation`: NARA tracks GeoTIFF (`NF00201`) and TIFF as preferred/acceptable formats without currently listing `ZSTD` as a distinct preservation codec variant.
2. **LTO-9 FH Minimum DRM Floor (Verified):** Confirmed `180–400 MB/s` native Data Rate Matching window for IBM LTO-9 Full-Height drives (with half-height variants stepping lower to ~`101–300 MB/s`; cross-referenced in `r-storage-transmission-media.md`).

---

## 6. Candidate Figures & Worked Examples

1. **Worked Example (Ch 39)**: Forensic recovery walkthrough — carving raw `FF D8`..`FF D9` JPEG streams or reconstructing a truncated TIFF header by scanning pixel dimensions, tile byte offsets, and `libtiff` strip boundaries.
2. **Worked Example (Ch 39)**: Demonstrating how JBIG2 lossy symbol substitution fails vs. lossless JBIG2 refinement on a synthetic 1-bit engineering blueprint with `6` and `8` numerals.
3. **Candidate Figure (Ch 39 / App G)**: **Patent Expiration & Codec Adoption Timeline** — horizontal Gantt chart from 1977 to 2026 showing patent filing → enforcement → expiration dates (`LZW`, `Q-Coder`, `Forgent`, `MrSID`, `ECW`, `EBCOT`) overlaid with open-source inflection points (`PNG` 1995, `libjpeg` arithmetic enabled 2009, `AV1`/`AOM` 2018, `HTJ2K` 2019).
