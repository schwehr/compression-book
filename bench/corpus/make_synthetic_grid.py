"""Deterministic synthetic compression diagnostic grid extending example_grid.

Extends Kurt Schwehr's 83-panel, 14-family ``example_grid`` (Rows 0-13) with
3 compression-diagnostic rows (Rows 14-16: quantization/predictor/IEEE-754
subnormal probes, extended noise families, and block/chroma/bitplane stressors)
for a total of 101 panels separated by 100 px guards.

Generates aligned GeoTIFFs across ``uint8``, ``int16``, ``float32``,
``float64``, ``complex64``, 3-band ``uint8_rgb``, and 8-band
``uint16_spectral``, plus a 3D spatiotemporal ``float32`` diagnostic cube and
``manifest.json``.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import os
import time
import zlib
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import PIL.Image
import PIL.ImageDraw
import PIL.ImageFont
import scipy.ndimage
import scipy.spatial
from osgeo import gdal, osr

gdal.UseExceptions()

VERSION = "1.0.0"
DEFAULT_SEED = 559677208
VALUE_LIMIT = 1000.0
ROWS = 17
ORIGINAL_ROWS = 14
NODATA_ROW = 13
COLUMNS = 6

GRID_DTYPES = (
    "uint8",
    "int16",
    "float32",
    "float64",
    "complex64",
    "uint8_rgb",
    "uint16_spectral",
)

FAMILIES = {
    0: "calibration",
    1: "categorical",
    2: "lines",
    3: "checkers",
    4: "frequency",
    5: "sparse",
    6: "steps",
    7: "diagonal",
    8: "terrain",
    9: "terraces",
    10: "slopes",
    11: "noise",
    12: "imagery",
    13: "nodata",
    14: "quant_predictor",
    15: "noise_extended",
    16: "compression_stress",
}

FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/Roboto-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)

CLASS_CODES = (-1000, -750, -500, -250, 250, 500, 750, 1000)
NLCD_CODES = (11, 21, 22, 23, 24, 31, 41, 42, 43, 52, 71, 81, 82, 90, 95)
CALIB_VALUES = (1000, -1000, 333, -777)
MODE_A, MODE_B, MODE_C, MODE_D = 100, -200, 300, -400
LINE_SPACINGS = (2, 3, 4, 5, 8, 16, 32)
LINE_ANGLES = (5, 15, 30, 45, 60, 75)
CHECKER_PAIRS = ((-1000, 1000), (0, 1000), (-1000, 0), (500, 1000))
GRATING_PERIODS = (2.5, 3, 4, 5, 6, 8, 12, 16)
USAF_WIDTHS = (1, 2, 3, 4, 6, 8, 12, 16)
SQUARE_SIZES = (1, 2, 3, 4, 5, 7, 8, 9, 15, 16, 17, 31, 32, 33)
DISK_DIAMETERS = (1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 40, 48, 64)
BAR_WIDTHS = (1, 2, 3, 4, 6, 8, 12, 16)
STEP_HEIGHTS = (1, 2, 3, 5, 10, 50, 200)
PEAK_SIGMAS = (1, 2, 4, 8, 16, 32, 64, 150)
NOISE_SCALES = (8, 32, 128)
TEXT_CAP_HEIGHTS = (192, 128, 64, 32, 16, 8)
TEXT = "Google"


def _round_up(value: int, multiple: int) -> int:
    return -(-value // multiple) * multiple


@dataclasses.dataclass(frozen=True)
class Layout:
    """Grid geometry with explicit guard bands and alignment."""

    panel_px: int = 1024
    guard_px: int = 100
    margin_px: int = 100
    columns: int = COLUMNS
    rows: int = ROWS
    overview_count: int = 5

    @property
    def pitch(self) -> int:
        return self.panel_px + self.guard_px

    @property
    def align(self) -> int:
        return 2**self.overview_count

    @property
    def raw_width(self) -> int:
        return 2 * self.margin_px + self.columns * self.panel_px + (self.columns - 1) * self.guard_px

    @property
    def raw_height(self) -> int:
        return 2 * self.margin_px + self.rows * self.panel_px + (self.rows - 1) * self.guard_px

    @property
    def width(self) -> int:
        return _round_up(self.raw_width, self.align)

    @property
    def height(self) -> int:
        return _round_up(self.raw_height, self.align)

    def panel_origin(self, row: int, col: int) -> tuple[int, int]:
        return (self.margin_px + col * self.pitch, self.margin_px + row * self.pitch)

    def validate(self) -> None:
        if self.panel_px < 64 or self.panel_px % 8:
            raise ValueError("panel_px must be a multiple of 8 and >= 64")
        if self.guard_px < 0 or self.margin_px < 0:
            raise ValueError("guard_px and margin_px must be >= 0")


@dataclasses.dataclass(frozen=True)
class Subregion:
    """A rectangle inside a panel in panel-relative coordinates."""

    id: str
    x: int
    y: int
    w: int
    h: int
    params: dict[str, Any] = dataclasses.field(default_factory=dict)

    def to_json(self) -> dict[str, Any]:
        out: dict[str, Any] = {"id": self.id, "x": self.x, "y": self.y, "w": self.w, "h": self.h}
        if self.params:
            out["params"] = self.params
        return out


@dataclasses.dataclass
class PanelResult:
    """Generated panel array and optional metadata/masks/multi-channel overrides."""

    values: np.ndarray
    nodata_mask: np.ndarray | None = None
    params: dict[str, Any] = dataclasses.field(default_factory=dict)
    subregions: list[Subregion] = dataclasses.field(default_factory=list)
    raw_float64: np.ndarray | None = None
    complex_values: np.ndarray | None = None
    rgb_values: np.ndarray | None = None


class Assets:
    """Loads permissive local assets with deterministic offline fallbacks."""

    def __init__(
        self,
        samples_dir: Path | None = None,
        font_path: str | None = None,
    ):
        self.samples_dir = samples_dir
        self._font_path = font_path
        self._font_cache: dict[int, PIL.ImageFont.FreeTypeFont | PIL.ImageFont.ImageFont] = {}
        self._cat_rgb: np.ndarray | None = None
        self._logo_rgba: np.ndarray | None = None
        self._satellite: np.ndarray | None = None

    @property
    def font_path(self) -> str | None:
        if self._font_path and os.path.exists(self._font_path):
            return self._font_path
        for cand in FONT_CANDIDATES:
            if os.path.exists(cand):
                return cand
        return None

    def font(self, size: int) -> PIL.ImageFont.FreeTypeFont | PIL.ImageFont.ImageFont:
        if size not in self._font_cache:
            path = self.font_path
            if path is not None:
                self._font_cache[size] = PIL.ImageFont.truetype(path, size)
            else:
                self._font_cache[size] = PIL.ImageFont.load_default()
        return self._font_cache[size]

    @property
    def cat_rgb(self) -> np.ndarray:
        """Chelsea the cat (skimage CC0) as uint8 RGB."""
        if self._cat_rgb is not None:
            return self._cat_rgb
        if self.samples_dir is not None:
            cand = self.samples_dir / "chelsea_cat.png"
            if cand.exists():
                with PIL.Image.open(cand) as img:
                    self._cat_rgb = np.asarray(img.convert("RGB"), dtype=np.uint8)
                    return self._cat_rgb
        try:
            import skimage.data

            self._cat_rgb = np.asarray(skimage.data.chelsea(), dtype=np.uint8)
        except Exception:
            rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(DEFAULT_SEED + 1)))
            y, x = np.mgrid[0:300, 0:451]
            r = np.clip(128 + 80 * np.sin(x / 35.0) + rng.normal(0, 12, (300, 451)), 0, 255)
            g = np.clip(110 + 70 * np.cos(y / 30.0) + rng.normal(0, 10, (300, 451)), 0, 255)
            b = np.clip(90 + 60 * np.sin((x + y) / 45.0) + rng.normal(0, 10, (300, 451)), 0, 255)
            self._cat_rgb = np.stack([r, g, b], axis=-1).astype(np.uint8)
        return self._cat_rgb

    @property
    def cat(self) -> np.ndarray:
        """Chelsea the cat as float64 grayscale in [0, 255]."""
        rgb = self.cat_rgb.astype(np.float64)
        return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]

    @property
    def logo(self) -> np.ndarray:
        """Synthetic geometric globe/raster logo as float64 RGBA in [0, 255]."""
        if self._logo_rgba is not None:
            return self._logo_rgba
        size = 512
        img = PIL.Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = PIL.ImageDraw.Draw(img)
        draw.ellipse([24, 24, size - 24, size - 24], fill=(26, 115, 232, 255), outline=(255, 255, 255, 255), width=10)
        for lat in range(-60, 61, 30):
            y = size // 2 + int((lat / 90.0) * (size // 2 - 36))
            draw.line([(40, y), (size - 40, y)], fill=(255, 255, 255, 220), width=5)
        for rx in (70, 140, 200):
            draw.ellipse([size // 2 - rx, 28, size // 2 + rx, size - 28], outline=(174, 203, 250, 220), width=5)
        draw.polygon([(120, 320), (220, 190), (295, 275), (365, 165), (415, 320)], fill=(52, 168, 83, 240))
        self._logo_rgba = np.asarray(img, dtype=np.float64)
        return self._logo_rgba

    @property
    def satellite(self) -> np.ndarray:
        """Landsat-like panchromatic coastal/island chip (float64)."""
        if self._satellite is not None:
            return self._satellite
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(DEFAULT_SEED + 2)))
        n = 1024
        cy, cx = np.mgrid[0:n, 0:n].astype(np.float64) + 0.5
        base = scipy.ndimage.gaussian_filter(rng.standard_normal((n, n)), 42.0, mode="wrap")
        detail = scipy.ndimage.gaussian_filter(rng.standard_normal((n, n)), 5.0, mode="wrap")
        bank = np.exp(-(((cx - 520) / 260) ** 2 + ((cy - 540) / 140) ** 2))
        land = (base + 0.35 * detail + 0.65 * bank) > 0.12
        bathy = 8000.0 + 4000.0 * bank + 1200.0 * base
        land_tex = 14000.0 + 3500.0 * detail + 1800.0 * np.sin(cx / 25.0) * np.cos(cy / 25.0)
        chip = np.where(land, land_tex, bathy) + rng.normal(0.0, 220.0, (n, n))
        self._satellite = np.clip(chip, 100.0, 32000.0)
        return self._satellite


@dataclasses.dataclass(frozen=True)
class PanelContext:
    size: int
    origin: tuple[int, int]
    rng: np.random.Generator
    assets: Assets


@dataclasses.dataclass(frozen=True)
class PanelSpec:
    panel_id: str
    row: int
    col: int
    family: str
    generator: Callable[[PanelContext], PanelResult]
    designed_integer: bool
    uses_nodata: bool
    label: str


PANELS: dict[str, PanelSpec] = {}


def register_panel(
    panel_id: str,
    row: int,
    col: int,
    *,
    designed_integer: bool,
    label: str,
) -> Callable[[Callable[[PanelContext], PanelResult]], Callable[[PanelContext], PanelResult]]:
    """Decorator registering a panel generator at (row, col)."""

    def decorator(fn: Callable[[PanelContext], PanelResult]) -> Callable[[PanelContext], PanelResult]:
        if panel_id in PANELS:
            raise ValueError(f"Duplicate panel {panel_id}")
        for spec in PANELS.values():
            if (spec.row, spec.col) == (row, col):
                raise ValueError(f"Slot {(row, col)} already used by {spec.panel_id}")
        PANELS[panel_id] = PanelSpec(
            panel_id=panel_id,
            row=row,
            col=col,
            family=FAMILIES[row],
            generator=fn,
            designed_integer=designed_integer,
            uses_nodata=(row == NODATA_ROW),
            label=label,
        )
        return fn

    return decorator


def panel_rng(seed: int, panel_id: str) -> np.random.Generator:
    seq = np.random.SeedSequence([seed, zlib.crc32(panel_id.encode("utf-8"))])
    return np.random.Generator(np.random.PCG64(seq))


def round_half_away(values: np.ndarray) -> np.ndarray:
    return np.sign(values) * np.floor(np.abs(values) + 0.5)


def grid_xy(n: int, m: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    h = n if m is None else m
    y, x = np.mgrid[0:h, 0:n].astype(np.float64)
    return x, y


def centers(n: int, m: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    x, y = grid_xy(n, m)
    return x + 0.5, y + 0.5


def pm(mask: np.ndarray, hi: float = 1000.0, lo: float = -1000.0) -> np.ndarray:
    return np.where(mask, hi, lo).astype(np.float64)


def quadrants(n: int) -> list[tuple[int, int, int, int]]:
    h = n // 2
    return [(0, 0, h, h), (h, 0, n - h, h), (0, h, h, n - h), (h, h, n - h, n - h)]


def normalize(values: np.ndarray, percentile: float = 99.9) -> np.ndarray:
    centered = values - np.mean(values)
    scale = np.percentile(np.abs(centered), percentile)
    if scale <= 0:
        return np.zeros_like(values)
    return np.clip(centered / scale * VALUE_LIMIT, -VALUE_LIMIT, VALUE_LIMIT)


def draw_mask(n: int, draw_fn: Callable[[PIL.ImageDraw.ImageDraw], None], m: int | None = None) -> np.ndarray:
    img = PIL.Image.new("L", (n, n if m is None else m), 0)
    draw_fn(PIL.ImageDraw.Draw(img))
    return np.asarray(img) > 127


def peaks_function(n: int) -> np.ndarray:
    cx, cy = centers(n)
    x = cx / n * 6.0 - 3.0
    y = cy / n * 6.0 - 3.0
    return (
        3 * (1 - x) ** 2 * np.exp(-(x**2) - (y + 1) ** 2)
        - 10 * (x / 5 - x**3 - y**5) * np.exp(-(x**2) - y**2)
        - 1.0 / 3.0 * np.exp(-((x + 1) ** 2) - y**2)
    )


def scaled_peaks(n: int) -> np.ndarray:
    z = peaks_function(n)
    return z * (VALUE_LIMIT / np.max(np.abs(z)))


def _cells(n: int, count: int = 8) -> int:
    return n // count


def _fill_rect(arr: np.ndarray, x: int, y: int, w: int, h: int, value: float) -> None:
    arr[max(y, 0) : max(y + h, 0), max(x, 0) : max(x + w, 0)] = value


def _res(
    values: np.ndarray,
    params: dict[str, Any] | None = None,
    subregions: list[Subregion] | None = None,
    mask: np.ndarray | None = None,
    raw_float64: np.ndarray | None = None,
    complex_values: np.ndarray | None = None,
    rgb_values: np.ndarray | None = None,
) -> PanelResult:
    return PanelResult(
        values=np.asarray(values, dtype=np.float64),
        nodata_mask=mask,
        params=params or {},
        subregions=subregions or [],
        raw_float64=raw_float64,
        complex_values=complex_values,
        rgb_values=rgb_values,
    )


# ---------------------------------------------------------------------------
# Row 0: calibration
# ---------------------------------------------------------------------------


@register_panel("calib_constants", 0, 0, designed_integer=True, label="Constants +1000/-1000/+333/-777")
def _calib_constants(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    v = np.zeros((n, n))
    subs = []
    names = ("q_pos1000", "q_neg1000", "q_pos333", "q_neg777")
    for (x, y, w, h), val, name in zip(quadrants(n), CALIB_VALUES, names, strict=True):
        v[y : y + h, x : x + w] = val
        subs.append(Subregion(name, x, y, w, h, {"value": val}))
    return _res(v, {"values": list(CALIB_VALUES)}, subs)


@register_panel("calib_full_pos", 0, 1, designed_integer=True, label="Full panel +1000")
def _calib_full_pos(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    return _res(np.full((n, n), 1000.0), {"value": 1000}, [Subregion("all", 0, 0, n, n)])


def _rounding_motifs(k: int) -> dict[str, np.ndarray]:
    half = np.array([[k, k], [k + 1, k + 1]])
    quarter = np.array([[k, k], [k, k + 1]])
    three = np.array([[k, k + 1], [k + 1, k + 1]])
    m4 = np.array([[k] * 4, [k + 1] * 4, [k] * 4, [k] * 4])
    return {
        "half": half,
        "quarter": quarter,
        "three_quarter": three,
        "half_t": half.T,
        "quarter_t": quarter.T,
        "three_quarter_t": three.T,
        "m4_casc": m4,
        "m4_casc_t": m4.T,
    }


@register_panel("calib_rounding_int", 0, 2, designed_integer=True, label="Int16 rounding probes")
def _calib_rounding_int(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    c = _cells(n)
    v = np.zeros((n, n))
    subs = []
    for col, k in enumerate(range(-4, 4)):
        for row, (name, motif) in enumerate(_rounding_motifs(k).items()):
            tile = np.tile(motif, (4 // motif.shape[0], 4 // motif.shape[1]))
            v[row * c : (row + 1) * c, col * c : (col + 1) * c] = np.tile(tile, (c // 4, c // 4))
            subs.append(Subregion(f"{name}_k{k}", col * c, row * c, c, c))
    return _res(v, {"rounding": "half_away_from_zero"}, subs)


@register_panel("calib_mode_ties", 0, 3, designed_integer=True, label="MODE tie probes")
def _calib_mode_ties(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    c = _cells(n)
    v = np.zeros((n, n))
    a, b, cc, d = MODE_A, MODE_B, MODE_C, MODE_D
    m4 = np.block(
        [
            [np.full((2, 2), b), np.array([[a, b], [cc, d]])],
            [np.array([[a, cc], [d, b]]), np.array([[a, a], [cc, d]])],
        ]
    )
    motifs = {
        "tie_rows": np.array([[a, a], [b, b]]),
        "tie_cols": np.array([[a, b], [a, b]]),
        "tie_diag": np.array([[a, b], [b, a]]),
        "distinct": np.array([[a, b], [cc, d]]),
        "majority": np.array([[b, a], [a, a]]),
        "tie_rows_t": np.array([[b, b], [a, a]]),
    }
    row = 0
    for motif in motifs.values():
        for col in range(8):
            rolled = motif if col % 2 == 0 else -motif
            v[row * c : (row + 1) * c, col * c : (col + 1) * c] = np.tile(rolled, (c // 2, c // 2))
        row += 1
    for r in range(row, 8):
        v[r * c : (r + 1) * c, :] = np.tile(m4, (c // 4, n // 4))
    return _res(v, {"values": [a, b, cc, d]})


def _impulse(ctx: PanelContext, value: float) -> PanelResult:
    n = ctx.size
    c = _cells(n)
    v = np.zeros((n, n))
    pts = [(c * i + c // 2 + i, c * j + c // 2 + j) for j in range(8) for i in range(8)]
    for x, y in pts:
        v[y, x] = value
    return _res(v, {"value": value, "num_points": len(pts)})


@register_panel("calib_impulse_pos", 0, 4, designed_integer=True, label="Impulses +1000, offsets 0-7")
def _calib_impulse_pos(ctx: PanelContext) -> PanelResult:
    return _impulse(ctx, 1000.0)


@register_panel("calib_impulse_neg", 0, 5, designed_integer=True, label="Impulses -1000, offsets 0-7")
def _calib_impulse_neg(ctx: PanelContext) -> PanelResult:
    return _impulse(ctx, -1000.0)


# ---------------------------------------------------------------------------
# Row 1: categorical
# ---------------------------------------------------------------------------


def voronoi_labels(n: int, count: int, rng: np.random.Generator) -> np.ndarray:
    seeds = rng.uniform(0, n, size=(max(count, 2), 2))
    tree = scipy.spatial.cKDTree(seeds)
    cx, cy = centers(n)
    _, idx = tree.query(np.column_stack([cx.ravel(), cy.ravel()]))
    return idx.reshape(n, n)


def _voronoi(ctx: PanelContext, count: int) -> tuple[np.ndarray, int]:
    labels = voronoi_labels(ctx.size, count, ctx.rng)
    codes = ctx.rng.choice(np.array(CLASS_CODES), size=labels.max() + 1)
    return codes[labels].astype(np.float64), count


@register_panel("cat_voronoi_large", 1, 0, designed_integer=True, label="Voronoi ~150 px, 8 classes")
def _cat_voronoi_large(ctx: PanelContext) -> PanelResult:
    count = max(8, round(40 * (ctx.size / 1024) ** 2))
    v, count = _voronoi(ctx, count)
    return _res(v, {"cells": count, "classes": list(CLASS_CODES)})


@register_panel("cat_voronoi_fine", 1, 1, designed_integer=True, label="Voronoi 4-16 px, 8 classes")
def _cat_voronoi_fine(ctx: PanelContext) -> PanelResult:
    count = ctx.size * ctx.size // 100
    v, count = _voronoi(ctx, count)
    return _res(v, {"cells": count, "classes": list(CLASS_CODES)})


def smooth_field(n: int, sigma: float, rng: np.random.Generator) -> np.ndarray:
    field = scipy.ndimage.gaussian_filter(rng.standard_normal((n, n)), sigma, mode="wrap")
    return (field - field.mean()) / (field.std() + 1e-12)


def quantize_codes(field: np.ndarray, codes: Sequence[int]) -> np.ndarray:
    edges = np.quantile(field, np.linspace(0, 1, len(codes) + 1)[1:-1])
    return np.asarray(codes, dtype=np.float64)[np.digitize(field, edges)]


@register_panel("cat_landcover_codes", 1, 2, designed_integer=True, label="NLCD-style land cover codes")
def _cat_landcover_codes(ctx: PanelContext) -> PanelResult:
    field = smooth_field(ctx.size, ctx.size / 32, ctx.rng)
    return _res(quantize_codes(field, NLCD_CODES), {"codes": list(NLCD_CODES)})


@register_panel("cat_thin_features", 1, 3, designed_integer=True, label="Thin roads (24) and rivers (11)")
def _cat_thin_features(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    background = (41, 42, 43, 52, 71, 81, 82)
    v = quantize_codes(smooth_field(n, n / 16, ctx.rng), background)
    step = n / 6

    def roads(draw: PIL.ImageDraw.ImageDraw) -> None:
        for i, w in enumerate(range(1, 6)):
            y = int(step * (i + 0.5))
            draw.line([(0, y), (n, y + n // 8)], fill=255, width=w)

    def rivers(draw: PIL.ImageDraw.ImageDraw) -> None:
        ys = np.arange(0, n + 1, 2)
        for i, w in enumerate(range(1, 6)):
            x0 = step * (i + 0.5)
            xs = x0 + 0.04 * n * np.sin(2 * np.pi * ys / (n / 3) + i)
            draw.line(list(zip(xs.tolist(), ys.tolist(), strict=True)), fill=255, width=w)

    v[draw_mask(n, rivers)] = 11
    v[draw_mask(n, roads)] = 24
    return _res(v, {"road_code": 24, "river_code": 11})


@register_panel("cat_majority_dither", 1, 4, designed_integer=True, label="Majority dither 10/25/40/50 %")
def _cat_majority_dither(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    v = np.full((n, n), 250.0)
    subs = []
    for (x, y, w, h), p in zip(quadrants(n), (0.10, 0.25, 0.40, 0.50), strict=True):
        sub = ctx.rng.random((h, w)) < p
        v[y : y + h, x : x + w][sub] = -750.0
        subs.append(Subregion(f"minority_{int(p * 100)}", x, y, w, h, {"fraction": p}))
    return _res(v, {"class_a": 250, "class_b": -750}, subs)


@register_panel("cat_edge_phase", 1, 5, designed_integer=True, label="Class edges at offsets 0-7")
def _cat_edge_phase(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    c = _cells(n)
    half = n // 2
    v = np.full((n, n), -500.0)
    for p in range(8):
        x = p * c
        v[:half, x + c // 2 + p : x + c] = 500.0
        v[half + (half // 2) + p :, x : x + c] = 500.0
    return _res(v, {"classes": [-500, 500]})


# ---------------------------------------------------------------------------
# Row 2: lines
# ---------------------------------------------------------------------------


def _line_bands(n: int) -> tuple[np.ndarray, list[Subregion]]:
    _, y = grid_xy(n)
    band = n // 8
    on = np.zeros((n, n), dtype=bool)
    subs = []
    for i, s in enumerate(LINE_SPACINGS):
        rows = slice(i * band, (i + 1) * band)
        on[rows] = (y[rows] % s) == 0
        subs.append(Subregion(f"spacing_{s}", 0, i * band, n, band, {"spacing": s}))
    return on, subs


@register_panel("lines_horizontal", 2, 0, designed_integer=True, label="1 px horizontal lines")
def _lines_horizontal(ctx: PanelContext) -> PanelResult:
    on, subs = _line_bands(ctx.size)
    return _res(pm(on), {"spacings": list(LINE_SPACINGS)}, subs)


@register_panel("lines_vertical", 2, 1, designed_integer=True, label="1 px vertical lines")
def _lines_vertical(ctx: PanelContext) -> PanelResult:
    on, subs = _line_bands(ctx.size)
    subs = [Subregion(s.id, s.y, s.x, s.h, s.w, s.params) for s in subs]
    return _res(pm(on.T), {"spacings": list(LINE_SPACINGS)}, subs)


@register_panel("lines_crosshatch", 2, 2, designed_integer=True, label="Crosshatch 4-32 px")
def _lines_crosshatch(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    x, y = grid_xy(n)
    on = np.zeros((n, n), dtype=bool)
    subs = []
    for (qx, qy, w, h), s in zip(quadrants(n), (4, 8, 16, 32), strict=True):
        sl = np.s_[qy : qy + h, qx : qx + w]
        on[sl] = ((x[sl] % s) == 0) | ((y[sl] % s) == 0)
        subs.append(Subregion(f"spacing_{s}", qx, qy, w, h, {"spacing": s}))
    return _res(pm(on), {"spacings": [4, 8, 16, 32]}, subs)


@register_panel("lines_widths", 2, 3, designed_integer=True, label="Isolated lines 1-8 px wide")
def _lines_widths(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    pitch = n // 16
    v = np.full((n, n), -1000.0)
    half = n // 2
    for i in range(8):
        w = i + 1
        y = pitch * i + pitch // 2
        v[y : y + w, :] = 1000.0
        x = pitch * i + pitch // 2
        v[half:, x : x + w] = 1000.0
    return _res(v, {"widths": list(range(1, 9)), "pitch": pitch})


@register_panel("lines_angled", 2, 4, designed_integer=True, label="Aliased 1 px lines 5-75 deg")
def _lines_angled(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    band = n // 6
    v = np.full((n, n), -1000.0)
    subs = []
    for i, deg in enumerate(LINE_ANGLES):
        h = band if i < 5 else n - 5 * band
        t = math.tan(math.radians(deg))

        def lines(draw: PIL.ImageDraw.ImageDraw, t: float = t) -> None:
            for x0 in range(-4 * n, 4 * n, 32):
                draw.line([(x0, 0), (x0 + n / t, n)], fill=255, width=1)

        m = draw_mask(n, lines, h)
        v[i * band : i * band + h][m] = 1000.0
        subs.append(Subregion(f"angle_{deg}", 0, i * band, n, h, {"angle": deg}))
    return _res(v, {"angles": list(LINE_ANGLES)}, subs)


@register_panel("lines_crossing_diagonal", 2, 5, designed_integer=True, label="Crossing diagonal line grids")
def _lines_crossing_diagonal(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    x, y = grid_xy(n)
    on = np.zeros((n, n), dtype=bool)
    subs = []
    for (qx, qy, w, h), s in zip(quadrants(n), (4, 8, 16, 32), strict=True):
        sl = np.s_[qy : qy + h, qx : qx + w]
        on[sl] = (((x[sl] + y[sl]) % s) == 0) | (((x[sl] - y[sl]) % s) == 0)
        subs.append(Subregion(f"spacing_{s}", qx, qy, w, h, {"spacing": s}))
    return _res(pm(on), {"spacings": [4, 8, 16, 32]}, subs)


# ---------------------------------------------------------------------------
# Row 3: checkers and stripes
# ---------------------------------------------------------------------------


def _checker(x: np.ndarray, y: np.ndarray, c: int) -> np.ndarray:
    return ((x // c + y // c) % 2) == 1


def _checker_quadrants(n: int, sizes: Sequence[int]) -> tuple[np.ndarray, list[Subregion]]:
    x, y = grid_xy(n)
    on = np.zeros((n, n), dtype=bool)
    subs = []
    for (qx, qy, w, h), c in zip(quadrants(n), sizes, strict=True):
        sl = np.s_[qy : qy + h, qx : qx + w]
        on[sl] = _checker(x[sl], y[sl], c)
        subs.append(Subregion(f"cell_{c}", qx, qy, w, h, {"cell": c}))
    return pm(on), subs


@register_panel("checker_fine", 3, 0, designed_integer=True, label="Checkers 1-4 px")
def _checker_fine(ctx: PanelContext) -> PanelResult:
    v, subs = _checker_quadrants(ctx.size, (1, 2, 3, 4))
    return _res(v, {"cells": [1, 2, 3, 4]}, subs)


@register_panel("checker_coarse", 3, 1, designed_integer=True, label="Checkers 5-32 px")
def _checker_coarse(ctx: PanelContext) -> PanelResult:
    v, subs = _checker_quadrants(ctx.size, (5, 8, 16, 32))
    return _res(v, {"cells": [5, 8, 16, 32]}, subs)


def _stripes(n: int, periods: Sequence[int]) -> tuple[np.ndarray, list[Subregion]]:
    x, _ = grid_xy(n)
    on = np.zeros((n, n), dtype=bool)
    subs = []
    for (qx, qy, w, h), p in zip(quadrants(n), periods, strict=True):
        sl = np.s_[qy : qy + h, qx : qx + w]
        on[sl] = (np.floor(2 * x[sl] / p) % 2) == 1
        subs.append(Subregion(f"period_{p}", qx, qy, w, h, {"period": p}))
    return on, subs


@register_panel("stripes_vertical", 3, 2, designed_integer=True, label="Vertical stripes 2-6 px")
def _stripes_vertical(ctx: PanelContext) -> PanelResult:
    on, subs = _stripes(ctx.size, (2, 3, 4, 6))
    return _res(pm(on), {"periods": [2, 3, 4, 6]}, subs)


@register_panel("stripes_horizontal", 3, 3, designed_integer=True, label="Horizontal stripes 2-6 px")
def _stripes_horizontal(ctx: PanelContext) -> PanelResult:
    on, subs = _stripes(ctx.size, (2, 3, 4, 6))
    subs = [Subregion(s.id, s.y, s.x, s.h, s.w, s.params) for s in subs]
    return _res(pm(on.T), {"periods": [2, 3, 4, 6]}, subs)


@register_panel("checker_offset", 3, 4, designed_integer=True, label="1 px checkers, offset value pairs")
def _checker_offset(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    x, y = grid_xy(n)
    on = _checker(x, y, 1)
    v = np.zeros((n, n))
    subs = []
    for (qx, qy, w, h), (lo, hi) in zip(quadrants(n), CHECKER_PAIRS, strict=True):
        sl = np.s_[qy : qy + h, qx : qx + w]
        v[sl] = np.where(on[sl], hi, lo)
        subs.append(Subregion(f"pair_{lo}_{hi}".replace("-", "m"), qx, qy, w, h))
    return _res(v, {"pairs": [list(p) for p in CHECKER_PAIRS]}, subs)


@register_panel("stripes_duty_cycle", 3, 5, designed_integer=True, label="Stripes 1 on / 3 or 7 off")
def _stripes_duty_cycle(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    x, _ = grid_xy(n)
    half = n // 2
    on = np.zeros((n, n), dtype=bool)
    on[:half] = (x[:half] % 4) < 1
    on[half:] = (x[half:] % 8) < 1
    return _res(pm(on), {"periods": [4, 8]})


# ---------------------------------------------------------------------------
# Row 4: frequency response
# ---------------------------------------------------------------------------


@register_panel("freq_zone_plate", 4, 0, designed_integer=False, label="Zone plate to Nyquist")
def _freq_zone_plate(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cx, cy = centers(n)
    r = np.hypot(cx - n / 2, cy - n / 2)
    big_r = n / 2
    v = VALUE_LIMIT * np.cos(np.pi * r * r / (2 * big_r))
    return _res(np.where(r <= big_r, v, 0.0), {"nyquist_radius": big_r})


def _chirp(length: int, f0: float = 1 / 64, f1: float = 0.5) -> np.ndarray:
    t = np.arange(length) + 0.5
    phase = 2 * np.pi * (f0 * t + (f1 - f0) * t * t / (2 * length))
    return VALUE_LIMIT * np.sin(phase)


@register_panel("freq_chirp_xy", 4, 1, designed_integer=False, label="x and y chirps, 64 to 2 px")
def _freq_chirp_xy(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    half = n // 2
    v = np.zeros((n, n))
    v[:half, :] = _chirp(n)[None, :]
    v[half:, :] = _chirp(n - half)[:, None]
    return _res(v, {"period_start": 64, "period_end": 2})


@register_panel("freq_siemens_star", 4, 2, designed_integer=True, label="Siemens star, 36 cycles")
def _freq_siemens_star(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cx, cy = centers(n)
    theta = np.arctan2(cy - n / 2, cx - n / 2)
    return _res(pm(np.sin(36 * theta) >= 0), {"cycles": 36})


def _sine_grating(w: int, h: int, period: float, angle_deg: float) -> np.ndarray:
    cx, cy = centers(w, h)
    a = math.radians(angle_deg)
    return VALUE_LIMIT * np.sin(2 * np.pi * (cx * math.cos(a) + cy * math.sin(a)) / period)


@register_panel("freq_sine_gratings", 4, 3, designed_integer=False, label="Sine gratings 2.5-16 px, 0/90 deg")
def _freq_sine_gratings(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    s = n // 4
    v = np.zeros((n, n))
    i = 0
    for angle in (0, 90):
        for p in GRATING_PERIODS:
            r, c = divmod(i, 4)
            v[r * s : (r + 1) * s, c * s : (c + 1) * s] = _sine_grating(s, s, p, angle)
            i += 1
    return _res(v, {"periods": list(GRATING_PERIODS), "angles": [0, 90]})


@register_panel("freq_sine_gratings_oblique", 4, 4, designed_integer=False, label="Sine gratings at 30/45/60 deg")
def _freq_sine_gratings_oblique(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    sw, sh = n // 4, n // 6
    v = np.zeros((n, n))
    i = 0
    for angle in (30, 45, 60):
        for p in GRATING_PERIODS:
            r, c = divmod(i, 4)
            h = sh if r < 5 else n - 5 * sh
            v[r * sh : r * sh + h, c * sw : (c + 1) * sw] = _sine_grating(sw, h, p, angle)
            i += 1
    return _res(v, {"periods": list(GRATING_PERIODS), "angles": [30, 45, 60]})


@register_panel("freq_usaf1951", 4, 5, designed_integer=True, label="USAF-1951 style bars 1-16 px")
def _freq_usaf1951(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    s = n // 4
    v = np.full((n, n), -1000.0)
    i = 0
    for orient in ("vertical", "horizontal"):
        for w in USAF_WIDTHS:
            r, c = divmod(i, 4)
            i += 1
            size = 5 * w
            if size + 8 > s:
                continue
            x0 = c * s + (s - size) // 2
            y0 = r * s + (s - size) // 2
            for b in range(3):
                if orient == "vertical":
                    _fill_rect(v, x0 + 2 * b * w, y0, w, size, 1000.0)
                else:
                    _fill_rect(v, x0, y0 + 2 * b * w, size, w, 1000.0)
    return _res(v, {"bar_widths": list(USAF_WIDTHS)})


# ---------------------------------------------------------------------------
# Row 5: sparse posts and holes
# ---------------------------------------------------------------------------


def _slot_features(n: int, slot: int, sizes: Sequence[int], offsets: Sequence[int]) -> list[tuple[int, int, int, int]]:
    per_row = n // slot
    out = []
    k = 0
    for off in offsets:
        for size in sizes:
            if k >= per_row * per_row:
                return out
            if size + off + 2 > slot:
                continue
            r, c = divmod(k, per_row)
            out.append((c * slot + off, r * slot + off, size, off))
            k += 1
    return out


def _squares(ctx: PanelContext, value: float) -> PanelResult:
    n = ctx.size
    v = np.zeros((n, n))
    feats = _slot_features(n, 64, SQUARE_SIZES, range(8))
    for x, y, size, _ in feats:
        v[y : y + size, x : x + size] = value
    return _res(v, {"value": value, "num_features": len(feats)})


@register_panel("sparse_posts_square", 5, 0, designed_integer=True, label="+1000 square posts 1-33 px")
def _sparse_posts_square(ctx: PanelContext) -> PanelResult:
    return _squares(ctx, 1000.0)


@register_panel("sparse_holes_square", 5, 1, designed_integer=True, label="-1000 square holes 1-33 px")
def _sparse_holes_square(ctx: PanelContext) -> PanelResult:
    return _squares(ctx, -1000.0)


def _disks(ctx: PanelContext, value: float) -> PanelResult:
    n = ctx.size
    v = np.zeros((n, n))
    x, y = grid_xy(n)
    feats = _slot_features(n, _cells(n), DISK_DIAMETERS, range(4))
    for fx, fy, d, _ in feats:
        r = d / 2
        cxx, cyy = fx + r, fy + r
        sl = np.s_[fy : fy + d + 1, fx : fx + d + 1]
        inside = (x[sl] + 0.5 - cxx) ** 2 + (y[sl] + 0.5 - cyy) ** 2 <= r * r
        v[sl][inside] = value
    return _res(v, {"value": value, "num_features": len(feats)})


@register_panel("sparse_posts_disk", 5, 2, designed_integer=True, label="+1000 disks 1-64 px")
def _sparse_posts_disk(ctx: PanelContext) -> PanelResult:
    return _disks(ctx, 1000.0)


@register_panel("sparse_holes_disk", 5, 3, designed_integer=True, label="-1000 disks 1-64 px")
def _sparse_holes_disk(ctx: PanelContext) -> PanelResult:
    return _disks(ctx, -1000.0)


@register_panel("sparse_on_slope", 5, 4, designed_integer=False, label="Posts and holes on a ramp")
def _sparse_on_slope(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cx, _ = centers(n)
    v = -500.0 + 1000.0 * cx / n
    c = _cells(n)
    sizes = (1, 2, 4, 8, 16)
    for i, size in enumerate(sizes):
        for j in range(8):
            if size + 2 > c:
                continue
            x = j * c + c // 2
            y = i * (n // len(sizes)) + c // 2
            v[y : y + size, x : x + size] = 1000.0 if j % 2 == 0 else -1000.0
    return _res(v, {"sizes": list(sizes)})


@register_panel("sparse_dipoles", 5, 5, designed_integer=True, label="Post/hole dipoles, gap 0-16 px")
def _sparse_dipoles(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    v = np.zeros((n, n))
    c = _cells(n)
    gaps = (0, 1, 2, 3, 4, 6, 8, 16)
    for row, size in enumerate((1, 2, 4, 8, 1, 2, 4, 8)):
        for col, gap in enumerate(gaps):
            if 2 * size + gap + 2 > c:
                continue
            if row >= 4:
                x, y = col * c + c // 2, row * c + (c - 2 * size - gap) // 2
                v[y : y + size, x : x + size] = 1000.0
                v[y + size + gap : y + 2 * size + gap, x : x + size] = -1000.0
            else:
                x, y = col * c + (c - 2 * size - gap) // 2, row * c + c // 2
                v[y : y + size, x : x + size] = 1000.0
                v[y : y + size, x + size + gap : x + 2 * size + gap] = -1000.0
    return _res(v, {"gaps": list(gaps)})


# ---------------------------------------------------------------------------
# Row 6: steps
# ---------------------------------------------------------------------------


@register_panel("step_horizontal", 6, 0, designed_integer=True, label="Horizontal step -1000/+1000")
def _step_horizontal(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    half = n // 2
    v = np.full((n, n), -1000.0)
    v[half:] = 1000.0
    return _res(v, {"edge_row": half}, [Subregion("low", 0, 0, n, half), Subregion("high", 0, half, n, half)])


@register_panel("step_vertical", 6, 1, designed_integer=True, label="Vertical step -1000/+1000")
def _step_vertical(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    half = n // 2
    v = np.full((n, n), -1000.0)
    v[:, half:] = 1000.0
    return _res(v, {"edge_col": half}, [Subregion("low", 0, 0, half, n), Subregion("high", half, 0, half, n)])


@register_panel("step_both", 6, 2, designed_integer=True, label="Square and quadrant checker corners")
def _step_both(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    half, q = n // 2, n // 4
    v = np.full((n, n), -1000.0)
    v[q + q // 2 : q + q // 2 + q, q // 2 : q // 2 + q] = 1000.0
    v[:q, half + q :] = 1000.0
    v[q:half, half : half + q] = 1000.0
    v[half + q :, half : half + q] = 1000.0
    v[half : half + q, half + q :] = 1000.0
    return _res(v)


@register_panel("step_phase", 6, 3, designed_integer=True, label="Step edges at offsets 0-7")
def _step_phase(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    c = _cells(n)
    half = n // 2
    v = np.full((n, n), -1000.0)
    for p in range(8):
        x = p * c
        v[:half, x + c // 2 + p : x + c] = 1000.0
        v[half + half // 2 + p :, x : x + c] = 1000.0
    return _res(v)


@register_panel("step_bars", 6, 4, designed_integer=True, label="Bars 1-16 px on -1000")
def _step_bars(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    pitch = n // 8
    half = n // 2
    v = np.full((n, n), -1000.0)
    for i, w in enumerate(BAR_WIDTHS):
        x = i * pitch + pitch // 2 - w // 2
        v[:half, x : x + w] = 1000.0
        y = half + (i * pitch) // 2 + pitch // 4 - w // 2
        if y + w <= n:
            v[y : y + w, :] = 1000.0
    return _res(v, {"widths": list(BAR_WIDTHS)})


@register_panel("step_small", 6, 5, designed_integer=True, label="Small steps 1-200")
def _step_small(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    w = n // 7
    half = n // 2
    v = np.zeros((n, n))
    for i, h in enumerate(STEP_HEIGHTS):
        x1 = n if i == 6 else (i + 1) * w
        v[half:, i * w : x1] = h
    return _res(v, {"heights": list(STEP_HEIGHTS)})


# ---------------------------------------------------------------------------
# Row 7: diagonal steps
# ---------------------------------------------------------------------------


def half_plane(n: int, angle_deg: float, m: int | None = None, supersample: int = 1) -> np.ndarray:
    m = n if m is None else m
    a = math.radians(angle_deg)
    total = np.zeros((m, n))
    y, x = np.mgrid[0:m, 0:n].astype(np.float64)
    for i in range(supersample):
        for j in range(supersample):
            sx = x + (i + 0.5) / supersample - n / 2
            sy = y + (j + 0.5) / supersample - m / 2
            total += (sx * math.sin(a) - sy * math.cos(a)) > 0
    return total / (supersample * supersample)


@register_panel("diag_step_45", 7, 0, designed_integer=True, label="45 deg step")
def _diag_step_45(ctx: PanelContext) -> PanelResult:
    return _res(pm(half_plane(ctx.size, 45) > 0.5), {"angle": 45})


@register_panel("diag_step_5deg", 7, 1, designed_integer=True, label="5 deg slanted edge")
def _diag_step_5deg(ctx: PanelContext) -> PanelResult:
    return _res(pm(half_plane(ctx.size, 95) > 0.5), {"angle_from_vertical": 5})


@register_panel("diag_step_30_60", 7, 2, designed_integer=True, label="30 and 60 deg steps")
def _diag_step_30_60(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    half = n // 2
    v = np.zeros((n, n))
    v[:, :half] = pm(half_plane(half, 30, n) > 0.5)
    v[:, half:] = pm(half_plane(n - half, 60, n) > 0.5)
    return _res(v, {"angles": [30, 60]})


@register_panel("diag_diamond", 7, 3, designed_integer=True, label="Diamond +1000 on -1000")
def _diag_diamond(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cx, cy = centers(n)
    big_r = 3 * n / 8
    return _res(pm(np.abs(cx - n / 2) + np.abs(cy - n / 2) <= big_r), {"radius": big_r})


@register_panel("diag_bars_45", 7, 4, designed_integer=True, label="45 deg bars 1-16 px")
def _diag_bars_45(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cx, cy = centers(n)
    t = (cx - cy) / math.sqrt(2)
    pitch = n / 12
    on = np.zeros((n, n), dtype=bool)
    for i, w in enumerate(BAR_WIDTHS):
        on |= np.abs(t - (i - 3.5) * pitch) < w / 2
    return _res(pm(on), {"widths": list(BAR_WIDTHS)})


@register_panel("diag_edge_antialiased", 7, 5, designed_integer=False, label="22.5 deg edge: anti-aliased vs aliased")
def _diag_edge_antialiased(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    half = n // 2
    v = np.zeros((n, n))
    v[:, :half] = -1000.0 + 2000.0 * half_plane(half, 67.5, n, supersample=8)
    v[:, half:] = pm(half_plane(n - half, 67.5, n) > 0.5)
    return _res(v, {"angle_from_vertical": 22.5, "supersample": 8})


# ---------------------------------------------------------------------------
# Row 8: terrain
# ---------------------------------------------------------------------------


def _gaussian_peaks(n: int) -> np.ndarray:
    cx, cy = centers(n)
    pts = [
        (n / 8, n / 8),
        (3 * n / 8, n / 8),
        (5 * n / 8, n / 8),
        (7 * n / 8, n / 8),
        (n / 4, 3 * n / 8),
        (3 * n / 4, 3 * n / 8),
        (n / 4, 3 * n / 4),
        (3 * n / 4, 3 * n / 4),
    ]
    out = np.zeros((n, n))
    for (px, py), s in zip(pts, PEAK_SIGMAS, strict=True):
        px, py = math.floor(px) + 0.5, math.floor(py) + 0.5
        out = np.maximum(out, np.exp(-((cx - px) ** 2 + (cy - py) ** 2) / (2 * s * s)))
    return VALUE_LIMIT * out


@register_panel("terrain_mountains", 8, 0, designed_integer=False, label="Gaussian peaks sigma 1-150")
def _terrain_mountains(ctx: PanelContext) -> PanelResult:
    return _res(_gaussian_peaks(ctx.size), {"sigmas": list(PEAK_SIGMAS)})


@register_panel("terrain_pits", 8, 1, designed_integer=False, label="Gaussian pits sigma 1-150")
def _terrain_pits(ctx: PanelContext) -> PanelResult:
    return _res(-_gaussian_peaks(ctx.size), {"sigmas": list(PEAK_SIGMAS)})


@register_panel("terrain_ridges_valleys", 8, 2, designed_integer=False, label="Ridges and valleys sigma 1-32")
def _terrain_ridges_valleys(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    v = np.zeros((n, n))
    sigmas = (1, 2, 4, 8, 16, 32)
    for (qx, qy, w, h), angle in zip(quadrants(n), (0, 30, 60, 90), strict=True):
        cx, cy = centers(w, h)
        a = math.radians(angle)
        d = (cx - w / 2) * math.cos(a) + (cy - h / 2) * math.sin(a)
        q = np.zeros((h, w))
        for i, s in enumerate(sigmas):
            pos = (i - 2.5) * w / 7
            sign = 1.0 if i % 2 == 0 else -1.0
            q += sign * VALUE_LIMIT * np.exp(-((d - pos) ** 2) / (2 * s * s))
        v[qy : qy + h, qx : qx + w] = q
    return _res(v, {"sigmas": list(sigmas)})


def _unit_xy(n: int) -> tuple[np.ndarray, np.ndarray]:
    cx, cy = centers(n)
    return cx / n * 2 - 1, cy / n * 2 - 1


@register_panel("terrain_saddle", 8, 3, designed_integer=False, label="Saddle x^2 - y^2")
def _terrain_saddle(ctx: PanelContext) -> PanelResult:
    x, y = _unit_xy(ctx.size)
    return _res(VALUE_LIMIT * (x * x - y * y))


@register_panel("terrain_monkey_saddle", 8, 4, designed_integer=False, label="Monkey saddle x^3 - 3xy^2")
def _terrain_monkey_saddle(ctx: PanelContext) -> PanelResult:
    x, y = _unit_xy(ctx.size)
    z = x**3 - 3 * x * y * y
    return _res(VALUE_LIMIT * z / np.max(np.abs(z)))


@register_panel("terrain_peaks", 8, 5, designed_integer=False, label="MATLAB peaks")
def _terrain_peaks(ctx: PanelContext) -> PanelResult:
    return _res(scaled_peaks(ctx.size))


# ---------------------------------------------------------------------------
# Row 9: terraces
# ---------------------------------------------------------------------------


def cone(n: int, m: int | None = None) -> np.ndarray:
    m = n if m is None else m
    cx, cy = centers(n, m)
    r = np.hypot(cx - n / 2, cy - m / 2)
    return np.clip(VALUE_LIMIT - 2 * VALUE_LIMIT * r / (min(n, m) / 2), -VALUE_LIMIT, VALUE_LIMIT)


def terraces(z: np.ndarray, step: float = 100.0) -> np.ndarray:
    return np.clip(step * np.floor(z / step), -VALUE_LIMIT, VALUE_LIMIT)


def soft_terraces(z: np.ndarray, step: float = 100.0, sharpness: float = 12.0) -> np.ndarray:
    m = np.round(z / step)
    return step * (m - 0.5 + 0.5 * np.tanh(sharpness * (z / step - m)))


@register_panel("terrace_cone", 9, 0, designed_integer=True, label="Cone, 20 terraces")
def _terrace_cone(ctx: PanelContext) -> PanelResult:
    return _res(terraces(cone(ctx.size)), {"step": 100})


@register_panel("terrace_peaks", 9, 1, designed_integer=True, label="Peaks, 100-unit terraces")
def _terrace_peaks(ctx: PanelContext) -> PanelResult:
    return _res(terraces(scaled_peaks(ctx.size)), {"step": 100})


@register_panel("terrace_spiral", 9, 2, designed_integer=True, label="Archimedean spiral terraces")
def _terrace_spiral(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cx, cy = centers(n)
    dx, dy = cx - n / 2, cy - n / 2
    r = np.hypot(dx, dy)
    theta = np.arctan2(dy, dx)
    spacing = max(n / 16, 8)
    level = np.floor(r / spacing - theta / (2 * np.pi)) % 20
    return _res(-1000.0 + 100.0 * level, {"spacing": spacing})


@register_panel("terrace_sinuous", 9, 3, designed_integer=True, label="Meandering and elliptical terraces")
def _terrace_sinuous(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cx, cy = centers(n)
    x, y = cx / n, cy / n
    z = 600 * np.sin(2 * np.pi * (1.5 * x + 0.3 * np.sin(2 * np.pi * 2 * y)))
    z += 400 * np.cos(2 * np.pi * np.hypot((x - 0.5) * 2, y - 0.5) * 1.5)
    return _res(terraces(z), {"step": 100})


@register_panel("terrace_fine", 9, 4, designed_integer=True, label="Circular terraces 2-4 px")
def _terrace_fine(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cx, cy = centers(n)
    r = np.hypot(cx - n / 2, cy - n / 2)
    v = np.zeros((n, n))
    for (qx, qy, w, h), width in zip(quadrants(n), (2, 3, 4, 2.5), strict=True):
        sl = np.s_[qy : qy + h, qx : qx + w]
        v[sl] = -1000.0 + 100.0 * (np.floor(r[sl] / width) % 20)
    return _res(v, {"widths": [2, 3, 4, 2.5]})


@register_panel("terrace_soft_vs_sharp", 9, 5, designed_integer=False, label="Sharp vs tanh-smoothed risers")
def _terrace_soft_vs_sharp(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    half = n // 2
    v = np.zeros((n, n))
    v[:, :half] = terraces(cone(half, n))
    v[:, half:] = soft_terraces(cone(n - half, n))
    return _res(v, {"step": 100, "sharpness": 12})


# ---------------------------------------------------------------------------
# Row 10: slopes
# ---------------------------------------------------------------------------


@register_panel("slope_x", 10, 0, designed_integer=False, label="Ramp in x")
def _slope_x(ctx: PanelContext) -> PanelResult:
    cx, _ = centers(ctx.size)
    return _res(-1000.0 + 2000.0 * cx / ctx.size)


@register_panel("slope_y", 10, 1, designed_integer=False, label="Ramp in y")
def _slope_y(ctx: PanelContext) -> PanelResult:
    _, cy = centers(ctx.size)
    return _res(-1000.0 + 2000.0 * cy / ctx.size)


@register_panel("slope_diagonal", 10, 2, designed_integer=False, label="Ramp along x + y")
def _slope_diagonal(ctx: PanelContext) -> PanelResult:
    cx, cy = centers(ctx.size)
    return _res(-1000.0 + 1000.0 * (cx + cy) / ctx.size)


@register_panel("slope_gentle", 10, 3, designed_integer=False, label="Gentle ramps 0.1 and 0.37 per px")
def _slope_gentle(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    half = n // 2
    cx, _ = centers(n)
    v = np.zeros((n, n))
    v[:half] = 0.1 * (cx[:half] - n / 2)
    v[half:] = 0.37 * (cx[half:] - n / 2)
    return _res(v, {"slopes": [0.1, 0.37]})


@register_panel("slope_sawtooth", 10, 4, designed_integer=False, label="Sawtooth 8/32/128 px")
def _slope_sawtooth(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    x, _ = grid_xy(n)
    band = n // 3
    v = np.zeros((n, n))
    for i, p in enumerate((8, 32, 128)):
        y1 = n if i == 2 else (i + 1) * band
        v[i * band : y1] = -1000.0 + 2000.0 * ((x[i * band : y1] % p) + 0.5) / p
    return _res(v, {"periods": [8, 32, 128]})


@register_panel("slope_cone_bowl", 10, 5, designed_integer=False, label="Cone and bowl")
def _slope_cone_bowl(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    half = n // 2
    v = np.zeros((n, n))
    v[:, :half] = cone(half, n)
    v[:, half:] = -cone(n - half, n)
    return _res(v)


# ---------------------------------------------------------------------------
# Row 11: noise
# ---------------------------------------------------------------------------


def _fade(t: np.ndarray) -> np.ndarray:
    return t * t * t * (t * (t * 6 - 15) + 10)


def perlin(n: int, scale: float, rng: np.random.Generator) -> np.ndarray:
    cells = int(math.ceil(n / scale)) + 2
    angles = rng.uniform(0, 2 * np.pi, size=(cells, cells))
    gx, gy = np.cos(angles), np.sin(angles)
    c = (np.arange(n) + 0.5) / scale
    i = np.floor(c).astype(np.int64)
    f = c - i
    xi, yi = i[None, :], i[:, None]
    xf, yf = f[None, :], f[:, None]

    def dot(ox: int, oy: int) -> np.ndarray:
        return gx[yi + oy, xi + ox] * (xf - ox) + gy[yi + oy, xi + ox] * (yf - oy)

    u, v = _fade(xf), _fade(yf)
    top = dot(0, 0) * (1 - u) + dot(1, 0) * u
    bottom = dot(0, 1) * (1 - u) + dot(1, 1) * u
    return top * (1 - v) + bottom * v


_F2 = 0.5 * (math.sqrt(3.0) - 1.0)
_G2 = (3.0 - math.sqrt(3.0)) / 6.0
_GRAD2 = np.array([[1, 1], [-1, 1], [1, -1], [-1, -1], [1, 0], [-1, 0], [0, 1], [0, -1]], dtype=np.float64)


def simplex(n: int, scale: float, rng: np.random.Generator) -> np.ndarray:
    perm = rng.permutation(256)
    perm = np.concatenate([perm, perm])
    cx, cy = centers(n)
    x, y = cx / scale, cy / scale
    s = (x + y) * _F2
    i = np.floor(x + s).astype(np.int64)
    j = np.floor(y + s).astype(np.int64)
    t = (i + j) * _G2
    x0, y0 = x - (i - t), y - (j - t)
    i1 = (x0 > y0).astype(np.int64)
    j1 = 1 - i1
    x1, y1 = x0 - i1 + _G2, y0 - j1 + _G2
    x2, y2 = x0 - 1 + 2 * _G2, y0 - 1 + 2 * _G2
    ii, jj = np.mod(i, 256), np.mod(j, 256)
    g0 = perm[ii + perm[jj]] % 8
    g1 = perm[ii + i1 + perm[jj + j1]] % 8
    g2 = perm[ii + 1 + perm[jj + 1]] % 8
    total = np.zeros_like(x)
    for g, dx, dy in ((g0, x0, y0), (g1, x1, y1), (g2, x2, y2)):
        tt = 0.5 - dx * dx - dy * dy
        total += np.where(tt > 0, tt**4 * (_GRAD2[g, 0] * dx + _GRAD2[g, 1] * dy), 0.0)
    return total


def fbm(
    n: int,
    scale: float,
    rng: np.random.Generator,
    noise: Callable[[int, float, np.random.Generator], np.ndarray],
    octaves: int = 6,
) -> np.ndarray:
    total = np.zeros((n, n))
    for o in range(octaves):
        total += 0.5**o * noise(n, max(scale / 2**o, 1.0), rng)
    return total


def _smooth_noise_panel(
    ctx: PanelContext,
    noise: Callable[[int, float, np.random.Generator], np.ndarray],
) -> PanelResult:
    n = ctx.size
    v = np.zeros((n, n))
    quads = quadrants(n)
    for (qx, qy, w, h), scale in zip(quads[:3], NOISE_SCALES, strict=True):
        v[qy : qy + h, qx : qx + w] = normalize(noise(w, scale, ctx.rng))[:h, :w]
    qx, qy, w, h = quads[3]
    v[qy : qy + h, qx : qx + w] = normalize(fbm(w, 128, ctx.rng, noise))[:h, :w]
    return _res(v, {"scales": list(NOISE_SCALES), "fbm_octaves": 6})


@register_panel("noise_uniform", 11, 0, designed_integer=False, label="Uniform noise +/-1000")
def _noise_uniform(ctx: PanelContext) -> PanelResult:
    return _res(ctx.rng.uniform(-1000, 1000, size=(ctx.size, ctx.size)))


@register_panel("noise_biased", 11, 1, designed_integer=False, label="Biased noise quadrants")
def _noise_biased(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    v = np.zeros((n, n))
    specs = (
        lambda s: ctx.rng.uniform(0, 1000, s),
        lambda s: ctx.rng.uniform(-1000, 0, s),
        lambda s: ctx.rng.normal(500, 150, s),
        lambda s: ctx.rng.normal(-500, 150, s),
    )
    for (qx, qy, w, h), fn in zip(quadrants(n), specs, strict=True):
        v[qy : qy + h, qx : qx + w] = fn((h, w))
    return _res(np.clip(v, -1000, 1000))


@register_panel("noise_gaussian", 11, 2, designed_integer=False, label="Gaussian noise sigma 300")
def _noise_gaussian(ctx: PanelContext) -> PanelResult:
    return _res(np.clip(ctx.rng.normal(0, 300, size=(ctx.size, ctx.size)), -1000, 1000), {"sigma": 300})


@register_panel("noise_perlin", 11, 3, designed_integer=False, label="Perlin noise 8/32/128 px + fBm")
def _noise_perlin(ctx: PanelContext) -> PanelResult:
    return _smooth_noise_panel(ctx, perlin)


@register_panel("noise_simplex", 11, 4, designed_integer=False, label="Simplex noise 8/32/128 px + fBm")
def _noise_simplex(ctx: PanelContext) -> PanelResult:
    return _smooth_noise_panel(ctx, simplex)


@register_panel("noise_salt_pepper", 11, 5, designed_integer=True, label="Salt and pepper 1/5/20/50 %")
def _noise_salt_pepper(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    v = np.zeros((n, n))
    for (qx, qy, w, h), p in zip(quadrants(n), (0.01, 0.05, 0.20, 0.50), strict=True):
        hit = ctx.rng.random((h, w)) < p
        sign = np.where(ctx.rng.random((h, w)) < 0.5, 1000.0, -1000.0)
        v[qy : qy + h, qx : qx + w] = np.where(hit, sign, 0.0)
    return _res(v, {"densities": [0.01, 0.05, 0.2, 0.5]})


# ---------------------------------------------------------------------------
# Row 12: imagery and text (5 panels, preserving exact 83-panel Rows 0-13 count)
# ---------------------------------------------------------------------------


@register_panel("img_cat", 12, 0, designed_integer=False, label="Chelsea the cat (skimage CC0)")
def _img_cat(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    rgb = ctx.assets.cat_rgb
    h = round(rgb.shape[0] * n / rgb.shape[1])
    img_l = PIL.Image.fromarray(ctx.assets.cat.astype(np.float32), mode="F")
    scaled_l = np.asarray(img_l.resize((n, h), PIL.Image.Resampling.LANCZOS), dtype=np.float64)
    v = np.zeros((n, n))
    y0 = (n - h) // 2
    v[y0 : y0 + h] = scaled_l / 255.0 * 2000.0 - 1000.0
    rgb_img = PIL.Image.fromarray(rgb, mode="RGB").resize((n, h), PIL.Image.Resampling.LANCZOS)
    rgb_panel = np.zeros((n, n, 3), dtype=np.uint8)
    rgb_panel[y0 : y0 + h] = np.clip(np.asarray(rgb_img, dtype=np.float64) * (250.0 / 255.0), 0, 250).astype(np.uint8)
    return _res(np.clip(v, -1000, 1000), {"source": "skimage chelsea (CC0)", "height": h}, rgb_values=rgb_panel)


def _font_for_cap_height(assets: Assets, cap: int, scale: int = 1) -> PIL.ImageFont.FreeTypeFont | PIL.ImageFont.ImageFont:
    target = cap * scale
    if assets.font_path is None:
        return assets.font(max(8, target))
    size = max(1, round(target * 100 / 73))
    best: tuple[int, int] | None = None
    for s in range(max(1, size - 4), size + 5):
        font = assets.font(s)
        b = font.getbbox("G")
        err = abs((b[3] - b[1]) - target)
        if best is None or err < best[0]:
            best = (err, s)
    assert best is not None
    return assets.font(best[1])


def _render_text(assets: Assets, n: int, scale: int = 1) -> np.ndarray:
    size = n * scale
    img = PIL.Image.new("L", (size, size), 0)
    draw = PIL.ImageDraw.Draw(img)
    y = 8 * scale
    for cap in TEXT_CAP_HEIGHTS:
        font = _font_for_cap_height(assets, cap, scale)
        left, top, right, bottom = draw.textbbox((0, 0), TEXT, font=font)
        width = right - left
        height = bottom - top
        if width + 16 * scale > size or y + height > size - 4 * scale:
            continue
        draw.text((8 * scale, y - top), TEXT, font=font, fill=255)
        y += height + max(cap // 4, 4) * scale
    return np.asarray(img, dtype=np.float64) / 255.0


@register_panel("img_text_google_binary", 12, 1, designed_integer=True, label="'Google' text, binary")
def _img_text_google_binary(ctx: PanelContext) -> PanelResult:
    cov = _render_text(ctx.assets, ctx.size)
    return _res(pm(cov >= 0.5), {"text": TEXT})


@register_panel("img_text_google_aa", 12, 2, designed_integer=False, label="'Google' text, anti-aliased, inverted")
def _img_text_google_aa(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cov = _render_text(ctx.assets, n, scale=4)
    cov = cov.reshape(n, 4, n, 4).mean(axis=(1, 3))
    return _res(1000.0 - 2000.0 * cov, {"text": TEXT, "supersample": 4})


@register_panel("img_ee_logo", 12, 3, designed_integer=False, label="Synthetic geometric globe logo")
def _img_ee_logo(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    rgba = ctx.assets.logo
    side = max(32, n - 24)
    img = PIL.Image.fromarray(rgba.astype(np.uint8), mode="RGBA")
    img.thumbnail((side, side), PIL.Image.Resampling.LANCZOS)
    rgba = np.asarray(img, dtype=np.float64)
    lum = 0.299 * rgba[..., 0] + 0.587 * rgba[..., 1] + 0.114 * rgba[..., 2]
    alpha = rgba[..., 3] / 255.0
    logo = alpha * (lum / 255.0 * 2000.0 - 1000.0)
    v = np.zeros((n, n))
    h, w = logo.shape
    y0, x0 = (n - h) // 2, (n - w) // 2
    v[y0 : y0 + h, x0 : x0 + w] = logo
    rgb_panel = np.zeros((n, n, 3), dtype=np.uint8)
    rgb_panel[y0 : y0 + h, x0 : x0 + w] = np.clip(rgba[..., :3] * alpha[..., None] * (250.0 / 255.0), 0, 250).astype(np.uint8)
    return _res(v, {"width": w, "height": h}, rgb_values=rgb_panel)


@register_panel("img_landsat", 12, 4, designed_integer=False, label="Coastal/shoal panchromatic chip")
def _img_landsat(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    chip = ctx.assets.satellite
    y0 = max((chip.shape[0] - n) // 2, 0)
    x0 = max((chip.shape[1] - n) // 2, 0)
    chip = chip[y0 : y0 + n, x0 : x0 + n]
    lo, hi = np.percentile(chip, [2, 98])
    v = np.zeros((n, n))
    v[: chip.shape[0], : chip.shape[1]] = -1000.0 + 2000.0 * (chip - lo) / max(hi - lo, 1e-6)
    return _res(np.clip(v, -1000, 1000), {"p2": float(lo), "p98": float(hi)})


# ---------------------------------------------------------------------------
# Row 13: nodata
# ---------------------------------------------------------------------------


@register_panel("nodata_holes_on_ramp", 13, 0, designed_integer=False, label="Nodata holes 1-64 px on a ramp")
def _nodata_holes_on_ramp(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cx, _ = centers(n)
    v = -1000.0 + 2000.0 * cx / n
    mask = np.zeros((n, n), dtype=bool)
    c = _cells(n)
    for r, size in enumerate((1, 2, 3, 4, 8, 16, 32, 64)):
        for off in range(8):
            if size + off + 2 > c:
                continue
            x, y = off * c + off + 2, r * c + off + 2
            mask[y : y + size, x : x + size] = True
    return _res(v, {"sizes": [1, 2, 3, 4, 8, 16, 32, 64]}, mask=mask)


@register_panel("nodata_random_masks", 13, 1, designed_integer=False, label="Random nodata 5/25/50/95 %")
def _nodata_random_masks(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    v = normalize(smooth_field(n, n / 16, ctx.rng)) * 0.8
    mask = np.zeros((n, n), dtype=bool)
    for (qx, qy, w, h), p in zip(quadrants(n), (0.05, 0.25, 0.50, 0.95), strict=True):
        mask[qy : qy + h, qx : qx + w] = ctx.rng.random((h, w)) < p
    return _res(v, {"fractions": [0.05, 0.25, 0.5, 0.95]}, mask=mask)


@register_panel("nodata_lines_checker", 13, 2, designed_integer=True, label="1 px nodata lines and checker")
def _nodata_lines_checker(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    x, y = grid_xy(n)
    v = np.full((n, n), 500.0)
    mask = np.zeros((n, n), dtype=bool)
    for (qx, qy, w, h), name in zip(quadrants(n), ("h_lines", "v_lines", "checker", "checker_shifted"), strict=True):
        sl = np.s_[qy : qy + h, qx : qx + w]
        if name == "h_lines":
            mask[sl] = (y[sl] % 8) == 0
        elif name == "v_lines":
            mask[sl] = (x[sl] % 8) == 0
        elif name == "checker":
            mask[sl] = ((x[sl] + y[sl]) % 2) == 0
        else:
            mask[sl] = ((x[sl] + y[sl]) % 2) == 1
    return _res(v, {"value": 500}, mask=mask)


@register_panel("nodata_step_gaps", 13, 3, designed_integer=True, label="Nodata gaps 1-16 px in a step")
def _nodata_step_gaps(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    half = n // 2
    v = np.full((n, n), -1000.0)
    v[:, half:] = 1000.0
    mask = np.zeros((n, n), dtype=bool)
    band = n // 8
    gaps = (1, 2, 3, 4, 6, 8, 12, 16)
    for i, g in enumerate(gaps):
        x0 = half - g // 2
        mask[i * band : (i + 1) * band, x0 : x0 + g] = True
    return _res(v, {"gaps": list(gaps)}, mask=mask)


@register_panel("nodata_coastline", 13, 4, designed_integer=False, label="Terrain coastline, nodata ocean")
def _nodata_coastline(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cx, _ = centers(n)
    field = smooth_field(n, n / 12, ctx.rng) + (cx / n - 0.5) * 4
    mask = field <= 0
    v = np.clip(field / max(float(np.max(field)), 1e-6), 0, 1) * 1000.0
    return _res(v, {"land_fraction": float(1 - mask.mean())}, mask=mask)


@register_panel("nodata_categorical", 13, 5, designed_integer=True, label="Nodata patches in classes")
def _nodata_categorical(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    v, _ = _voronoi(ctx, max(8, round(40 * (n / 1024) ** 2)))
    x, y = grid_xy(n)
    mask = np.zeros((n, n), dtype=bool)
    for _ in range(12):
        px, py = ctx.rng.uniform(0, n, 2)
        r = ctx.rng.uniform(4, n / 12)
        mask |= (x - px) ** 2 + (y - py) ** 2 <= r * r
    for size in (1, 2, 4, 8):
        px, py = ctx.rng.integers(0, n - size, 2)
        mask[py : py + size, px : px + size] = True
    return _res(v, {"classes": list(CLASS_CODES)}, mask=mask)


# ---------------------------------------------------------------------------
# Row 14: quantization, predictor & IEEE-754 probes
# ---------------------------------------------------------------------------


@register_panel("quant_poly_linear_quad", 14, 0, designed_integer=False, label="Quadratic polynomials (2nd-order predictor probe)")
def _quant_poly_linear_quad(ctx: PanelContext) -> PanelResult:
    x, y = _unit_xy(ctx.size)
    v = 300.0 * (x * x - 0.5 * y * y + 0.75 * x * y) + 250.0 * x - 180.0 * y + 50.0
    return _res(np.clip(v, -1000.0, 1000.0), {"degree": 2})


@register_panel("quant_poly_cubic", 14, 1, designed_integer=False, label="Cubic polynomial surface (3rd-order predictor probe)")
def _quant_poly_cubic(ctx: PanelContext) -> PanelResult:
    x, y = _unit_xy(ctx.size)
    v = 450.0 * (x**3 + y**3 - 1.5 * x * y * y + 0.8 * x * x * y) - 120.0 * x + 90.0 * y
    return _res(np.clip(v, -1000.0, 1000.0), {"degree": 3})


@register_panel("quant_hdr_exponential", 14, 2, designed_integer=False, label="HDR exponential field (1e-6 to 1e6)")
def _quant_hdr_exponential(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    x, y = _unit_xy(ctx.size)
    log_exp = 6.0 * (0.7 * x + 0.3 * np.sin(np.pi * y))
    raw_f64 = (10.0**log_exp) * np.where((x + y) >= 0, 1.0, -1.0)
    mapped = np.sign(raw_f64) * (np.log10(np.abs(raw_f64)) + 6.0) / 12.0 * VALUE_LIMIT
    assert raw_f64.shape == (n, n)
    return _res(np.clip(mapped, -1000.0, 1000.0), {"dynamic_range": "1e-6..1e6"}, raw_float64=raw_f64)


@register_panel("quant_ieee754_subnormal", 14, 3, designed_integer=False, label="IEEE-754 subnormals, -0.0, exponent jumps")
def _quant_ieee754_subnormal(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    raw_f64 = np.zeros((n, n), dtype=np.float64)
    mapped = np.zeros((n, n), dtype=np.float64)
    quads = quadrants(n)
    # TL: float32 subnormals (1e-42 .. 1e-38)
    qx, qy, w, h = quads[0]
    raw_f64[qy : qy + h, qx : qx + w] = ctx.rng.uniform(1e-42, 1e-38, size=(h, w))
    mapped[qy : qy + h, qx : qx + w] = -500.0
    # TR: float64 subnormals (1e-315 .. 1e-309)
    qx, qy, w, h = quads[1]
    raw_f64[qy : qy + h, qx : qx + w] = ctx.rng.uniform(1e-315, 1e-309, size=(h, w))
    mapped[qy : qy + h, qx : qx + w] = 500.0
    # BL: alternating +0.0 and -0.0
    qx, qy, w, h = quads[2]
    xx, yy = grid_xy(w, h)
    neg_zero = ((xx + yy) % 2) == 1
    raw_f64[qy : qy + h, qx : qx + w] = np.where(neg_zero, -0.0, 0.0)
    mapped[qy : qy + h, qx : qx + w] = np.where(neg_zero, -100.0, 100.0)
    # BR: sharp exponent jumps across powers of 2
    qx, qy, w, h = quads[3]
    exps = np.linspace(-20, 20, w)[None, :]
    raw_f64[qy : qy + h, qx : qx + w] = (2.0 ** np.floor(exps)) * np.ones((h, 1))
    mapped[qy : qy + h, qx : qx + w] = (np.floor(exps) / 20.0) * 1000.0
    return _res(mapped, {"contains_subnormals": True, "contains_neg_zero": True}, raw_float64=raw_f64)


@register_panel("quant_prime_period", 14, 4, designed_integer=True, label="Prime-period stripes (3,5,7,11,13,17,19)")
def _quant_prime_period(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    x, y = grid_xy(n)
    primes = (3, 5, 7, 11, 13, 17, 19)
    band = n // len(primes)
    v = np.full((n, n), -1000.0)
    for i, p in enumerate(primes):
        y1 = n if i == len(primes) - 1 else (i + 1) * band
        sl = np.s_[i * band : y1, :]
        on = ((x[sl] % p) == 0) | ((y[sl] % p) == 0)
        v[sl] = pm(on)
    return _res(v, {"primes": list(primes)})


@register_panel("quant_sparse_islands", 14, 5, designed_integer=False, label="Sparse exact-zero matrix with isolated islands")
def _quant_sparse_islands(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cx, cy = centers(n)
    v = np.zeros((n, n), dtype=np.float64)
    islands = ((n * 0.25, n * 0.25, n * 0.08, 900.0), (n * 0.72, n * 0.35, n * 0.06, -850.0), (n * 0.45, n * 0.78, n * 0.1, 700.0))
    for ix, iy, rad, amp in islands:
        r2 = (cx - ix) ** 2 + (cy - iy) ** 2
        inside = r2 <= rad**2
        v[inside] = amp * (1.0 - r2[inside] / (rad**2))
    return _res(v, {"sparsity_zero_frac": float(np.mean(v == 0.0))})


# ---------------------------------------------------------------------------
# Row 15: extended noise families
# ---------------------------------------------------------------------------


def _fft_spectral_noise(n: int, exponent: float, rng: np.random.Generator) -> np.ndarray:
    white = rng.standard_normal((n, n))
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    f = np.hypot(fx, fy)
    filt = 1.0 / np.maximum(f, 1.0 / n) ** (exponent / 2.0)
    filt[0, 0] = 0.0
    shaped = np.fft.ifft2(np.fft.fft2(white) * filt).real
    return normalize(shaped)


@register_panel("noise_poisson", 15, 0, designed_integer=False, label="Poisson shot noise (lambda 1/10/100/1000)")
def _noise_poisson(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    v = np.zeros((n, n))
    for (qx, qy, w, h), lam in zip(quadrants(n), (1.0, 10.0, 100.0, 1000.0), strict=True):
        counts = ctx.rng.poisson(lam, size=(h, w)).astype(np.float64)
        z = (counts - lam) / math.sqrt(lam)
        v[qy : qy + h, qx : qx + w] = np.clip(z * 250.0, -1000.0, 1000.0)
    return _res(v, {"lambdas": [1, 10, 100, 1000]})


@register_panel("noise_speckle_sar", 15, 1, designed_integer=False, label="Multiplicative SAR speckle (1-look & 4-look)")
def _noise_speckle_sar(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    half = n // 2
    cx, _ = centers(n)
    rcs = 200.0 + 600.0 * (0.5 + 0.5 * np.sin(2 * np.pi * cx / (n / 3)))
    v = np.zeros((n, n))
    speckle_1 = ctx.rng.gamma(shape=1.0, scale=1.0, size=(n, half))
    speckle_4 = ctx.rng.gamma(shape=4.0, scale=0.25, size=(n, n - half))
    v[:, :half] = np.clip(rcs[:, :half] * speckle_1 - 500.0, -1000.0, 1000.0)
    v[:, half:] = np.clip(rcs[:, half:] * speckle_4 - 500.0, -1000.0, 1000.0)
    return _res(v, {"looks": [1, 4]})


@register_panel("noise_pink_1f", 15, 2, designed_integer=False, label="Pink 1/f spectral noise")
def _noise_pink_1f(ctx: PanelContext) -> PanelResult:
    return _res(_fft_spectral_noise(ctx.size, 1.0, ctx.rng), {"exponent": 1.0})


@register_panel("noise_red_1f2", 15, 3, designed_integer=False, label="Red/Brownian 1/f^2 spectral noise")
def _noise_red_1f2(ctx: PanelContext) -> PanelResult:
    return _res(_fft_spectral_noise(ctx.size, 2.0, ctx.rng), {"exponent": 2.0})


@register_panel("noise_anisotropic", 15, 4, designed_integer=False, label="Correlated anisotropic 2D noise")
def _noise_anisotropic(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    raw = ctx.rng.standard_normal((n, n))
    aniso = scipy.ndimage.gaussian_filter(raw, sigma=(1.2, 14.0), mode="wrap")
    rot = scipy.ndimage.rotate(aniso, angle=32.0, reshape=False, mode="wrap")
    return _res(normalize(rot), {"sigma": [1.2, 14.0], "angle_deg": 32.0})


@register_panel("noise_sensor_striping", 15, 5, designed_integer=False, label="Sensor banding and column striping")
def _noise_sensor_striping(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    base = 0.5 * normalize(smooth_field(n, n / 10, ctx.rng))
    col_bias = ctx.rng.normal(0.0, 180.0, size=(1, n))
    row_band = 140.0 * np.sin(2 * np.pi * np.arange(n)[:, None] / 16.0)
    return _res(np.clip(base + col_bias + row_band, -1000.0, 1000.0))


# ---------------------------------------------------------------------------
# Row 16: compression stress & complex probes
# ---------------------------------------------------------------------------


@register_panel("stress_dct_blocking", 16, 0, designed_integer=False, label="8x8 and 16x16 discontinuous block stress")
def _stress_dct_blocking(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    x, y = grid_xy(n)
    bx = (x // 8).astype(np.int64)
    by = (y // 8).astype(np.int64)
    block_val = ((bx * 37 + by * 73) % 17 - 8) * 110.0
    grad = ((x % 8) + (y % 8)) * 12.0
    return _res(np.clip(block_val + grad, -1000.0, 1000.0), {"block": 8})


@register_panel("stress_chroma_subpixel", 16, 1, designed_integer=True, label="Complementary chroma subpixel edges (4:2:0 trap)")
def _stress_chroma_subpixel(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    x, y = grid_xy(n)
    half = n // 2
    on = np.where(y < half, (x % 2) == 0, ((x + y) % 2) == 0)
    rgb = np.zeros((n, n, 3), dtype=np.uint8)
    # Red vs Cyan (isoluminant-ish saturated pair to stress 4:2:0)
    rgb[on, 0] = 240
    rgb[on, 1] = 20
    rgb[on, 2] = 20
    rgb[~on, 0] = 20
    rgb[~on, 1] = 220
    rgb[~on, 2] = 220
    return _res(pm(on), {"subsampling_trap": "4:2:0"}, rgb_values=rgb)


@register_panel("stress_mantissa_entropy", 16, 2, designed_integer=False, label="Truncated vs full-entropy float mantissas")
def _stress_mantissa_entropy(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    half = n // 2
    smooth = scaled_peaks(n)
    raw = smooth.astype(np.float64).copy()
    # Left half: quantized to 8 mantissa bits; right half: randomized LSB perturbation
    q = np.round(raw[:, :half] * 16.0) / 16.0
    noise = ctx.rng.uniform(-0.25, 0.25, size=(n, n - half))
    raw[:, :half] = q
    raw[:, half:] = smooth[:, half:] + noise
    return _res(np.clip(raw, -1000.0, 1000.0), raw_float64=raw)


@register_panel("stress_bitplane_sparse", 16, 3, designed_integer=True, label="Power-of-two bitplane stripes (1..512)")
def _stress_bitplane_sparse(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    x, y = grid_xy(n)
    v = np.zeros((n, n))
    band = n // 10
    for b in range(10):
        y1 = n if b == 9 else (b + 1) * band
        sl = np.s_[b * band : y1, :]
        mask = ((x[sl] + y[sl]) % (b + 2)) == 0
        v[sl] = np.where(mask, float(1 << b), 0.0)
    return _res(np.clip(v, -1000.0, 1000.0), {"bitplanes": 10})


@register_panel("stress_repeating_tiles", 16, 4, designed_integer=False, label="Repeating 32x32 tiles + slight jitter (LZ distance probe)")
def _stress_repeating_tiles(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    tile = 32
    base_tile = normalize(peaks_function(tile)) * 0.7
    tiled = np.tile(base_tile, (n // tile + 1, n // tile + 1))[:n, :n]
    jitter = ctx.rng.normal(0.0, 15.0, size=(n, n))
    return _res(np.clip(tiled + jitter, -1000.0, 1000.0), {"tile_px": tile})


@register_panel("stress_complex_chirp", 16, 5, designed_integer=False, label="Wrapped phase & complex I/Q chirp")
def _stress_complex_chirp(ctx: PanelContext) -> PanelResult:
    n = ctx.size
    cx, cy = centers(n)
    r2 = (cx - n / 2) ** 2 + (cy - n / 2) ** 2
    phase = (np.pi * r2 / (max(n, 64) * 1.5)) % (2 * np.pi) - np.pi
    amp = 500.0 + 400.0 * np.exp(-r2 / (2 * (n / 3) ** 2))
    cpx = (amp * (np.cos(phase) + 1j * np.sin(phase))).astype(np.complex64)
    return _res(phase / np.pi * VALUE_LIMIT, {"wrapped_phase": True}, complex_values=cpx)


# ---------------------------------------------------------------------------
# Multi-dtype & 3D cube conversion and writers
# ---------------------------------------------------------------------------


def _panel_to_dtype(
    result: PanelResult,
    dtype: str,
    panel_id: str,
) -> np.ndarray:
    """Converts a PanelResult to the requested target array dtype/band layout."""
    vals = result.values
    mask = result.nodata_mask
    n = vals.shape[0]
    if dtype == "uint8":
        out = np.clip(np.round((vals + 1000.0) * 0.125), 0, 250).astype(np.uint8)
        if mask is not None:
            out[mask] = 255
        return out
    if dtype == "int16":
        out = round_half_away(vals).astype(np.int16)
        if mask is not None:
            out[mask] = -9999
        return out
    if dtype == "float32":
        src = result.raw_float64 if result.raw_float64 is not None else vals
        out = src.astype(np.float32)
        if mask is not None:
            out[mask] = np.float32(np.nan)
        return out
    if dtype == "float64":
        src = result.raw_float64 if result.raw_float64 is not None else vals
        out = src.astype(np.float64).copy()
        if mask is not None:
            out[mask] = np.float64(np.nan)
        return out
    if dtype == "complex64":
        if result.complex_values is not None:
            out = result.complex_values.astype(np.complex64).copy()
        else:
            imag = (np.roll(vals, -1, axis=1) - vals).astype(np.float32)
            out = (vals.astype(np.float32) + 1j * imag).astype(np.complex64)
        if mask is not None:
            out[mask] = np.complex64(complex(np.nan, np.nan))
        return out
    if dtype == "uint8_rgb":
        if result.rgb_values is not None:
            rgb = result.rgb_values.copy()
        else:
            r = np.clip(np.round((vals + 1000.0) * 0.125), 0, 250).astype(np.uint8)
            g = np.clip(np.round((0.5 * vals + 0.5 * np.roll(vals, 1, axis=0) + 1000.0) * 0.125), 0, 250).astype(np.uint8)
            b = np.clip(np.round((-0.6 * vals + 1000.0) * 0.125), 0, 250).astype(np.uint8)
            rgb = np.stack([r, g, b], axis=-1)
        if mask is not None:
            rgb[mask, :] = 255
        # Return (bands, H, W) for GDAL WriteArray
        return np.transpose(rgb, (2, 0, 1))
    if dtype == "uint16_spectral":
        # 8 correlated spectral bands [0, 65000], nodata=65535
        base = np.clip((vals + 1000.0) / 2000.0, 0.0, 1.0)
        bands = np.empty((8, n, n), dtype=np.uint16)
        weights = (0.55, 0.65, 0.72, 0.80, 0.92, 1.00, 0.85, 0.68)
        offsets = (4000.0, 5000.0, 6500.0, 7500.0, 9000.0, 11000.0, 8000.0, 5500.0)
        for b_idx, (w_b, off_b) in enumerate(zip(weights, offsets, strict=True)):
            # Mild deterministic inter-band modulation
            mod = 0.08 * math.sin((b_idx + 1) * 0.7 + zlib.crc32(panel_id.encode("utf-8")) % 7)
            band_f = off_b + (52000.0 * w_b) * np.clip(base + mod * (base - 0.5), 0.0, 1.0)
            arr_b = np.clip(np.round(band_f), 0, 65000).astype(np.uint16)
            if mask is not None:
                arr_b[mask] = 65535
            bands[b_idx] = arr_b
        return bands
    raise ValueError(f"Unsupported grid dtype: {dtype}")


def _gdal_type_info(dtype: str) -> tuple[int, int, int, float | int | None, float]:
    """Returns (gdal_type, bands, predictor, nodata, guard_value)."""
    if dtype == "uint8":
        return gdal.GDT_Byte, 1, 2, 255, 0
    if dtype == "int16":
        return gdal.GDT_Int16, 1, 2, -9999, 0
    if dtype == "float32":
        return gdal.GDT_Float32, 1, 3, float("nan"), 0.0
    if dtype == "float64":
        return gdal.GDT_Float64, 1, 3, float("nan"), 0.0
    if dtype == "complex64":
        return gdal.GDT_CFloat32, 1, 1, None, 0.0
    if dtype == "uint8_rgb":
        return gdal.GDT_Byte, 3, 2, 255, 0
    if dtype == "uint16_spectral":
        return gdal.GDT_UInt16, 8, 2, 65535, 0
    raise ValueError(f"Unsupported grid dtype: {dtype}")


def generate_cube3d(output_dir: Path, profile: str, seed: int) -> dict[str, Any]:
    """Generates the 3D spatiotemporal float32 diagnostic cube."""
    t_len, h, w = (16, 128, 128) if profile == "small" else (64, 512, 512)
    rng = panel_rng(seed, "example_grid_cube3d")
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    cube = np.empty((t_len, h, w), dtype=np.float32)
    for t in range(t_len):
        cx1 = w * (0.25 + 0.5 * t / max(t_len - 1, 1))
        cy1 = h * (0.5 + 0.2 * math.sin(2 * math.pi * t / max(t_len, 1)))
        vortex = 800.0 * np.exp(-(((xx - cx1) ** 2 + (yy - cy1) ** 2) / (2 * (w * 0.12) ** 2)))
        front = 300.0 * np.tanh((xx - w * (0.3 + 0.4 * t / max(t_len - 1, 1))) / 4.0)
        wave = 120.0 * np.sin(2 * math.pi * (xx / 24.0 - 0.15 * t)) * np.cos(2 * math.pi * yy / 32.0)
        noise = rng.normal(0.0, 5.0, size=(h, w))
        frame = (vortex + front + wave + noise).astype(np.float32)
        # Corner NaN coastline mask
        frame[(xx + yy) < (0.18 * w)] = np.float32(np.nan)
        cube[t] = frame
    path = output_dir / "example_grid_cube3d_float32.npy"
    np.save(path, cube)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "id": "example_grid_cube3d_float32",
        "path": path.name,
        "abs_path": str(path),
        "shape": list(cube.shape),
        "dtype": "float32",
        "nodata": "nan",
        "bytes": path.stat().st_size,
        "sha256": sha,
    }


def _sha256_gdal_raster(path: Path, strip_rows: int = 512) -> str:
    ds = gdal.Open(str(path))
    digest = hashlib.sha256()
    try:
        for b in range(1, ds.RasterCount + 1):
            band = ds.GetRasterBand(b)
            for y in range(0, ds.RasterYSize, strip_rows):
                rows = min(strip_rows, ds.RasterYSize - y)
                digest.update(np.ascontiguousarray(band.ReadAsArray(0, y, ds.RasterXSize, rows)).tobytes())
    finally:
        ds = None
    return digest.hexdigest()


def generate_synthetic_grid(
    output_dir: str | Path,
    profile: str = "small",
    seed: int = DEFAULT_SEED,
    dtypes: Sequence[str] = GRID_DTYPES,
    samples_dir: str | Path | None = None,
    zstd_level: int = 9,
    num_threads: int = 4,
) -> dict[str, Any]:
    """Generates the extended synthetic compression grid suite and manifest.json."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    panel_px = 256 if profile == "small" else 1024
    layout = Layout(panel_px=panel_px, guard_px=100, margin_px=100, columns=COLUMNS, rows=ROWS)
    layout.validate()

    assets = Assets(samples_dir=Path(samples_dir) if samples_dir else None)
    srs = osr.SpatialReference()
    srs.SetFromUserInput("EPSG:3857")
    srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    gt = [0.0, 10.0, 0.0, 0.0, 0.0, -10.0]

    driver = gdal.GetDriverByName("GTiff")
    datasets: dict[str, tuple[gdal.Dataset, Path]] = {}
    t0 = time.perf_counter()

    for dt in dtypes:
        gdt, bands, pred, nodata_val, guard_val = _gdal_type_info(dt)
        tif_path = out_dir / f"example_grid_{dt}.tif"
        block_sz = 256 if profile == "small" else 512
        opts = [
            "TILED=YES",
            f"BLOCKXSIZE={block_sz}",
            f"BLOCKYSIZE={block_sz}",
            "COMPRESS=ZSTD",
            f"ZSTD_LEVEL={zstd_level}",
            f"PREDICTOR={pred}",
            "BIGTIFF=IF_SAFER",
            f"NUM_THREADS={num_threads}",
        ]
        ds = driver.Create(str(tif_path), layout.width, layout.height, bands, gdt, options=opts)
        ds.SetGeoTransform(gt)
        ds.SetSpatialRef(srs)
        for b_idx in range(1, bands + 1):
            band = ds.GetRasterBand(b_idx)
            if nodata_val is not None:
                band.SetNoDataValue(float(nodata_val))
            band.Fill(float(guard_val))
        datasets[dt] = (ds, tif_path)

    panel_entries: list[dict[str, Any]] = []
    for spec in sorted(PANELS.values(), key=lambda s: (s.row, s.col)):
        ox, oy = layout.panel_origin(spec.row, spec.col)
        ctx = PanelContext(size=layout.panel_px, origin=(ox, oy), rng=panel_rng(seed, spec.panel_id), assets=assets)
        result = spec.generator(ctx)
        vals = np.asarray(result.values, dtype=np.float64)
        if vals.shape != (layout.panel_px, layout.panel_px):
            raise ValueError(f"{spec.panel_id}: invalid shape {vals.shape}")
        if result.nodata_mask is not None:
            if not spec.uses_nodata:
                raise ValueError(f"{spec.panel_id}: nodata outside row {NODATA_ROW}")
            vals = np.where(result.nodata_mask, 0.0, vals)
        if not np.all(np.isfinite(vals)):
            raise ValueError(f"{spec.panel_id}: non-finite values")
        vals = np.clip(vals, -VALUE_LIMIT, VALUE_LIMIT)
        result.values = vals

        for dt, (ds, _) in datasets.items():
            arr = _panel_to_dtype(result, dt, spec.panel_id)
            if arr.ndim == 2:
                ds.GetRasterBand(1).WriteArray(arr, ox, oy)
            else:
                for b_idx in range(arr.shape[0]):
                    ds.GetRasterBand(b_idx + 1).WriteArray(arr[b_idx], ox, oy)

        valid = vals if result.nodata_mask is None else vals[~result.nodata_mask]
        panel_entries.append(
            {
                "id": spec.panel_id,
                "row": spec.row,
                "col": spec.col,
                "family": spec.family,
                "label": spec.label,
                "x": ox,
                "y": oy,
                "width": layout.panel_px,
                "height": layout.panel_px,
                "designed_integer": spec.designed_integer,
                "uses_nodata": spec.uses_nodata,
                "params": result.params,
                "input_stats": {
                    "min": float(valid.min()) if valid.size else None,
                    "max": float(valid.max()) if valid.size else None,
                    "nodata_count": int(vals.size - valid.size),
                },
                "subregions": [s.to_json() for s in result.subregions],
            }
        )

    files_meta: dict[str, Any] = {}
    for dt, (ds, tif_path) in datasets.items():
        ds.SetMetadata({"EXAMPLE_GRID_SEED": str(seed), "EXAMPLE_GRID_PROFILE": profile, "EXAMPLE_GRID_DTYPE": dt})
        ds.FlushCache()
        ds = None
        gdt, bands, _, nodata_val, guard_val = _gdal_type_info(dt)
        files_meta[dt] = {
            "id": f"example_grid_{dt}",
            "path": tif_path.name,
            "abs_path": str(tif_path),
            "shape": [layout.height, layout.width] if bands == 1 else [bands, layout.height, layout.width],
            "dtype": dt,
            "bands": bands,
            "nodata": "nan" if (isinstance(nodata_val, float) and math.isnan(nodata_val)) else nodata_val,
            "guard_value": guard_val,
            "bytes": tif_path.stat().st_size,
            "sha256": _sha256_gdal_raster(tif_path),
        }
    datasets.clear()

    cube_meta = generate_cube3d(out_dir, profile, seed)
    files_meta["cube3d_float32"] = cube_meta
    elapsed = round(time.perf_counter() - t0, 3)

    manifest = {
        "schema_version": 1,
        "generator": {
            "name": "bench.corpus.make_synthetic_grid",
            "version": VERSION,
            "profile": profile,
            "seed": seed,
            "gdal_version": gdal.VersionInfo("RELEASE_NAME"),
            "numpy_version": np.__version__,
            "elapsed_s": elapsed,
        },
        "grid": {
            "width": layout.width,
            "height": layout.height,
            "raw_width": layout.raw_width,
            "raw_height": layout.raw_height,
            "panel_px": layout.panel_px,
            "guard_px": layout.guard_px,
            "margin_px": layout.margin_px,
            "columns": layout.columns,
            "rows": layout.rows,
            "panel_count": len(panel_entries),
            "original_panel_count": sum(1 for p in panel_entries if p["row"] < ORIGINAL_ROWS),
            "extended_panel_count": sum(1 for p in panel_entries if p["row"] >= ORIGINAL_ROWS),
            "crs": "EPSG:3857",
            "geotransform": gt,
        },
        "files": files_meta,
        "panels": panel_entries,
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return manifest


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Generate extended synthetic compression grid.")
    parser.add_argument("--output_dir", required=True, help="Directory for generated grids and manifest.json.")
    parser.add_argument("--profile", choices=("small", "full"), default="small")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--dtypes", default=",".join(GRID_DTYPES))
    parser.add_argument("--samples_dir", default=None)
    parser.add_argument("--zstd_level", type=int, default=9)
    parser.add_argument("--num_threads", type=int, default=4)
    args = parser.parse_args(argv)
    dtypes = [d.strip() for d in args.dtypes.split(",") if d.strip()]
    manifest = generate_synthetic_grid(
        output_dir=args.output_dir,
        profile=args.profile,
        seed=args.seed,
        dtypes=dtypes,
        samples_dir=args.samples_dir,
        zstd_level=args.zstd_level,
        num_threads=args.num_threads,
    )
    print(json.dumps({"elapsed_s": manifest["generator"]["elapsed_s"], "panels": manifest["grid"]["panel_count"], "files": {k: v["bytes"] for k, v in manifest["files"].items()}}, indent=2))


if __name__ == "__main__":
    main()
