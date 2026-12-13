"""Deterministic benchmark corpus package (synthetic grid, 15 domains, open samples)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import PIL.Image
from osgeo import gdal

from bench.corpus.fetch_open_samples import fetch_open_samples
from bench.corpus.make_domain_datasets import DOMAIN_CATEGORIES, generate_domain_datasets
from bench.corpus.make_synthetic_grid import (
    DEFAULT_SEED,
    GRID_DTYPES,
    PANELS,
    generate_synthetic_grid,
)
from bench.corpus.manifest import build_corpus_manifest, verify_corpus_manifest

gdal.UseExceptions()

__all__ = [
    "DEFAULT_SEED",
    "DOMAIN_CATEGORIES",
    "GRID_DTYPES",
    "PANELS",
    "build_corpus_manifest",
    "ensure_corpus",
    "fetch_open_samples",
    "generate_domain_datasets",
    "generate_synthetic_grid",
    "load_dataset_array",
    "verify_corpus_manifest",
]


def ensure_corpus(
    output_dir: str | Path,
    *,
    profile: str = "small",
    seed: int = DEFAULT_SEED,
    samples_dir: str | Path | None = "data/samples",
    force: bool = False,
) -> dict[str, Any]:
    """Ensures synthetic grids + 15 domain datasets + corpus_manifest.json exist."""
    root = Path(output_dir)
    manifest_path = root / "corpus_manifest.json"
    if not force and manifest_path.exists() and not verify_corpus_manifest(manifest_path):
        import json

        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        if data.get("profile") == profile and data.get("seed") == seed:
            return data

    sdir = Path(samples_dir) if samples_dir is not None else None
    if sdir is not None and not sdir.exists():
        sdir = None

    generate_synthetic_grid(
        root / "synthetic_grid",
        profile=profile,
        seed=seed,
        samples_dir=sdir,
    )
    generate_domain_datasets(
        root,
        profile=profile,
        seed=seed,
        samples_dir=sdir,
    )
    return build_corpus_manifest(
        root,
        profile=profile,
        seed=seed,
        samples_dir=sdir,
    )


def load_dataset_array(entry: dict[str, Any]) -> np.ndarray:
    """Loads a dataset entry from corpus_manifest.json as a NumPy array."""
    fpath = Path(entry["abs_path"])
    suffix = fpath.suffix.lower()
    if suffix == ".npy":
        return np.load(fpath)
    if suffix in (".tif", ".tiff"):
        ds = gdal.Open(str(fpath))
        try:
            arr = ds.ReadAsArray()
        finally:
            ds = None
        return np.ascontiguousarray(arr)
    if suffix == ".png":
        with PIL.Image.open(fpath) as img:
            return np.asarray(img)
    if suffix == ".fits":
        from astropy.io import fits

        with fits.open(fpath) as hdul:
            return np.ascontiguousarray(hdul[0].data)
    raise ValueError(f"Unsupported dataset format: {fpath}")
