"""Random-access subset, 3D slice, 1D drill, overview, and HTTP Range amplification probes."""

from __future__ import annotations

import math
import re
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import zarr
from osgeo import gdal


@dataclass(frozen=True)
class RandomAccessResult:
    """One row of `random_access.parquet` matching PLAN.md §5.3 schema."""

    dataset_id: str
    container: str
    codec: str
    chunk_shape: str
    query_type: str
    wall_ms: float
    bytes_read: int
    bytes_requested: int
    read_amp: float
    pixels_decoded: int
    pixels_requested: int
    decode_amp: float
    http_range_requests: int

    def to_dict(self) -> dict[str, Any]:
        """Return dict representation suitable for DataFrame / Parquet serialization."""
        return asdict(self)


class RangeRequestTracker:
    """Thread-safe counter for HTTP Range GET/HEAD requests and bytes served."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self.get_requests = 0
            self.head_requests = 0
            self.range_requests = 0
            self.bytes_sent = 0
            self.ranges: list[tuple[int, int]] = []

    def record(self, method: str, start: int | None, end: int | None, nbytes: int) -> None:
        with self._lock:
            if method == "HEAD":
                self.head_requests += 1
            elif method == "GET":
                self.get_requests += 1
                self.bytes_sent += nbytes
                if start is not None and end is not None:
                    self.range_requests += 1
                    self.ranges.append((start, end))

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "get_requests": self.get_requests,
                "head_requests": self.head_requests,
                "range_requests": self.range_requests,
                "bytes_sent": self.bytes_sent,
                "ranges": list(self.ranges),
            }


_RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")


class _RangeHTTPRequestHandler(BaseHTTPRequestHandler):
    """HTTP/1.1 handler serving static files with RFC 9110 byte Range support."""

    protocol_version = "HTTP/1.1"

    def __init__(
        self,
        *args: Any,
        root_dir: Path,
        tracker: RangeRequestTracker,
        **kwargs: Any,
    ) -> None:
        self.root_dir = root_dir.resolve()
        self.tracker = tracker
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Suppress noisy stderr logs during benchmarks and pytest
        return

    def _resolve_target(self) -> Path | None:
        rel = self.path.split("?", 1)[0].lstrip("/")
        target = (self.root_dir / rel).resolve()
        if not str(target).startswith(str(self.root_dir)) or not target.is_file():
            return None
        return target

    def _handle_request(self, send_body: bool) -> None:
        self.close_connection = True
        target = self._resolve_target()
        if target is None:
            self.send_response(HTTPStatus.NOT_FOUND)
            self.send_header("Connection", "close")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        file_size = target.stat().st_size
        range_hdr = self.headers.get("Range")
        if range_hdr is None:
            if send_body:
                self.tracker.record("GET", None, None, file_size)
            else:
                self.tracker.record("HEAD", None, None, 0)
            self.send_response(HTTPStatus.OK)
            self.send_header("Connection", "close")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(file_size))
            self.end_headers()
            if send_body:
                with target.open("rb") as fh:
                    self.wfile.write(fh.read())
            return

        match = _RANGE_RE.match(range_hdr.strip())
        if match is None or (not match.group(1) and not match.group(2)):
            self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
            self.send_header("Connection", "close")
            self.send_header("Content-Range", f"bytes */{file_size}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        s_str, e_str = match.groups()
        if s_str and e_str:
            start = int(s_str)
            end = min(int(e_str), file_size - 1)
        elif s_str:
            start = int(s_str)
            end = file_size - 1
        else:
            suffix = int(e_str)
            start = max(0, file_size - suffix)
            end = file_size - 1

        if start > end or start >= file_size:
            self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
            self.send_header("Connection", "close")
            self.send_header("Content-Range", f"bytes */{file_size}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        length = end - start + 1
        if send_body:
            self.tracker.record("GET", start, end, length)
        else:
            self.tracker.record("HEAD", start, end, 0)
        self.send_response(HTTPStatus.PARTIAL_CONTENT)
        self.send_header("Connection", "close")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
        self.send_header("Content-Length", str(length))
        self.end_headers()

        if send_body:
            with target.open("rb") as fh:
                fh.seek(start)
                self.wfile.write(fh.read(length))

    def do_GET(self) -> None:  # noqa: N802
        self._handle_request(send_body=True)

    def do_HEAD(self) -> None:  # noqa: N802
        self._handle_request(send_body=False)


class _RangeThreadingHTTPServer(ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True


class RangeCountingHTTPServer:
    """Embedded localhost ThreadingHTTPServer with Range support and request tracking."""

    def __init__(self, root_dir: Path) -> None:
        self.root_dir = Path(root_dir).resolve()
        self.tracker = RangeRequestTracker()
        handler_cls = partial(
            _RangeHTTPRequestHandler, root_dir=self.root_dir, tracker=self.tracker
        )
        self._httpd = _RangeThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
        self._thread: threading.Thread | None = None

    @property
    def port(self) -> int:
        return int(self._httpd.server_address[1])

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> None:
        if self._thread is None:
            self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None


@contextmanager
def serve_range_directory(root_dir: Path) -> Iterator[RangeCountingHTTPServer]:
    """Context manager starting and cleanly shutting down a local HTTP Range server."""
    srv = RangeCountingHTTPServer(root_dir)
    srv.start()
    try:
        yield srv
    finally:
        srv.stop()


def _estimate_tiff_decoded_pixels(
    block_w: int, block_h: int, req_x: int, req_y: int, req_w: int, req_h: int, bands: int
) -> int:
    """Compute exact number of pixels decoded from intersecting TIFF blocks/strips."""
    bx0 = req_x // block_w
    bx1 = (req_x + req_w - 1) // block_w
    by0 = req_y // block_h
    by1 = (req_y + req_h - 1) // block_h
    n_blocks = (bx1 - bx0 + 1) * (by1 - by0 + 1)
    return n_blocks * block_w * block_h * bands


def probe_geotiff_vsicurl(
    tiff_path: Path,
    *,
    dataset_id: str,
    codec: str,
    query_type: str = "crop_256",
    crop_origin: tuple[int, int] = (0, 0),
    crop_size: tuple[int, int] = (256, 256),
    overview_factor: int | None = None,
) -> RandomAccessResult:
    """Measure read/decode amplification and HTTP Range requests via GDAL `/vsicurl/`."""
    tiff_path = Path(tiff_path).resolve()
    with serve_range_directory(tiff_path.parent) as srv:
        url = f"/vsicurl/{srv.base_url}/{tiff_path.name}"
        srv.tracker.reset()
        gdal.VSICurlClearCache()

        old_opts = {
            k: gdal.GetConfigOption(k)
            for k in (
                "GDAL_DISABLE_READDIR_ON_OPEN",
                "VSI_CACHE",
                "CPL_VSIL_CURL_ALLOWED_EXTENSIONS",
                "CPL_VSIL_CURL_USE_HEAD",
                "GDAL_HTTP_MULTIRANGE",
            )
        }
        gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
        gdal.SetConfigOption("VSI_CACHE", "FALSE")
        gdal.SetConfigOption("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif,.tiff")
        gdal.SetConfigOption("CPL_VSIL_CURL_USE_HEAD", "YES")
        gdal.SetConfigOption("GDAL_HTTP_MULTIRANGE", "SINGLE")

        try:
            t0 = time.perf_counter_ns()
            ds = gdal.Open(url, gdal.GA_ReadOnly)
            if ds is None:
                raise RuntimeError(f"GDAL failed to open {url}")
            try:
                bands = ds.RasterCount
                band1 = ds.GetRasterBand(1)
                dtype_bytes = gdal.GetDataTypeSize(band1.DataType) // 8
                block_w, block_h = band1.GetBlockSize()
                chunk_shape = f"({block_h}, {block_w})"

                if overview_factor is not None:
                    out_w = max(1, ds.RasterXSize // overview_factor)
                    out_h = max(1, ds.RasterYSize // overview_factor)
                    # Check if matching internal overview exists
                    target_band = band1
                    for i in range(band1.GetOverviewCount()):
                        ov = band1.GetOverview(i)
                        if ov.XSize <= out_w * 1.1 and ov.XSize >= out_w * 0.9:
                            target_band = ov
                            break
                    ov_bw, ov_bh = target_band.GetBlockSize()
                    arr = ds.ReadAsArray(0, 0, ds.RasterXSize, ds.RasterYSize, buf_xsize=out_w, buf_ysize=out_h)
                    req_px = int(out_w * out_h * bands)
                    dec_px = _estimate_tiff_decoded_pixels(
                        ov_bw, ov_bh, 0, 0, target_band.XSize, target_band.YSize, bands
                    )
                    q_name = f"overview_{overview_factor}x"
                else:
                    y0, x0 = crop_origin
                    ch, cw = crop_size
                    cw = min(cw, max(1, ds.RasterXSize - x0))
                    ch = min(ch, max(1, ds.RasterYSize - y0))
                    arr = ds.ReadAsArray(x0, y0, cw, ch)
                    req_px = int(cw * ch * bands)
                    dec_px = _estimate_tiff_decoded_pixels(block_w, block_h, x0, y0, cw, ch, bands)
                    q_name = query_type

                if arr is None:
                    raise RuntimeError(f"GDAL ReadAsArray returned None for {url}")
            finally:
                ds = None
            t1 = time.perf_counter_ns()
        finally:
            for k, v in old_opts.items():
                gdal.SetConfigOption(k, v)

        snap = srv.tracker.snapshot()
        bytes_read = int(snap["bytes_sent"])
        bytes_req = int(req_px * max(1, dtype_bytes))
        http_reqs = int(snap["range_requests"]) or int(snap["get_requests"])

    return RandomAccessResult(
        dataset_id=dataset_id,
        container="COG/GeoTIFF",
        codec=codec,
        chunk_shape=chunk_shape,
        query_type=q_name,
        wall_ms=(t1 - t0) / 1e6,
        bytes_read=bytes_read,
        bytes_requested=bytes_req,
        read_amp=bytes_read / max(1, bytes_req),
        pixels_decoded=dec_px,
        pixels_requested=req_px,
        decode_amp=dec_px / max(1, req_px),
        http_range_requests=http_reqs,
    )


def _slice_bounds(dim_len: int, s: slice) -> tuple[int, int]:
    start, stop, step = s.indices(dim_len)
    return start, max(start, stop)


def _count_intersecting_chunks(
    shape: tuple[int, ...], chunks: tuple[int, ...], slices: tuple[slice, ...]
) -> int:
    """Count number of N-D chunks touched by an orthogonal slice tuple."""
    total_chunks = 1
    for dim_len, c_len, s in zip(shape, chunks, slices, strict=True):
        start, stop = _slice_bounds(dim_len, s)
        if stop <= start:
            return 0
        c0 = start // c_len
        c1 = (stop - 1) // c_len
        total_chunks *= c1 - c0 + 1
    return total_chunks


def _compute_chunk_disk_bytes_zarr(store_dir: Path, array_path: str = "") -> int | None:
    """Sum compressed chunk file sizes in a local Zarr directory if inspectable."""
    root = store_dir / array_path if array_path else store_dir
    if not root.exists():
        return None
    total = 0
    for p in root.rglob("*"):
        if p.is_file() and p.name not in (".zarray", ".zattrs", ".zgroup", "zarr.json"):
            total += p.stat().st_size
    return total


def probe_zarr_subset(
    zarr_path: Path,
    *,
    dataset_id: str,
    codec: str,
    slices: tuple[slice, ...],
    query_type: str,
    array_key: str | None = None,
) -> RandomAccessResult:
    """Measure Zarr v2/v3 subset/slice/drill read and decode amplification."""
    zarr_path = Path(zarr_path)
    obj = zarr.open(str(zarr_path), mode="r")
    arr = obj[array_key] if isinstance(obj, zarr.Group) and array_key else obj
    if not isinstance(arr, zarr.Array):
        if isinstance(obj, zarr.Group):
            first_key = next(iter(obj.array_keys()))
            arr = obj[first_key]
        else:
            raise TypeError(f"Expected Zarr Array at {zarr_path}")

    chunks = tuple(arr.chunks)
    shape = tuple(arr.shape)
    n_chunks = _count_intersecting_chunks(shape, chunks, slices)
    chunk_pixels = int(math.prod(chunks))
    dec_px = n_chunks * chunk_pixels

    t0 = time.perf_counter_ns()
    sub = np.asarray(arr[slices])
    t1 = time.perf_counter_ns()

    req_px = int(sub.size)
    bytes_req = int(sub.nbytes)
    total_chunk_bytes = _compute_chunk_disk_bytes_zarr(zarr_path, array_key or "")
    total_arr_chunks = max(
        1, int(math.prod(math.ceil(s / c) for s, c in zip(shape, chunks, strict=True)))
    )
    if total_chunk_bytes is not None and total_chunk_bytes > 0:
        bytes_read = int(round((n_chunks / total_arr_chunks) * total_chunk_bytes))
    else:
        bytes_read = bytes_req

    return RandomAccessResult(
        dataset_id=dataset_id,
        container="Zarr",
        codec=codec,
        chunk_shape=str(chunks),
        query_type=query_type,
        wall_ms=(t1 - t0) / 1e6,
        bytes_read=bytes_read,
        bytes_requested=bytes_req,
        read_amp=bytes_read / max(1, bytes_req),
        pixels_decoded=dec_px,
        pixels_requested=req_px,
        decode_amp=dec_px / max(1, req_px),
        http_range_requests=0,
    )


def probe_hdf5_subset(
    h5_path: Path,
    *,
    dataset_id: str,
    codec: str,
    slices: tuple[slice, ...],
    query_type: str,
    dataset_key: str = "data",
) -> RandomAccessResult:
    """Measure HDF5 chunked subset/slice/drill read and decode amplification."""
    h5_path = Path(h5_path)
    with h5py.File(h5_path, "r") as fh:
        dset = fh[dataset_key] if dataset_key in fh else fh[next(iter(fh.keys()))]
        chunks = tuple(dset.chunks) if dset.chunks is not None else tuple(dset.shape)
        shape = tuple(dset.shape)
        n_chunks = _count_intersecting_chunks(shape, chunks, slices)
        dec_px = n_chunks * int(math.prod(chunks))
        storage_bytes = int(dset.id.get_storage_size())
        total_chunks = max(
            1, int(math.prod(math.ceil(s / c) for s, c in zip(shape, chunks, strict=True)))
        )

        t0 = time.perf_counter_ns()
        sub = np.asarray(dset[slices])
        t1 = time.perf_counter_ns()

    req_px = int(sub.size)
    bytes_req = int(sub.nbytes)
    bytes_read = (
        int(round((n_chunks / total_chunks) * storage_bytes)) if storage_bytes > 0 else bytes_req
    )

    return RandomAccessResult(
        dataset_id=dataset_id,
        container="HDF5",
        codec=codec,
        chunk_shape=str(chunks),
        query_type=query_type,
        wall_ms=(t1 - t0) / 1e6,
        bytes_read=bytes_read,
        bytes_requested=bytes_req,
        read_amp=bytes_read / max(1, bytes_req),
        pixels_decoded=dec_px,
        pixels_requested=req_px,
        decode_amp=dec_px / max(1, req_px),
        http_range_requests=0,
    )


def standard_3d_queries(shape: tuple[int, int, int]) -> dict[str, tuple[slice, ...]]:
    """Build standard XY, XZ, YZ slices and 1D time/depth drill queries for a 3D cube."""
    t_len, h, w = shape
    mt, my, mx = t_len // 2, h // 2, w // 2
    cw, ch = min(256, w), min(256, h)
    y0 = max(0, my - ch // 2)
    x0 = max(0, mx - cw // 2)
    return {
        "crop_256": (slice(mt, mt + 1), slice(y0, y0 + ch), slice(x0, x0 + cw)),
        "slice_xy": (slice(mt, mt + 1), slice(0, h), slice(0, w)),
        "slice_xz": (slice(0, t_len), slice(my, my + 1), slice(0, w)),
        "slice_yz": (slice(0, t_len), slice(0, h), slice(mx, mx + 1)),
        "drill_t": (slice(0, t_len), slice(my, my + 1), slice(mx, mx + 1)),
    }


def probe_adapter_random_access(
    adapter: Any,
    src_path: Path,
    *,
    dataset_id: str,
    chunk_shape: str = "unknown",
    slices: tuple[slice, ...] | None = None,
    overview_factors: tuple[int, ...] = (2, 4, 8, 16, 32),
) -> list[RandomAccessResult]:
    """Run subset and overview queries against any CodecAdapter implementing read_subset/overview."""
    results: list[RandomAccessResult] = []
    if slices is not None and hasattr(adapter, "read_subset"):
        sub = adapter.read_subset(src_path, slices)
        results.append(
            RandomAccessResult(
                dataset_id=dataset_id,
                container=getattr(adapter, "family", "codec"),
                codec=getattr(adapter, "name", str(adapter)),
                chunk_shape=chunk_shape,
                query_type="subset",
                wall_ms=float(sub.wall_ms),
                bytes_read=int(sub.bytes_read),
                bytes_requested=int(sub.bytes_requested),
                read_amp=float(sub.bytes_read) / max(1, int(sub.bytes_requested)),
                pixels_decoded=int(sub.pixels_decoded),
                pixels_requested=int(sub.pixels_requested),
                decode_amp=float(sub.pixels_decoded) / max(1, int(sub.pixels_requested)),
                http_range_requests=int(getattr(sub, "http_range_requests", 0)),
            )
        )
    if hasattr(adapter, "read_overview"):
        for factor in overview_factors:
            ov = adapter.read_overview(src_path, factor)
            results.append(
                RandomAccessResult(
                    dataset_id=dataset_id,
                    container=getattr(adapter, "family", "codec"),
                    codec=getattr(adapter, "name", str(adapter)),
                    chunk_shape=chunk_shape,
                    query_type=f"overview_{factor}x",
                    wall_ms=float(ov.wall_ms),
                    bytes_read=int(ov.bytes_read),
                    bytes_requested=int(ov.bytes_requested),
                    read_amp=float(ov.bytes_read) / max(1, int(ov.bytes_requested)),
                    pixels_decoded=int(ov.pixels_decoded),
                    pixels_requested=int(ov.pixels_requested),
                    decode_amp=float(ov.pixels_decoded) / max(1, int(ov.pixels_requested)),
                    http_range_requests=int(getattr(ov, "http_range_requests", 0)),
                )
            )
    return results
