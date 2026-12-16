# Research Dossier 1.14: Storage & Transmission Media Physics

**Dossier ID:** 1.14
**Status:** Draft v1.0 (Phase 1 Primary-Source Dossier)
**Target Chapters & Appendices:** Ch 30 (*Impact of Transmission and Storage Media*), Ch 18 (*Remote Sensing, Spaceborne, and Planetary Compression Platforms*), Ch 31 (*Object Storage and Cloud-Optimized Architectures*), Ch 34 (*FPGAs, ASICs, and Spaceborne Radiation-Hardened Silicon*)

---

## 1. Scope & Chapters Fed

This dossier compiles primary specifications, architectural monographs, and physical device constraints across the transmission and storage hierarchy:

* **Ch 30 (Impact of Transmission and Storage Media):** Grounds the media-physics sections covering deep-space RF links, LTO-8/LTO-9 linear magnetic tape (hardware compression and shoe-shining), DRAM/HBM memory bandwidth vs. CPU compute ("the memory wall" and `zram`/`zswap`/Blosc/ZFP), 512e/4Kn HDD sectors and Host-Managed Shingled Magnetic Recording (SMR via ZBC/ZAC), and NVMe SSD Flash Translation Layer (FTL) write amplification, endurance (TBW), and Zoned Namespaces (ZNS).
* **Ch 18 & Ch 34:** Connects onboard spacecraft compression ratios directly to NASA Deep Space Network (DSN) link-budget equations and CCSDS 131.0 coding gain.

---

## 2. Key Questions

1. **Deep-Space Links:** How do carrier-to-noise density ($C/N_0$), required $E_b/N_0$ under CCSDS 131.0 Turbo/LDPC channel coding, and Earth–Mars range govern downlink rates (from 34.4 bps safe-mode telemetry to multi-Mbps science return), and why does high-ratio onboard lossless/near-lossless compression multiply science return more cheaply than enlarging ground antennas?
2. **LTO Tape & Shoe-Shining:** What happens mechanically when an upstream host feeds incompressible or pre-compressed data to an LTO-8/LTO-9 drive whose native streaming rate is 300–400 MB/s (vs. 750–1,000 MB/s compressed), and how do variable speed matching and LTFS small-file tar/container staging prevent backhitching ("shoe-shining")?
3. **Memory-Wall & DRAM/HBM Compression:** When does compressing data in RAM (`Blosc`, `ZFP`, `zram`, `zswap`) *increase* effective application throughput by trading spare CPU/GPU cycles for reduced DRAM/HBM bus traffic?
4. **HDD Geometry & SMR Shingled Zones:** Why do unaligned sub-4 KiB writes on `512e` drives trigger read-modify-write penalties, and how do SMR overlapping tracks (ZBC/ZAC) force append-only sequential zone writes?
5. **NVMe SSD Write Amplification & ZNS:** How does inline SSD controller compression interact with FTL garbage collection, write amplification (WAF), and TBW endurance, and how do NVMe Zoned Namespaces (ZNS) eliminate FTL block-interface overhead?

---

## 3. Primary Sources Catalog

### 3.1 Deep-Space & RF Telemetry Links
1. **CCSDS 131.0-B-5 (*TM Synchronization and Channel Coding*):** Normative Blue Book defining Convolutional, Reed-Solomon, concatenated, Turbo (block lengths $1784$–$8920$ bits, rates $1/2$–$1/6$), and LDPC channel codes for space telemetry — [CCSDS 131.0-B-5 PDF](https://public.ccsds.org/Pubs/131x0b5.pdf) and [CCSDS Publications Portal](https://public.ccsds.org/).
2. **NASA/JPL DSN Telecommunications Link Design Handbook (DSN No. 810-005, JPL D-19379):** Official Deep Space Network interface, antenna (34-m BWG / 70-m), X/Ka-band, and modulation performance specification — [DSN 810-005 Handbook](https://deepspace.jpl.nasa.gov/dsndocs/810-005/).
3. **Taylor, Lee & Shambayati (2006), *Mars Reconnaissance Orbiter Telecommunications* (JPL DESCANSO Article 12):** Primary mission monograph documenting MRO X-band/Ka-band link budgets, safe-mode 34.38 bps telemetry, and high-rate science downlinks — [DESCANSO MRO PDF](https://descanso.jpl.nasa.gov/DPSummary/MRO_092106.pdf) and [DESCANSO Series Index](https://descanso.jpl.nasa.gov/DPSummary/summary.html).

### 3.2 Magnetic Tape (LTO-8 / LTO-9)
4. **LTO Program Official Specifications (LTO-8 & LTO-9):** Technology Provider Companies (HPE, IBM, Quantum) official capacity, native/compressed throughput (2.5:1 assumed ratio), LTFS, and hardware encryption specifications — [LTO-9 Specifications](https://www.lto.org/lto-9/) and [LTO-8 Specifications](https://www.lto.org/lto-8/).
5. **ECMA-319 (*Data Interchange on 12,7 mm 384-Track Magnetic Tape Cartridges — Ultrium-1 Format*):** Foundational open interchange specification defining the LTO-1 physical recording and data compression framework (also ISO/IEC 22050) — [ECMA-319 Standard](https://ecma-international.org/publications-and-standards/standards/ecma-319/).

### 3.3 DRAM, HBM & In-Memory Compression
6. **Alted (2010), *Why Modern CPUs Are Starving and What Can Be Done About It*:** *Computing in Science & Engineering*, Vol. 12, No. 2, pp. 68–71 (introducing cache-blocked `Blosc` compression to overcome the DRAM memory wall) — [IEEE CiSE DOI 10.1109/MCSE.2010.51](https://doi.org/10.1109/MCSE.2010.51).
7. **Lindstrom (2014), *Fixed-Rate Compressed Floating-Point Arrays*:** *IEEE Transactions on Visualization and Computer Graphics*, Vol. 20, No. 12, pp. 2674–2683 (introducing `ZFP` fixed-rate random-access in-memory array compression) — [IEEE TVCG DOI 10.1109/TVCG.2014.2346458](https://doi.org/10.1109/TVCG.2014.2346458).
8. **Linux Kernel `zram` & `zswap` Documentation:** Upstream kernel documentation for compressed RAM block devices and compressed swap caches — [Linux `zram` Docs](https://docs.kernel.org/admin-guide/blockdev/zram.html) and [Linux `zswap` Docs](https://docs.kernel.org/admin-guide/mm/zswap.html).
9. **NVIDIA H100 Tensor Core GPU Specifications:** Official datasheet/product reference detailing HBM3 (80 GB SXM5 up to 3.35 TB/s; 94 GB NVL up to 3.9 TB/s) memory bandwidth hierarchy — [NVIDIA H100 Product Page](https://www.nvidia.com/en-us/data-center/h100/).

### 3.4 Spinning HDDs, SMR Zoned Storage & NVMe SSDs
10. **Zoned Storage Initiative (`zonedstorage.io`):** Technical documentation unifying INCITS T10 ZBC (SCSI/SAS SMR), INCITS T13 ZAC (ATA/SATA SMR), and NVMe Zoned Namespaces (ZNS) in the Linux storage stack — [Zoned Storage Documentation](https://zonedstorage.io/docs/introduction/zoned-storage) and [Linux `zonefs` Docs](https://docs.kernel.org/filesystems/zonefs.html).
11. **NVM Express (NVMe) Specifications Portal:** Official home of NVMe Base and Zoned Namespaces (ZNS) Command Set specifications — [NVMe Specifications](https://nvmexpress.org/specifications/).
12. **Bjørling et al. (2021), *ZNS: Avoiding the Block Interface Tax for Flash-based SSDs*:** *USENIX ATC '21*, quantifying FTL write-amplification reduction, DRAM overhead savings, and tail-latency predictability under ZNS — [USENIX ATC '21 Presentation & Paper](https://www.usenix.org/conference/atc21/presentation/bjorling).

---

## 4. Exact Technical Data & Media Comparison Matrix

### 4.1 Media Physical Constraints & Compression Interactions

| Medium | Typical Access Unit / Granularity | Native Bandwidth / Rate | Compression Interaction & Failure Modes |
| :--- | :--- | :--- | :--- |
| **Deep-Space RF (X / Ka Band)** | CCSDS TM frames / Turbo & LDPC codeblocks | `34.38 bps` (MRO safe mode, [DESCANSO Article 12](https://descanso.jpl.nasa.gov/DPSummary/MRO_092106.pdf)) to multi-Mbps (MRO X/Ka science) | **Multiplier on science return:** Channel coding (CCSDS 131.0) pushes $E_b/N_0$ near Shannon capacity; *source* compression (CCSDS 121–123) is the only way to multiply pixel yield per Watt-second without larger dishes. Single bit flips propagate unless framed per packet. |
| **LTO-9 Magnetic Tape** | Sequential linear stream (`8,960` tracks on `1,035 m` × `5.2 µm` BaFe tape) | 400 MB/s native (FH), up to 1,000 MB/s compressed (2.5:1); HH drives ~300 MB/s native | **Shoe-shining & compression-rate mismatch:** Hardware compression shrinks host bytes *before* the write head; if a `250 MB/s` host feeds raw 2.5:1 compressible data, the physical tape write rate drops to `250 / 2.5 = 100 MB/s`—falling below LTO-9's `~180 MB/s` minimum streaming speed (Digital Speed Matching floor) and causing backhitching unless buffered! Conversely, pre-compressed `1:1` streams bypass drive compression and stream at the full `250 MB/s` host rate (safely inside `180–400 MB/s`), though slower hosts (`<180 MB/s`) still shoe-shine. LTO-9 also requires a one-time media optimization pass on initial cartridge load. |
| **DRAM / HBM3** | 64-byte CPU cache lines / GPU 128-byte transactions | ~50–400 GB/s (DDR4/DDR5 socket) up to ~3.35–3.9 TB/s (H100 HBM3) | **Memory wall bypass:** Lightweight codecs (`Blosc` LZ4/Zstd+Shuffle, `ZFP` fixed-rate) compress/decompress faster than slow DRAM channels can feed ALU cores, turning memory-bound stencils compute-efficient. |
| **HDD (`512e`/`4Kn`) & Host-Managed SMR** | 512 B logical / 4096 B physical sectors; SMR sequential zones | ~150–280 MB/s sequential; ~5–12 ms seek latency | **Unaligned RMW & zone sequentiality:** Random small writes on `512e` trigger 4 KiB read-modify-write. Host-managed SMR (ZBC/ZAC) requires append-only sequential writes at the zone write pointer; compressed chunks/shards must align cleanly to zone/append boundaries. |
| **NVMe SSD (FTL vs. ZNS)** | 4–16 KiB NAND pages; multi-MB erase blocks | ~3–14 GB/s (PCIe Gen4/Gen5) | **Write Amplification (WAF) & TBW:** Inline compression reduces physical NAND writes, lowering WAF and extending TBW endurance (JEDEC `JESD218`/`JESD219` endurance classes, paired with ZNS empirical analysis in Bjørling et al. 2021, `Chapter 30`). Variable-size compressed chunks misaligned to erase-block lifetimes worsen FTL garbage collection unless mapped to ZNS zones. |

### 4.2 Deep-Space Link Budget Equation

From DSN 810-005 and CCSDS 131.0 link-budget engineering:

$$\text{Link Margin (dB)} = \left(\frac{C}{N_0}\right)_{\text{received}} - 10\log_{10}(R_b) - \left(\frac{E_b}{N_0}\right)_{\text{req}} - L_{\text{impl}}$$

where $R_b$ is the coded/uncoded information bit rate (bps) and $(E_b/N_0)_{\text{req}}$ is fixed by the target frame/bit error rate (e.g., $\text{BER} = 10^{-6}$) and CCSDS 131.0 code selection (e.g., CCSDS 131.0-B-5 Turbo/LDPC codes approaching the channel capacity limit; see `Chapter 30` and `Chapter 35`). Halving $R_b$ via 2:1 lossless source compression yields an immediate **+3.01 dB** effective link advantage (or doubles science pixels delivered per pass).

### 4.3 LTO-8 vs. LTO-9 Verified Cartridge Specifications (`lto.org`)

| Generation | Native Capacity | Compressed Capacity (2.5:1) | Full-Height Native Rate | Full-Height Compressed Rate | Compatibility |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **LTO-8** | 12 TB | 30 TB | 360 MB/s (FH; 300 MB/s HH) | 900 MB/s (FH at 2.5:1; 750 MB/s HH) | R/W LTO-7 (including Type M `M8` `9 TB` native format) |
| **LTO-9** | 18 TB | 45 TB | 400 MB/s | 1,000 MB/s | R/W LTO-8 |

---

## 5. Reconciled Verification Notes

1. **`LTO-7` Type M (`M8`) & `LTO-8/9` specifications:** Confirmed against [`lto.org`](https://www.lto.org/lto-8/) / [`lto.org/lto-9`](https://www.lto.org/lto-9/) (`LTO-7M` initializes unrecorded LTO-7 media at `9 TB` native / `22.5 TB` compressed in LTO-8 drives; `LTO-9` Digital Speed Matching floor `~180 MB/s`, `400 MB/s` FH native max, `18 TB` native).
2. **`ECMA-319` / `ECMA-321` (`SLDC`/`ALDC`):** Verified primary Ecma standards [`ECMA-319`](https://ecma-international.org/publications-and-standards/standards/ecma-319/) and [`ECMA-321`](https://ecma-international.org/publications-and-standards/standards/ecma-321/) governing tape streaming compression (`Chapter 30`).
3. **SSD ZNS / WAF & Deep-Space RF (`CCSDS 131.0-B-5`):** Linked directly to open primary [`CCSDS 131.0-B-5`](https://public.ccsds.org/Pubs/131x0b5.pdf), [`MRO DESCANSO 12`](https://descanso.jpl.nasa.gov/DPSummary/MRO_092106.pdf), and USENIX ATC `Bjørling et al. 2021` (`Chapter 30`, `Chapter 41`).

---

## 6. Candidate Figures & Worked Examples

1. **Figure 30.1 — Media Hierarchy Throughput vs. Random-Access Penalty (`SVG`):** Log-log scatter/band diagram mapping deep-space RF (bps–Mbps), LTO-9 tape (400 MB/s sequential, tens of seconds seek), HDD/SMR (~200 MB/s sequential, ms seek), NVMe SSD (GB/s, tens of $\mu$s), DRAM (~100 GB/s, ~100 ns), and HBM3 (3.35 TB/s), annotated with optimal compression chunk sizes per tier.
2. **Worked Example 30.1 — LTO-9 Shoe-Shining Risk Calculation:** Compare feeding an LTO-9 Full-Height drive (native max `400 MB/s`, Digital Speed Matching floor `~180 MB/s` per `lto.org` LTO-9 spec) from a `250 MB/s` NAS over 10 GbE with (a) raw scientific cubes (hardware 2.5:1 compression reduces physical tape write demand to `250 / 2.5 = 100 MB/s < 180 MB/s` → buffer empties and drive shoe-shines without staging!) vs. (b) pre-compressed `ZSTD` archives (`1:1` tape ratio → physical tape demand remains `250 MB/s`, inside `180–400 MB/s` → steady streaming).
3. **Worked Example 30.2 — Memory-Wall Crossover:** Given a socket DRAM read bandwidth of $50\text{ GB/s}$ and `LZ4`/`ZFP` decompression at $12\text{ GB/s/core}$ across 8 cores ($96\text{ GB/s}$ aggregate), calculate the net speedup for a 3:1 compressed `float32` array during a memory-bound stencil sweep.
