"""Corpus manifest generator and SHA-256 integrity verifier.

Aggregates ``synthetic_grid/manifest.json``, ``domains/domains_manifest.json``,
and optional ``data/samples/`` metadata into ``corpus_manifest.json`` with
file SHA-256 checksums, dimensions, dtypes, domain tags, and provenance metadata.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bench.corpus.make_domain_datasets import DOMAIN_CATEGORIES
from bench.corpus.make_synthetic_grid import DEFAULT_SEED

DTYPE_BYTES: dict[str, int] = {
    "bool": 1,
    "uint8": 1,
    "int8": 1,
    "uint8_rgb": 1,
    "uint16": 2,
    "int16": 2,
    "uint16_spectral": 2,
    "float16": 2,
    "uint32": 4,
    "int32": 4,
    "float32": 4,
    "int64": 8,
    "float64": 8,
    "complex64": 8,
    "complex128": 16,
}


def sha256_file(path: Path) -> str:
    """Computes the hex SHA-256 digest of a file on disk."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def raw_bytes_for(shape: Sequence[int], dtype: str) -> int:
    """Computes uncompressed element count * itemsize bytes."""
    n_elems = 1
    for dim in shape:
        n_elems *= int(dim)
    return n_elems * DTYPE_BYTES.get(dtype, 4)


def build_corpus_manifest(
    corpus_dir: str | Path,
    *,
    profile: str = "small",
    seed: int = DEFAULT_SEED,
    samples_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Builds and writes ``corpus_manifest.json`` under ``corpus_dir``."""
    root = Path(corpus_dir)
    root.mkdir(parents=True, exist_ok=True)
    datasets: list[dict[str, Any]] = []

    grid_manifest_path = root / "synthetic_grid" / "manifest.json"
    if grid_manifest_path.exists():
        grid_meta = json.loads(grid_manifest_path.read_text(encoding="utf-8"))
        for key, info in grid_meta.get("files", {}).items():
            fpath = Path(info["abs_path"]) if "abs_path" in info else root / "synthetic_grid" / info["path"]
            rel = str(fpath.relative_to(root)) if fpath.is_relative_to(root) else str(fpath)
            dtype = info["dtype"]
            shape = info["shape"]
            datasets.append(
                {
                    "dataset_id": info.get("id", f"example_grid_{key}"),
                    "category_num": 0,
                    "domain": "00_synthetic_grid",
                    "domain_tags": ["synthetic_grid", "example_grid", dtype],
                    "format": fpath.suffix.lstrip("."),
                    "path": rel,
                    "abs_path": str(fpath.resolve()),
                    "shape": shape,
                    "dtype": dtype,
                    "nodata": info.get("nodata"),
                    "raw_bytes": raw_bytes_for(shape, dtype),
                    "bytes": fpath.stat().st_size,
                    "file_sha256": sha256_file(fpath),
                    "data_sha256": info.get("sha256"),
                    "provenance": {
                        "source": "bench.corpus.make_synthetic_grid",
                        "license": "CC0-1.0",
                        "seed": grid_meta.get("generator", {}).get("seed", seed),
                        "panel_count": grid_meta.get("grid", {}).get("panel_count"),
                    },
                }
            )

    domains_manifest_path = root / "domains" / "domains_manifest.json"
    if domains_manifest_path.exists():
        dom_meta = json.loads(domains_manifest_path.read_text(encoding="utf-8"))
        for rec in dom_meta.get("datasets", []):
            fpath = Path(rec["abs_path"]) if "abs_path" in rec else root / rec["path"]
            rel = str(fpath.relative_to(root)) if fpath.is_relative_to(root) else str(fpath)
            dtype = rec["dtype"]
            shape = rec["shape"]
            datasets.append(
                {
                    "dataset_id": rec["dataset_id"],
                    "category_num": rec["category_num"],
                    "domain": rec["domain"],
                    "domain_tags": rec.get("tags", [rec["domain"]]),
                    "format": rec.get("format", fpath.suffix.lstrip(".")),
                    "path": rel,
                    "abs_path": str(fpath.resolve()),
                    "shape": shape,
                    "dtype": dtype,
                    "nodata": rec.get("nodata"),
                    "raw_bytes": raw_bytes_for(shape, dtype),
                    "bytes": fpath.stat().st_size,
                    "file_sha256": sha256_file(fpath),
                    "data_sha256": rec.get("sha256"),
                    "provenance": {
                        "source": rec.get("provenance", "synthetic_deterministic"),
                        "license": "CC0-1.0",
                        "seed": dom_meta.get("seed", seed),
                    },
                }
            )

    samples_meta: list[dict[str, Any]] = []
    if samples_dir is not None and Path(samples_dir).exists():
        for spath in sorted(Path(samples_dir).iterdir()):
            if spath.is_file() and not spath.name.startswith("."):
                samples_meta.append(
                    {
                        "filename": spath.name,
                        "abs_path": str(spath.resolve()),
                        "bytes": spath.stat().st_size,
                        "file_sha256": sha256_file(spath),
                    }
                )

    present_categories = sorted({int(d["category_num"]) for d in datasets if int(d["category_num"]) >= 1})
    expected_categories = [c[0] for c in DOMAIN_CATEGORIES]
    manifest = {
        "schema_version": 1,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "profile": profile,
        "seed": seed,
        "corpus_dir": str(root.resolve()),
        "dataset_count": len(datasets),
        "total_bytes": sum(d["bytes"] for d in datasets),
        "total_raw_bytes": sum(d["raw_bytes"] for d in datasets),
        "categories_present": present_categories,
        "all_15_categories_present": present_categories == expected_categories,
        "datasets": datasets,
        "open_samples": samples_meta,
    }
    out_path = root / "corpus_manifest.json"
    out_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def verify_corpus_manifest(manifest_path: str | Path, *, require_all_15: bool = True) -> list[str]:
    """Verifies file existence, sizes, SHA-256 digests, and category coverage."""
    mpath = Path(manifest_path)
    if not mpath.exists():
        return [f"Missing manifest: {mpath}"]
    data = json.loads(mpath.read_text(encoding="utf-8"))
    errors: list[str] = []
    root = Path(data.get("corpus_dir", mpath.parent))

    for entry in data.get("datasets", []):
        fpath = Path(entry["abs_path"]) if "abs_path" in entry else root / entry["path"]
        if not fpath.exists():
            errors.append(f"Missing dataset file: {fpath}")
            continue
        actual_size = fpath.stat().st_size
        if actual_size != entry["bytes"]:
            errors.append(f"Size mismatch for {entry['dataset_id']}: {actual_size} != {entry['bytes']}")
        actual_sha = sha256_file(fpath)
        if actual_sha != entry["file_sha256"]:
            errors.append(f"SHA-256 mismatch for {entry['dataset_id']}: {actual_sha} != {entry['file_sha256']}")

    if require_all_15:
        present = {int(d["category_num"]) for d in data.get("datasets", []) if int(d["category_num"]) >= 1}
        missing = sorted(set(range(1, 16)) - present)
        if missing:
            errors.append(f"Missing domain categories: {missing}")

    return errors


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Build or verify corpus_manifest.json.")
    parser.add_argument("--corpus_dir", required=True)
    parser.add_argument("--profile", choices=("small", "full"), default="small")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--samples_dir", default="data/samples")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    if args.verify:
        errs = verify_corpus_manifest(Path(args.corpus_dir) / "corpus_manifest.json")
        if errs:
            raise SystemExit("\n".join(errs))
        print("OK: corpus_manifest.json verified")
    else:
        manifest = build_corpus_manifest(args.corpus_dir, profile=args.profile, seed=args.seed, samples_dir=args.samples_dir)
        print(
            json.dumps(
                {
                    "dataset_count": manifest["dataset_count"],
                    "total_mb": round(manifest["total_bytes"] / (1024 * 1024), 2),
                    "all_15_categories_present": manifest["all_15_categories_present"],
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
