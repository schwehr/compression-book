"""Verify manuscript numeric claims against bench/results/ Parquet/CSV outputs."""

from __future__ import annotations

import argparse
import re
import shlex
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._common import discover_book_qmds  # noqa: E402

BENCH_QUERY_RE = re.compile(r"<!--\s*bench:query\s+(.*?)\s*-->", re.DOTALL)


@dataclass(frozen=True)
class BenchQuery:
    """Parsed <!-- bench:query ... --> assertion."""

    file: str
    filter_expr: str
    metric: str
    agg: str
    expected: float
    tol: float


def parse_bench_query_attrs(attr_str: str) -> BenchQuery:
    """Parse key=value attributes inside a bench:query HTML comment."""
    tokens = shlex.split(attr_str)
    attrs: dict[str, str] = {}
    for tok in tokens:
        if "=" not in tok:
            raise ValueError(f"Malformed bench:query token '{tok}'")
        k, v = tok.split("=", 1)
        attrs[k.strip()] = v.strip()

    required = ("file", "metric", "expected")
    for req in required:
        if req not in attrs:
            raise ValueError(f"bench:query missing required attribute '{req}'")

    return BenchQuery(
        file=attrs["file"],
        filter_expr=attrs.get("filter", ""),
        metric=attrs["metric"],
        agg=attrs.get("agg", "median").lower(),
        expected=float(attrs["expected"]),
        tol=float(attrs.get("tol", "0.01")),
    )


def _load_table(results_dir: Path, filename: str) -> pd.DataFrame:
    path = results_dir / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing benchmark result file: {path}")
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix == ".csv":
        return pd.read_csv(path)
    raise ValueError(f"Unsupported benchmark result format: {path.suffix}")


def _aggregate(series: pd.Series, agg: str) -> float:
    if series.empty:
        raise ValueError("Filtered benchmark slice is empty")
    if agg == "median":
        return float(series.median())
    if agg == "mean":
        return float(series.mean())
    if agg == "min":
        return float(series.min())
    if agg == "max":
        return float(series.max())
    if agg == "sum":
        return float(series.sum())
    if agg == "count":
        return float(series.count())
    if agg == "first":
        return float(series.iloc[0])
    raise ValueError(f"Unsupported aggregation '{agg}'")


def check_bench_consistency(root: Path) -> tuple[list[str], int]:
    """Validate all <!-- bench:query ... --> directives in book .qmd files."""
    qmds = discover_book_qmds(root)
    all_qmds = [p for group in qmds.values() for p in group]
    results_dir = root / "bench" / "results"
    cache: dict[str, pd.DataFrame] = {}
    errors: list[str] = []
    checked = 0

    for qmd in all_qmds:
        rel = qmd.relative_to(root).as_posix()
        text = qmd.read_text(encoding="utf-8")
        for match in BENCH_QUERY_RE.finditer(text):
            checked += 1
            try:
                q = parse_bench_query_attrs(match.group(1))
                if q.file not in cache:
                    cache[q.file] = _load_table(results_dir, q.file)
                df = cache[q.file]
                if q.filter_expr:
                    df = df.query(q.filter_expr)
                if q.metric not in df.columns:
                    raise KeyError(f"Column '{q.metric}' not found in {q.file}")
                actual = _aggregate(df[q.metric], q.agg)
                if abs(actual - q.expected) > q.tol:
                    errors.append(
                        f"{rel}: bench mismatch for {q.file} ({q.filter_expr}) "
                        f"{q.agg}({q.metric})={actual:.6g}, expected {q.expected:.6g} ± {q.tol}"
                    )
            except Exception as exc:
                errors.append(f"{rel}: {exc}")

    return errors, checked


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify manuscript claims against bench/results/.")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Repository root.")
    args = parser.parse_args(argv)
    root = args.root.resolve()

    errors, checked = check_bench_consistency(root)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print(f"OK: checked {checked} bench:query assertion(s) with 0 mismatches.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
