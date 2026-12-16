# Research Dossier 1.23: Implementation Languages & Ecosystems for Compression Libraries

**Dossier ID:** 1.23
**Status:** Draft v1.0 (Phase 1 Primary-Source Dossier)
**Target Chapters & Appendices:** Ch 28 (*Programming Languages for Compression Libraries — C, C++, Rust, Assembly, and Beyond*), Ch 32 (*CPU Microarchitecture, SIMD, and ISA Offloads*), Ch 36 (*Security Vulnerabilities, Parsers, and Decompression Bombs*), Appendix B

---

## 1. Scope & Chapters Fed

This dossier catalogs primary upstream repositories, compiler/ABI contracts, SIMD/memory-safety tradeoffs, and cross-language benchmarks across **13 language and hardware-description tiers**:

1. **C** (`zlib`, `libdeflate`, `libtiff`, `libpng`, `libjpeg-turbo`, `zstd`, `lz4`, `libaec`, `OpenJPEG`, `c-blosc2`, `zfp`)
2. **C++** (`GDAL`, `LERC`, `OpenJPH`, `SZ3`, `MGARD`, `SPERR`, `OpenEXR`, `OpenVDB`, `Kakadu`, `libjxl` + Google `Highway`)
3. **Rust** (`image-rs`, `zune-jpeg`, `jxl-oxide`, `pcodec`, `rav1e`, `zlib-rs`, `zarrs`, `flate2-rs`)
4. **Assembly (`x86-64` AVX2/AVX-512, `ARM64` NEON/SVE, `RISC-V` RVV)** (`dav1d`, `libjpeg-turbo`, `x264`, `x265`, `SVT-AV1`, Intel `ISA-L`)
5. **Wuffs** (`google/wuffs` compile-time memory-safe zero-overhead parser language)
6. **Fortran** (`ecCodes` Fortran bindings, `netcdf-fortran`, column-major HPC I/O)
7. **Go** (`klauspost/compress` + Plan 9 Go assembly, GC vs. CGo FFI overhead)
8. **Java / JVM** (`NetCDF-Java`, `OME Bio-Formats`, `zstd-jni`, OpenJDK Panama Vector API JEP 338+)
9. **C# / .NET** (`SixLabors.ImageSharp`, `System.IO.Compression`, `Span<T>`, `System.Runtime.Intrinsics`)
10. **Python / Cython / Numba / Julia** (`numcodecs`, `imagecodecs`, `hdf5plugin`, `PyO3`, `Cython`, `Numba`, `TranscodingStreams.jl`, `CodecZlib.jl`, `Blosc.jl`)
11. **JavaScript / TypeScript / WebAssembly** (`geotiff.js`, `Esri/lerc` JS/Wasm, `OpenJPH` Wasm, WebAssembly 2.0 SIMD)
12. **GPU Kernel Languages (`CUDA` / `HIP` / `OpenCL` / `WGSL`)** (`NVIDIA nvCOMP`, `cuSZ`, `ROCm hipCOMP-core`, W3C `WGSL`)
13. **Hardware Description & HLS Languages (`Verilog` / `SystemVerilog` / `VHDL` / `HLS`)** (AMD/Xilinx `Vitis_Libraries` `data_compression` HLS, ESA `SHyLoC` VHDL CCSDS cores)

---

## 2. Key Questions

1. **The C ABI Lingua Franca vs. Memory-Safety CVEs:** Why do virtually all OS-level, Python, R, and GIS compression stacks expose C ABIs (`zlib`, `libtiff`, `zstd`, `libaec`), and what is the security cost in C/C++ buffer/integer overflows (`CVE-2023-4863`, `CVE-2022-3970`, `CVE-2024-11403`)?
2. **Rust vs. Wuffs vs. C/Assembly:** Can `Rust` (`zlib-rs`, `zune-jpeg`, `pcodec`, `rav1e`) and `Wuffs` (compile-time proof-carrying C translation) match C/Assembly throughput without sacrificing memory safety, and where do Rust codecs still drop into `unsafe` SIMD intrinsics or assembly (`rav1e` asm)?
3. **Why Hand-Written Assembly Persists:** Why do modern decoders (`dav1d`, `libjpeg-turbo`, `ISA-L`, `x264`/`x265`, `SVT-AV1`) still maintain tens of thousands of lines of `NASM`/GAS/ARM64/RVV assembly alongside C/C++ intrinsics?
4. **Managed Runtimes (Go, JVM, .NET) & GC Pressure:** How do `klauspost/compress` (Go + Plan 9 asm), `ImageSharp` (`Span<T>` + `System.Runtime.Intrinsics`), and JVM (`zstd-jni` JNI bridge vs. OpenJDK Vector API) balance native FFI overhead, bounds checks, and garbage collection pauses?
5. **The Two-Language & Browser Layers:** How do Python (`imagecodecs`, `numcodecs`, `Cython`, `PyO3`), Julia (`CodecZlib.jl`, `Blosc.jl`), and Browser/Wasm (`geotiff.js`, `lerc`, `OpenJPH` Wasm + WebAssembly 2.0 128-bit SIMD) bridge high-level array ergonomics to native kernels?

---

## 3. Primary Sources Catalog

### 3.1 C Libraries (ABI Standard & Core Codecs)
1. **`zlib` (`madler/zlib`):** Canonical DEFLATE C reference library — [github.com/madler/zlib](https://github.com/madler/zlib).
2. **`libdeflate` (`ebiggers/libdeflate`):** Whole-buffer C + SIMD DEFLATE/zlib/gzip implementation — [github.com/ebiggers/libdeflate](https://github.com/ebiggers/libdeflate).
3. **`libtiff` (`gitlab.com/libtiff/libtiff`):** Reference C TIFF/BigTIFF library — [gitlab.com/libtiff/libtiff](https://gitlab.com/libtiff/libtiff).
4. **`libpng` (`pnggroup/libpng`):** Reference C PNG library — [github.com/pnggroup/libpng](https://github.com/pnggroup/libpng).
5. **`libjpeg-turbo`:** C + NASM/GAS SIMD baseline JPEG library — [github.com/libjpeg-turbo/libjpeg-turbo](https://github.com/libjpeg-turbo/libjpeg-turbo).
6. **`Zstandard` (`meta/zstd`):** Reference C + assembly Zstd library (RFC 8878) — [github.com/meta/zstd](https://github.com/meta/zstd).
7. **`LZ4` (`lz4/lz4`):** Reference C LZ4 high-speed codec — [github.com/lz4/lz4](https://github.com/lz4/lz4).
8. **`libaec` (`Deutsches-Klimarechenzentrum/libaec`):** C Adaptive Entropy Coding (CCSDS 121.0 / SZIP drop-in) — [github.com/Deutsches-Klimarechenzentrum/libaec](https://github.com/Deutsches-Klimarechenzentrum/libaec).
9. **`OpenJPEG` (`uclouvain/openjpeg`):** Reference C JPEG 2000 Part 1/2 library — [github.com/uclouvain/openjpeg](https://github.com/uclouvain/openjpeg).
10. **`c-blosc2` (`Blosc/c-blosc2`):** C cache-blocked chunked numerical container/codec — [github.com/Blosc/c-blosc2](https://github.com/Blosc/c-blosc2).
11. **`ZFP` (`llnl/zfp`):** C (with C++/Python/CUDA bindings) fixed-rate/precision/accuracy floating-point compressor — [github.com/llnl/zfp](https://github.com/llnl/zfp).

### 3.2 C++ Libraries (Templates, Portable SIMD & Proprietary Ecosystems)
12. **`GDAL` (`OSGeo/gdal`):** C++ geospatial raster/vector translator unifying GTiff, COG, LERC, JP2K, HDF5, NetCDF, Zarr — [github.com/OSGeo/gdal](https://github.com/OSGeo/gdal).
13. **`Esri LERC` (`Esri/lerc`):** C++ Limited Error Raster Compression library (with C API & JS/Python wrappers) — [github.com/Esri/lerc](https://github.com/Esri/lerc).
14. **`OpenJPH` (`aous72/OpenJPH`):** C++ High-Throughput JPEG 2000 (HTJ2K) with AVX2/AVX-512/NEON/Wasm SIMD — [github.com/aous72/OpenJPH](https://github.com/aous72/OpenJPH).
15. **`SZ3` (`szcompressor/SZ3`):** C++ templated modular error-bounded scientific compressor — [github.com/szcompressor/SZ3](https://github.com/szcompressor/SZ3).
16. **`MGARD` (`CODARcode/MGARD`):** C++ multigrid adaptive data reduction library — [github.com/CODARcode/MGARD](https://github.com/CODARcode/MGARD).
17. **`SPERR` (`NCAR/SPERR`):** C++ 2D/3D SPECK wavelet scientific floating-point compressor — [github.com/NCAR/SPERR](https://github.com/NCAR/SPERR).
18. **`OpenEXR` (`AcademySoftwareFoundation/openexr`):** C++ HDR VFX image library (`PIZ`, `PXR24`, `B44`, `DWAA`/`DWAB`) — [github.com/AcademySoftwareFoundation/openexr](https://github.com/AcademySoftwareFoundation/openexr).
19. **`OpenVDB` (`AcademySoftwareFoundation/openvdb`):** C++ sparse voxel $B^+$ tree library — [github.com/AcademySoftwareFoundation/openvdb](https://github.com/AcademySoftwareFoundation/openvdb).
20. **`libjxl` (`libjxl/libjxl`) & Google `Highway` (`google/highway`):** C++ JPEG XL reference codec and portable runtime-dispatched SIMD library — [github.com/libjxl/libjxl](https://github.com/libjxl/libjxl) and [github.com/google/highway](https://github.com/google/highway).
21. **`Kakadu` (`kakadusoftware.com`):** Proprietary C++ commercial JPEG 2000 / HTJ2K toolkit — [kakadusoftware.com](https://kakadusoftware.com/).

### 3.3 Rust Codecs & Bridges
22. **`image-rs` (`image-rs/image`):** Pure-Rust image decoding/encoding ecosystem — [github.com/image-rs/image](https://github.com/image-rs/image).
23. **`zune-image` / `zune-jpeg` (`etemesi254/zune-image`):** High-speed Rust JPEG/image decoders with explicit SIMD intrinsics — [github.com/etemesi254/zune-image](https://github.com/etemesi254/zune-image).
24. **`jxl-oxide` (`tirr-c/jxl-oxide`):** Pure-Rust JPEG XL decoder — [github.com/tirr-c/jxl-oxide](https://github.com/tirr-c/jxl-oxide).
25. **`pcodec` (`pcodec/pcodec`):** Pure-Rust numerical entropy compressor (`pco`) with C-ABI & Python bindings — [github.com/pcodec/pcodec](https://github.com/pcodec/pcodec).
26. **`rav1e` (`xiph/rav1e`):** Rust AV1 encoder (combining safe Rust control with assembly hot paths) — [github.com/xiph/rav1e](https://github.com/xiph/rav1e).
27. **`zlib-rs` (`trifectatechfoundation/zlib-rs`) & `flate2-rs` (`rust-lang/flate2-rs`):** Memory-safe Rust `zlib` implementation and Rust DEFLATE wrapper — [github.com/trifectatechfoundation/zlib-rs](https://github.com/trifectatechfoundation/zlib-rs) and [github.com/rust-lang/flate2-rs](https://github.com/rust-lang/flate2-rs).
28. **`zarrs` (`zarrs/zarrs`):** Rust Zarr v3 (including `sharding_indexed`) implementation — [github.com/zarrs/zarrs](https://github.com/zarrs/zarrs).
29. **`PyO3` (`PyO3/pyo3`):** Rust-to-Python zero-copy FFI bindings — [github.com/PyO3/pyo3](https://github.com/PyO3/pyo3).

### 3.4 Hand-Tuned Assembly (`x86-64`, `ARM64`, `RISC-V RVV`) & `Wuffs`
30. **`dav1d` (`videolan/dav1d`):** C + hand-written x86-64 AVX2/AVX-512, ARM64 NEON, and RISC-V RVV AV1 decoder — [github.com/videolan/dav1d](https://github.com/videolan/dav1d).
31. **`SVT-AV1` (`AOMediaCodec/SVT-AV1`):** C + NASM/intrinsic AV1 encoder — [gitlab.com/AOMediaCodec/SVT-AV1](https://gitlab.com/AOMediaCodec/SVT-AV1).
32. **`x264` (`mirror/x264`) & `x265` (`Multicorewareinc/x265`):** Canonical H.264/HEVC encoders with extensive assembly kernels — [github.com/mirror/x264](https://github.com/mirror/x264) and [github.com/Multicorewareinc/x265](https://github.com/Multicorewareinc/x265).
33. **Intel `ISA-L` (`intel/isa-l`):** C + NASM/GAS x86 AVX2/AVX-512, ARM64, and RISC-V RVV 1.0 storage/compression kernels — [github.com/intel/isa-l](https://github.com/intel/isa-l).
34. **Google `Wuffs` (`google/wuffs`):** Compile-time bounds- and overflow-proven parser language compiling to dependency-free C/C++ — [github.com/google/wuffs](https://github.com/google/wuffs).

### 3.5 Fortran, Go, Java/JVM & C#/.NET
35. **Fortran (`ecCodes` & `netcdf-fortran`):** WMO GRIB2/BUFR and NetCDF Fortran interfaces for column-major NWP/climate models — [github.com/ecmwf/eccodes](https://github.com/ecmwf/eccodes) and [github.com/Unidata/netcdf-fortran](https://github.com/Unidata/netcdf-fortran).
36. **Go (`klauspost/compress`):** Pure-Go + Plan 9 assembly DEFLATE, Zstd, Snappy, LZ4 suite avoiding CGo overhead — [github.com/klauspost/compress](https://github.com/klauspost/compress).
37. **Java / JVM (`NetCDF-Java`, `OME Bio-Formats`, `zstd-jni`, OpenJDK Vector API):** Pure-JVM scientific/WSI readers, JNI Zstd wrapper, and JEP 338 / JEP 508 (JDK 25) Vector API — [github.com/Unidata/netcdf-java](https://github.com/Unidata/netcdf-java), [github.com/ome/bioformats](https://github.com/ome/bioformats), [github.com/luben/zstd-jni](https://github.com/luben/zstd-jni), [OpenJDK JEP 338](https://openjdk.org/jeps/338), and [OpenJDK JEP 508](https://openjdk.org/jeps/508).
38. **C# / .NET (`SixLabors.ImageSharp` & `.NET Intrinsics/Compression`):** Managed `Span<T>` + hardware-intrinsic image codecs — [github.com/SixLabors/ImageSharp](https://github.com/SixLabors/ImageSharp), [.NET `System.IO.Compression`](https://learn.microsoft.com/en-us/dotnet/api/system.io.compression), and [.NET `System.Runtime.Intrinsics`](https://learn.microsoft.com/en-us/dotnet/api/system.runtime.intrinsics).

### 3.6 Python/Julia, JS/Wasm, GPU Kernels & HDLs/HLS
39. **Python & Julia Wrappers (`imagecodecs`, `numcodecs`, `hdf5plugin`, `Cython`, `Numba`, `JuliaIO`):** Native C/C++/Rust codecs exposed via Cython/CFFI/PyO3 and Julia `TranscodingStreams` — [github.com/cgohlke/imagecodecs](https://github.com/cgohlke/imagecodecs), [github.com/zarr-developers/numcodecs](https://github.com/zarr-developers/numcodecs), [github.com/silx-kit/hdf5plugin](https://github.com/silx-kit/hdf5plugin), [github.com/cython/cython](https://github.com/cython/cython), [github.com/numba/numba](https://github.com/numba/numba), [github.com/JuliaIO/TranscodingStreams.jl](https://github.com/JuliaIO/TranscodingStreams.jl), [github.com/JuliaIO/CodecZlib.jl](https://github.com/JuliaIO/CodecZlib.jl), and [github.com/JuliaIO/Blosc.jl](https://github.com/JuliaIO/Blosc.jl).
40. **JavaScript / TypeScript / WebAssembly:** Browser COG/LERC/HTJ2K decoders (`geotiff.js`, `Esri/lerc` JS/Wasm, `openjphjs`) and W3C WebAssembly 2.0 128-bit SIMD — [github.com/geotiffjs/geotiff.js](https://github.com/geotiffjs/geotiff.js), [Esri/lerc JS/Wasm](https://github.com/Esri/lerc/tree/master/OtherLanguages/js), [chafey/openjphjs](https://github.com/chafey/openjphjs), and [W3C WebAssembly Core 2.0](https://www.w3.org/TR/wasm-core-2/).
41. **GPU Kernels (`CUDA` / `HIP` / `WGSL`):** NVIDIA `nvCOMP` & `cuSZ`, AMD `ROCm/hipCOMP-core`, and W3C WebGPU Shading Language — [github.com/NVIDIA/nvcomp](https://github.com/NVIDIA/nvcomp), [github.com/szcompressor/cuSZ](https://github.com/szcompressor/cuSZ), [github.com/ROCm/hipCOMP-core](https://github.com/ROCm/hipCOMP-core), and [W3C WGSL Spec](https://www.w3.org/TR/WGSL/).
42. **RTL & HLS (`Vitis_Libraries`, `SHyLoC 2.0`):** C++ HLS compression kernels (LZ4/Snappy/Gzip/Zstd) and spaceborne VHDL CCSDS IP cores — [github.com/Xilinx/Vitis_Libraries](https://github.com/Xilinx/Vitis_Libraries) and [SHyLoC 2.0 (IEEE Access DOI 10.1109/ACCESS.2020.2980767)](https://doi.org/10.1109/ACCESS.2020.2980767).

---

## 4. Exact Technical Data & Cross-Language Comparison Matrix

| Language / Tier | Representative Libraries | Memory Safety | SIMD / Vector Mechanism | FFI / ABI & Distribution Friction | Primary Compression Tradeoff |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **C (C99/C11)** | `zlib`, `libdeflate`, `libtiff`, `zstd`, `libaec`, `OpenJPEG`, `c-blosc2` | Manual (prone to OOB/int-overflow CVEs) | Compiler intrinsics (`immintrin.h`, `arm_neon.h`) or `.S` asm | **Universal C ABI** (zero-friction `ctypes`/`cffi`/JNI/CGo/Wasm) | Lowest runtime footprint & universal ABI; highest parser CVE burden |
| **C++ (C++17/20)** | `GDAL`, `LERC`, `OpenJPH`, `SZ3`, `MGARD`, `SPERR`, `libjxl` | Manual / RAII (still CVE-prone on raw spans) | Templates + `Google Highway` dynamic dispatch | C++ ABI fragile across compilers → public headers wrap in `extern "C"` | Ideal for multi-dtype `float32`/`float64`/`int16` generic algorithms (`SZ3`, `SPERR`); heavy compile times |
| **Rust** | `zlib-rs`, `zune-jpeg`, `jxl-oxide`, `pcodec`, `rav1e`, `zarrs` | Safe by default (bounds-checked; explicit `unsafe` blocks for SIMD) | `std::arch` intrinsics, portable SIMD, or linked asm (`rav1e`) | Clean `extern "C"` (`cbindgen`) & `PyO3` wheels (`pcodec`) | Eliminates whole CVE classes while matching C speed; `unsafe` SIMD auditing still needed |
| **Assembly (`x86`/`ARM`/`RVV`)** | `dav1d`, `libjpeg-turbo`, `x264`/`x265`, `ISA-L` | Unsafe (manual register/pointer discipline) | Direct `AVX2`/`AVX-512`/`NEON`/`RVV` register scheduling | Linked inside C/Rust libraries via `.asm`/`.S` | Maximum throughput & zero compiler register-spill surprises; high multi-ISA maintenance cost |
| **Wuffs** | `google/wuffs` (PNG, GIF, DEFLATE, JPEG) | **Compile-time proven** (zero UB, zero OOB) | Explicit bounded slice ops + optional SIMD | Transpiles to single-file C/C++ (zero new runtime dep) | Zero-overhead memory-safe parsing drop-in for C/C++; restricted language expressiveness (parsers only) |
| **Fortran** | `ecCodes`, `netcdf-fortran` | Bounds-checked in debug (`-fcheck=bounds`) | Auto-vectorization; column-major loops | Links to C `libeccodes` / `libnetcdf` | Column-major `(i, j, k)` ordering clashes with row-major C/Python `(k, j, i)` chunk shapes if transposed carelessly |
| **Go** | `klauspost/compress` | Memory-safe + GC | Plan 9 Go assembly (`avx2`/`bmi2`) | Pure-Go fast; CGo FFI adds per-call scheduling cost | High pure-Go server throughput (`S3`/HTTP) without C CVEs; GC pauses on huge reusable scratch buffers if not pooled (`sync.Pool`) |
| **Java / JVM** | `NetCDF-Java`, `Bio-Formats`, `zstd-jni` | Memory-safe + GC | OpenJDK Panama Vector API (`JEP 338` / `JEP 508` JDK 25) or JNI C libs | Pure-JVM zero deploy friction vs. JNI native `.so` packaging | Bounds checks & lack of unsigned primitives (`uint8`/`uint16` sign-extension traps) slow tight bit-loops without Vector API / JNI |
| **C# / .NET** | `SixLabors.ImageSharp`, `System.IO.Compression` | Memory-safe (`Span<T>`) + GC | `System.Runtime.Intrinsics` (`Avx2`/`AdvSimd`) | Clean NuGet managed deployment | `Span<T>` eliminates slice allocations; matches native C closely on vectorized pixel loops |
| **Python / Cython / Numba / Julia** | `imagecodecs`, `numcodecs`, `Cython`, `CodecZlib.jl` | Memory-safe host | Delegates hot loops to C/C++/Rust/LLVM | `NumPy` buffer protocol (`Py_buffer`) enables zero-copy views | Pure Python `QOI`-like/`rle_delta` loops measure `59x–280x` slower (`4.8–6.6 MB/s` vs. `378–1,357 MB/s` C/Rust in Phase 3 `lang_comparison.parquet`); use only as orchestrator over native `imagecodecs`/`zarr` buffers |
| **JS / TS / Wasm** | `geotiff.js`, `Esri/lerc` JS/Wasm, `openjphjs` | Sandboxed linear memory | WebAssembly 2.0 128-bit SIMD (`v128`) | Zero-install browser execution via Emscripten / `wasm-bindgen` | Sandboxed untrusted decoding in browser; 4 GB 32-bit Wasm linear memory limit (`wasm32`) restricts giant cubes |
| **CUDA / HIP / WGSL** | `nvCOMP`, `cuSZ`, `hipCOMP-core`, `WGSL` | Manual GPU pointer bounds | SIMT warps / wavefronts / compute workgroups | Host-device PCIe copy + driver runtime | Highest parallel bandwidth; bit-serial Huffman/LZ77 suffers warp divergence |
| **Verilog / SV / VHDL / HLS** | `Vitis_Libraries`, `SHyLoC 2.0` | Static hardware registers/BRAM | Cycle-pipelined spatial/temporal parallelism | Synthesizes to FPGA bitstream or ASIC GDSII | Lowest `pJ/pixel` & deterministic latency; longest verification cycle |

*(Note: Local Phase 0.2 toolchain audit in `LEDGER.md` confirmed `gcc 15.2.0`, `clang 21.1.8`, `rustc 1.96.1`, `go 1.27.4`, `node v24.22.1`, `gfortran 15.2.0` installed on host, while `nasm`, `wasmtime`, `wuffs`, `dotnet`, `nvidia-smi` are absent — guiding Phase 2 `bench/probes/lang_compare.py` scope.)*

---

## 5. Reconciled Verification Notes

1. **Measured Python vs. C/Rust slowdown (`bench/results/lang_comparison.parquet`):** Measured directly in Phase 3 (`Chapter 28`): pure CPython (`Python 3.13.18`) encodes `qoi_like` at `6.45 MB/s` vs. C (`378.1 MB/s`, `59x`) and `rle_delta` at `4.84 MB/s` vs. Rust (`1,356.6 MB/s`, `280x`) / C+AVX2 (`1,242.8 MB/s`, `257x`).
2. **OpenJDK Vector API JEP status:** `JEP 508` (Vector API Tenth Incubator, JDK 25) confirmed current in `Chapter 28`.
3. **Memory-safe `Wuffs` and `zlib-rs` primary benchmarks:** Linked directly to upstream suites ([`google/wuffs`](https://github.com/google/wuffs) and [`trifectatechfoundation/zlib-rs`](https://github.com/trifectatechfoundation/zlib-rs)) in `Chapter 27` & `Chapter 28`.

---

## 6. Candidate Figures & Worked Examples

1. **Figure 28.1 — Throughput vs. Memory-Safety Class (`SVG`):** Scatter/bar chart from Phase 3 `lang_comparison.parquet` comparing C (`libdeflate`/`zlib`), C++ (`OpenJPH`), Rust (`zlib-rs`/`zune-jpeg`), Assembly-tuned (`libjpeg-turbo`/`ISA-L`), Go (`klauspost/compress`), Node/Wasm, and pure Python on identical `example_grid` tiles.
2. **Figure 28.2 — The Compression Language Stack (`SVG`):** Layered architectural diagram showing how Python/Julia/JS data science APIs sit atop C-ABI / `PyO3` / `Cython` / `Wasm` bridges calling C/C++/Rust/Assembly/GPU/FPGA kernels, and showing where CVE vs. safety boundaries fall.
3. **Worked Example 28.1 — Implementing `QOI` in Python vs. C vs. Rust vs. Wasm:** Side-by-side 40-line kernel implementation illustrating pointer arithmetic (`C`), bounds-checked slices (`Rust`), and `PyO3`/WebAssembly compilation, highlighting why `QOI` (`~300 LOC`) is an ideal cross-language probe.
