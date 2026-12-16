"""Chapter 27 companion: programmatic complexity, CCN, and dependency census.

Combines ``lizard`` static source analysis (SLOC, function count, average and
max cyclomatic complexity) on local codec/benchmark modules and an embedded
clean-room C QOI decoder snippet with live ``ldd`` shared-library dependency
auditing on compiled ``imagecodecs`` extension binaries.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import imagecodecs
import lizard

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


CLEAN_ROOM_QOI_DECODE_C = r"""
#include <stdint.h>
#include <stddef.h>

int qoi_decode_rgb24(const uint8_t *src, size_t src_len, uint8_t *dst, size_t npix) {
    uint8_t idx[64 * 3] = {0};
    uint8_t r = 0, g = 0, b = 0;
    size_t p = 0, out = 0;
    while (out < npix * 3 && p < src_len) {
        uint8_t tag = src[p++];
        if (tag == 0xFE) {
            if (p + 3 > src_len) return -1;
            r = src[p++]; g = src[p++]; b = src[p++];
        } else if ((tag & 0xC0) == 0x00) {
            size_t k = (size_t)(tag & 0x3F) * 3u;
            r = idx[k]; g = idx[k + 1]; b = idx[k + 2];
        } else if ((tag & 0xC0) == 0x40) {
            r += (uint8_t)(((tag >> 4) & 3) - 2);
            g += (uint8_t)(((tag >> 2) & 3) - 2);
            b += (uint8_t)((tag & 3) - 2);
        } else if ((tag & 0xC0) == 0x80) {
            if (p >= src_len) return -1;
            uint8_t b2 = src[p++];
            int dg = (int)(tag & 0x3F) - 32;
            r += (uint8_t)(dg + ((b2 >> 4) & 0x0F) - 8);
            g += (uint8_t)dg;
            b += (uint8_t)(dg + (b2 & 0x0F) - 8);
        } else {
            int run = (int)(tag & 0x3F) + 1;
            while (run-- > 0 && out < npix * 3) {
                dst[out++] = r; dst[out++] = g; dst[out++] = b;
            }
            continue;
        }
        size_t h = (size_t)((r * 3 + g * 5 + b * 7 + 255 * 11) & 63) * 3u;
        idx[h] = r; idx[h + 1] = g; idx[h + 2] = b;
        dst[out++] = r; dst[out++] = g; dst[out++] = b;
    }
    return (out == npix * 3) ? 0 : -1;
}
"""


@dataclass(frozen=True)
class SourceComplexityRow:
    """Static complexity metrics for a source file or directory."""

    target: str
    language: str
    nloc: int
    function_count: int
    ccn_avg: float
    ccn_max: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class BinaryDependencyRow:
    """Compiled binary footprint and shared-library dependency count."""

    extension: str
    size_kb: float
    shared_lib_deps: int
    dependencies: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def analyze_source_file(path: Path, *, label: str | None = None, language: str = "Python") -> SourceComplexityRow:
    """Runs lizard on a source file and summarizes NLOC and cyclomatic complexity."""
    info = lizard.analyze_file(str(path))
    ccns = [fn.cyclomatic_complexity for fn in info.function_list]
    ccn_avg = sum(ccns) / len(ccns) if ccns else 0.0
    ccn_max = max(ccns) if ccns else 0
    return SourceComplexityRow(
        target=label or str(path.relative_to(REPO_ROOT)),
        language=language,
        nloc=int(info.nloc),
        function_count=len(ccns),
        ccn_avg=round(ccn_avg, 2),
        ccn_max=int(ccn_max),
    )


def analyze_clean_room_qoi_c() -> SourceComplexityRow:
    """Measures static complexity of the self-contained C QOI RGB24 decoder."""
    with tempfile.TemporaryDirectory() as tmp:
        c_path = Path(tmp) / "qoi_decode_mini.c"
        c_path.write_text(CLEAN_ROOM_QOI_DECODE_C.strip() + "\n", encoding="utf-8")
        return analyze_source_file(c_path, label="clean_room_qoi_decode.c", language="C")


def inspect_shared_lib_deps(so_path: Path) -> BinaryDependencyRow:
    """Uses `ldd` (when present) to count linked shared libraries for a binary."""
    ldd_exe = shutil.which("ldd")
    deps: list[str] = []
    if ldd_exe is not None:
        proc = subprocess.run([ldd_exe, str(so_path)], capture_output=True, text=True, check=False, timeout=5)
        for line in proc.stdout.splitlines():
            m = re.match(r"^\s*([^\s=>]+)\s*(?:=>|\()", line)
            if m and not m.group(1).startswith("linux-vdso"):
                deps.append(m.group(1))
    return BinaryDependencyRow(
        extension=so_path.name,
        size_kb=round(so_path.stat().st_size / 1024.0, 1),
        shared_lib_deps=len(deps),
        dependencies=sorted(set(deps)),
    )


def run_complexity_census() -> dict[str, Any]:
    """Collects source complexity rows and compiled extension dependency stats."""
    source_rows: list[SourceComplexityRow] = [analyze_clean_room_qoi_c()]
    for rel in (
        "bench/metrics/complexity.py",
        "bench/metrics/math_metrics.py",
        "bench/corpus/manifest.py",
        "bench/probes/lang_compare.py",
    ):
        fpath = REPO_ROOT / rel
        if fpath.exists():
            source_rows.append(analyze_source_file(fpath))

    ic_dir = Path(imagecodecs.__file__).parent
    binary_rows: list[BinaryDependencyRow] = []
    for prefix in ("_qoi", "_lerc", "_zfp", "_blosc2", "_jpeg2k", "_jpegxl"):
        matches = sorted(ic_dir.glob(f"{prefix}*.so"))
        if matches:
            binary_rows.append(inspect_shared_lib_deps(matches[0]))

    return {
        "sources": [r.to_dict() for r in source_rows],
        "binaries": [b.to_dict() for b in binary_rows],
    }


def main() -> None:
    print(json.dumps(run_complexity_census(), indent=2))


if __name__ == "__main__":
    main()
