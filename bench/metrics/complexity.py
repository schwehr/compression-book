"""Code complexity, LOC, cyclomatic complexity, and shared-library dependency census."""

from __future__ import annotations

import csv
import importlib
import json
import re
import shutil
import subprocess
import warnings
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

import lizard

_LANG_EXTENSIONS: dict[str, str] = {
    ".c": "C",
    ".h": "C",
    ".cc": "C++",
    ".cpp": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".hh": "C++",
    ".rs": "Rust",
    ".py": "Python",
    ".go": "Go",
}


@dataclass(frozen=True)
class ComplexityRecord:
    """One row of `complexity_census.csv` matching PLAN.md §5.3 schema."""

    codec: str
    library: str
    version: str
    c_cpp_rust_loc: int | None
    cyclomatic_avg: float | None
    cyclomatic_max: int | None
    shared_lib_deps: int | None
    spec_pages: int | None
    clean_room_score: int | None


def _count_file_loc_builtin(path: Path) -> int:
    """Count non-blank, non-single-line-comment source lines for C/C++/Rust/Python/Go."""
    ext = path.suffix.lower()
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    if ext == ".py":
        return sum(1 for ln in lines if ln.strip() and not ln.lstrip().startswith("#"))

    loc = 0
    in_block = False
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        if in_block:
            if "*/" in s:
                in_block = False
            continue
        if s.startswith("/*"):
            if "*/" not in s[2:]:
                in_block = True
            continue
        if s.startswith("//"):
            continue
        loc += 1
    return loc


def count_loc_by_language(paths: list[Path] | Path) -> dict[str, int]:
    """Count lines of code by language (uses `tokei`/`cloc` if available, else built-in)."""
    path_list = [paths] if isinstance(paths, Path) else list(paths)
    existing = [p for p in path_list if p.exists()]
    if not existing:
        return {}

    tokei_exe = shutil.which("tokei")
    if tokei_exe is not None:
        proc = subprocess.run(
            [tokei_exe, "--output", "json", *(str(p) for p in existing)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0:
            try:
                data = json.loads(proc.stdout)
                out: dict[str, int] = {}
                for lang, info in data.items():
                    if lang != "Total" and isinstance(info, dict) and "code" in info:
                        out[lang] = int(info["code"])
                if out:
                    return out
            except json.JSONDecodeError:
                pass

    counts: dict[str, int] = {}
    for root in existing:
        files = [root] if root.is_file() else [p for p in root.rglob("*") if p.is_file()]
        for fp in files:
            lang = _LANG_EXTENSIONS.get(fp.suffix.lower())
            if lang is None:
                continue
            counts[lang] = counts.get(lang, 0) + _count_file_loc_builtin(fp)
    return counts


def analyze_cyclomatic_complexity(paths: list[Path] | Path) -> dict[str, Any]:
    """Measure cyclomatic complexity across files or directories using `lizard`."""
    path_list = [paths] if isinstance(paths, Path) else list(paths)
    files: list[str] = []
    for root in path_list:
        if not root.exists():
            continue
        if root.is_file():
            files.append(str(root))
        else:
            for fp in root.rglob("*"):
                if fp.is_file() and fp.suffix.lower() in _LANG_EXTENSIONS:
                    files.append(str(fp))

    if not files:
        return {"function_count": 0, "nloc": 0, "cyclomatic_avg": 0.0, "cyclomatic_max": 0}

    ccns: list[int] = []
    total_nloc = 0
    for fpath in files:
        info = lizard.analyze_file(fpath)
        total_nloc += int(info.nloc)
        for fn in info.function_list:
            ccns.append(int(fn.cyclomatic_complexity))

    if not ccns:
        return {"function_count": 0, "nloc": total_nloc, "cyclomatic_avg": 0.0, "cyclomatic_max": 0}

    return {
        "function_count": len(ccns),
        "nloc": total_nloc,
        "cyclomatic_avg": round(sum(ccns) / len(ccns), 3),
        "cyclomatic_max": max(ccns),
    }


def count_shared_lib_deps(binary_or_so: Path | str) -> tuple[int, list[str]]:
    """Run `ldd` on an ELF binary or shared library and return (count, sorted_lib_names)."""
    target = Path(binary_or_so)
    if not target.exists():
        raise FileNotFoundError(f"Binary or shared object not found: {target}")
    ldd_exe = shutil.which("ldd")
    if ldd_exe is None:
        return 0, []

    proc = subprocess.run([ldd_exe, str(target)], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return 0, []

    libs: set[str] = set()
    for line in proc.stdout.splitlines():
        s = line.strip()
        if not s or "not a dynamic executable" in s:
            continue
        if "linux-vdso.so" in s or "ld-linux" in s:
            continue
        name = s.split("=>")[0].strip().split()[0]
        if name:
            libs.add(name)
    sorted_libs = sorted(libs)
    return len(sorted_libs), sorted_libs


def count_spec_pages(spec_path: Path | str) -> int | None:
    """Measure specification page count from a local PDF (`pdfinfo`) or RFC text file."""
    path = Path(spec_path)
    if not path.exists():
        return None
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        pdfinfo_exe = shutil.which("pdfinfo")
        if pdfinfo_exe is not None:
            proc = subprocess.run([pdfinfo_exe, str(path)], capture_output=True, text=True, check=False)
            if proc.returncode == 0:
                m = re.search(r"^Pages:\s+(\d+)", proc.stdout, flags=re.MULTILINE)
                if m:
                    return int(m.group(1))
        raw = path.read_bytes()
        counts = [int(m.group(1)) for m in re.finditer(rb"/Count\s+(\d+)", raw)]
        return max(counts) if counts else None

    text = path.read_text(encoding="utf-8", errors="replace")
    form_feeds = text.count("\f")
    if form_feeds > 0:
        return form_feeds + (0 if text.endswith("\f") else 1)
    lines = max(1, len(text.splitlines()))
    return max(1, (lines + 57) // 58)


def find_module_shared_object(module_name: str) -> Path | None:
    """Locate the compiled `.so` file backing a Python extension module, if any."""
    try:
        mod = importlib.import_module(module_name)
    except ImportError:
        return None
    mod_file = getattr(mod, "__file__", None)
    if mod_file and mod_file.endswith(".so"):
        return Path(mod_file)
    return None


def measure_source_complexity(
    codec: str,
    library: str,
    version: str,
    source_paths: list[Path] | Path | None = None,
    *,
    binary_or_so: Path | str | None = None,
    spec_path: Path | str | None = None,
    spec_pages: int | None = None,
    clean_room_score: int | None = None,
) -> ComplexityRecord:
    """Measure LOC, lizard cyclomatic complexity, spec pages, and shared-lib dependencies."""
    c_cpp_rust_loc: int | None = None
    cyc_avg: float | None = None
    cyc_max: int | None = None

    if source_paths is not None:
        loc_map = count_loc_by_language(source_paths)
        native_loc = sum(loc_map.get(lang, 0) for lang in ("C", "C++", "Rust"))
        c_cpp_rust_loc = native_loc if native_loc > 0 else sum(loc_map.values())
        cyc = analyze_cyclomatic_complexity(source_paths)
        cyc_avg = float(cyc["cyclomatic_avg"])
        cyc_max = int(cyc["cyclomatic_max"])

    deps_count: int | None = None
    if binary_or_so is not None and Path(binary_or_so).exists():
        deps_count, _ = count_shared_lib_deps(binary_or_so)

    measured_pages = spec_pages
    if measured_pages is None and spec_path is not None:
        measured_pages = count_spec_pages(spec_path)

    return ComplexityRecord(
        codec=codec,
        library=library,
        version=version,
        c_cpp_rust_loc=c_cpp_rust_loc,
        cyclomatic_avg=cyc_avg,
        cyclomatic_max=cyc_max,
        shared_lib_deps=deps_count,
        spec_pages=measured_pages,
        clean_room_score=clean_room_score,
    )


def collect_installed_codec_census() -> list[ComplexityRecord]:
    """Collect live shared-library dependency counts & versions for installed codec libraries."""
    probes: list[tuple[str, str, str, str | None]] = [
        ("QOI", "imagecodecs._qoi", "imagecodecs", None),
        ("LZ4", "imagecodecs._lz4", "imagecodecs", None),
        ("PNG", "imagecodecs._png", "imagecodecs", None),
        ("JPEG", "imagecodecs._jpeg8", "imagecodecs", None),
        ("ZSTD", "imagecodecs._zstd", "imagecodecs", None),
        ("DEFLATE", "imagecodecs._deflate", "imagecodecs", None),
        ("LERC", "imagecodecs._lerc", "imagecodecs", None),
        ("JPEG2K", "imagecodecs._jpeg2k", "imagecodecs", None),
        ("HTJ2K", "imagecodecs._htj2k", "imagecodecs", None),
        ("JPEGXL", "imagecodecs._jpegxl", "imagecodecs", None),
        ("JPEGLS", "imagecodecs._jpegls", "imagecodecs", None),
        ("WEBP", "imagecodecs._webp", "imagecodecs", None),
        ("AVIF", "imagecodecs._avif", "imagecodecs", None),
        ("OPENEXR", "imagecodecs._exr", "imagecodecs", None),
        ("SZ3", "imagecodecs._sz3", "imagecodecs", None),
        ("SPERR", "imagecodecs._sperr", "imagecodecs", None),
        ("ZFP", "imagecodecs._zfp", "imagecodecs", None),
        ("PCODEC", "imagecodecs._pcodec", "imagecodecs", None),
        ("AEC", "imagecodecs._aec", "imagecodecs", None),
        ("BLOSC2", "blosc2.blosc2_ext", "blosc2", None),
        ("GDAL_GTiff", "osgeo._gdal", "osgeo.gdal", None),
    ]
    records: list[ComplexityRecord] = []
    for codec, ext_mod, pkg_name, _ in probes:
        so_path = find_module_shared_object(ext_mod)
        version = "unavailable"
        try:
            pkg = importlib.import_module(pkg_name)
            version = str(getattr(pkg, "__version__", getattr(pkg, "version_info", "unknown")))
        except ImportError:
            pass
        deps: int | None = None
        if so_path is not None:
            deps, _ = count_shared_lib_deps(so_path)
        records.append(
            ComplexityRecord(
                codec=codec,
                library=ext_mod,
                version=version,
                c_cpp_rust_loc=None,
                cyclomatic_avg=None,
                cyclomatic_max=None,
                shared_lib_deps=deps,
                spec_pages=None,
                clean_room_score=None,
            )
        )
    return records


def _clean_room_score_from_loc(loc: int | None) -> int | None:
    if loc is None:
        return None
    if loc < 1000:
        return 5
    if loc < 5000:
        return 4
    if loc < 20000:
        return 3
    if loc < 80000:
        return 2
    return 1


def _pkg_version(pkg_name: str) -> str:
    try:
        pkg = importlib.import_module(pkg_name)
        return str(getattr(pkg, "__version__", getattr(pkg, "version_info", "unknown")))
    except ImportError:
        return "unavailable"


def _ensure_shallow_clone(repo_url: str, dst_dir: Path) -> str | None:
    git_exe = shutil.which("git")
    if git_exe is None:
        return None
    if not (dst_dir / ".git").exists():
        dst_dir.parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(
            [git_exe, "clone", "--depth", "1", "--quiet", repo_url, str(dst_dir)],
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        if proc.returncode != 0:
            shutil.rmtree(dst_dir, ignore_errors=True)
            warnings.warn(f"Failed to clone {repo_url}: {proc.stderr.strip()}", stacklevel=2)
            return None
    sha_proc = subprocess.run(
        [git_exe, "-C", str(dst_dir), "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    return sha_proc.stdout.strip() if sha_proc.returncode == 0 else None


def _ensure_spec_file(spec_url: str, dst_path: Path) -> Path | None:
    if dst_path.exists() and dst_path.stat().st_size > 0:
        return dst_path
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = Request(spec_url, headers={"User-Agent": "compression-book-bench/1.0"})
        with urlopen(req, timeout=20) as resp:
            dst_path.write_bytes(resp.read())
        return dst_path
    except Exception as exc:
        warnings.warn(f"Failed to download spec {spec_url}: {exc}", stacklevel=2)
        return None


def collect_full_complexity_census(
    cache_dir: Path = Path("bench/cache/upstream_sources"),
) -> list[ComplexityRecord]:
    """Measure upstream C/C++/Rust LOC, cyclomatic complexity, deps, and RFC pages."""
    cache_dir = cache_dir.resolve()
    specs_dir = cache_dir / "specs"
    # (codec, repo_slug, repo_url, subpath, ext_mod, pkg_name, rfc_url)
    targets: list[tuple[str, str, str, str, str, str, str | None]] = [
        ("QOI", "qoi", "https://github.com/phoboslab/qoi.git", "qoi.h", "imagecodecs._qoi", "imagecodecs", None),
        ("LZ4", "lz4", "https://github.com/lz4/lz4.git", "lib", "imagecodecs._lz4", "imagecodecs", None),
        ("DEFLATE", "libdeflate", "https://github.com/ebiggers/libdeflate.git", "lib", "imagecodecs._deflate", "imagecodecs", "https://www.rfc-editor.org/rfc/rfc1951.txt"),
        ("AEC", "libaec", "https://github.com/MathisRosenhauer/libaec.git", "src", "imagecodecs._aec", "imagecodecs", None),
        ("LERC", "lerc", "https://github.com/Esri/lerc.git", "src/LercLib", "imagecodecs._lerc", "imagecodecs", None),
        ("JPEGLS", "charls", "https://github.com/team-charls/charls.git", "src", "imagecodecs._jpegls", "imagecodecs", None),
        ("ZFP", "zfp", "https://github.com/LLNL/zfp.git", "src", "imagecodecs._zfp", "imagecodecs", None),
        ("SPERR", "sperr", "https://github.com/NCAR/SPERR.git", "src", "imagecodecs._sperr", "imagecodecs", None),
        ("SZ3", "sz3", "https://github.com/szcompressor/SZ3.git", "include/SZ3", "imagecodecs._sz3", "imagecodecs", None),
        ("PCODEC", "pcodec", "https://github.com/pcodec/pcodec.git", "pco/src", "imagecodecs._pcodec", "imagecodecs", None),
        ("PNG", "libpng", "https://github.com/pnggroup/libpng.git", ".", "imagecodecs._png", "imagecodecs", None),
        ("ZSTD", "zstd", "https://github.com/facebook/zstd.git", "lib", "imagecodecs._zstd", "imagecodecs", "https://www.rfc-editor.org/rfc/rfc8878.txt"),
        ("BLOSC2", "c-blosc2", "https://github.com/Blosc/c-blosc2.git", "blosc", "blosc2.blosc2_ext", "blosc2", None),
        ("HTJ2K", "openjph", "https://github.com/aous72/OpenJPH.git", "src/core", "imagecodecs._htj2k", "imagecodecs", None),
        ("JPEG2K", "openjpeg", "https://github.com/uclouvain/openjpeg.git", "src/lib/openjp2", "imagecodecs._jpeg2k", "imagecodecs", None),
        ("WEBP", "libwebp", "https://github.com/webmproject/libwebp.git", "src", "imagecodecs._webp", "imagecodecs", "https://www.rfc-editor.org/rfc/rfc9649.txt"),
        ("TIFF", "libtiff", "https://gitlab.com/libtiff/libtiff.git", "libtiff", "imagecodecs._tiff", "imagecodecs", None),
        ("JPEGXL", "libjxl", "https://github.com/libjxl/libjxl.git", "lib/jxl", "imagecodecs._jpegxl", "imagecodecs", None),
        ("AVIF", "libavif", "https://github.com/AOMediaCodec/libavif.git", "src", "imagecodecs._avif", "imagecodecs", None),
        ("AV1_AOM", "aom", "https://aomedia.googlesource.com/aom", "av1", "imagecodecs._avif", "imagecodecs", None),
    ]

    records: list[ComplexityRecord] = []
    for codec, slug, repo_url, subpath, ext_mod, pkg_name, rfc_url in targets:
        repo_dir = cache_dir / slug
        sha = _ensure_shallow_clone(repo_url, repo_dir)
        pkg_ver = _pkg_version(pkg_name)
        ver_str = f"{pkg_ver} (upstream {sha})" if sha else pkg_ver
        so_path = find_module_shared_object(ext_mod)

        source_paths: list[Path] | Path | None = None
        if sha is not None:
            if slug == "libpng":
                source_paths = sorted(
                    p
                    for p in repo_dir.iterdir()
                    if p.is_file() and p.name.startswith("png") and p.suffix.lower() in (".c", ".h")
                )
            else:
                sub = repo_dir / subpath
                if sub.exists():
                    source_paths = sub

        spec_path: Path | None = None
        if rfc_url is not None:
            spec_path = _ensure_spec_file(rfc_url, specs_dir / Path(rfc_url).name)

        lib_label = "libavif-muxer" if slug == "libavif" else slug
        rec = measure_source_complexity(
            codec=codec,
            library=f"{lib_label} ({ext_mod})",
            version=ver_str,
            source_paths=source_paths,
            binary_or_so=so_path,
            spec_path=spec_path,
        )
        records.append(
            ComplexityRecord(
                codec=rec.codec,
                library=rec.library,
                version=rec.version,
                c_cpp_rust_loc=rec.c_cpp_rust_loc,
                cyclomatic_avg=rec.cyclomatic_avg,
                cyclomatic_max=rec.cyclomatic_max,
                shared_lib_deps=rec.shared_lib_deps,
                spec_pages=rec.spec_pages,
                clean_room_score=_clean_room_score_from_loc(rec.c_cpp_rust_loc),
            )
        )
    return records


def write_complexity_census_csv(records: list[ComplexityRecord], dst_path: Path) -> Path:
    """Write complexity census rows to CSV matching `complexity_census.csv` schema."""
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "codec",
        "library",
        "version",
        "c_cpp_rust_loc",
        "cyclomatic_avg",
        "cyclomatic_max",
        "shared_lib_deps",
        "spec_pages",
        "clean_room_score",
    ]
    with dst_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for rec in records:
            writer.writerow(asdict(rec))
    return dst_path
