# Stage 3 Independent Adversarial Review (Axis 1: Algorithm, C++/Rust Internals, `libtiff`, & Containers)

- **Reviewer Role:** Independent Stage 3 Adversarial Reviewer (Axis 1)
- **Target Artifact:** [`papers/lerc/lerc-compression-paper.qmd`](../../papers/lerc/lerc-compression-paper.qmd) (Sections 2, 3, 6, and 7.1–7.3, cross-checked against Section 1 and [`lerc-compression-paper.bibtex`](../../papers/lerc/lerc-compression-paper.bibtex))
- **Live Primary Sources Audited:**
  - `Esri/lerc` (`master` @ `3a8f131`, `v4.3.1`): `CHANGELOG.md`, `doc/MORE.md`, `doc/Lerc_ByteStream_Specification.pdf`, `src/LercLib/{Lerc.cpp,Lerc2.h,Lerc2.cpp,BitStuffer2.h,BitStuffer2.cpp,Huffman.h,Huffman.cpp,RLE.h,RLE.cpp,Defines.h,Lerc_c_api_impl.cpp,include/Lerc_c_api.h,fpl_Lerc2Ext.h,fpl_Lerc2Ext.cpp,fpl_Predictor.h,fpl_Predictor.cpp,fpl_UnitTypes.cpp,fpl_Compression.cpp,fpl_EsriHuffman.h,fpl_EsriHuffman.cpp,Lerc1Decode/CntZImage.h,Lerc1Decode/CntZImage.cpp}`
  - `schwehr/lerc-spork` (`main` @ `f53435b`): `doc/CLANG_TIDY_ISSUES.md`, `rust/{Cargo.toml,README.md,src/lib.rs,src/ffi.rs,src/limits.rs,src/lerc2/ranges.rs,src/*/mod.rs}`, `Esri/lerc` PRs `#342`, `#348`, `#349`
  - `libtiff` (`master`): `libtiff/tif_lerc.c`, `libtiff/tiff.h`
  - `HDFGroup/hdf5_plugins` (`master`): `docs/RegisteredFilterPlugins.md` (plus `LLNL/H5Z-ZFP/src/H5Zzfp.c`)
  - `OSGeo/gdal` (`master` & local `3.13.2`): `frmts/gtiff/{geotiff.cpp,gtiffdataset_write.cpp}`, live `GTiff`/`COG` creation options and `imagecodecs 2026.11.11` (`libLerc 4.3.0`) wire-byte checks.

---

## Executive Verdict

**REJECT / HOLD FOR REVISION — `3 P0 Blocking`, `5 P1 Important`, `5 P2 Minor`.**

While the paper's `Esri/lerc` `v4.1`–`v4.3.1` hardening summary, `schwehr/lerc-spork` `clang-tidy-22` metrics (`8,354` diagnostics / `50` files / `106` suppressions), `lerc-rs` 12-function C ABI summary, and `libtiff/tif_lerc.c` diagnostics (`LERC_VERSION_2_4` write check, tags `34887`/`50674`, ignored `PREDICTOR`, `ZLEVEL <= 12`) are well-verified against live sources, **Section 2 (`@sec-bitstream`) contains three `P0 Blocking` technical errors** in the normative wire-format specification—including a wrong header size (`76` vs. `90` bytes), missing `Data Ranges` region, misclassified `IEM_DeltaDeltaHuffman`, and four factual errors in the `fpl_Lerc2Ext` lossless float pipeline—alongside five `P1 Important` factual/feasibility issues across `HDFGroup/hdf5_plugins`, `Lerc1`/`Lerc2 v3` history, ULP threshold math (`1638` vs. `2048` m), GDAL creation-option naming, and Section 7.1–7.3 engineering proposals.

---

## Verification Matrix (Targeted Claims)

| Area | Verified Accurate | Discrepancies Found |
|---|---|---|
| Quantization & ULP (`Sec 2.1`) | `@eq-lerc-quant`, `+0.5` rounding, `double` scaling, `TryRaiseMaxZError()` existence, `<= 0.50` ULP behavior | **`1638 m` threshold is false** (must be `>= 2048 m`); `microBlockSize` is auto `8`/`16` (not user-configurable); clamping is to global band `hd.zMax` (not micro-block `z_max`) |
| `Lerc2 v6` Bitstream (`Sec 2.2`) | `"Lerc2 "` 6 B magic, Lucian Plesea Fletcher-32, RLE (`>= 5`, `-32768`), `Huffman.h` (32-bit cap, 12-bit LUT, `9,227,465`), Yuriy Yakimenko `fpl_Lerc2Ext` | **Header is `90` B (not `76` B)**; `bPassNoDataValues`/`bIsInt` are `Byte` (not `int32`); **omits `Data Ranges` region**; misplaces Fletcher-32 at end of blob; **`IEM_DeltaDeltaHuffman` is float/double only (not 8-bit)**; **4 errors in `fpl_Lerc2Ext`** (`0/1/2` is slice-wide over transformed words, LSB-to-MSB plane order, `MAX_DELTA=5` is extra 1D byte-delta cap, `10%` rule is vs. `nBytesTiling`) |
| Version History (`Sec 2.3`) | `Lerc1` `"CntZImage "`, `v2.2` `#121`, `v2.2` 3-byte padding fix, `v4` `nDim > 1`/bit-plane, `v5` `TryRaiseMaxZError`/inter-depth/license, `v6` `4.0.0`–`4.3.1` | `Lerc1` uses uniform rectangular tiling (**not quadtree**); `IEM_Huffman` (raw + delta on 8-bit) was **`v4`** (not `v3`); `PR #121` mislabeled `BUG #121` |
| C++ Hardening & `lerc-spork` (`Sec 2.4`) | `v4.1.0`–`v4.3.1` items; `clang-tidy-22` `8,354`/`50`/`106` & 0 Clang 22/GCC 15 warnings; PRs `#342`/`#348`/`#349`; `lerc-rs` 12 C API funcs, `src/ffi.rs` isolation, `#![forbid(unsafe_code)]` on core modules | Minor: crate root `lib.rs` uses `#![deny(unsafe_code)]`; `lerc-rs` matches `v4.3.0` (`hdr0.num_valid_pixel`), not `v4.3.1` multi-band max |
| `libtiff`, GDAL, HDF5 (`Sec 3` & `6`) | `LERC_VERSION_2_4`, tags `34887`/`50674`, ignored `PREDICTOR`, `ZLEVEL <= 12`, GDAL `Warning 6`, `0` HDF5 LERC filters, `imagecodecs` `masks=True` | **`RegisteredFilterPlugins.md` has `40` entries (not `~619`)**; GDAL `GTiff`/`COG` lacks `LERC_VERSION`/`ADD_COMPRESSION` creation options; `LERCVSetField` vs. `TIFFVSetField` |
| Future Directions (`Sec 7.1`–`7.3`) | Strip offsets (`v7`), `byte_index` intent, opt-in `v2.6` tag compatibility, 2D integer predictor motivation | `IEM_DeltaHuffman` & `PREDICTOR_ROWS_COLS` (`restoreCrossBytes`) cross strip boundaries; `ZSTD_c_nbWorkers` is encode-only; HDF5 uses `hid_t` (not `H5T_t`), needs `set_local` `cd_values` + decode-side `NaN`/fill restoration; 2D block predictor needs ZigZag, 2D mask handling, and entropy/byte-aligned coding |

---

## Findings

### P0 Blocking

#### `[P0-1]` `Lerc2 v6` header is **90 bytes** (not 76), with wrong field types/names, omitted `Data Ranges` region, and misplaced Fletcher-32 checksum (`lines 64–72`)

- **Location:** `papers/lerc/lerc-compression-paper.qmd:64-72` (`@sec-bitstream`).
- **Evidence (Live Primary Source & Empirical Bitstream Check):**
  1. In `Esri/lerc/src/LercLib/Lerc2.cpp:710-720` (`ComputeNumBytesHeaderToWrite`) and `724-786` (`WriteHeader`), and in `doc/Lerc_ByteStream_Specification.pdf` (p. 4), a `Lerc2 v6` header is **`90` bytes**, not `76`:
     - `6 B`: `FileKey` (`"Lerc2 "`)
     - `4 B`: `int32 version` (`= 6`)
     - `4 B`: `uint32 checksum` (Fletcher-32, covering all bytes after offset `14`)
     - `32 B`: **8** `int32` fields (`nRows`, `nCols`, `nDepth`, `numValidPixel`, `microBlockSize`, `blobSize`, `dt`, `nBlobsMore`)
     - `4 B`: **4** `Byte` (`uint8`) fields (`bPassNoDataValues`, `bIsInt`, `bReserved3`, `bReserved4`)
     - `40 B`: **5** `double` fields (`maxZError`, `zMin`, `zMax`, `noDataVal`, `noDataValOrig`)
     - Total = `6 + 4 + 4 + 32 + 4 + 40 = 90` bytes.
     - Empirically verified via `imagecodecs.lerc_encode(np.arange(64, dtype=np.float32).reshape(8, 8), level=0.0, version=6)`: `mask_bytes` (`0`) begins at **byte offset `90`**, followed by `Data Ranges` (`0.0, 63.0` as `float32`) at offset `94`.
  2. Line 66 wrongly states `bUseNoData`, `bAllInt` (`int32`), plus `two reserved header padding bytes` (all four flags are 1-byte `Byte` fields) and cites non-existent struct member names (`numValid`, `nRemainingBlobs`, `bUseNoData`, `bAllInt`, `MaxZError`, `internalNoData`, `origNoData`) instead of `Lerc2::HeaderInfo` (`Lerc2.h:102-126`).
  3. Lines 64–72 omit the **Data Ranges** region (`nDepth` raw `(min, max)` pairs of type `T`, written for `version >= 4` when `numValidPixel > 0` and `zMin != zMax`; `Lerc_ByteStream_Specification.pdf` pp. 3, 6; `Lerc2.cpp:415-426`), and Region 4 (`line 72`) falsely calls `Fletcher-32` an **"End-of-blob `Fletcher-32` digest"**—whereas `Fletcher-32` sits at header offset `+10..13` (`Lerc2.cpp:594-597, 742, 1020-1026`), and the "Control Signature" is bits `3..5` (pre-v2.5: `2..5`) of each micro-block header byte inside Pixel Values (`Lerc2.cpp:1955, 2042-2046`).
- **Concrete Correction:**
  - Change `"76-Byte Fixed Binary Header"` to `"90-Byte Fixed Binary Header"`, and list the exact `HeaderInfo` fields and sizes (`6 B` `"Lerc2 "`, `int32 version`, `uint32 checksum`, `8 × int32` [`nRows`, `nCols`, `nDepth`, `numValidPixel`, `microBlockSize`, `blobSize`, `dt`, `nBlobsMore`], `4 × uint8` [`bPassNoDataValues`, `bIsInt`, `bReserved3`, `bReserved4`], `5 × float64` [`maxZError`, `zMin`, `zMax`, `noDataVal`, `noDataValOrig`]).
  - Replace the four-region enumeration with the normative regions from `Lerc_ByteStream_Specification.pdf` p. 3: (1) `90`-byte Blob Header (housing the `Fletcher-32` checksum over bytes `[14..blobSize)`), (2) RLE Validity Bitmask (`4`-byte length + RLE payload), (3) `Data Ranges` (`2 * nDepth * sizeof(T)` for `v >= 4`), and (4) `Pixel Values` (including per-block control signature bits `3..5`).

---

#### `[P0-2]` `fpl_Lerc2Ext` floating-point lossless pipeline has four fundamental algorithmic errors (`line 71`)

- **Location:** `papers/lerc/lerc-compression-paper.qmd:71` (`@sec-bitstream`).
- **Evidence (Live Primary Source & Empirical Bitstream Check):**
  Inspecting `Esri/lerc/src/LercLib/fpl_Lerc2Ext.{h,cpp}`, `fpl_UnitTypes.cpp`, `fpl_Predictor.{h,cpp}`, `fpl_EsriHuffman.cpp`, and `Lerc2.cpp:322`:
  1. **Predictor `0/1/2` is slice-wide over transformed words, NOT per-byte-plane:** `LosslessFPCompression::ComputeHuffmanCodesFltSlice` (`fpl_Lerc2Ext.cpp:472-524, 580`) picks **one** slice-wide `m_predictor_code` (`PREDICTOR_NONE = 0`, `PREDICTOR_DELTA1 = 1`, `PREDICTOR_ROWS_COLS = 2`) and applies it to **full 32-bit `float` / 64-bit `double` words** *before* byte-plane splitting—first permuting `float32` bits via `UnitTypes::doFloatTransform` (`moveBits2Front`: exponent moved to bits `24..31`, sign to bit `23`, mantissa in `0..22`) and differencing exponent/sign and mantissa separately via `SUB32_BIT_FLT` / `SUB64_BIT_DBL` (`fpl_UnitTypes.cpp:39-155`).
  2. **Byte-plane order is little-endian (LSB-to-MSB), NOT "big-to-little significance order":** `fpl_Lerc2Ext.cpp:542-559` iterates `for (int byte = 0; byte < (int)unit_size; byte++)` over `block_values` in little-endian memory order. Inspecting a `64x64` `float32` `Lerc2 v6` blob confirms `plane 0` (`byte_index = 0`) is the LSB mantissa (`4097` B raw) and `plane 3` (`byte_index = 3`) is the exponent MSB (`6` B RLE constant).
  3. **`MAX_DELTA = 5` is NOT clamping in `PREDICTOR_ROWS_COLS`:** `fpl_Predictor.h:32` and `fpl_Predictor.cpp:29-32` define `MAX_DELTA = 5` as the ceiling on the **second-stage per-byte-plane 1D cumulative delta order** `best_level` (`[0, MAX_DELTA - getIntDelta(predictor)]`, i.e., `0..5`, `0..4`, or `0..3` for predictor `0`, `1`, `2`), computed per byte plane in `getBestLevel` (`fpl_Lerc2Ext.cpp:526-563`). There is no clamping inside `PREDICTOR_ROWS_COLS`.
  4. **`10%` acceptance rule is relative to `nBytesTiling`, NOT "raw uncompressed storage":** `Lerc2.cpp:322` requires `nBytesHuffman < nBytesTiling * 0.9` ("demand at least 10% better than not Huffman"; `Lerc_ByteStream_Specification.pdf` p. 16). Also, `fpl_EsriHuffman` (`fpl_EsriHuffman.cpp:229, 305-415`) writes a 1-byte mode prefix per plane choosing among `HUFFMAN_NORMAL (0)`, `HUFFMAN_RLE (1)`, `HUFFMAN_NO_ENCODING (2)`, and `HUFFMAN_PACKBITS (3)` (with `WriteCodeTable(..., 5)`). (Note also that when all finite floats are integers in `[-2^23, 2^23]`, `Lerc::FilterNoDataAndNaN` promotes `maxZError` from `0` to `0.5`, bypassing `TryHuffmanFlt()` via the `Lerc` C/C++ wrapper.)
- **Concrete Correction:** Rewrite line 71 to trace the exact pipeline: `doFloatTransform` (for `float32`) $\rightarrow$ slice-wide transformed-word predictor (`0=NONE`, `1=DELTA1`, `2=ROWS_COLS`) $\rightarrow$ `4` or `8` little-endian byte planes (`byte_index = 0..3/7`, LSB-to-MSB) $\rightarrow$ per-plane 1D byte-delta up to `5 - getIntDelta(predictor)` $\rightarrow$ `fpl_EsriHuffman` (`NORMAL`/`RLE`/`NO_ENCODING`/`PACKBITS`) $\rightarrow$ accepted iff `nBytesHuffman < 0.9 * nBytesTiling`.

---

#### `[P0-3]` `IEM_DeltaDeltaHuffman` (`3`), `TryHuffmanInt()`, and 8-bit Huffman predictor claims are wrong (`line 70`)

- **Location:** `papers/lerc/lerc-compression-paper.qmd:70` (`@sec-bitstream`).
- **Evidence (`Esri/lerc/src/LercLib/Lerc2.h:129-130`, `Lerc2.cpp:325, 667-680, 2344-2379`, `Huffman.h:43`):**
  1. `IEM_DeltaDeltaHuffman` (`3`) is **never** used for `int8`/`uint8`. In `Lerc2.cpp:325, 667-680`, `IEM_DeltaHuffman` (`1`) and `IEM_Huffman` (`2`, `v >= 4`) handle `TryHuffmanInt()` (`DT_Byte`/`DT_Char`), whereas `IEM_DeltaDeltaHuffman` (`3`) exclusively signals `TryHuffmanFlt()` (`version >= 6`, `DT_Float`/`DT_Double`, `maxZError == 0`).
  2. 8-bit Huffman **never** applies to `"quantized 8-bit outputs"` (neither lossy float quantization nor `maxZError >= 1` integer compression): `Lerc2::HeaderInfo::TryHuffmanInt()` (`Lerc2.h:129`) strictly enforces `(version >= 2) && (dt == DT_Byte || dt == DT_Char) && (maxZError == 0.5)`.
  3. `IEM_DeltaHuffman` uses a **2D spatial predictor** (`Lerc2.cpp:2344-2379`): left valid neighbor `(i, j-1)`, else valid above neighbor `(i-1, j)`, else `prevVal`—not `"1D spatial deltas"`.
  4. `Huffman.h:43` guarantees max 32-bit code length for **`< 9,227,465`** elements (strict inequality, since $F_{35} = 9,227,465$), not `"up to 9,227,465"`.
- **Concrete Correction:** Split `IEM_DeltaHuffman` (`1`) / `IEM_Huffman` (`2`) (strictly lossless `DT_Char`/`DT_Byte` with 2D left/above spatial delta) from `IEM_DeltaDeltaHuffman` (`3`) (strictly `Lerc2 v6` `fpl_Lerc2Ext`), remove `"and quantized 8-bit outputs"`, and change `"up to 9,227,465"` to `"< 9,227,465"`.

---

### P1 Important

#### `[P1-1]` `HDFGroup/hdf5_plugins` entry count `~619` is wrong by >15x (actual: `40`) (`line 112`)

- **Location:** `papers/lerc/lerc-compression-paper.qmd:112` (`@tbl-ecosystem`).
- **Evidence:** Live `HDFGroup/hdf5_plugins/docs/RegisteredFilterPlugins.md` (1,098 lines) contains **40** registered filter plugin entries (`257`, `258`, `305`, `307`, `32000`–`32035`) and `0` LERC filters.
- **Concrete Correction:** Replace `~619 documented plugin entries` with `40 registered filter plugins (IDs 257–32035)`.

---

#### `[P1-2]` `Lerc1` `"quadtree tiling"` and `Lerc2 v3` `"raw + delta"` claims contradict upstream source (`lines 78, 80`)

- **Location:** `papers/lerc/lerc-compression-paper.qmd:78, 80` (`@tbl-versions`).
- **Evidence:**
  1. `Lerc1Decode/CntZImage.cpp:225-260` (`CntZImage::readTiles`) decodes a flat uniform `numTilesVert x numTilesHori` grid of fixed-size rectangular blocks (with remainder edge tiles)—**not** a quadtree. Also, `CHANGELOG.md:107` references PR `#121`, not `BUG #121`.
  2. `Lerc2.h:53-63` documents that `Lerc2 v3` added the Fletcher-32 blob checksum and aligned `uint` buffer in `BitStuffer2`, whereas **`Lerc2 v4`** (`Lerc2.cpp:669`) added `IEM_Huffman` (extending 8-bit Huffman from delta-only to trying both delta and raw). `Lerc2.h` does not list `"2-bit LUT encoding refinements"` in `v3`.
- **Concrete Correction:** Update line 78 to `"uniform rectangular block tiling"` and `PR #121`; move `"raw + delta 8-bit Huffman (IEM_Huffman)"` from `v3` (`line 80`) to `v4` (`line 81`), and describe `v3` as adding the `Fletcher-32` checksum and `uint32`-aligned `BitStuffer2`.

---

#### `[P1-3]` Sub-ULP `float32` threshold `1638 m` is mathematically false (`line 60`), plus minor `@eq-lerc-quant`/`@eq-lerc-dequant` scope inaccuracies (`lines 49, 57, 69`)

- **Location:** `papers/lerc/lerc-compression-paper.qmd:49, 57, 60, 69`.
- **Evidence:**
  1. On line 60, for $\varepsilon = 10^{-4}$ m ($\Delta = 2 \times 10^{-4}$ m), `float32` at $|z| = 1638$ m ($\in [1024, 2048)$) has $1\;\text{ULP} = 2^{-13} = 1.2207 \times 10^{-4}\;\text{m} < 2 \times 10^{-4}\;\text{m}$. Thus $\Delta < \text{ULP}(|z|)$ holds only for **`|z| >= 2048` m** (where $\text{ULP} = 2^{-12} = 2.4414 \times 10^{-4}$ m), not `1638` m.
  2. Line 49 calls `microBlockSize` `"configurable"`, whereas `Lerc2` (`Lerc2.cpp:69, 335-356`) hardcodes `8` and auto-doubles to `16` when `nBytesTiling * 8 < numTotal * nDepth * 1.5` (no public setter exists in `Lerc2.h`, `Lerc.h`, or `Lerc_c_api.h`).
  3. Line 57 says clamping is to `"block/tile z_max"`, whereas `Lerc2.cpp:2112, 2160` clamps to the **band/slice maximum** (`hd.zMax` or `m_zMaxVec[iDepth]`), not micro-block `z_max`.
  4. Line 69 writes `q = z - zMin` for `BEM_BitStuffSimple` (true only for lossless integers), omitting `/ (2 * MaxZError)` scaling, and mixes `BlockEncodeMode` (`0..2`) with the 2-bit wire block flag (`0=raw, 1=BitStuffer2, 2=const 0, 3=const zMin`; `Lerc2.cpp:1962-1988`).
- **Concrete Correction:** Fix `1638` m $\rightarrow$ `2048` m; clarify `microBlockSize` is auto-selected (`8` or `16`); specify band/slice `z_max` clamping; and reference `@eq-lerc-quant` for `q` alongside the four 2-bit wire block types (`0..3`).

---

#### `[P1-4]` Section 7.2 `HDF5` filter design has ABI, `cd_values`, and `4D` `NaN` restoration gaps (`line 278`), and GDAL creation options are conflated with `libtiff` pseudo-tags (`lines 106, 279`)

- **Location:** `papers/lerc/lerc-compression-paper.qmd:106, 278-279`.
- **Evidence:**
  1. **HDF5 `H5T_t` vs. `hid_t` & `cd_values[]` completeness (`line 278`):** Public HDF5 filter callbacks (`can_apply`, `set_local`) receive `hid_t type_id` (`H5Tget_class`, `H5Tget_size`, `H5Tget_sign`, `H5Tget_order`), not HDF5's private internal `H5T_t` struct (see `H5Zzfp.c:130-165`). Furthermore, the runtime `H5Z_filter_lerc` callback receives **only** `cd_values[]` (not `type_id` or `chunk_space_id`), so `set_local` must append LERC `dataType`, chunk rank/dims, `zstd_level`, and `H5Pget_fill_value` metadata to `cd_values[]` (analogous to `H5Z-PHIDELITY` `32034` / `H5Z-MANS` `32035` / `BitRound` `32032`), using endian-neutral packing for the `double max_z_error` bits.
  2. **HDF5 `4D` `NaN` restoration gap (`line 278`):** `Lerc.cpp:1507-1510` and `Lerc_c_api.h:291-293` fail with `ErrCode::NaN` on mixed `NaN`/valid pixels when `nDepth > 1` if `pUsesNoData` is unset; and even when `pUsesNoData` is set or `nDepth == 1`, LERC pushes `NaN`s into the bitmask and `lerc_decode_4D` writes **`0`** (not `NaN` or fill values) into masked-out slots (`Lerc2.cpp:609`, `Lerc_ByteStream_Specification.pdf` p. 3). Moreover, `lerc-rs` rejects `noDataValues[i] = NaN` with `ErrCode::WrongParam` (`rust/README.md:48`). Thus an HDF5 LERC filter must explicitly track fill/NaN semantics in `cd_values[]` and restore `NaN` / HDF5 fill values on decode (just as `tif_lerc.c:812-945` does).
  3. **GDAL `GTiff`/`COG` options (`lines 106, 279`):** Live `GDAL 3.13.2` `GTiff` and `COG` drivers do **not** expose `LERC_VERSION` or `ADD_COMPRESSION` as creation options (`gtiffdataset_write.cpp:6264-6329` sets `TIFFTAG_LERC_ADD_COMPRESSION` from `COMPRESS=LERC*` and `TIFFTAG_LERC_MAXZERROR` from `MAX_Z_ERROR`, never `TIFFTAG_LERC_VERSION`). Those are `libtiff` C pseudo-tags (`TIFFTAG_LERC_VERSION = 65565`, `TIFFTAG_LERC_ADD_COMPRESSION = 65566`) and GDAL `IMAGE_STRUCTURE` metadata items. Unlocking `v2.6` for GDAL/QGIS/Rasterio users therefore requires both `#if LERC_AT_LEAST_VERSION(4, 0, 0)`-guarded `LERC_VERSION_2_6 = 6` support in `libtiff/tif_lerc.c` **and** exposing a `LERC_VERSION` creation option (or auto-selecting `v2.6` for lossless float) in GDAL `GTiff`/`COG`.
- **Concrete Correction:** Update line 278 to reference `hid_t`, `set_local`-populated `cd_values[]` (dtype, chunk shape, `zstd_level`, fill-value/`NaN` flags), and decode-side mask-to-`NaN`/fill restoration; fix line 106 to separate GDAL creation options (`COMPRESS=LERC*`, `MAX_Z_ERROR`) from `libtiff` pseudo-tags / `IMAGE_STRUCTURE` metadata, and note the GDAL `GTiff`/`COG` plumbing needed on line 279.

---

#### `[P1-5]` Section 7.1 & 7.3 feasibility gaps: `PREDICTOR_ROWS_COLS` / `IEM_DeltaHuffman` cross-strip dependencies, `ZSTD_c_nbWorkers` encode-only scope, and 2D predictor vs. `BitStuffer2` (`lines 272, 274, 286`)

- **Location:** `papers/lerc/lerc-compression-paper.qmd:272, 274, 286`.
- **Evidence:**
  1. **`v7` macro-strips & `fpl_Lerc2Ext` (`line 272`):**
     - `IEM_DeltaHuffman` carries `prevVal` and vertical `(i-1, j)` dependencies across strip boundaries (`Lerc2.cpp:2521-2526`), so strip-parallel Huffman requires resetting prediction state at each strip start.
     - In `fpl_Lerc2Ext`, only `4` byte planes exist for `float32` (so at most 4-way byte-plane decode parallelism, heavily imbalanced because LSB planes often use `NO_ENCODING` while MSB/exponent planes run `Huffman`), and when `PREDICTOR_ROWS_COLS` is active (`fpl_UnitTypes.cpp:765-801`), `restoreCrossBytes` executes a **whole-tile column prefix sum followed by a row prefix sum**—preventing independent strip decoding unless the predictor itself is reset per strip.
  2. **`ZSTD_c_nbWorkers` (`line 274`):** `ZSTD_c_nbWorkers` parallelizes **compression** only; standard single-frame Zstd decompression (`ZSTD_decompress` in `tif_lerc.c:550`) is single-threaded and does not accelerate single-tile `~700 MB/s` decode without multi-frame/seekable Zstd framing.
  3. **2D intra-block predictor (`line 286`):**
     - Lorenzo (`a + b - c`) and MED (`LOCO-I`) are distinct predictors (MED clamps to `[min(a,b), max(a,b)]` on edges).
     - `BitStuffer2` encodes unsigned integers only, whereas residuals $r = q - \hat{q}$ are signed (requiring ZigZag mapping and 2D valid-mask handling instead of 1D packed `dataBuf`; `Lerc2.cpp:1769-1790`).
     - Most importantly, fixed-width `BitStuffer2` forces all 64 pixels in an `8x8` block to pay the bit width of the single largest edge residual and packs residuals across unaligned bit boundaries; closing the ratio gap to `SZ3`/`SPERR` requires variable-length entropy coding (e.g., Golomb-Rice/Huffman/ANS) or byte-aligned residual packing rather than raw fixed-width `BitStuffer2`.
- **Concrete Correction:** Add these explicit engineering caveats to Sections 7.1 and 7.3 so the `v7` and 2D-predictor proposals are implementation-sound.

---

### P2 Minor

1. **`[P2-1]` `lerc-rs` crate-level `#![deny(unsafe_code)]` vs. `v4.3.0` parity (`lines 94, 111, 288`):** `schwehr/lerc-spork/rust/src/lib.rs:17` declares `#![deny(unsafe_code)]` at crate root with `#[allow(unsafe_code)] pub mod ffi;`, while every core module (`bitmask.rs`, `bitstuffer2.rs`, `c_types.rs`, `checksum.rs`, `codec.rs`, `error.rs`, `huffman.rs`, `limits.rs`, `rle.rs`, `fpl/mod.rs`, `lerc1/mod.rs`, `lerc2/mod.rs`) enforces `#![forbid(unsafe_code)]`. Also note `lerc-rs` (`version = "4.3.0"`) matches `Esri/lerc v4.3.0` (`ranges.rs:252` returns band-0 `num_valid_pixel` rather than `v4.3.1`'s max across bands, and intentionally rejects `NaN` in `noDataValues` with `WrongParam`).
2. **`[P2-2]` `OtherLanguages/js/dist` absent in live `Esri/lerc` git tree (`line 110`):** `OtherLanguages/js/.gitignore` excludes `dist/**/*.*`; the live repository tracks `OtherLanguages/js/src/lerc-wasm.js` (and publishes built artifacts via npm `lerc`). Update the path reference from `OtherLanguages/js/dist` to `OtherLanguages/js` / npm `lerc`.
3. **`[P2-3]` `tif_lerc.c` setter name & GDAL `Warning 6` / `PREDICTOR` phrasing (`lines 117, 232, 257`):** In `libtiff/tif_lerc.c:1789`, the setter function is `LERCVSetField` (installed as `tif->tif_tagmethods.vsetfield`, not `TIFFVSetField`). On line 232, GDAL omits the `PREDICTOR` tag (`PREDICTOR` not written) rather than writing a `PREDICTOR=none` tag; on line 257, the exact `GDAL 3.13.2` warning is `PREDICTOR option is ignored for COMPRESS=LERC. Only valid for DEFLATE, LZW, LZMA or ZSTD`.
4. **`[P2-4]` `TryRaiseMaxZError` candidate list & `777` cheat code (`lines 60, 82`):** Note that `TryRaiseMaxZError()` (`Lerc2.cpp:1242-1318`) tests 9 fixed candidate step sizes (`{1, 0.5, 0.1, 0.05, 0.01, 0.005, 0.001, 0.0005, 0.0001} / 2`) whenever `dt >= DT_Float && maxZError > 0` (regardless of header version in `Encode` unless `Lerc::EncodeInternal_v5` is used), which directly interacts with `0.01`/`0.001` m decimal-quantized NOAA datasets.
5. **`[P2-5]` `RLE` worst-case bound & `float32` plane count (`lines 67, 272`):** `RLE.h:39` gives worst-case expansion `~1 + 2/32767` (~`1.00006` bits/pixel plus 4-byte `numBytesMask` and 2-byte `-32768` sentinel), slightly above `1.00000` bpp. On line 272, clarify `4` byte planes for `float32` (`8` for `float64`) when discussing byte-plane parallelism.
