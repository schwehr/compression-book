"""Base interfaces, result dataclasses, and utilities for codec adapters."""

from __future__ import annotations

import json
import resource
import struct
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

_FRAME_MAGIC = b"CMPF01\x00\x00"


@dataclass(slots=True)
class EncodeResult:
    """Result returned by ``CodecAdapter.encode``."""

    compressed_bytes: int
    encode_s: float
    peak_rss_mb: float = 0.0
    cpu_ins: int | None = None
    lib_version: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class DecodeResult:
    """Result returned by ``CodecAdapter.decode``."""

    array: np.ndarray
    decode_s: float
    peak_rss_mb: float = 0.0
    cpu_ins: int | None = None
    lib_version: str = ""


@dataclass(slots=True)
class SubsetResult:
    """Result returned by ``CodecAdapter.read_subset``."""

    array: np.ndarray
    wall_ms: float
    bytes_read: int
    bytes_requested: int
    pixels_decoded: int
    pixels_requested: int
    http_range_requests: int = 0


@dataclass(slots=True)
class OverviewResult:
    """Result returned by ``CodecAdapter.read_overview``."""

    array: np.ndarray
    wall_ms: float
    factor: int = 1
    bytes_read: int = 0
    bytes_requested: int = 0
    pixels_decoded: int = 0
    pixels_requested: int = 0
    http_range_requests: int = 0


@dataclass(slots=True)
class PartialResult:
    """Result returned by ``CodecAdapter.partial_decode``."""

    exit_status: int
    crashed: bool
    pixels_recovered_pct: float
    array: np.ndarray | None = None
    error: str | None = None


def current_rss_mb() -> float:
    """Return current process maximum resident set size in MiB."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def path_size_bytes(path: Path | str) -> int:
    """Return total byte size of a file or directory tree."""
    p = Path(path)
    if not p.exists():
        return 0
    if p.is_file():
        return p.stat().st_size
    total = 0
    for child in p.rglob("*"):
        if child.is_file():
            total += child.stat().st_size
    return total


def write_framed_payload(dst_path: Path | str, payload: bytes, meta: dict[str, Any]) -> int:
    """Write a raw bitstream with a compact self-describing metadata header.

    Returns the length of ``payload`` (excluding framing header) so benchmarks
    measure pure codec bitstream bytes.
    """
    p = Path(dst_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    header = json.dumps(meta, separators=(",", ":"), sort_keys=True).encode("utf-8")
    with p.open("wb") as fh:
        fh.write(_FRAME_MAGIC)
        fh.write(struct.pack("<I", len(header)))
        fh.write(header)
        fh.write(payload)
    return len(payload)


def read_framed_payload(src_path: Path | str) -> tuple[dict[str, Any], bytes]:
    """Read a framed payload written by :func:`write_framed_payload`."""
    raw = Path(src_path).read_bytes()
    if len(raw) < len(_FRAME_MAGIC) + 4 or raw[: len(_FRAME_MAGIC)] != _FRAME_MAGIC:
        raise ValueError("Invalid or corrupted framed codec stream header")
    off = len(_FRAME_MAGIC)
    (hlen,) = struct.unpack("<I", raw[off : off + 4])
    off += 4
    if off + hlen > len(raw):
        raise ValueError("Truncated framed codec metadata header")
    meta = json.loads(raw[off : off + hlen].decode("utf-8"))
    payload = raw[off + hlen :]
    return meta, payload


def normalize_slices(shape: tuple[int, ...], slices: tuple[slice, ...]) -> tuple[slice, ...]:
    """Normalize a slice tuple to match ``shape`` dimensions."""
    norm: list[slice] = []
    for i, dim in enumerate(shape):
        if i < len(slices):
            start, stop, step = slices[i].indices(dim)
            norm.append(slice(start, stop, step))
        else:
            norm.append(slice(0, dim, 1))
    return tuple(norm)


def slice_shape(slices: tuple[slice, ...]) -> tuple[int, ...]:
    """Compute resulting shape for normalized slices."""
    out: list[int] = []
    for s in slices:
        start, stop, step = s.start, s.stop, s.step
        step = 1 if step is None else step
        if step > 0:
            n = max(0, (stop - start + step - 1) // step)
        else:
            n = max(0, (start - stop - step - 1) // (-step))
        out.append(n)
    return tuple(out)


class CodecAdapter(ABC):
    """Uniform adapter interface for all compression codecs and containers."""

    name: str = ""
    family: str = ""
    supported_dtypes: tuple[str, ...] = ()
    supports_lossless: bool = True
    supports_lossy: bool = False
    supports_error_bound: bool = False
    supports_random_access: bool = False

    def is_available(self) -> bool:
        """Return True if the backing codec library/CLI is usable in this environment."""
        return True

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        """Return True if this adapter can process ``array`` under ``mode_cfg``."""
        _ = mode_cfg
        return str(array.dtype) in self.supported_dtypes

    @abstractmethod
    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        """Encode ``array`` to ``dst_path`` and return timing/size metrics."""

    @abstractmethod
    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        """Decode ``src_path`` into a NumPy array and return timing metrics."""

    def read_subset(
        self,
        src_path: Path | str,
        slices: tuple[slice, ...],
    ) -> SubsetResult:
        """Read an arbitrary N-D slice subset, defaulting to full decode + slice."""
        t0 = time.perf_counter_ns()
        dec = self.decode(src_path, {})
        arr = dec.array
        norm = normalize_slices(arr.shape, slices)
        sub = np.ascontiguousarray(arr[norm])
        wall_ms = (time.perf_counter_ns() - t0) / 1e6
        total_bytes = path_size_bytes(src_path)
        req_bytes = int(sub.nbytes)
        return SubsetResult(
            array=sub,
            wall_ms=wall_ms,
            bytes_read=total_bytes,
            bytes_requested=req_bytes,
            pixels_decoded=int(arr.size),
            pixels_requested=int(sub.size),
            http_range_requests=0,
        )

    def read_overview(self, src_path: Path | str, factor: int) -> OverviewResult:
        """Read a ``factor``x subsampled overview, defaulting to full decode + stride."""
        if factor < 1:
            raise ValueError(f"Overview factor must be >= 1, got {factor}")
        t0 = time.perf_counter_ns()
        dec = self.decode(src_path, {})
        arr = dec.array
        if arr.ndim == 2:
            ov = np.ascontiguousarray(arr[::factor, ::factor])
        elif arr.ndim == 3:
            # Handle both (H, W, C) and (C, H, W) cleanly by subsampling spatial dims
            if arr.shape[2] <= 16 and arr.shape[0] > 16 and arr.shape[1] > 16:
                ov = np.ascontiguousarray(arr[::factor, ::factor, :])
            else:
                ov = np.ascontiguousarray(arr[:, ::factor, ::factor])
        else:
            sl = tuple(slice(None, None, factor) for _ in range(arr.ndim))
            ov = np.ascontiguousarray(arr[sl])
        wall_ms = (time.perf_counter_ns() - t0) / 1e6
        total_bytes = path_size_bytes(src_path)
        return OverviewResult(
            array=ov,
            wall_ms=wall_ms,
            factor=factor,
            bytes_read=total_bytes,
            bytes_requested=int(ov.nbytes),
            pixels_decoded=int(arr.size),
            pixels_requested=int(ov.size),
            http_range_requests=0,
        )

    def partial_decode(
        self,
        corrupted_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> PartialResult:
        """Attempt resilient decoding of a corrupted/truncated artifact."""
        try:
            dec = self.decode(corrupted_path, mode_cfg)
            return PartialResult(
                exit_status=0,
                crashed=False,
                pixels_recovered_pct=100.0,
                array=dec.array,
                error=None,
            )
        except Exception as exc:
            return PartialResult(
                exit_status=1,
                crashed=False,
                pixels_recovered_pct=0.0,
                array=None,
                error=f"{type(exc).__name__}: {exc}",
            )
