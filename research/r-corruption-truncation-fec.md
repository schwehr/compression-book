# Research Dossier 1.16: Corruption, Truncation, Partial Decoding & Error Correction

**Dossier ID:** 1.16
**Status:** Draft v1.0 (Phase 1 Primary-Source Dossier)
**Target Chapters & Appendices:** Ch 35 (*Data Corruption, Truncation, Partial Decoding, and Error Correction*), Ch 15, Ch 16, Ch 30, Ch 39

---

## 1. Scope & Chapters Fed

This dossier establishes the primary specifications and fault-isolation mechanisms governing bitstream behavior under random bit flips, dropped tiles/chunks, prefix truncation (slow or interrupted links), and forward error correction:

* **Ch 35 (Data Corruption, Truncation, Partial Decoding, and Error Correction):** Grounds variable-length entropy desynchronization, JPEG restart markers (`DRI`/`RST0`–`RST7`), JPEG 2000 packet resynchronization (`SOP`/`EPH`) and Wireless Error Protection (`JPWL` / ISO 15444-11), PNG chunk CRCs & `Adam7` progressive interlacing, Zstandard `XXH64` content checksums (RFC 8878), container-level chunk isolation (`COG`/`Zarr`/`HDF5`), Forward Error Correction (`CCSDS 131.0` Turbo/LDPC/RS, `RFC 5510` Reed-Solomon, `RFC 6330` RaptorQ), and Joint Source-Channel Coding / Unequal Error Protection (JSCC/UEP).
* **Ch 15, Ch 16, Ch 30 & Ch 39:** Links progressive/resilient bitstream modes directly to slow-link delivery and damaged-file forensic recovery.

---

## 2. Key Questions

1. **Entropy Desynchronization Physics:** Why does a single flipped bit inside an unframed Huffman, Golomb-Rice, arithmetic/MQ, or rANS stream corrupt or desynchronize every symbol downstream until the next explicit resynchronization boundary?
2. **Built-In Resync vs. Checksum Isolation:** How do JPEG `RST0`–`RST7` (`0xFFD0`–`0xFFD7`), JPEG 2000 `SOP` (`0xFF91`)/`EPH` (`0xFF92`), PNG chunk-level `CRC32`, and Zstd `Content_Checksum` (`XXH64` low 32 bits) differ in whether they *detect* corruption, *isolate* spatial damage, or *recover* decoder state?
3. **Prefix Truncation & Slow-Link Progressive Survival:** Why does truncating a single-frame `ZSTD` or baseline `PNG` stream at 25% yield 0%–25% of rows (or total failure if headers/tables are missing), whereas progressive JPEG, `PNG Adam7`, and resolution/layer-progressive `JPEG 2000` / `HTJ2K` reconstruct a usable full-frame preview from the first 10%–25% of bytes?
4. **Channel Coding & Erasure FEC:** When should systems rely on transport/storage FEC (CCSDS 131.0 Turbo/LDPC on bit-error channels vs. Reed-Solomon RFC 5510 and RaptorQ RFC 6330 on packet-erasure channels) instead of embedding error resilience inside the image codec?
5. **Unequal Error Protection (UEP / JSCC):** Why does protecting embedded/layered wavelet headers and low-frequency subbands more strongly than refinement passes outperform uniform FEC under tight bandwidth/SNR budgets?

---

## 3. Primary Sources Catalog

### 3.1 Image & Compression Format Resilience Specifications
1. **ITU-T Rec. T.81 / ISO/IEC 10918-1 (JPEG-1):** Normative specification defining `DRI` (`0xFFDD`, restart interval `Ri` MCUs) and modulo-8 `RST0`–`RST7` (`0xFFD0`–`0xFFD7`) markers that reset DC DPCM predictors and realign entropy decoding — [ITU-T T.81 Recommendation](https://www.itu.int/rec/T-REC-T.81).
2. **ITU-T Rec. T.800 / ISO/IEC 15444-1 (JPEG 2000 Part 1):** Normative specification defining progressive resolution/quality layers (`LRCP`, `RLCP`, `RPCL`, `PCRL`, `CPRL`), `SOP` (`0xFF91` with 2-byte `Nsop` sequence number), and `EPH` (`0xFF92`) packet-header boundaries — [ITU-T T.800 Recommendation](https://www.itu.int/rec/T-REC-T.800).
3. **ITU-T Rec. T.810 / ISO/IEC 15444-11 (JPWL — JPEG 2000 Wireless):** Normative error-resilience extension defining `ESD` (Error Sensitivity Descriptor), `RED` (Residual Error Descriptor), and Reed-Solomon header/bitstream protection — [ITU-T T.810 Recommendation](https://www.itu.int/rec/T-REC-T.810).
4. **PNG Specification (RFC 2083 & W3C PNG Third Edition):** Normative definitions for chunk-scoped `CRC32` integrity checks (`IHDR`, `IDAT`, etc.) and 7-pass 2D `Adam7` interlacing — [RFC 2083](https://www.rfc-editor.org/info/rfc2083/) and [W3C PNG Third Edition](https://www.w3.org/TR/png-3/).
5. **GZIP (RFC 1952) & Zstandard (RFC 8878):** Frame trailer integrity specs: GZIP 32-bit `CRC32` + `ISIZE` (`mod 2^32`), and Zstandard optional 4-byte little-endian `Content_Checksum` (low 32 bits of `XXH64` seeded with `0` over decoded output) — [RFC 1952](https://www.rfc-editor.org/info/rfc1952/), [RFC 8878](https://www.rfc-editor.org/info/rfc8878/), and [meta/zstd Repository](https://github.com/meta/zstd).
6. **Zarr v3 `sharding_indexed` (`crc32c`) & OGC COG:** Independent tile/chunk fault containment where each tile or inner chunk is an isolated compressed payload (with optional `crc32c` index protection in ZEP0002) — [Zarr Sharding Spec](https://zarr-specs.readthedocs.io/en/latest/v3/codecs/sharding-indexed/index.html) and [OGC COG 21-026](https://docs.ogc.org/is/21-026/21-026.html).

### 3.2 Forward Error Correction (FEC) & JSCC / UEP
7. **CCSDS 131.0-B-5 (*TM Synchronization and Channel Coding*):** Space link Convolutional (`r ∈ {1/2, 2/3, 3/4, 5/6, 7/8}`), Reed-Solomon (`E=16` → `(255,223)` and `E=8` → `(255,239)`, interleaving depth $I \in \{1, 2, 3, 4, 5, 8\}$), Turbo (`r ∈ {1/2, 1/3, 1/4, 1/6}`, $k \in \{1784, 3568, 7136, 8920\}$ bits), and LDPC (`r ∈ {1/2, 2/3, 4/5}` at $k \in \{1024, 4096, 16384\}$ bits; `r = 7/8` at $k = 7136$ bits) error-correcting codes (§12 Tables 12-2–12-6) — [CCSDS 131.0-B-5 PDF](https://public.ccsds.org/Pubs/131x0b5.pdf).
8. **RFC 5510 (*Reed-Solomon Forward Error Correction (FEC) Schemes*):** IETF specification for MDS packet-erasure Reed-Solomon codes over $GF(2^m)$ — [RFC 5510](https://www.rfc-editor.org/info/rfc5510/).
9. **RFC 6330 (*RaptorQ Forward Error Correction Scheme for Object Delivery*):** IETF specification for near-optimal rateless Fountain codes supporting large object erasure recovery — [RFC 6330](https://www.rfc-editor.org/info/rfc6330/).
10. **Nicholson, Lamy-Bergot et al. (2003), *JPEG 2000 Backward Compatible Error Protection with Reed-Solomon Codes*:** *IEEE Trans. Consumer Electronics*, Vol. 49, No. 4, pp. 855–860 — [IEEE TCE DOI 10.1109/TCE.2003.1261166](https://doi.org/10.1109/TCE.2003.1261166).
11. **Natu & Taubman (2002), *Unequal Protection of JPEG2000 Code-Streams in Wireless Channels*:** *IEEE GLOBECOM 2002* (seminal UEP/JSCC wavelet packet protection) — [IEEE GLOBECOM DOI 10.1109/GLOCOM.2002.1188136](https://doi.org/10.1109/GLOCOM.2002.1188136).

---

## 4. Exact Technical Data & Resilience Taxonomy

### 4.1 Codec & Container Fault-Behavior Matrix

| Format / Feature | Prefix Truncation (10%–50%) | Single Bit Flip in Payload | Missing / Zeroed Tile or Chunk | Built-In Integrity Check |
| :--- | :--- | :--- | :--- | :--- |
| **Single-Frame `ZSTD` / `GZIP`** | Fails or stops cleanly at last complete block; if single solid frame without seekable table, tail is lost (and frame checksum check fails on truncated stream) | Corrupts Huffman/FSE/LZ state → garbage output until frame end; caught at trailer (`XXH64` / `CRC32`) | N/A (single stream; [Zstandard Seekable Format](https://github.com/meta/zstd/blob/dev/contrib/seekable_format/zstd_seekable_compression_format.md) isolates per-frame payloads) | `ZSTD`: optional low 32 bits of `XXH64(seed=0)`; `GZIP`: mandatory `CRC32` + `ISIZE` |
| **PNG Baseline vs. `Adam7`** | Baseline: top scanlines only; `Adam7`: coarse full-image grid visible after pass 1 (`1/64` pixels) | `IDAT` `CRC32` flags bad chunk; zlib Adler-32 flags stream error; decoder stops at corrupt `IDAT` | Missing `IDAT` breaks remaining zlib stream | Per-chunk `CRC32` + zlib `Adler-32` |
| **JPEG-1 Baseline vs. Progressive + `RST`** | Baseline: top MCU rows only; Progressive: full image at coarse DC/low-AC quality refining over time | Without `RST`: propagates to end of scan (Huffman desync + DC drift). With `DRI`/`RST0`–`RST7`: damage bounded to $\le R_i$ MCUs; DC predictor resets to `0` at next `0xFFD0..D7` | N/A unless packetized at `RST` intervals | None (entropy/marker syntax violation only) |
| **JPEG 2000 / `HTJ2K` (`SOP`/`EPH` + `JPWL`)** | Resolution (`RLCP`/`RPCL`) or Quality (`LRCP`) progressive: early prefix decodes full-frame low-res or low-SNR preview | `SOP` (`0xFF91`) + `EPH` (`0xFF92`) + arithmetic termination modes (`SEGMARK`, `RESTART`) isolate errors to one code-block/packet; `JPWL` (T.810) repairs headers via RS FEC | Missing tile/packet degrades only that precinct/quality layer (zero fill) | Optional `SEGMARK` (`0xA` symbol) / `JPWL` RS codes |
| **Tiled `COG` / `Zarr` / `HDF5` Chunked** | Truncated tail drops trailing spatial tiles/chunks while intact leading tiles (COG IFD at head) remain valid | Bit flip inside tile $k$ corrupts only tile $k$ (and triggers tile codec error/CRC if enabled) | Missing tile/chunk renders as `NoData` / `fill_value` with zero propagation to neighbors | Optional `crc32c` on Zarr v3 shard index / per-chunk `fletcher32` in HDF5 |

### 4.2 Resynchronization Marker Byte Reference

* **JPEG-1 (ITU-T T.81):**
  * `DRI` = `0xFFDD`, `Lr = 4` (2 bytes), `Ri` = restart interval in MCUs (2 bytes; `0` disables).
  * `RST0`..`RST7` = `0xFFD0`..`0xFFD7` (2-byte standalone markers inside entropy-coded segment, cycling `mod 8`).
* **JPEG 2000 (ITU-T T.800):**
  * `SOP` = `0xFF91`, `Lsop = 4`, `Nsop` = 16-bit packet sequence index.
  * `EPH` = `0xFF92` (2-byte marker at end of packet header).

---

## 5. Open Verification Items

1. **CCSDS 131.0-B-5 Reed-Solomon, Turbo & LDPC Parameters (Verified):** Extracted directly from [CCSDS 131.0-B-5](https://public.ccsds.org/Pubs/131x0b5.pdf) §12 Tables 12-2–12-6: RS $E=16$ (`(255,223)`) and $E=8$ (`(255,239)`) with $I \in \{1, 2, 3, 4, 5, 8\}$; Turbo $r \in \{1/2, 1/3, 1/4, 1/6\}$ with $k \in \{1784, 3568, 7136, 8920\}$; LDPC $r \in \{1/2, 2/3, 4/5\}$ with $k \in \{1024, 4096, 16384\}$ and $r=7/8$ with $k=7136$.
2. **Zstandard Seekable Format Specification URL (Verified):** [`contrib/seekable_format/zstd_seekable_compression_format.md`](https://github.com/meta/zstd/blob/dev/contrib/seekable_format/zstd_seekable_compression_format.md) inside `meta/zstd` (HTTP 200).

---

## 6. Candidate Figures & Worked Examples

1. **Figure 35.1 — Prefix Truncation Survival Contact Sheet (`PNG` / `SVG`):** Visual comparison at `10%`, `25%`, `50%`, `90%` prefix truncation across Baseline PNG, `Adam7` PNG, Baseline JPEG, Progressive JPEG, `HTJ2K` (`RLCP`), and `ZSTD`-compressed raw TIFF (populated from Phase 3 `corruption_matrix.parquet`).
2. **Figure 35.2 — Bit-Flip Blast Radius (`SVG`):** Shows spatial error propagation on `example_grid` when a single payload bit is flipped inside: (a) raw un-chunked `ZSTD`, (b) JPEG without `DRI`, (c) JPEG with `DRI=16` (`RST` resets), and (d) tiled `COG`/`Zarr` with `CRC32C`.
3. **Worked Example 35.1 — Erasure FEC Overhead vs. Re-Transmit Cost:** Size a `RaptorQ` (`RFC 6330`) or `Reed-Solomon` (`RFC 5510`) packet stream for a 100 MB tiled COG sent over a 5% packet-loss UDP/broadcast link without a return channel.
