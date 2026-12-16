"""Tests for Chapter 21 companion demo."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lossless_float_demo import (  # noqa: E402
    benchmark_lossless_float32,
    bitplane_shannon_entropy,
    demo_fields,
    pcodec_mode_delta_probe,
    repeat_statistics,
)


def test_bitplane_entropy_exponent_vs_mantissa() -> None:
    arr = np.round(14.5 + 0.4 * np.sin(np.linspace(0, 8 * np.pi, 4096)), 2).astype(np.float32)
    ent = bitplane_shannon_entropy(arr)
    assert len(ent) == 32
    # Sign bit (index 0) and leading exponent bits are constant -> 0 entropy
    assert ent[0] == 0.0
    assert sum(ent[1:9]) < 2.0


def test_lossless_float_codecs_roundtrip_and_ranking() -> None:
    smooth = (14.5 + 0.4 * np.sin(np.linspace(0, 8 * np.pi, 16384))).astype(np.float32)
    res = benchmark_lossless_float32(smooth)
    assert res["blosc2_shuffle_zstd"]["ratio"] > res["zstd_raw"]["ratio"]
    assert res["pcodec"]["ratio"] > res["blosc2_shuffle_zstd"]["ratio"]

    decimal = np.round(smooth, 2).astype(np.float32)
    dec_res = benchmark_lossless_float32(decimal)
    assert dec_res["pcodec"]["ratio"] > dec_res["zstd_raw"]["ratio"]


def test_blosc2_shuffle_roundtrip_is_checked(monkeypatch) -> None:  # noqa: ANN001
    """A corrupted byte-shuffle payload must trip the round-trip assertion in the benchmark."""
    import blosc2
    import pytest

    smooth, _, _ = demo_fields(4096)
    benchmark_lossless_float32(smooth)

    real_compress = blosc2.compress2
    real_decompress = blosc2.decompress2
    shuffle_payloads: list[bytes] = []

    def recording_compress(src: object, **kwargs: object) -> bytes:
        payload = real_compress(src, **kwargs)
        if kwargs.get("filters") == [blosc2.Filter.SHUFFLE]:
            shuffle_payloads.append(bytes(payload))
        return payload

    def corrupt_shuffle_only(payload: bytes, **kwargs: object) -> bytes:
        out = bytearray(real_decompress(payload, **kwargs))
        if bytes(payload) in shuffle_payloads:
            out[0] ^= 0xFF
        return bytes(out)

    monkeypatch.setattr(blosc2, "compress2", recording_compress)
    monkeypatch.setattr(blosc2, "decompress2", corrupt_shuffle_only)
    with pytest.raises(AssertionError):
        benchmark_lossless_float32(smooth)
    assert len(shuffle_payloads) == 1


def test_pcodec_mode_delta_and_repeat_statistics() -> None:
    """Pin the figures chapter 21 quotes for the 32,768-value demo fields (pcodec 1.1.0)."""
    smooth, decimal, _ = demo_fields()
    assert benchmark_lossless_float32(smooth)["pcodec"]["bytes"] == 6498
    assert benchmark_lossless_float32(decimal)["pcodec"]["bytes"] == 773

    s = pcodec_mode_delta_probe(smooth)
    assert s["auto_bytes"] == 6498
    assert s["classic_consecutive2_bytes"] == 6498
    assert s["classic_consecutive2_identical_to_auto"] is True
    assert [s[f"classic_consecutive{k}_identical_to_auto"] for k in (0, 1, 3)] == [False, False, False]
    assert s["float_mult_bytes"] > s["auto_bytes"]

    d = pcodec_mode_delta_probe(decimal)
    assert d["auto_bytes"] == 773
    assert d["classic_consecutive1_bytes"] == 773
    assert d["classic_consecutive1_identical_to_auto"] is True
    assert [d[f"classic_consecutive{k}_identical_to_auto"] for k in (0, 2, 3)] == [False, False, False]
    assert d["float_mult_bytes"] == 4803

    r = repeat_statistics(decimal)
    assert r["values"] == 32768
    assert r["distinct_values"] == 81
    assert r["zero_deltas"] == 32127
    assert round(100.0 * r["zero_delta_fraction"], 1) == 98.0
