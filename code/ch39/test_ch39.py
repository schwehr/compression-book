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


def test_patent_table_expirations() -> None:
    exp = demo.patent_expirations()
    rows = {pid: (prio, grant, app) for pid, prio, grant, app in demo.PATENTS}

    # US4905297A (filed 1988-11-18) descends from an application filed 1986-09-15, so the
    # 20-year leg runs from 1986 and the 17-years-from-grant leg (1990-02-27) is the later one.
    assert rows["US4905297A"] == (dt.date(1986, 9, 15), dt.date(1990, 2, 27), dt.date(1988, 11, 18))
    assert exp["US4905297A"] == dt.date(2007, 2, 27)
    # US4814746A (filed 1986-08-11) continues an application filed 1983-06-01.
    assert rows["US4814746A"] == (dt.date(1983, 6, 1), dt.date(1989, 3, 21), dt.date(1986, 8, 11))
    assert exp["US4814746A"] == dt.date(2006, 3, 21)

    assert exp == {
        "US4122440A": dt.date(1997, 3, 4),
        "US4464650A": dt.date(2001, 8, 10),
        "US4558302A": dt.date(2003, 6, 20),
        "US4698672A": dt.date(2006, 10, 27),
        "US4814746A": dt.date(2006, 3, 21),
        "US4905297A": dt.date(2007, 2, 27),
        "US5710835A": dt.date(2015, 11, 14),
        "US6201897B1": dt.date(2018, 11, 9),
        "US6633688B1": dt.date(2020, 4, 28),
        "US6778709B1": dt.date(2019, 3, 12),
    }
    # The earliest filing date never follows the application's own filing date.
    for prio, _grant, app in rows.values():
        assert app is None or prio <= app
