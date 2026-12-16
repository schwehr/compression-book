"""Unit tests for Chapter 40 multi-axis codec recommender engine."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_SCRIPT = Path(__file__).with_name("codec_recommender.py")
_SPEC = importlib.util.spec_from_file_location("codec_recommender", _SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MOD
_SPEC.loader.exec_module(_MOD)


def test_coastal_dem_recommends_lerc_with_nodata_guardrail() -> None:
    rec = _MOD.recommend_codec(
        _MOD.CodecSpecInput(
            dtype="float32",
            ndim=2,
            fidelity="error_bounded",
            access="cloud_roi_2d",
            has_nodata_or_nan=True,
        )
    )
    assert "LERC" in rec.primary
    assert "COG" in rec.container
    assert any("NoData" in w for w in rec.warnings)


def test_archival_bilevel_bans_lossy_jbig2() -> None:
    rec = _MOD.recommend_codec(
        _MOD.CodecSpecInput(
            dtype="bilevel",
            ndim=2,
            fidelity="lossless",
            hardware="archival_longterm",
        )
    )
    assert "CCITT Group 4" in rec.primary
    assert any("symbol-matching JBIG2" in w for w in rec.warnings)


def test_scientific_float_warns_against_hvs_codecs() -> None:
    rec = _MOD.recommend_codec(
        _MOD.CodecSpecInput(
            dtype="float32",
            ndim=3,
            fidelity="perceptual_hvs",
        )
    )
    assert any("Never apply HVS perceptual" in w for w in rec.warnings)


def test_cloud_lossless_float_enables_predictor3_and_zarr_pcodec() -> None:
    rec = _MOD.recommend_codec(
        _MOD.CodecSpecInput(
            dtype="float32",
            ndim=2,
            fidelity="lossless",
            access="cloud_roi_2d",
        )
    )
    assert "PREDICTOR=3" in rec.primary
    assert "Pcodec" in rec.primary
    assert any("PREDICTOR=3" in w for w in rec.warnings)


def test_spaceborne_fpga_16bit_selects_ccsds123() -> None:
    rec = _MOD.recommend_codec(
        _MOD.CodecSpecInput(
            dtype="uint16",
            ndim=3,
            fidelity="lossless",
            hardware="fpga_space",
            noisy_rf_channel=True,
        )
    )
    assert "CCSDS 123.0-B-2" in rec.primary
    assert any("UEP/FEC" in w for w in rec.warnings)
