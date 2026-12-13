"""Chapter 4 companion script: IEEE-754 float dissection, RCT, byte-shuffle, and Z-order curves."""

from __future__ import annotations

import struct
import zlib

import numpy as np


def dissect_float32(val: float) -> dict[str, int | str]:
    """Dissect an IEEE-754 binary32 scalar into sign, exponent, mantissa, and hex."""
    raw_bytes = struct.pack(">f", np.float32(val))
    bits = struct.unpack(">I", raw_bytes)[0]
    sign = (bits >> 31) & 0x1
    exp = (bits >> 23) & 0xFF
    mant = bits & 0x7FFFFF
    return {
        "hex": f"0x{bits:08x}",
        "sign": sign,
        "exponent": exp,
        "unbiased_exp": exp - 127 if 0 < exp < 255 else (1 - 127 if exp == 0 else 128),
        "mantissa": mant,
        "binary": f"{sign:1b}_{exp:08b}_{mant:023b}",
    }


def rct_forward(r: int, g: int, b: int) -> tuple[int, int, int]:
    """JPEG 2000 Reversible Color Transform (ISO/IEC 15444-1)."""
    y = (r + 2 * g + b) // 4
    u = b - g
    v = r - g
    return y, u, v


def rct_inverse(y: int, u: int, v: int) -> tuple[int, int, int]:
    """Exact integer inverse of JPEG 2000 RCT."""
    g = y - ((u + v) // 4)
    r = v + g
    b = u + g
    return r, g, b


def morton_encode_2d(x: int, y: int) -> int:
    """Interleave 16-bit integer coordinates (x, y) into a 32-bit Morton Z-order index."""
    z = 0
    for bit in range(16):
        z |= ((x >> bit) & 1) << (2 * bit)
        z |= ((y >> bit) & 1) << (2 * bit + 1)
    return z


def byte_shuffle_zlib_gain(size: int = 128) -> tuple[int, int]:
    """Compare raw zlib vs. byte-plane-transposed zlib on a smooth float32 terrain grid."""
    yy, xx = np.mgrid[0:size, 0:size]
    terrain = (100.0 + 15.0 * np.sin(xx * 0.05) + 10.0 * np.cos(yy * 0.05)).astype(np.float32)
    raw = terrain.tobytes()
    shuffled = terrain.view(np.uint8).reshape(-1, 4).T.tobytes()
    return len(zlib.compress(raw, level=6)), len(zlib.compress(shuffled, level=6))


def main() -> None:
    for sample in [3.14159, -0.0, 1e-40, float("nan")]:
        info = dissect_float32(sample)
        print(f"{str(sample):10s} -> {info['hex']}  {info['binary']}")

    y, u, v = rct_forward(210, 185, 92)
    r, g, b = rct_inverse(y, u, v)
    print(f"\nRCT (210,185,92) -> (Y={y}, U={u}, V={v}) -> ({r},{g},{b})")

    c_raw, c_shuf = byte_shuffle_zlib_gain()
    print(f"\nSmooth float32 grid zlib: raw={c_raw} B vs. byte-shuffled={c_shuf} B "
          f"({c_raw / c_shuf:.2f}x smaller)")


if __name__ == "__main__":
    main()
