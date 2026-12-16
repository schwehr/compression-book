"""Bounded raster header preflight, overflow math, and decompression-bomb guards."""

from __future__ import annotations

import io
import struct
import zlib
from dataclasses import dataclass

from PIL import Image


@dataclass(frozen=True)
class PngHeaderInfo:
    """Minimal validated metadata parsed strictly from the first 33 bytes of a PNG."""

    width: int
    height: int
    bit_depth: int
    color_type: int
    channels: int
    uncompressed_bytes: int


_PNG_SIG = b"\x89PNG\r\n\x1a\n"
_PNG_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def uint32_overflow_bytes(width: int, height: int, bpp: int) -> tuple[int, int]:
    """Return (exact_bytes, wrapped_uint32_bytes) showing 32-bit allocation wraparound."""
    exact = width * height * bpp
    wrapped = exact & 0xFFFFFFFF
    return exact, wrapped


def build_minimal_png_header(width: int, height: int, color_type: int = 6, bit_depth: int = 8) -> bytes:
    """Build a valid 33-byte PNG signature + IHDR prefix without allocating pixels."""
    ihdr_data = struct.pack(">IIBBBBB", width, height, bit_depth, color_type, 0, 0, 0)
    crc = zlib.crc32(b"IHDR" + ihdr_data) & 0xFFFFFFFF
    return _PNG_SIG + struct.pack(">I", len(ihdr_data)) + b"IHDR" + ihdr_data + struct.pack(">I", crc)


def inspect_png_header(stream: bytes) -> PngHeaderInfo:
    """Inspect PNG dimensions and uncompressed memory footprint from header bytes only."""
    if len(stream) < 33 or not stream.startswith(_PNG_SIG):
        raise ValueError("Invalid or truncated PNG signature/IHDR prefix")
    chunk_len, chunk_type = struct.unpack(">I4s", stream[8:16])
    if chunk_type != b"IHDR" or chunk_len != 13:
        raise ValueError("Missing or malformed IHDR chunk")
    width, height, bit_depth, color_type, _, _, _ = struct.unpack(">IIBBBBB", stream[16:29])
    channels = _PNG_CHANNELS.get(color_type)
    if channels is None:
        raise ValueError(f"Unsupported PNG color_type={color_type}")
    bytes_per_channel = max(1, (bit_depth + 7) // 8)
    raw_bytes = width * height * channels * bytes_per_channel
    return PngHeaderInfo(
        width=width,
        height=height,
        bit_depth=bit_depth,
        color_type=color_type,
        channels=channels,
        uncompressed_bytes=raw_bytes,
    )


def safe_inflate_bounded(compressed: bytes, max_output_bytes: int) -> bytes:
    """Decompress a zlib stream with an explicit hard output-byte cap."""
    dec = zlib.decompressobj()
    out = dec.decompress(compressed, max_output_bytes)
    if dec.unconsumed_tail:
        raise MemoryError(
            f"Decompression exceeded hard limit of {max_output_bytes} bytes"
        )
    return out


def make_constant_png(width: int, height: int) -> bytes:
    """Create a small valid zero-filled RGBA PNG in memory via Pillow."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG", compress_level=9)
    return buf.getvalue()


def safe_open_png_budgeted(png_bytes: bytes, max_pixels: int) -> tuple[int, int]:
    """Open a PNG safely using header preflight and Pillow's MAX_IMAGE_PIXELS guard."""
    info = inspect_png_header(png_bytes[:33])
    pixels = info.width * info.height
    if pixels > max_pixels:
        raise MemoryError(f"Pixel budget exceeded: {pixels} > {max_pixels}")
    prev_limit = Image.MAX_IMAGE_PIXELS
    try:
        Image.MAX_IMAGE_PIXELS = max_pixels
        with Image.open(io.BytesIO(png_bytes)) as im:
            im.load()
            return im.size
    finally:
        Image.MAX_IMAGE_PIXELS = prev_limit


def main() -> None:
    exact, wrapped = uint32_overflow_bytes(65536, 65537, 4)
    print(f"uint32 overflow (65536 x 65537 x 4): exact={exact:,} B, wrapped_32={wrapped:,} B")

    bomb_hdr = build_minimal_png_header(100_000, 100_000)
    hdr_info = inspect_png_header(bomb_hdr)
    print(
        f"header bomb preflight: {hdr_info.width}x{hdr_info.height}x{hdr_info.channels} "
        f"-> {hdr_info.uncompressed_bytes / 1e9:.1f} GB raw from {len(bomb_hdr)} B"
    )

    zero_block = b"\x00" * (256 * 1024)
    z_bomb = zlib.compress(zero_block, level=9)
    print(f"deflate zero run: {len(zero_block):,} B -> {len(z_bomb):,} B ({len(zero_block)/len(z_bomb):.1f}x)")

    small_png = make_constant_png(1024, 1024)
    print(f"constant 1024x1024 RGBA PNG: {len(small_png):,} B -> 4,194,304 B raw ({4194304/len(small_png):.1f}x)")


if __name__ == "__main__":
    main()
