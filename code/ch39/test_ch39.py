"""Tests for Chapter 39 forensic header recovery, JBIG2 swap simulation, and URAA dates."""

from __future__ import annotations

import datetime as dt
import io
import sys
from pathlib import Path

import imagecodecs
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forensic_recovery_demo as demo  # noqa: E402


def test_jpeg_and_tiff_forensic_recovery() -> None:
    img = demo.make_test_gray_image()
    jpg = imagecodecs.jpeg_encode(img, level=90)
    corrupted_jpg = (b"\x00" * 16) + jpg[16:]
    carved = demo.carve_corrupted_jpeg_prefix(corrupted_jpg)
    assert np.array_equal(imagecodecs.jpeg_decode(jpg), imagecodecs.jpeg_decode(carved))

    buf = io.BytesIO()
    Image.fromarray(img, mode="L").save(buf, format="TIFF", compression=None)
    raw_tiff = buf.getvalue()
    clobbered = (b"\xff" * 64) + raw_tiff[64:]
    rebuilt = demo.reconstruct_raw_tiff_from_tail(clobbered, 64, 64)
    with Image.open(io.BytesIO(rebuilt)) as im:
        assert np.array_equal(img, np.asarray(im))


def test_jbig2_symbol_substitution_and_patents() -> None:
    hamming, swapped = demo.simulate_lossy_symbol_substitution(max_hamming=3)
    assert hamming == 2
    assert swapped is True

    # Forgent US4698672A and IBM US4814746A verified URAA expirations
    assert demo.urra_expiration_date(dt.date(1986, 10, 27), dt.date(1987, 10, 6)) == dt.date(2006, 10, 27)
    assert (
        demo.urra_expiration_date(dt.date(1983, 6, 1), dt.date(1989, 3, 21), dt.date(1986, 8, 11))
        == dt.date(2006, 3, 21)
    )
    assert demo.urra_expiration_date(dt.date(1999, 3, 12), dt.date(2004, 8, 17)) == dt.date(2019, 3, 12)
