"""Unit tests for Chapter 27 complexity & dependency census demo."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from complexity_census_demo import analyze_clean_room_qoi_c, run_complexity_census


def test_clean_room_qoi_c_and_census() -> None:
    qoi_row = analyze_clean_room_qoi_c()
    assert qoi_row.nloc < 60
    assert qoi_row.function_count == 1
    assert qoi_row.ccn_max >= 8

    census = run_complexity_census()
    assert len(census["sources"]) >= 4
    by_ext = {b["extension"]: b for b in census["binaries"]}
    assert any(k.startswith("_qoi") for k in by_ext)
    assert any(k.startswith("_jpegxl") for k in by_ext)
    # Complex C++ codecs (jpegxl) are larger binaries or pull more shared libraries than clean-room _qoi
    qoi_bin = next(b for k, b in by_ext.items() if k.startswith("_qoi"))
    jxl_bin = next(b for k, b in by_ext.items() if k.startswith("_jpegxl"))
    assert jxl_bin["size_kb"] + jxl_bin["shared_lib_deps"] * 100 > qoi_bin["size_kb"]
