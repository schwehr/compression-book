"""Chapter 13 companion script: Clean-room QOI RGBA encoder and decoder."""

from __future__ import annotations

import struct
import zlib

import numpy as np


def qoi_encode_rgba(rgba: np.ndarray) -> bytes:
    """Encode an (H, W, 4) uint8 RGBA array into a spec-compliant QOI bitstream."""
    h, w, c = rgba.shape
    assert c == 4 and rgba.dtype == np.uint8
    out = bytearray(b"qoif" + struct.pack(">IIBB", w, h, 4, 0))
    index = [(0, 0, 0, 0)] * 64
    prev = (0, 0, 0, 255)
    run = 0
    flat = rgba.reshape(-1, 4)
    n_pix = len(flat)

    for idx_px in range(n_pix):
        r, g, b, a = (int(flat[idx_px, 0]), int(flat[idx_px, 1]), int(flat[idx_px, 2]), int(flat[idx_px, 3]))
        px = (r, g, b, a)
        if px == prev:
            run += 1
            if run == 62 or idx_px == n_pix - 1:
                out.append(0xC0 | (run - 1))
                run = 0
            continue
        if run > 0:
            out.append(0xC0 | (run - 1))
            run = 0

        hash_idx = (r * 3 + g * 5 + b * 7 + a * 11) % 64
        if index[hash_idx] == px:
            out.append(hash_idx)
        else:
            index[hash_idx] = px
            if a == prev[3]:
                dr = ((r - prev[0]) + 128) % 256 - 128
                dg = ((g - prev[1]) + 128) % 256 - 128
                db = ((b - prev[2]) + 128) % 256 - 128
                dr_dg = dr - dg
                db_dg = db - dg
                if -2 <= dr <= 1 and -2 <= dg <= 1 and -2 <= db <= 1:
                    out.append(0x40 | ((dr + 2) << 4) | ((dg + 2) << 2) | (db + 2))
                elif -32 <= dg <= 31 and -8 <= dr_dg <= 7 and -8 <= db_dg <= 7:
                    out.append(0x80 | (dg + 32))
                    out.append(((dr_dg + 8) << 4) | (db_dg + 8))
                else:
                    out.extend((0xFE, r, g, b))
            else:
                out.extend((0xFF, r, g, b, a))
        prev = px

    out.extend(b"\x00\x00\x00\x00\x00\x00\x00\x01")
    return bytes(out)


def qoi_decode_rgba(data: bytes) -> np.ndarray:
    """Decode a QOI RGBA bitstream back into an (H, W, 4) uint8 array."""
    assert data[:4] == b"qoif"
    w, h, _ch, _cs = struct.unpack(">IIBB", data[4:14])
    index = [(0, 0, 0, 0)] * 64
    prev = (0, 0, 0, 255)
    pixels = np.empty((h * w, 4), dtype=np.uint8)
    pos = 14
    p_idx = 0
    while p_idx < h * w:
        b1 = data[pos]
        pos += 1
        if b1 == 0xFE:
            px = (data[pos], data[pos + 1], data[pos + 2], prev[3])
            pos += 3
        elif b1 == 0xFF:
            px = (data[pos], data[pos + 1], data[pos + 2], data[pos + 3])
            pos += 4
        elif (b1 & 0xC0) == 0x00:
            px = index[b1]
        elif (b1 & 0xC0) == 0x40:
            dr = ((b1 >> 4) & 0x03) - 2
            dg = ((b1 >> 2) & 0x03) - 2
            db = (b1 & 0x03) - 2
            px = ((prev[0] + dr) & 0xFF, (prev[1] + dg) & 0xFF, (prev[2] + db) & 0xFF, prev[3])
        elif (b1 & 0xC0) == 0x80:
            b2 = data[pos]
            pos += 1
            dg = (b1 & 0x3F) - 32
            dr_dg = ((b2 >> 4) & 0x0F) - 8
            db_dg = (b2 & 0x0F) - 8
            px = ((prev[0] + dg + dr_dg) & 0xFF, (prev[1] + dg) & 0xFF, (prev[2] + dg + db_dg) & 0xFF, prev[3])
        else:
            run = (b1 & 0x3F) + 1
            for _ in range(run):
                pixels[p_idx] = prev
                p_idx += 1
            continue
        index[(px[0] * 3 + px[1] * 5 + px[2] * 7 + px[3] * 11) % 64] = px
        pixels[p_idx] = px
        p_idx += 1
        prev = px
    return pixels.reshape(h, w, 4)


def main() -> None:
    # 4x2 worked patch exercising RGB, DIFF, LUMA, RUN, and INDEX
    patch = np.array(
        [
            [[100, 120, 140, 255], [101, 119, 140, 255], [101, 119, 140, 255], [101, 119, 140, 255]],
            [[111, 130, 148, 255], [100, 120, 140, 255], [100, 120, 140, 255], [200, 50, 10, 128]],
        ],
        dtype=np.uint8,
    )
    encoded = qoi_encode_rgba(patch)
    decoded = qoi_decode_rgba(encoded)
    assert np.array_equal(patch, decoded)
    payload = encoded[14:-8]
    print(f"4x2 RGBA raw={patch.nbytes} B, QOI total={len(encoded)} B, payload={len(payload)} B")
    print("Payload hex:", payload.hex(" "))
    print("zlib(raw) bytes:", len(zlib.compress(patch.tobytes())))


if __name__ == "__main__":
    main()
