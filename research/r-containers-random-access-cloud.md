# Research Dossier 1.13: Multidimensional Containers, Random Access & Cloud-Native Object Storage

**Dossier ID:** 1.13
**Status:** Draft v1.0 (Phase 1 Primary-Source Dossier)
**Target Chapters & Appendices:** Ch 20 (*Multidimensional Containers, Chunking, and Array Storage Systems*), Ch 29 (*Arbitrary Subset Retrieval and Multi-Resolution Overviews*), Ch 31 (*Object Storage and Cloud-Optimized Architectures*), Appendix B, Appendix I

---

## 1. Scope & Chapters Fed

This dossier establishes the primary specifications, byte-level index architectures, cloud object-storage physics, and HTTP range-read protocols governing modern raster and $N$-dimensional array containers:

* **Ch 20 (Multidimensional Containers, Chunking, and Array Storage Systems):** Separates container layout from inner codec selection across HDF5, NetCDF-4 (including NetCDF-4 Classic), Zarr v2/v3 (with ZEP0002 sharding), TileDB, WMO FM 92 GRIB2, OpenVDB/NanoVDB, and virtual reference layers (`Kerchunk`, `VirtualiZarr`).
* **Ch 29 (Arbitrary Subset Retrieval and Multi-Resolution Overviews):** Grounding for read-amplification and decode-amplification math across strips vs. tiles vs. $N$D chunks, B-tree vs. flat IFD vs. Hilbert-indexed directories, and native overview pyramids vs. virtual overviews.
* **Ch 31 (Object Storage and Cloud-Optimized Architectures):** Grounding for AWS S3, Google Cloud Storage (GCS), and Azure Blob HTTP `Range` requests (`206 Partial Content`), OGC Cloud Optimized GeoTIFF (COG 1.0), PMTiles v3, Zarr v3 sharding, GDAL `/vsicurl/`/`/vsis3/`/`/vsigs/`/`/vsiaz/`, and range coalescing/prefetching.

---

## 2. Key Questions

1. **Container vs. Codec Separation:** How do containers decouple logical $N$D array coordinates from physical compressed byte payloads, and what metadata structures (TIFF IFDs, HDF5 B-trees, Zarr key-value/shard indexes, PMTiles Hilbert directories) sit on the critical path of the *first* byte read?
2. **Small-Object Explosion vs. Read Amplification:** Why did Zarr v2's one-chunk-per-object design create metadata/listing/GET-cost bottlenecks on S3/GCS/Azure, and how does Zarr v3's `sharding_indexed` codec (ZEP0002) trade single-request tail latency for coalesced inner-chunk indexing?
3. **Cloud Object Storage Physics:** What are the concrete API mechanics, HTTP `Range` headers, recommended range sizes, and single-stream vs. parallel byte-range fetch patterns documented by AWS S3, GCS, and Azure Blob Storage?
4. **Virtualizing Legacy Archives:** How do Kerchunk and VirtualiZarr expose un-sharded HDF5/NetCDF-4/GRIB2 archives on object storage as virtual Zarr stores without rewriting petabytes of source data, and when do HDF5 filter/chunk-index layouts defeat virtualization?
5. **Cloud Geospatial Standards:** What normative file-layout constraints distinguish a Cloud Optimized GeoTIFF (OGC 21-026) or PMTiles v3 archive from an arbitrary TIFF or MBTiles SQLite blob?

---

## 3. Primary Sources Catalog

### 3.1 Geospatial & Map-Tile Cloud Standards
1. **OGC Cloud Optimized GeoTIFF (COG) Standard v1.0 (OGC 21-026):** Open Geospatial Consortium normative specification defining tiled TIFF/BigTIFF layout, internal reduced-resolution subfiles (overviews), GeoTIFF keys, header/IFD placement before image data, and HTTP `Range` requirements — [OGC 21-026 Specification](https://docs.ogc.org/is/21-026/21-026.html).
2. **GDAL COG Driver & Virtual File Systems (`/vsicurl/`, `/vsis3/`, `/vsigs/`, `/vsiaz/`):** Upstream reference documentation covering `CPL_VSIL_CURL_CACHE_SIZE`, multi-range batching, IFD prefetching, and COG creation/validation — [GDAL COG Driver Docs](https://gdal.org/en/stable/drivers/raster/cog.html) and [GDAL Virtual File Systems Docs](https://gdal.org/en/stable/user/virtual_file_systems.html).
3. **PMTiles v3 Specification (Protomaps):** Normative single-file tile pyramid layout specifying the 127-byte fixed header, 16 KiB initial root-directory budget, Hilbert-curve tile IDs, and root/leaf directory encoding — [PMTiles v3 Spec (`spec.md`)](https://github.com/protomaps/PMTiles/blob/main/spec/v3/spec.md).

### 3.2 Multidimensional Scientific Array Containers & Virtualization
4. **HDF5 File Format Specification (The HDF Group):** Normative byte-level specification for the HDF5 superblock (`\211HDF\r\n\032\n`), v1/v2 B-trees, fractal/local heaps, object headers, filter pipelines, and chunked dataset indexing — [HDF5 File Format Specification](https://support.hdfgroup.org/documentation/hdf5/latest/_s_p_e_c.html).
5. **Unidata NetCDF-4 File Format Specifications & CF Conventions:** Reference documentation explaining how NetCDF-4 and NetCDF-4 Classic map onto HDF5 storage objects, plus Climate and Forecast (CF) metadata conventions — [NetCDF File Format Specifications](https://docs.unidata.ucar.edu/netcdf-c/current/file_format_specifications.html) and [CF Conventions](https://cfconventions.org/).
6. **Zarr Specifications (v2.0, v3 Core, ZEP0001, ZEP0002 Sharding):** Normative Zarr array metadata, chunk key encoding, codec pipeline (`array -> array`, `array -> bytes`, `bytes -> bytes`), and binary `sharding_indexed` layout — [Zarr v2.0 Spec](https://zarr-specs.readthedocs.io/en/latest/v2/v2.0.html), [Zarr v3 Core Spec](https://zarr-specs.readthedocs.io/en/latest/v3/core/index.html), [Zarr Sharding Codec Spec](https://zarr-specs.readthedocs.io/en/latest/v3/codecs/sharding-indexed/index.html), [ZEP0001](https://zarr.dev/zeps/accepted/ZEP0001.html), [ZEP0002](https://zarr.dev/zeps/accepted/ZEP0002.html), and [zarr-specs Repository](https://github.com/zarr-developers/zarr-specs).
7. **TileDB Storage Engine:** Open-source dense and sparse multidimensional array engine with cloud object-store fragment architecture — [TileDB Repository](https://github.com/TileDB-Inc/TileDB).
8. **WMO FM 92 GRIB2 Specification & NCEP Tables:** World Meteorological Organization machine-readable code tables and NOAA/NCEP binary section specification (Sections 0–8, Data Representation Templates including Grid Point Packing / CCSDS AEC / JPEG 2000) — [WMO Machine-Readable Codes](https://wis.wmo.int/machine-readable-codes/) and [NCEP GRIB2 Documentation](https://www.nco.ncep.noaa.gov/pmb/docs/grib2/grib2_doc/).
9. **OpenVDB / NanoVDB (ASWF):** Hierarchical sparse $B^+$ tree voxel storage (`5-4-3` default `Root -> Internal(5: 32^3) -> Internal(4: 16^3) -> Leaf(3: 8^3)` configuration) and GPU-friendly linearized NanoVDB representation — [OpenVDB Repository](https://github.com/AcademySoftwareFoundation/openvdb).
10. **Kerchunk & VirtualiZarr:** Virtual Zarr reference specification (`fsspec` reference filesystem) and Xarray-native virtual dataset builder for HDF5/NetCDF/GRIB2/TIFF archives — [Kerchunk Repository](https://github.com/fsspec/kerchunk) and [VirtualiZarr Repository](https://github.com/zarr-developers/VirtualiZarr).

### 3.3 Cloud Object Storage Specifications & Empirical Studies
11. **Abernathey et al. (2021):** *Cloud-Native Repositories for Big Scientific Data*, *Computing in Science & Engineering*, Vol. 23, No. 2, pp. 26–35 — [IEEE CiSE DOI 10.1109/MCSE.2021.3059437](https://doi.org/10.1109/MCSE.2021.3059437).
12. **Durbin, Quinn & Shum (2020):** *Task 51 — Cloud-Optimized Format Study* (NASA ESDIS / EED2-TP-125 Rev 01, GSFC-E-DAA-TN77973), comparing HDF5, Zarr, and COG read patterns and latency in S3 — [NASA NTRS Citation 20200001178](https://ntrs.nasa.gov/citations/20200001178).
13. **AWS S3 Performance Design Patterns:** Official guidance on byte-range fetches (`Range: bytes=start-end`), 8–16 MB parallel range sizing, and prefix/connection scaling — [AWS S3 Optimizing Performance](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance-design-patterns.html).
14. **Google Cloud Storage (GCS) Object Downloads:** Official documentation on sliced/range downloads via HTTP `Range` (`206 Partial Content`) — [GCS Downloading Objects](https://docs.cloud.google.com/storage/docs/downloading-objects).
15. **Azure Blob Storage `Get Blob` REST API:** Official specification for `Range` / `x-ms-range` headers and `206 Partial Content` responses — [Azure Get Blob REST API](https://learn.microsoft.com/en-us/rest/api/storageservices/get-blob).

---

## 4. Exact Technical Data, Layouts & Container Comparisons

### 4.1 Container Architecture Comparison

| Container | Data Model | Addressing / Index Structure | Compression Granularity | Initial Metadata Reads on Remote Object Store | Cloud-Native Strengths & Bottlenecks |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **GeoTIFF / COG (OGC 21-026)** | 2D multiband raster + overview IFDs | Linked list of Image File Directories (IFDs) + `TileOffsets`/`TileByteCounts` arrays | Per-tile (or per-strip in non-COG TIFF) | 1–2 `Range` GETs if IFDs + tile arrays fit in initial prefetch (typically 16–64 KiB) | Excellent for 2D spatial tiles + pyramids; single-file packaging; poor for 3D/4D hypercubes or non-spatial slice axes |
| **HDF5 / NetCDF-4** | Hierarchical DAG of Groups + $N$D Datasets | Superblock (`\211HDF\r\n\032\n`) + v1/v2 B-tree mapping logical chunk coords → file byte offset | Per-$N$D chunk via filter pipeline (DEFLATE, Shuffle, SZIP, plugin filters) | Multiple dependent pointer hops (Superblock → Root Group → Dataset Header → B-tree nodes) unless cached/virtualized | Rich scientific metadata & partial chunking; pointer-chasing B-tree hurts high-latency S3 reads without Kerchunk/HSDS/Page Buffering |
| **Zarr v2** | Group hierarchy + `.zgroup`/`.zarray` | Deterministic key naming (`0.0.0`, `0/0/0`) — zero central index | Per-$N$D chunk object | 1–2 GETs (`.zmetadata` consolidated JSON + `.zarray`) | Zero central index bottleneck and massively parallel writes; millions of tiny chunks inflate `LIST`/PUT/GET request counts and billing |
| **Zarr v3 + `sharding_indexed`** | Unified `zarr.json` + typed codec chain | Outer shard object holds packed inner chunks + binary `[chunks_per_shard..., 2]` `uint64` `(offset, nbytes)` index (+ optional `crc32c`) | Hierarchical: per-inner-chunk codec + optional outer index `crc32c` | `zarr.json` + 1 suffix/prefix `Range` GET for shard index (or cached in-shard header) | Solves S3 small-object explosion while preserving small inner-chunk random access; index can sit at `start` or `end` of shard |
| **PMTiles v3** | Web map pyramid `(z, x, y)` | 127-byte fixed header + Hilbert-curve tile ID sorted root/leaf directories | Per-tile (internal gzip/brotli/zstd for directories & metadata) | **1–2 GETs**: single initial `Range: bytes=0-16383` (16 KiB) covers header + root directory | Optimal static-bucket web tile delivery; single-file; restricted to 2D power-of-two map pyramids |
| **TileDB** | Dense & sparse $N$D arrays | Immutable timestamped fragments with R-tree / tile-offset metadata | Per-tile attribute buffers | Fragment metadata consolidation reduces S3 GETs | Supports sparse coordinates + time-travel versioning; heavier write-compaction model |
| **WMO GRIB2** | Sequential self-describing 2D meteorological fields | Linear concatenation of Sections 0 (`GRIB`) through 8 (`7777`) per message | Per-2D message (PNG, JPEG 2000, CCSDS AEC, simple/complex packing) | Sequential scan of message headers unless externally indexed (`.idx` sidecar / Kerchunk) | Universal NWP operational format; poor native random access without external byte-offset index |

### 4.2 Verified Binary Layout Details

1. **Zarr v3 `sharding_indexed` Index Layout (ZEP0002):**
   * Index array shape is `(*chunks_per_shard, 2)` of `uint64` (`offset`, `nbytes`), relative to the start of the shard.
   * Empty/missing inner chunks are encoded as both `offset = 2^64 - 1` and `nbytes = 2^64 - 1`, interpreted as filled with the array's `fill_value`.
   * Example from the normative spec: shard `[64, 64]` with inner chunks `[32, 32]` (`[2, 2]` = 4 inner chunks) using `little-endian` + `crc32c` index codecs yields an index size of $16\text{ bytes} \times 4 + 4\text{ bytes (CRC32C)} = 68\text{ bytes}$.
   * `index_location` parameter may be `"end"` (default, enables streaming append without knowing index size ahead of data, read via suffix range `Range: bytes=-N`) or `"start"` (enables single-initial-read header+index fetch).

2. **PMTiles v3 Binary Layout:**
   * Header is strictly **127 bytes** at byte offset `0`, beginning with 7-byte UTF-8 magic `PMTiles` (`0x50 0x4D 0x54 0x69 0x6C 0x65 0x73`) and 1-byte version `0x03`.
   * Normative constraint: `Header + Root Directory` **MUST** reside within the first **16,384 bytes (16 KiB)** so clients issue a single speculative `Range: bytes=0-16383` fetch on cold open.
   * Tiles are ordered along a 2D **Hilbert space-filling curve** across zoom levels so spatially adjacent tiles cluster together in contiguous byte ranges, improving HTTP range coalescing.

3. **OGC COG 1.0 (OGC 21-026) Structural Rules:**
   * Must use TIFF (`42`) or BigTIFF (`43`) tiling (`TileWidth`, `TileLength`, `TileOffsets`, `TileByteCounts`), not strips.
   * Reduced-resolution subfiles (overviews) must follow standard TIFF IFD linking with `NewSubfileType` bit 0 set (`1`), ordered so IFDs and tile offset/bytecount arrays precede actual raster tile payloads in the file.
   * HTTP server requirement (Requirement Class HTTP range, `http://www.opengis.net/spec/COG/1.0/req/http-range` in [OGC 21-026](https://docs.ogc.org/is/21-026/21-026.html)): Server must honor `Accept-Ranges: bytes` and HTTP `206 Partial Content` for `Range` requests.

4. **Cloud Object Storage Byte-Range Physics:**
   * Every `GET` request incurs an independent round-trip time-to-first-byte (TTFB) overhead (typically tens of milliseconds on S3/GCS/Azure vs. microseconds on local NVMe).
   * AWS S3 documentation explicitly recommends **byte-range fetches of 8–16 MB** per concurrent connection to saturate network links via horizontal TCP scaling while bounding per-retry waste.
   * For small scattered tiles (e.g., 32–256 KiB raster tiles), issuing thousands of individual `Range` GETs becomes latency- and per-request-cost-bound; **range coalescing** (merging adjacent or nearby byte ranges within a gap threshold into one `Range` GET, as performed by GDAL `/vsicurl/` and Zarr/fsspec coalescers) trades minor read amplification for dramatic latency and request-count reduction.

---

## 5. Open Verification Items

* None for primary specification URLs, binary header sizes, or ZEP0002 index formulas (all verified directly from upstream specs via HTTP 200 checks).
* *Benchmark-deferred items (Phase 3):* Exact measured TTFB latency distributions, HTTP `GET` request counts, and read/decode amplification numbers for `bench/probes/random_access.py` will be populated from our local range-capable HTTP server runs in Phase 3 (`random_access.parquet`), not extrapolated from external cloud blogs.

---

## 6. Candidate Figures & Worked Examples

1. **Figure 20.1 / 31.1 — Cold-Open Request Waterfall (`SVG`):** Side-by-side HTTP `Range` round-trip ladder comparing: (a) Striped legacy GeoTIFF (full-file or scatter-scan), (b) OGC COG (`16 KiB` IFD prefetch + single/coalesced tile fetch), (c) HDF5 B-tree traversal over HTTP vs. Kerchunk virtual reference sidecar, (d) Zarr v2 small-chunk explosion vs. Zarr v3 `sharding_indexed` (`index_location="end"` suffix read + inner-chunk range fetch), and (e) PMTiles v3 (`0-16383` single cold-start fetch).
2. **Worked Example 20.1 — Chunk Geometry & Read Amplification:** Exact arithmetic comparing `(1, 512, 512)` vs. `(64, 64, 64)` chunking on a `512 × 512 × 512` `float32` cube under (i) a `512 × 512` $XY$ map slice and (ii) a `512 × 1 × 1` $T$-axis drill-through, calculating `bytes_read / bytes_requested` and number of S3 `GET` requests.
3. **Worked Example 31.1 — Zarr v3 Shard Index Byte Math:** Hand-decoding a 68-byte `[2, 2, 2]` `uint64` + `CRC32C` shard index from a binary hex dump, identifying an empty inner chunk (`0xFFFFFFFFFFFFFFFF`) and locating inner chunk `(1, 0)` via `Range: bytes=offset-(offset+nbytes-1)`.
