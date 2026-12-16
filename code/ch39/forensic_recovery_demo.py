"""Forensic header carving, JBIG2 symbol-substitution simulation, and URAA patent math."""

from __future__ import annotations

import datetime as dt
import io
import struct

import imagecodecs
import numpy as np
from PIL import Image


def make_test_gray_image(shape: tuple[int, int] = (64, 64)) -> np.ndarray:
    """Create a deterministic 64x64 uint8 gradient + edge test pattern."""
    h, w = shape
    y, x = np.mgrid[0:h, 0:w]
    img = (40 + 2 * x + y + 30 * (((x // 8) + (y // 8)) % 2)).astype(np.uint8)
    return img


def carve_corrupted_jpeg_prefix(raw_stream: bytes) -> bytes:
    """Carve a JPEG bitstream whose SOI/APP0 prefix was overwritten by garbage."""
    dqt_idx = raw_stream.find(b"\xff\xdb")
    eoi_idx = raw_stream.rfind(b"\xff\xd9")
    if dqt_idx < 0 or eoi_idx < 0 or eoi_idx <= dqt_idx:
        raise ValueError("Cannot locate DQT (FF DB) .. EOI (FF D9) markers")
    return b"\xff\xd8" + raw_stream[dqt_idx : eoi_idx + 2]


def reconstruct_raw_tiff_from_tail(corrupted_stream: bytes, width: int, height: int) -> bytes:
    """Carve trailing uncompressed pixel strip and build a valid Classic Little-Endian TIFF."""
    expected = width * height
    if len(corrupted_stream) < expected:
        raise ValueError("Stream shorter than expected raster dimensions")
    pixel_strip = corrupted_stream[-expected:]
    # Header (8 B) + pixels (W*H B) + IFD (2 + 8*12 + 4 = 102 B)
    strip_offset = 8
    ifd_offset = strip_offset + len(pixel_strip)
    entries = [
        (256, 4, 1, width),        # ImageWidth (LONG)
        (257, 4, 1, height),       # ImageLength (LONG)
        (258, 3, 1, 8),            # BitsPerSample (SHORT)
        (259, 3, 1, 1),            # Compression = NONE
        (262, 3, 1, 1),            # PhotometricInterpretation = MinIsBlack
        (273, 4, 1, strip_offset), # StripOffsets
        (278, 4, 1, height),       # RowsPerStrip
        (279, 4, 1, expected),     # StripByteCounts
    ]
    header = struct.pack("<2sHI", b"II", 42, ifd_offset)
    ifd = bytearray(struct.pack("<H", len(entries)))
    for tag, typ, cnt, val in entries:
        ifd.extend(struct.pack("<HHII", tag, typ, cnt, val))
    ifd.extend(struct.pack("<I", 0))
    return header + pixel_strip + bytes(ifd)


def make_digit_glyphs() -> tuple[np.ndarray, np.ndarray]:
    """Return 9x7 1-bit bitmaps of '6' and '8' differing by exactly 2 pixels."""
    g6 = np.array(
        [
            [0, 1, 1, 1, 1, 1, 0],
            [1, 1, 0, 0, 0, 1, 1],
            [1, 1, 0, 0, 0, 0, 0],
            [1, 1, 0, 0, 0, 0, 0],
            [1, 1, 1, 1, 1, 1, 0],
            [1, 1, 0, 0, 0, 1, 1],
            [1, 1, 0, 0, 0, 1, 1],
            [1, 1, 0, 0, 0, 1, 1],
            [0, 1, 1, 1, 1, 1, 0],
        ],
        dtype=np.uint8,
    )
    g8 = g6.copy()
    g8[2, 5:7] = 1
    return g6, g8


def simulate_lossy_symbol_substitution(max_hamming: int = 3) -> tuple[int, bool]:
    """Measure Hamming distance between '6' and '8' and whether lossy matching swaps them."""
    g6, g8 = make_digit_glyphs()
    hamming = int(np.sum(g6 != g8))
    swapped = hamming <= max_hamming
    return hamming, swapped


def _add_years(d: dt.date, years: int) -> dt.date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        return d.replace(year=d.year + years, day=28)


def urra_expiration_date(
    earliest_filing: dt.date,
    grant_date: dt.date,
    application_filing: dt.date | None = None,
) -> dt.date:
    """Compute US utility patent statutory expiration under pre-/post-1995-06-08 URAA rules."""
    actual_filing = application_filing or earliest_filing
    cutoff = dt.date(1995, 6, 8)
    filing_20 = _add_years(earliest_filing, 20)
    if actual_filing < cutoff:
        grant_17 = _add_years(grant_date, 17)
        return max(grant_17, filing_20)
    return filing_20


# (publication id, earliest US filing date in the continuation chain, grant date,
#  filing date of the granted application itself when it differs from the earliest one).
# Dates are the "Priority date", "Filing date" and "Publication date" fields of
# https://patents.google.com/patent/<id>/en. Two rows are continuations:
#   US4814746A: filed 1986-08-11, continuation of Ser. No. 499,943 filed 1983-06-01.
#   US4905297A: filed 1988-11-18 (Ser. No. 07/274,711), parent application filed 1986-09-15.
PATENTS: list[tuple[str, dt.date, dt.date, dt.date | None]] = [
    ("US4122440A", dt.date(1977, 3, 4), dt.date(1978, 10, 24), None),
    ("US4464650A", dt.date(1981, 8, 10), dt.date(1984, 8, 7), None),
    ("US4558302A", dt.date(1983, 6, 20), dt.date(1985, 12, 10), None),
    ("US4698672A", dt.date(1986, 10, 27), dt.date(1987, 10, 6), None),
    ("US4814746A", dt.date(1983, 6, 1), dt.date(1989, 3, 21), dt.date(1986, 8, 11)),
    ("US4905297A", dt.date(1986, 9, 15), dt.date(1990, 2, 27), dt.date(1988, 11, 18)),
    ("US5710835A", dt.date(1995, 11, 14), dt.date(1998, 1, 20), None),
    ("US6201897B1", dt.date(1998, 11, 9), dt.date(2001, 3, 13), None),
    ("US6633688B1", dt.date(2000, 4, 28), dt.date(2003, 10, 14), None),
    ("US6778709B1", dt.date(1999, 3, 12), dt.date(2004, 8, 17), None),
]


def patent_expirations() -> dict[str, dt.date]:
    """Return the statutory expiration date of every row in `PATENTS`."""
    return {pid: urra_expiration_date(prio, grant, app) for pid, prio, grant, app in PATENTS}


def main() -> None:
    img = make_test_gray_image()

    # 1. JPEG prefix corruption -> marker carving
    jpg_bytes = imagecodecs.jpeg_encode(img, level=90)
    corrupted_jpg = (b"\x00" * 16) + jpg_bytes[16:]
    carved_jpg = carve_corrupted_jpeg_prefix(corrupted_jpg)
    ref_dec = imagecodecs.jpeg_decode(jpg_bytes)
    carved_dec = imagecodecs.jpeg_decode(carved_jpg)
    print(f"JPEG marker carving: len={len(jpg_bytes)} B, diff_from_ref={int(np.max(np.abs(ref_dec - carved_dec)))}")

    # 2. TIFF clobbered header+IFD prefix (first 64 B zeroed) -> trailing strip IFD reconstruction
    buf = io.BytesIO()
    Image.fromarray(img, mode="L").save(buf, format="TIFF", compression=None)
    raw_tiff = buf.getvalue()
    clobbered_tiff = (b"\xff" * 64) + raw_tiff[64:]
    recovered_tiff = reconstruct_raw_tiff_from_tail(clobbered_tiff, 64, 64)
    with Image.open(io.BytesIO(recovered_tiff)) as im:
        rec_arr = np.asarray(im)
    print(f"TIFF header reconstruction: raw_len={len(raw_tiff)} B, exact_match={bool(np.array_equal(img, rec_arr))}")

    # 3. Synthetic JBIG2 digit substitution
    hamming, swapped = simulate_lossy_symbol_substitution(max_hamming=3)
    print(f"JBIG2 '6' vs '8' Hamming distance={hamming}/63 pixels, unrefined swap={swapped}")

    # 4. Patent expiration verification
    for pid, exp in patent_expirations().items():
        print(f"  {pid}: exp={exp.isoformat()}")


if __name__ == "__main__":
    main()
