"""Operational probes: random access, corruption resilience, forensics, and cross-language speed."""

from bench.probes.corruption import (
    CorruptionResult,
    compute_recovery_metrics,
    decode_in_subprocess,
    inject_bitflip,
    inject_dropped_blocks,
    inject_dropped_directory_chunks,
    inject_prefix_truncation,
    run_fault_suite,
)
from bench.probes.forensics import (
    detect_double_jpeg,
    detect_mantissa_truncation,
    detect_quantization_comb,
    estimate_jpeg_quality,
    extract_jpeg_qtables,
)
from bench.probes.lang_compare import (
    LangCompareResult,
    make_test_payload,
    run_lang_compare,
    write_lang_comparison_parquet,
)
from bench.probes.random_access import (
    RandomAccessResult,
    RangeCountingHTTPServer,
    RangeRequestTracker,
    probe_adapter_random_access,
    probe_geotiff_vsicurl,
    probe_hdf5_subset,
    probe_zarr_subset,
    serve_range_directory,
    standard_3d_queries,
)

__all__ = [
    "CorruptionResult",
    "LangCompareResult",
    "RandomAccessResult",
    "RangeCountingHTTPServer",
    "RangeRequestTracker",
    "compute_recovery_metrics",
    "decode_in_subprocess",
    "detect_double_jpeg",
    "detect_mantissa_truncation",
    "detect_quantization_comb",
    "estimate_jpeg_quality",
    "extract_jpeg_qtables",
    "inject_bitflip",
    "inject_dropped_blocks",
    "inject_dropped_directory_chunks",
    "inject_prefix_truncation",
    "make_test_payload",
    "probe_adapter_random_access",
    "probe_geotiff_vsicurl",
    "probe_hdf5_subset",
    "probe_zarr_subset",
    "run_fault_suite",
    "run_lang_compare",
    "serve_range_directory",
    "standard_3d_queries",
    "write_lang_comparison_parquet",
]
