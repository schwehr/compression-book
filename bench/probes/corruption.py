"""Corruption, prefix truncation, bit-flip, and dropped-chunk resilience probes."""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np


@dataclass(frozen=True)
class CorruptionResult:
    """One row of `corruption_matrix.parquet` matching PLAN.md §5.3 schema."""

    dataset_id: str
    codec: str
    fault_type: str
    exit_status: int
    crashed: bool
    pixels_recovered_pct: float
    recovered_rmse: float | None

    def to_dict(self) -> dict[str, Any]:
        """Return dict representation for DataFrame / Parquet export."""
        return asdict(self)


def inject_prefix_truncation(data: bytes, keep_pct: float) -> bytes:
    """Truncate a compressed bitstream to `keep_pct`% prefix (e.g. 10.0 to 99.0)."""
    pct = max(0.0, min(100.0, float(keep_pct)))
    n = max(0, int(math.floor(len(data) * (pct / 100.0))))
    return data[:n]


def inject_bitflip(
    data: bytes,
    *,
    region: str = "payload",
    offset_frac: float = 0.5,
    bit_idx: int = 0,
    header_bytes: int = 64,
) -> bytes:
    """Flip a single bit in the header or payload of a compressed byte buffer."""
    if not data:
        return data
    buf = bytearray(data)
    hdr_end = min(len(buf), max(1, header_bytes))
    if region == "header":
        pos = min(hdr_end - 1, max(0, int(round((hdr_end - 1) * offset_frac))))
    elif region == "payload":
        start = hdr_end if len(buf) > hdr_end else 0
        span = max(0, len(buf) - 1 - start)
        pos = start + int(round(span * max(0.0, min(1.0, offset_frac))))
    else:
        raise ValueError(f"Unknown bitflip region: {region!r}")

    buf[pos] ^= 1 << (bit_idx % 8)
    return bytes(buf)


def inject_dropped_blocks(
    data: bytes,
    *,
    drop_pct: float,
    block_size: int = 4096,
    header_bytes: int = 64,
    seed: int = 559677208,
) -> bytes:
    """Zero out `drop_pct`% of payload blocks inside a single-file compressed stream."""
    if not data:
        return data
    buf = bytearray(data)
    start = min(len(buf), header_bytes)
    payload_len = len(buf) - start
    if payload_len <= 0:
        return bytes(buf)

    eff_bs = max(1, min(block_size, payload_len))
    n_blocks = max(1, math.ceil(payload_len / eff_bs))
    n_drop = max(1, int(round(n_blocks * (max(0.0, min(100.0, drop_pct)) / 100.0))))
    n_drop = min(n_drop, n_blocks)

    rng = np.random.default_rng(seed)
    chosen = rng.choice(n_blocks, size=n_drop, replace=False)
    for b_idx in chosen:
        b0 = start + int(b_idx) * eff_bs
        b1 = min(len(buf), b0 + eff_bs)
        buf[b0:b1] = b"\x00" * (b1 - b0)
    return bytes(buf)


def inject_dropped_directory_chunks(
    src_dir: Path,
    dst_dir: Path,
    *,
    drop_pct: float,
    seed: int = 559677208,
) -> int:
    """Copy a chunked store (e.g. Zarr) to `dst_dir` and delete `drop_pct`% of chunk files."""
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    shutil.copytree(src_dir, dst_dir)

    meta_names = {".zarray", ".zattrs", ".zgroup", ".zmetadata", "zarr.json"}
    chunk_files = sorted(
        p for p in dst_dir.rglob("*") if p.is_file() and p.name not in meta_names
    )
    if not chunk_files:
        return 0

    n_drop = max(1, int(round(len(chunk_files) * (max(0.0, min(100.0, drop_pct)) / 100.0))))
    n_drop = min(n_drop, len(chunk_files))
    rng = np.random.default_rng(seed)
    chosen = rng.choice(len(chunk_files), size=n_drop, replace=False)
    for idx in chosen:
        chunk_files[int(idx)].unlink()
    return n_drop


def compute_recovery_metrics(
    ref: np.ndarray,
    recovered: np.ndarray | None,
    *,
    pixels_recovered_pct: float | None = None,
) -> tuple[float, float | None]:
    """Compute (pixels_recovered_pct, recovered_rmse) against reference array."""
    if recovered is None:
        return 0.0, None
    rec = np.asarray(recovered)
    if rec.size == 0:
        return 0.0, None

    if rec.shape != ref.shape:
        # Handle partial strip/row decode where fewer rows were decoded
        common_slices = tuple(slice(0, min(a, b)) for a, b in zip(ref.shape, rec.shape, strict=False))
        if len(common_slices) != ref.ndim:
            return 0.0, None
        ref_sub = ref[common_slices]
        rec_sub = rec[common_slices]
    else:
        ref_sub = ref
        rec_sub = rec

    if np.issubdtype(rec_sub.dtype, np.floating) or np.iscomplexobj(rec_sub):
        valid = np.isfinite(rec_sub) & np.isfinite(ref_sub)
    else:
        valid = np.ones(rec_sub.shape, dtype=bool)

    if not np.any(valid):
        return 0.0, None

    computed_pct = 100.0 * float(np.sum(valid)) / float(ref.size)
    pct = float(pixels_recovered_pct) if pixels_recovered_pct is not None else computed_pct
    if np.iscomplexobj(ref_sub) or np.iscomplexobj(rec_sub):
        diff = np.abs(rec_sub[valid].astype(np.complex128) - ref_sub[valid].astype(np.complex128))
        rmse = float(np.sqrt(np.mean(diff**2)))
    else:
        diff = rec_sub[valid].astype(np.float64) - ref_sub[valid].astype(np.float64)
        rmse = float(np.sqrt(np.mean(diff**2)))
    return pct, rmse


def decode_in_subprocess(
    module_func: str,
    corrupted_path: Path,
    ref_shape: tuple[int, ...],
    ref_dtype: str,
    timeout_s: float = 10.0,
) -> tuple[int, bool, np.ndarray | None]:
    """Run a decoder function in a fresh subprocess to isolate C-level crashes/hangs.

    `module_func` must be `"pkg.mod:func"` taking `(Path)` and returning an ndarray.
    """
    mod_name, fn_name = module_func.split(":", 1)
    with tempfile.TemporaryDirectory() as tmp:
        out_npy = Path(tmp) / "decoded.npy"
        script = (
            "import importlib, numpy as np\n"
            "from pathlib import Path\n"
            f"mod = importlib.import_module({mod_name!r})\n"
            f"fn = getattr(mod, {fn_name!r})\n"
            f"arr = fn(Path({str(corrupted_path)!r}))\n"
            "if arr is not None:\n"
            "    out_arr = np.asarray(arr)\n"
            "    if out_arr.dtype != object:\n"
            f"        np.save({str(out_npy)!r}, out_arr)\n"
        )
        try:
            proc = subprocess.run(
                [sys.executable, "-c", script],
                capture_output=True,
                timeout=timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return 124, True, None

        crashed = proc.returncode < 0 or proc.returncode >= 128
        arr = np.load(out_npy) if out_npy.exists() else None
        return int(proc.returncode), crashed, arr


def run_fault_suite(
    compressed_path: Path,
    ref_array: np.ndarray,
    *,
    dataset_id: str,
    codec: str,
    decode_fn: Callable[[Path], np.ndarray | None] | None = None,
    adapter: Any | None = None,
    mode_cfg: dict[str, Any] | None = None,
    truncation_pcts: tuple[float, ...] = (10.0, 25.0, 50.0, 75.0, 90.0, 99.0),
    drop_pcts: tuple[float, ...] = (1.0, 10.0, 25.0),
    seed: int = 559677208,
) -> list[CorruptionResult]:
    """Inject truncation, header/payload bit-flips, and chunk drops and record survival."""
    compressed_path = Path(compressed_path)
    mode = mode_cfg or {}
    results: list[CorruptionResult] = []
    is_dir = compressed_path.is_dir()

    def _attempt(fault_name: str, target_path: Path) -> CorruptionResult:
        if adapter is not None and hasattr(adapter, "partial_decode"):
            try:
                pr = adapter.partial_decode(target_path, mode)
                pct, rmse = compute_recovery_metrics(
                    ref_array,
                    getattr(pr, "array", None),
                    pixels_recovered_pct=getattr(pr, "pixels_recovered_pct", None),
                )
                return CorruptionResult(
                    dataset_id=dataset_id,
                    codec=codec,
                    fault_type=fault_name,
                    exit_status=int(getattr(pr, "exit_status", 0)),
                    crashed=bool(getattr(pr, "crashed", False)),
                    pixels_recovered_pct=pct,
                    recovered_rmse=rmse,
                )
            except Exception:
                return CorruptionResult(
                    dataset_id=dataset_id,
                    codec=codec,
                    fault_type=fault_name,
                    exit_status=1,
                    crashed=False,
                    pixels_recovered_pct=0.0,
                    recovered_rmse=None,
                )

        if decode_fn is None:
            raise ValueError("Provide either `adapter` with partial_decode or `decode_fn`")

        try:
            arr = decode_fn(target_path)
            pct, rmse = compute_recovery_metrics(ref_array, arr)
            return CorruptionResult(
                dataset_id=dataset_id,
                codec=codec,
                fault_type=fault_name,
                exit_status=0,
                crashed=False,
                pixels_recovered_pct=pct,
                recovered_rmse=rmse,
            )
        except Exception:
            return CorruptionResult(
                dataset_id=dataset_id,
                codec=codec,
                fault_type=fault_name,
                exit_status=1,
                crashed=False,
                pixels_recovered_pct=0.0,
                recovered_rmse=None,
            )

    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        if is_dir:
            for pct in drop_pcts:
                fault_dir = tmp_dir / f"drop_{int(pct)}"
                inject_dropped_directory_chunks(
                    compressed_path, fault_dir, drop_pct=pct, seed=seed
                )
                results.append(_attempt(f"drop_chunk_{int(pct)}pct", fault_dir))
            return results

        raw_bytes = compressed_path.read_bytes()
        suffix = compressed_path.suffix

        for pct in truncation_pcts:
            p = tmp_dir / f"trunc_{int(pct)}{suffix}"
            p.write_bytes(inject_prefix_truncation(raw_bytes, pct))
            results.append(_attempt(f"truncate_{int(pct)}", p))

        for region in ("header", "payload"):
            p = tmp_dir / f"bitflip_{region}{suffix}"
            p.write_bytes(inject_bitflip(raw_bytes, region=region))
            results.append(_attempt(f"bitflip_{region}", p))

        for pct in drop_pcts:
            p = tmp_dir / f"drop_{int(pct)}{suffix}"
            p.write_bytes(inject_dropped_blocks(raw_bytes, drop_pct=pct, seed=seed))
            results.append(_attempt(f"drop_chunk_{int(pct)}pct", p))

    return results
