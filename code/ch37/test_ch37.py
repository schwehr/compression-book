"""Tests for Chapter 37 blind lossy forensics and explicit provenance extraction."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forensics_lineage_demo as demo  # noqa: E402


def test_jpeg_qtables_and_double_jpeg_detection() -> None:
    res = demo.run_forensic_suite()
    assert 85.0 <= res["single_q"] <= 95.0
    assert 90.0 <= res["double_header_q"] <= 98.0
    assert res["double_check"]["is_double_compressed"] is True
    assert res["double_check"]["periodicity_score"] > res["single_double_check"]["periodicity_score"]


def test_lerc_quantization_comb_and_float_bitround() -> None:
    res = demo.run_forensic_suite()
    assert res["comb_raw"]["comb_detected"] is False
    assert res["comb_lerc"]["comb_detected"] is True
    assert res["comb_lerc"]["mode"] in {"global", "block_lerc"}
    assert res["comb_lerc"]["estimated_step"] == pytest.approx(0.5, abs=0.1)

    assert res["mant_raw"]["truncated"] is False
    assert res["mant_br10"]["truncated"] is True
    assert res["mant_br10"]["detected_kept_mantissa_bits"] == 10
    assert res["mant_br10"]["trailing_zero_bits_min"] >= 13


def test_explicit_exif_xmp_and_geotiff_provenance() -> None:
    res = demo.run_forensic_suite()
    jp = res["jpeg_provenance"]
    assert jp["exif"]["Software"] == "compression-book-ch37/1.0"
    assert jp["xmp"]["CreatorTool"] == "ch37_forensics_pipeline"
    assert jp["xmp"]["creator"] == "compression-bench"

    gp = res["geotiff_provenance"]
    assert gp["epsg"] == "4326"
    assert gp["compression"] == "ZSTD"
    assert gp["metadata"]["TIFFTAG_SOFTWARE"] == "GDAL 3.13.2 / ch37-lineage"
    assert "zstd_pred3_archive" in gp["metadata"]["HISTORY"]
