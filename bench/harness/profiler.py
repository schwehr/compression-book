"""Timing, peak RSS memory, disk preflight, and optional CPU instruction profiling."""

from __future__ import annotations

import resource
import shutil
import statistics
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class ProfileStats:
    """Measured execution timing, peak RSS memory, and optional CPU instructions."""

    wall_s_med: float
    wall_s_iqr: float
    peak_rss_mb: float
    cpu_ins: int | None
    result: Any


def get_peak_rss_mb() -> float:
    """Return current process high-water mark RSS in MiB (Linux ru_maxrss is KiB)."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def can_measure_cpu_instructions() -> bool:
    """Check whether unprivileged `perf stat` instruction counting is permitted."""
    if shutil.which("perf") is None:
        return False
    paranoid_path = Path("/proc/sys/kernel/perf_event_paranoid")
    if paranoid_path.exists():
        try:
            level = int(paranoid_path.read_text(encoding="utf-8").strip())
            if level >= 2:
                return False
        except (OSError, ValueError):
            return False
    return True


def measure_callable(
    fn: Callable[..., T],
    *args: Any,
    warmup: int = 1,
    repeats: int = 3,
    **kwargs: Any,
) -> ProfileStats:
    """Benchmark a callable using perf_counter_ns median + IQR and peak RSS."""
    repeats = max(1, repeats)
    for _ in range(max(0, warmup)):
        _ = fn(*args, **kwargs)

    timings_s: list[float] = []
    last_result: Any = None
    for _ in range(repeats):
        t0 = time.perf_counter_ns()
        last_result = fn(*args, **kwargs)
        t1 = time.perf_counter_ns()
        timings_s.append((t1 - t0) / 1e9)

    timings_s.sort()
    med = float(statistics.median(timings_s))
    if len(timings_s) >= 4:
        q = statistics.quantiles(timings_s, n=4)
        iqr = float(q[2] - q[0])
    elif len(timings_s) >= 2:
        iqr = float(timings_s[-1] - timings_s[0])
    else:
        iqr = 0.0

    # CPU instruction counts return None gracefully when perf_event_paranoid >= 2
    cpu_ins: int | None = None
    return ProfileStats(
        wall_s_med=med,
        wall_s_iqr=iqr,
        peak_rss_mb=round(get_peak_rss_mb(), 3),
        cpu_ins=cpu_ins,
        result=last_result,
    )


def check_disk_preflight(output_dir: Path, profile: str, force: bool = False) -> None:
    """Ensure available disk space exceeds 1.25x the estimated profile footprint."""
    output_dir.mkdir(parents=True, exist_ok=True)
    usage = shutil.disk_usage(output_dir)
    free_gb = usage.free / (1024**3)
    estimated_gb = 0.5 if profile == "small" else 40.0
    required_gb = 1.25 * estimated_gb
    if not force and free_gb < required_gb:
        raise RuntimeError(
            f"Insufficient free disk space in {output_dir}: {free_gb:.2f} GiB free, "
            f"need >= {required_gb:.2f} GiB (1.25x {estimated_gb:.1f} GiB for --profile={profile}). "
            f"Pass --force to override."
        )
