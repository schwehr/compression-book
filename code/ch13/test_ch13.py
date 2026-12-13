"""Unit tests for Chapter 13 companion code."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from qoi_trace import qoi_decode_rgba, qoi_encode_rgba  # noqa: E402


def test_qoi_4x2_worked_patch_exact_roundtrip() -> None:
    patch = np.array(
        [
            [[100, 120, 140, 255], [101, 119, 140, 255], [101, 119, 140, 255], [101, 119, 140, 255]],
            [[111, 130, 148, 255], [100, 120, 140, 255], [100, 120, 140, 255], [200, 50, 10, 128]],
        ],
        dtype=np.uint8,
    )
    enc = qoi_encode_rgba(patch)
    assert enc[:4] == b"qoif"
    assert enc[-8:] == b"\x00\x00\x00\x00\x00\x00\x00\x01"
    dec = qoi_decode_rgba(enc)
    assert np.array_equal(patch, dec)


def test_qoi_random_rgba_roundtrip() -> None:
    rng = np.random.default_rng(13)
    img = rng.integers(0, 256, size=(32, 32, 4), dtype=np.uint8)
    assert np.array_equal(img, qoi_decode_rgba(qoi_encode_rgba(img)))
