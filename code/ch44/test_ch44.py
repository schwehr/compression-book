"""Deterministic unit tests for Chapter 44 compressed-domain computing demo."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_SCRIPT = Path(__file__).with_name("compressed_domain_demo.py")
_SPEC = importlib.util.spec_from_file_location("compressed_domain_demo", _SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MOD
_SPEC.loader.exec_module(_MOD)


def test_header_pruned_threshold_query_is_exact_and_skips_bytes() -> None:
    dem = _MOD.make_synthetic_dem(128)
    stream = _MOD.encode_tiled_blocks(dem, tile_size=16)
    stats = _MOD.count_exceeding_compressed_domain(stream, threshold=800.0)
    assert stats.count_exceeding_compressed_domain == stats.count_exceeding_full_decode
    assert stats.pruned_below_tiles + stats.pruned_above_tiles > 0
    assert stats.decoded_boundary_tiles < stats.total_tiles
    assert stats.bytes_read_pruned < 0.35 * stats.bytes_read_full


def test_dct_dc_mean_matches_spatial_mean() -> None:
    dem = _MOD.make_synthetic_dem(128)
    max_diff = _MOD.dct_dc_mean_equivalence(dem, tile_size=16)
    assert max_diff < 1e-4
