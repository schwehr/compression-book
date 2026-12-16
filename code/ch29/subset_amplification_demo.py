"""Companion code for Chapter 29: Subset read vs. decode amplification in 2D TIFF/COG/JP2K and 3D Zarr."""

from __future__ import annotations

import tempfile
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import imagecodecs
import numpy as np
import tifffile
import zarr
from osgeo import gdal
from zarr.abc.store import ByteRequest
from zarr.core.buffer import Buffer, BufferPrototype
from zarr.storage import LocalStore, WrapperStore

gdal.UseExceptions()


class ByteCountingStore(WrapperStore):
    """Zarr v3 WrapperStore recording exact compressed payload bytes and GET ops."""

    def __init__(self, store: LocalStore, stats: dict[str, int] | None = None) -> None:
        super().__init__(store)
        self.stats = stats if stats is not None else {"bytes_read": 0, "get_calls": 0}

    def _with_store(self, store: LocalStore) -> ByteCountingStore:
        return ByteCountingStore(store=store, stats=self.stats)

    def reset(self) -> None:
        self.stats["bytes_read"] = 0
        self.stats["get_calls"] = 0

    @property
    def bytes_read(self) -> int:
        return self.stats["bytes_read"]

    async def get(
        self, key: str, prototype: BufferPrototype, byte_range: ByteRequest | None = None
    ) -> Buffer | None:
        buf = await self._store.get(key, prototype, byte_range)
        if buf is not None:
            self.stats["bytes_read"] += len(buf)
        self.stats["get_calls"] += 1
        return buf

    async def get_partial_values(
        self,
        prototype: BufferPrototype,
        key_ranges: Iterable[tuple[str, ByteRequest | None]],
    ) -> list[Buffer | None]:
        ranges = list(key_ranges)
        res = await self._store.get_partial_values(prototype, ranges)
        for buf in res:
            self.stats["get_calls"] += 1
            if buf is not None:
                self.stats["bytes_read"] += len(buf)
        return res


def measure_2d_roi_amplification(tmp_dir: Path | None = None) -> list[dict[str, Any]]:
    """Measure read/decode amplification for a 256x256 ROI inside a 2048x2048 uint16 raster."""
    own_tmp = tmp_dir is None
    ctx = tempfile.TemporaryDirectory() if own_tmp else None
    work_dir = Path(ctx.name) if ctx is not None else Path(tmp_dir)  # type: ignore[arg-type]

    try:
        h, w = 2048, 2048
        yy, xx = np.mgrid[0:h, 0:w]
        arr = (((xx // 4 + yy // 4) % 512) * 8 + ((xx * 3 + yy) % 13)).astype(np.uint16)

        req_pixels = 256 * 256
        req_bytes = req_pixels * 2

        rows: list[dict[str, Any]] = []

        # 1. Full-strip TIFF (1 strip = entire 2048x2048 frame)
        full_strip = work_dir / "full_strip.tif"
        tifffile.imwrite(full_strip, arr, rowsperstrip=h, compression="zlib")
        with tifffile.TiffFile(full_strip) as tf:
            page = tf.pages[0]
            comp_bytes = int(sum(page.databytecounts))
        dec_full = tifffile.imread(full_strip)[512:768, 512:768]
        assert np.array_equal(dec_full, arr[512:768, 512:768])
        rows.append(
            {
                "format": "TIFF full-strip (2048x2048)",
                "query": "aligned_256x256",
                "bytes_read": comp_bytes,
                "read_amp": comp_bytes / req_bytes,
                "decode_amp": (h * w) / req_pixels,
            }
        )

        # 2. Tiled TIFF 256x256 (aligned crop vs straddling 4-tile unaligned crop)
        tiled_tif = work_dir / "tiled_256.tif"
        tifffile.imwrite(tiled_tif, arr, tile=(256, 256), compression="zlib")
        with tifffile.TiffFile(tiled_tif) as tf:
            page = tf.pages[0]
            counts = page.databytecounts
            # Aligned crop (512:768, 512:768) hits tile (ty=2, tx=2) -> idx 2*8 + 2 = 18
            aligned_bytes = int(counts[2 * 8 + 2])
            # Unaligned crop (500:756, 500:756) straddles tiles (1..2, 1..2) -> 4 tiles
            unaligned_bytes = int(sum(counts[ty * 8 + tx] for ty in (1, 2) for tx in (1, 2)))
        rows.append(
            {
                "format": "TIFF tiled (256x256)",
                "query": "aligned_256x256",
                "bytes_read": aligned_bytes,
                "read_amp": aligned_bytes / req_bytes,
                "decode_amp": 1.0,
            }
        )
        rows.append(
            {
                "format": "TIFF tiled (256x256)",
                "query": "straddled_256x256",
                "bytes_read": unaligned_bytes,
                "read_amp": unaligned_bytes / req_bytes,
                "decode_amp": 4.0,
            }
        )

        # 3. COG with 256x256 blocks & internal overviews via GDAL
        src_tif = work_dir / "src.tif"
        cog_tif = work_dir / "cog_256.tif"
        drv = gdal.GetDriverByName("GTiff")
        ds = drv.Create(str(src_tif), w, h, 1, gdal.GDT_UInt16)
        ds.GetRasterBand(1).WriteArray(arr)
        ds = None
        gdal.Translate(
            str(cog_tif),
            str(src_tif),
            format="COG",
            creationOptions=["COMPRESS=DEFLATE", "BLOCKSIZE=256"],
        )
        cog_ds = gdal.Open(str(cog_tif), gdal.GA_ReadOnly)
        ov_count = cog_ds.GetRasterBand(1).GetOverviewCount()
        assert ov_count >= 2
        ov_8x = cog_ds.ReadAsArray(0, 0, w, h, buf_xsize=256, buf_ysize=256)
        assert ov_8x.shape == (256, 256)
        cog_ds = None
        with tifffile.TiffFile(cog_tif) as tf:
            # Find overview IFD matching 256x256 (8x reduction)
            ov_bytes = 0
            for p in tf.pages:
                if p.shape == (256, 256):
                    ov_bytes = int(sum(p.databytecounts))
                    break
        rows.append(
            {
                "format": "COG (256x256 + overviews)",
                "query": "overview_8x (256x256)",
                "bytes_read": ov_bytes,
                "read_amp": ov_bytes / req_bytes,
                "decode_amp": 1.0,
            }
        )

        # 4. Whole-codestream HTJ2K (OpenJPH) baseline vs single-tile size
        j2k_bytes = imagecodecs.htj2k_encode(arr, level=0)
        dec_j2k = imagecodecs.htj2k_decode(j2k_bytes)
        assert np.array_equal(dec_j2k, arr)
        rows.append(
            {
                "format": "HTJ2K single-codestream",
                "query": "full_codestream_decode",
                "bytes_read": len(j2k_bytes),
                "read_amp": len(j2k_bytes) / req_bytes,
                "decode_amp": (h * w) / req_pixels,
            }
        )
        return rows
    finally:
        if ctx is not None:
            ctx.cleanup()


def measure_3d_zarr_amplification(tmp_dir: Path | None = None) -> list[dict[str, Any]]:
    """Measure XY map, XZ curtain, and 1D time-drill amplification on a (128, 64, 64) float32 cube."""
    own_tmp = tmp_dir is None
    ctx = tempfile.TemporaryDirectory() if own_tmp else None
    work_dir = Path(ctx.name) if ctx is not None else Path(tmp_dir)  # type: ignore[arg-type]

    try:
        shape = (128, 64, 64)
        tt, yy, xx = np.mgrid[0:128, 0:64, 0:64]
        cube = (np.sin(tt * 0.1) + 0.5 * np.cos(yy * 0.15) + 0.01 * xx).astype(np.float32)

        queries = [
            ("xy_slice", (slice(10, 11), slice(None), slice(None)), 64 * 64),
            ("xz_curtain", (slice(None), slice(32, 33), slice(None)), 128 * 64),
            ("1d_time_drill", (slice(None), slice(32, 33), slice(32, 33)), 128),
        ]

        configs = [
            ("Zarr v2 XY-slab (1,64,64)", 2, (1, 64, 64), None),
            ("Zarr v2 isotropic (16,16,16)", 2, (16, 16, 16), None),
            ("Zarr v3 sharded (64^3 shard / 16^3 chunk)", 3, (64, 64, 64), (16, 16, 16)),
        ]

        rows: list[dict[str, Any]] = []
        for idx, (label, zfmt, chunks, subchunk) in enumerate(configs):
            store_path = work_dir / f"cube_{idx}.zarr"
            local_store = LocalStore(store_path)
            if zfmt == 2:
                arr = zarr.open_array(
                    local_store,
                    mode="w",
                    zarr_format=2,
                    shape=shape,
                    chunks=chunks,
                    dtype="float32",
                )
            else:
                assert subchunk is not None
                arr = zarr.open_array(
                    local_store,
                    mode="w",
                    zarr_format=3,
                    shape=shape,
                    chunks=chunks,
                    dtype="float32",
                    codecs=[
                        zarr.codecs.ShardingCodec(
                            chunk_shape=subchunk,
                            codecs=[zarr.codecs.BytesCodec(), zarr.codecs.ZstdCodec(level=3)],
                        )
                    ],
                )
            arr[:] = cube
            chunk_files = sum(
                1 for p in store_path.rglob("*") if p.is_file() and not p.name.startswith(".") and p.name != "zarr.json"
            )

            counting = ByteCountingStore(LocalStore(store_path))
            r_arr = zarr.open_array(counting, mode="r")

            for q_name, slc, req_px in queries:
                counting.reset()
                sub = r_arr[slc]
                assert np.array_equal(sub, cube[slc])
                req_bytes = req_px * 4
                # Estimate exact pixels decoded from touched chunks
                unit_chunk = subchunk if subchunk is not None else chunks
                touched_chunks = 1
                for dim_n, c_n, s in zip(shape, unit_chunk, slc, strict=True):
                    start, stop, _ = s.indices(dim_n)
                    c0 = start // c_n
                    c1 = (stop - 1) // c_n
                    touched_chunks *= c1 - c0 + 1
                dec_px = touched_chunks * int(np.prod(unit_chunk))
                rows.append(
                    {
                        "layout": label,
                        "chunk_files": chunk_files,
                        "query": q_name,
                        "bytes_read": counting.bytes_read,
                        "read_amp": counting.bytes_read / req_bytes,
                        "decode_amp": dec_px / req_px,
                    }
                )
        return rows
    finally:
        if ctx is not None:
            ctx.cleanup()


if __name__ == "__main__":
    print("=== 2D ROI Amplification (2048x2048 uint16 -> 256x256 query) ===")
    for r in measure_2d_roi_amplification():
        print(r)
    print("\n=== 3D Datacube Zarr Amplification ((128, 64, 64) float32) ===")
    for r in measure_3d_zarr_amplification():
        print(r)
