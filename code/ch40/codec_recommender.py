"""Multi-axis codec recommendation and safety-warning engine for Chapter 40.

Models domain requirements across data type, dimensionality, fidelity mode,
cloud random-access pattern, channel noise / archival horizon, and target
compute hardware, returning ranked codec recommendations and explicit hazard
warnings (e.g., forbidding JPEG 4:2:0 on scientific rasters or requiring
PREDICTOR=3 on float32 GeoTIFFs).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

DtypeKind = Literal["bilevel", "uint8", "uint16", "int16", "float32", "float64", "complex64"]
FidelityMode = Literal["lossless", "error_bounded", "perceptual_hvs"]
AccessMode = Literal["sequential", "cloud_roi_2d", "nd_slice", "random_block_o1"]
HardwareTarget = Literal["cpu_scalar_simd", "gpu", "fpga_space", "archival_longterm"]


@dataclass(frozen=True)
class CodecSpecInput:
    """Engineering constraints describing a target raster or array workload."""

    dtype: DtypeKind
    ndim: int
    fidelity: FidelityMode
    access: AccessMode = "sequential"
    hardware: HardwareTarget = "cpu_scalar_simd"
    has_nodata_or_nan: bool = False
    is_categorical_or_text: bool = False
    noisy_rf_channel: bool = False


@dataclass(frozen=True)
class CodecRecommendation:
    """Ranked primary/fallback recommendation plus safety guardrails."""

    primary: str
    fallback: str
    container: str
    warnings: tuple[str, ...]
    rationale: str


def recommend_codec(spec: CodecSpecInput) -> CodecRecommendation:
    """Select ranked primary/fallback codecs and domain warnings."""
    warnings: list[str] = []

    if spec.has_nodata_or_nan:
        warnings.append(
            "Dataset contains NoData/NaN sentinels: enforce validity bitmasks or harmonic "
            "inpainting before continuous wavelet/DCT transforms to prevent coastline ringing."
        )

    if spec.is_categorical_or_text and spec.fidelity == "perceptual_hvs":
        warnings.append(
            "Never apply 4:2:0 chroma-subsampled lossy JPEG/AVIF to categorical labels, CAD, "
            "or crisp UI text; switch to 4:4:4, JXL Modular, or lossless PNG/WebP."
        )

    if spec.dtype in ("float32", "float64", "complex64") and spec.fidelity == "perceptual_hvs":
        warnings.append(
            "Never apply HVS perceptual or generative codecs to scientific floating-point or "
            "complex radar measurements; switch to lossless or strict error-bounded coding."
        )

    if spec.noisy_rf_channel:
        warnings.append(
            "Noisy channel detected: isolate tiles/frames with reset markers or UEP/FEC "
            "(RS/LDPC); do not span one unbroken LZ77/arithmetic stream across packets."
        )

    # 1. Archival 50-100+ year governance override (OAIS / LoC RFS)
    if spec.hardware == "archival_longterm":
        if spec.dtype == "bilevel":
            return CodecRecommendation(
                primary="TIFF CCITT Group 4 (ITU-T T.6)",
                fallback="Lossless JBIG2 Refinement or PNG 1-bit",
                container="TIFF / PDF/A",
                warnings=tuple(
                    warnings
                    + [
                        "Strictly prohibit lossy symbol-matching JBIG2 to prevent semantic "
                        "digit substitution (e.g., 6 <-> 8)."
                    ]
                ),
                rationale="Long-term document preservation requires open bit-exact bi-level standards.",
            )
        if spec.dtype in ("float32", "float64") and spec.ndim >= 3:
            return CodecRecommendation(
                primary="HDF5 / NetCDF-4 (DEFLATE or libaec SZIP)",
                fallback="Zarr v3 (DEFLATE / Zstd) with CF metadata",
                container="HDF5 / NetCDF-4 (CF-1.x)",
                warnings=tuple(warnings),
                rationale="Open self-describing scientific container favored by LoC RFS / OAIS.",
            )
        return CodecRecommendation(
            primary="GeoTIFF / TIFF (DEFLATE or NONE) or PNG / JP2K 5/3 Lossless",
            fallback="FITS RICE_1 (astronomy) or DICOM JPEG-LS (medical)",
            container="TIFF / GeoTIFF / PNG",
            warnings=tuple(
                warnings
                + [
                    "Avoid proprietary vendor SDKs (ECW, MrSID) for multi-decade archival masters."
                ]
            ),
            rationale="Open normative standards maximize multi-decade independent decodability.",
        )

    # 2. Spaceborne / FPGA telemetry target
    if spec.hardware == "fpga_space":
        if spec.ndim >= 3 and spec.dtype in ("uint16", "int16"):
            return CodecRecommendation(
                primary="CCSDS 123.0-B-2 (Lossless or Near-Lossless m_z <= floor(r_z |s| / 2^D))",
                fallback="CCSDS 121.0-B-3 (libaec) + spectral DPCM",
                container="CCSDS Space Packet / Raw Telemetry",
                warnings=tuple(warnings),
                rationale="Low-SRAM causal spectral predictor designed for space-grade FPGAs.",
            )
        return CodecRecommendation(
            primary="CCSDS 121.0-B-3 (Adaptive Golomb-Rice / libaec)",
            fallback="CCSDS 122.0-B-2 (2D DWT) or BAQ/FDBAQ (raw SAR echoes)",
            container="CCSDS Space Packet",
            warnings=tuple(warnings),
            rationale="Deterministic integer arithmetic and tight BRAM budget fit radiation-hard FPGAs.",
        )

    # 3. Bi-level rasters
    if spec.dtype == "bilevel":
        return CodecRecommendation(
            primary="TIFF CCITT Group 4 (T.6) or PNG 1-bit",
            fallback="WebP Lossless (VP8L) or Lossless JBIG2 Refinement",
            container="TIFF / PNG",
            warnings=tuple(warnings),
            rationale="2D run-length / backward-reference prediction eliminates white-space overhead.",
        )

    # 4. O(1) random block access in memory / GPU PDE arrays
    if spec.access == "random_block_o1" and spec.dtype in ("float32", "float64"):
        return CodecRecommendation(
            primary="ZFP Fixed-Rate Mode (4^d blocks)",
            fallback="ZFP Fixed-Accuracy Mode or Blosc2 (BITSHUFFLE + LZ4)",
            container="Raw / HDF5 / Zarr v3",
            warnings=tuple(warnings),
            rationale="Deterministic byte offset per 4^d block enables O(1) GPU/PDE random reads.",
        )

    # 5. Error-bounded scientific compression
    if spec.fidelity == "error_bounded":
        if spec.ndim <= 2 and spec.access in ("sequential", "cloud_roi_2d"):
            return CodecRecommendation(
                primary="LERC / LERC_ZSTD (MaxZError + built-in validity bitmask)",
                fallback="GeoTIFF PREDICTOR=3 + ZSTD (with DISCARD_LSB if precision allows)",
                container="COG (OGC 21-026)" if spec.access == "cloud_roi_2d" else "GeoTIFF / Zarr",
                warnings=tuple(
                    warnings
                    + [
                        "Compute header min/max bounds over post-quantization decoded pixels "
                        "to keep compressed-domain threshold pruning exact."
                    ]
                ),
                rationale="Guarantees strict L_inf <= MaxZError while preserving NoData masks natively.",
            )
        return CodecRecommendation(
            primary="SZ3 (or MGARD-QoI for derived physical invariants)",
            fallback="ZFP Fixed-Accuracy or SPERR (3D SPECK)",
            container="Zarr v3 (Sharded)" if spec.access == "nd_slice" else "HDF5 / ADIOS2",
            warnings=tuple(warnings),
            rationale="Exploits 3D/4D smoothness and PDE/QoI error bounds at 10x-100x reduction.",
        )

    # 6. Perceptual HVS photography / web / cloud browsing
    if spec.fidelity == "perceptual_hvs":
        if spec.access == "cloud_roi_2d":
            return CodecRecommendation(
                primary="HTJ2K (ISO/IEC 15444-15, RPCL + PLT/TLM)",
                fallback="COG with JPEG-XL / JPEG / WebP tiles + overviews",
                container="JP2 / JPH / COG (OGC 21-026)",
                warnings=tuple(warnings),
                rationale="Single codestream progressive resolution & HTTP range crops without extra pyramids.",
            )
        return CodecRecommendation(
            primary="JPEG XL (VarDCT XYB) or AVIF (10-bit 4:2:0 / 4:4:4)",
            fallback="Progressive JPEG-1 (mozjpeg trellis quantization)",
            container="JXL / AVIF / JPEG",
            warnings=tuple(warnings),
            rationale="Superior perceptual efficiency with wide-gamut/HDR and lossless JPEG-1 transcoding.",
        )

    # 7. Lossless floating-point or multi-band arrays
    if spec.dtype in ("float32", "float64", "complex64"):
        if spec.access == "cloud_roi_2d":
            warnings.append(
                "Enable TIFF PREDICTOR=3 (floating-point byte shuffle) with ZSTD in GeoTIFF/COG; "
                "raw unshuffled DEFLATE/ZSTD stalls on IEEE-754 mantissa noise."
            )
            return CodecRecommendation(
                primary="COG (PREDICTOR=3 + ZSTD) or Zarr v3 (Pcodec)",
                fallback="LERC (MaxZError=0 lossless mode) + ZSTD",
                container="COG (OGC 21-026) / Zarr v3",
                warnings=tuple(warnings),
                rationale="Byte-plane shuffling or Pcodec removes IEEE-754 exponent/mantissa noise drag.",
            )
        return CodecRecommendation(
            primary="Pcodec (pco) or Blosc2 (BITSHUFFLE + Zstd)",
            fallback="ALP (decimal floats) or ZFP lossless (reversible mode)",
            container="Zarr v3 (Sharded)" if spec.access == "nd_slice" else "Zarr / HDF5",
            warnings=tuple(warnings),
            rationale="Vectorized binned tANS / bit-shuffle reaches fast SIMD/GPU speeds on floats.",
        )

    # 8. Lossless 8-bit / 16-bit integer rasters
    if spec.access == "cloud_roi_2d":
        return CodecRecommendation(
            primary="COG (PREDICTOR=2 + ZSTD) or HTJ2K 5/3 Lossless (RPCL)",
            fallback="COG (PREDICTOR=2 + DEFLATE) for strict legacy reader parity",
            container="COG (OGC 21-026)",
            warnings=tuple(warnings),
            rationale="Horizontal differencing cuts integer raster entropy cleanly before Zstd/DEFLATE.",
        )

    if spec.hardware == "gpu":
        return CodecRecommendation(
            primary="Zarr v3 Sharded + nvCOMP Parallel LZ4 / Bitcomp",
            fallback="HTJ2K (FBCOT parallel codeblocks) or QOI (ultra-simple decode)",
            container="Zarr v3 / KTX2 / JPH",
            warnings=tuple(warnings),
            rationale="Independent small chunks prevent GPU warp divergence during entropy decoding.",
        )

    return CodecRecommendation(
        primary="JPEG XL Modular or PNG / WebP Lossless (VP8L)",
        fallback="JPEG-LS Lossless (16-bit medical/EO) or QOI (fast RGB/RGBA)",
        container="JXL / PNG / TIFF",
        warnings=tuple(warnings),
        rationale="2D spatial predictors (MED/CALIC/Paeth) + entropy coding maximize integer lossless ratio.",
    )


def main() -> None:
    scenarios = [
        ("Coastal Float32 DEM (bounded 0.05m + NoData)", CodecSpecInput(dtype="float32", ndim=2, fidelity="error_bounded", access="cloud_roi_2d", has_nodata_or_nan=True)),
        ("4D Climate Array (Zarr cloud slice, lossless float32)", CodecSpecInput(dtype="float32", ndim=4, fidelity="lossless", access="nd_slice")),
        ("UI Map Labels mistakenly marked perceptual", CodecSpecInput(dtype="uint8", ndim=2, fidelity="perceptual_hvs", is_categorical_or_text=True)),
        ("100-Year Archival Document Scan (bilevel)", CodecSpecInput(dtype="bilevel", ndim=2, fidelity="lossless", hardware="archival_longterm")),
    ]
    for label, spec in scenarios:
        rec = recommend_codec(spec)
        print(f"[{label}] -> Primary: {rec.primary} | Container: {rec.container}")
        for w in rec.warnings:
            print(f"   WARN: {w}")


if __name__ == "__main__":
    main()
