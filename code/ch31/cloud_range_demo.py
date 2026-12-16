"""Companion code for Chapter 31: HTTP Range request counts, byte transfers, and cloud TTFB latency."""

from __future__ import annotations

import sys
import tempfile
import urllib.error
import urllib.request
from collections.abc import AsyncIterator, Iterable
from pathlib import Path
from typing import Any

import numpy as np
import tifffile
import zarr
from osgeo import gdal
from zarr.abc.store import (
    ByteRequest,
    OffsetByteRequest,
    RangeByteRequest,
    Store,
    SuffixByteRequest,
)
from zarr.core.buffer import Buffer, BufferPrototype

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from bench.probes.random_access import serve_range_directory  # noqa: E402

gdal.UseExceptions()


class ReadOnlyHTTPZarrStore(Store):
    """Minimal read-only Zarr Store executing real HTTP/1.1 Range GETs via urllib."""

    def __init__(self, base_url: str) -> None:
        super().__init__(read_only=True)
        self.base_url = base_url.rstrip("/")

    def __eq__(self, value: object) -> bool:
        return isinstance(value, ReadOnlyHTTPZarrStore) and self.base_url == value.base_url

    @property
    def supports_writes(self) -> bool:
        return False

    @property
    def supports_deletes(self) -> bool:
        return False

    @property
    def supports_listing(self) -> bool:
        return False

    def with_read_only(self, read_only: bool = False) -> ReadOnlyHTTPZarrStore:
        return self

    async def get(
        self,
        key: str,
        prototype: BufferPrototype,
        byte_range: ByteRequest | None = None,
    ) -> Buffer | None:
        url = f"{self.base_url}/{key.lstrip('/')}"
        headers: dict[str, str] = {}
        if isinstance(byte_range, RangeByteRequest):
            headers["Range"] = f"bytes={byte_range.start}-{byte_range.end - 1}"
        elif isinstance(byte_range, OffsetByteRequest):
            headers["Range"] = f"bytes={byte_range.offset}-"
        elif isinstance(byte_range, SuffixByteRequest):
            headers["Range"] = f"bytes=-{byte_range.suffix}"
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                data = resp.read()
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            raise
        return prototype.buffer.from_bytes(data)

    async def get_partial_values(
        self,
        prototype: BufferPrototype,
        key_ranges: Iterable[tuple[str, ByteRequest | None]],
    ) -> list[Buffer | None]:
        return [await self.get(k, prototype, br) for k, br in key_ranges]

    async def exists(self, key: str) -> bool:
        req = urllib.request.Request(f"{self.base_url}/{key.lstrip('/')}", method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=5.0):
                return True
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return False
            raise

    async def set(self, key: str, value: Buffer) -> None:
        raise NotImplementedError

    async def delete(self, key: str) -> None:
        raise NotImplementedError

    async def is_empty(self, prefix: str) -> bool:
        return False

    async def list(self) -> AsyncIterator[str]:
        if False:  # pragma: no cover
            yield ""

    async def list_prefix(self, prefix: str) -> AsyncIterator[str]:
        if False:  # pragma: no cover
            yield ""

    async def list_dir(self, prefix: str) -> AsyncIterator[str]:
        if False:  # pragma: no cover
            yield ""


def analytical_cloud_ttfb_ms(http_requests: int, bytes_sent: int, ttfb_ms: float = 40.0, bw_mbps: float = 1000.0) -> float:
    """Estimate total sequential cloud fetch wall time from HTTP request count + payload transfer."""
    transfer_ms = (bytes_sent * 8.0 / (bw_mbps * 1e6)) * 1000.0
    return (http_requests * ttfb_ms) + transfer_ms


def _probe_vsicurl_tiff(file_path: Path, query_mode: str) -> tuple[int, int]:
    """Run GDAL /vsicurl/ crop or overview read over RangeCountingHTTPServer."""
    with serve_range_directory(file_path.parent) as srv:
        url = f"/vsicurl/{srv.base_url}/{file_path.name}"
        srv.tracker.reset()
        gdal.VSICurlClearCache()
        opts = {
            "GDAL_DISABLE_READDIR_ON_OPEN": gdal.GetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN"),
            "VSI_CACHE": gdal.GetConfigOption("VSI_CACHE"),
            "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": gdal.GetConfigOption("CPL_VSIL_CURL_ALLOWED_EXTENSIONS"),
            "CPL_VSIL_CURL_USE_HEAD": gdal.GetConfigOption("CPL_VSIL_CURL_USE_HEAD"),
        }
        gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
        gdal.SetConfigOption("VSI_CACHE", "FALSE")
        gdal.SetConfigOption("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif,.tiff")
        gdal.SetConfigOption("CPL_VSIL_CURL_USE_HEAD", "YES")
        try:
            ds = gdal.Open(url, gdal.GA_ReadOnly)
            assert ds is not None
            if query_mode == "crop_256":
                arr = ds.ReadAsArray(512, 512, 256, 256)
                assert arr.shape == (256, 256)
            elif query_mode == "overview_8x":
                arr = ds.ReadAsArray(0, 0, ds.RasterXSize, ds.RasterYSize, buf_xsize=256, buf_ysize=256)
                assert arr.shape == (256, 256)
            else:
                raise ValueError(query_mode)
            ds = None
        finally:
            for k, v in opts.items():
                gdal.SetConfigOption(k, v)
        snap = srv.tracker.snapshot()
        return int(snap["get_requests"]), int(snap["bytes_sent"])


def measure_cloud_http_range_reads(tmp_dir: Path | None = None) -> list[dict[str, Any]]:
    """Compare HTTP GET counts, bytes transferred, and 40ms TTFB latency across TIFF, COG, Zarr v2, Zarr v3."""
    own_tmp = tmp_dir is None
    ctx = tempfile.TemporaryDirectory() if own_tmp else None
    work_dir = Path(ctx.name) if ctx is not None else Path(tmp_dir)  # type: ignore[arg-type]

    try:
        h, w = 2048, 2048
        yy, xx = np.mgrid[0:h, 0:w]
        arr2d = (((xx // 4 + yy // 4) % 512) * 8 + ((xx + yy) % 7)).astype(np.uint16)

        # Build Striped TIFF (no overviews, 16-row strips) & COG (256x256 + overviews)
        striped_tif = work_dir / "striped.tif"
        tifffile.imwrite(striped_tif, arr2d, rowsperstrip=16, compression="zlib")

        src_tif = work_dir / "src.tif"
        cog_tif = work_dir / "cog.tif"
        ds = gdal.GetDriverByName("GTiff").Create(str(src_tif), w, h, 1, gdal.GDT_UInt16)
        ds.GetRasterBand(1).WriteArray(arr2d)
        ds = None
        gdal.Translate(str(cog_tif), str(src_tif), format="COG", creationOptions=["COMPRESS=DEFLATE", "BLOCKSIZE=256"])

        rows: list[dict[str, Any]] = []
        for label, fpath, qmode in [
            ("Striped TIFF (16-row strips)", striped_tif, "crop_256"),
            ("Striped TIFF (no overviews)", striped_tif, "overview_8x"),
            ("COG (256x256 + overviews)", cog_tif, "crop_256"),
            ("COG (256x256 + overviews)", cog_tif, "overview_8x"),
        ]:
            reqs, bsent = _probe_vsicurl_tiff(fpath, qmode)
            rows.append(
                {
                    "store": label,
                    "query": qmode,
                    "http_gets": reqs,
                    "bytes_sent": bsent,
                    "est_40ms_ttfb_ms": round(analytical_cloud_ttfb_ms(reqs, bsent, ttfb_ms=40.0), 2),
                }
            )

        # Build Zarr v2 vs Zarr v3 sharded stores and query 4 sub-blocks over HTTP
        tt, zy, zx = np.mgrid[0:64, 0:64, 0:64]
        cube = (np.sin(tt * 0.1) + 0.3 * np.cos(zy * 0.2) + 0.01 * zx).astype(np.float32)

        zv2_dir = work_dir / "cube_v2.zarr"
        z2 = zarr.open_array(zv2_dir, mode="w", zarr_format=2, shape=(64, 64, 64), chunks=(16, 16, 16), dtype="float32")
        z2[:] = cube

        zv3_dir = work_dir / "cube_v3.zarr"
        z3 = zarr.open_array(
            zv3_dir,
            mode="w",
            zarr_format=3,
            shape=(64, 64, 64),
            chunks=(64, 64, 64),
            dtype="float32",
            codecs=[
                zarr.codecs.ShardingCodec(
                    chunk_shape=(16, 16, 16),
                    codecs=[zarr.codecs.BytesCodec(), zarr.codecs.ZstdCodec(level=3)],
                )
            ],
        )
        z3[:] = cube

        for label, zdir in [
            ("Zarr v2 unsharded (16^3 chunks)", zv2_dir),
            ("Zarr v3 sharded (64^3 shard / 16^3)", zv3_dir),
        ]:
            with serve_range_directory(zdir) as srv:
                srv.tracker.reset()
                http_store = ReadOnlyHTTPZarrStore(srv.base_url)
                r_arr = zarr.open_array(http_store, mode="r")
                sub = r_arr[:, 16:32, 16:32]
                assert np.array_equal(sub, cube[:, 16:32, 16:32])
                snap = srv.tracker.snapshot()
                reqs = int(snap["get_requests"])
                bsent = int(snap["bytes_sent"])
                rows.append(
                    {
                        "store": label,
                        "query": "time_drill_4chunks",
                        "http_gets": reqs,
                        "bytes_sent": bsent,
                        "est_40ms_ttfb_ms": round(analytical_cloud_ttfb_ms(reqs, bsent, ttfb_ms=40.0), 2),
                    }
                )

        return rows
    finally:
        if ctx is not None:
            ctx.cleanup()


if __name__ == "__main__":
    for row in measure_cloud_http_range_reads():
        print(row)
