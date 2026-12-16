"""GDAL GeoTIFF/COG, libtiff (PIXARLOG/SGILOG/JXL), and libaec/SZIP codec adapters."""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import numpy as np

from bench.codecs.base import (
    CodecAdapter,
    DecodeResult,
    EncodeResult,
    OverviewResult,
    PartialResult,
    SubsetResult,
    current_rss_mb,
    normalize_slices,
    path_size_bytes,
    read_framed_payload,
    write_framed_payload,
)

try:
    from osgeo import gdal

    gdal.UseExceptions()
    _HAS_GDAL = True
except Exception:
    gdal = None
    _HAS_GDAL = False

try:
    import imagecodecs

    _HAS_IMAGECODECS = True
except Exception:
    imagecodecs = None
    _HAS_IMAGECODECS = False

try:
    import tifffile

    _HAS_TIFFFILE = True
except Exception:
    tifffile = None
    _HAS_TIFFFILE = False


_NP_TO_GDAL: dict[str, int] = {}
if _HAS_GDAL:
    _NP_TO_GDAL = {
        "uint8": gdal.GDT_Byte,
        "int8": gdal.GDT_Int8,
        "uint16": gdal.GDT_UInt16,
        "int16": gdal.GDT_Int16,
        "uint32": gdal.GDT_UInt32,
        "int32": gdal.GDT_Int32,
        "float32": gdal.GDT_Float32,
        "float64": gdal.GDT_Float64,
        "complex64": gdal.GDT_CFloat32,
        "complex128": gdal.GDT_CFloat64,
    }
    if hasattr(gdal, "GDT_Int64"):
        _NP_TO_GDAL["int64"] = gdal.GDT_Int64
    if hasattr(gdal, "GDT_UInt64"):
        _NP_TO_GDAL["uint64"] = gdal.GDT_UInt64


def _gdal_version() -> str:
    return f"GDAL {gdal.__version__}" if _HAS_GDAL else ""


def _split_hw_bands(array: np.ndarray) -> tuple[np.ndarray, str]:
    """Normalize 2D/3D array to ``(bands, H, W)`` and return layout tag."""
    if array.ndim == 2:
        return array[np.newaxis, :, :], "HW"
    if array.ndim == 3:
        # Heuristic: treat trailing dim <= 16 when spatial dims > 16 as channels-last (H, W, C).
        if array.shape[2] <= 16 and array.shape[0] > 16 and array.shape[1] > 16:
            return np.moveaxis(array, 2, 0), "HWC"
        if array.shape[2] in (1, 2, 3, 4) and array.shape[0] >= 4 and array.shape[1] >= 4 and array.shape[0] > array.shape[2]:
            return np.moveaxis(array, 2, 0), "HWC"
        return array, "CHW"
    raise ValueError(f"GDAL raster adapters support 2D or 3D arrays, got shape {array.shape}")


def _restore_layout(arr: np.ndarray, layout: str | None) -> np.ndarray:
    """Restore original axis layout from GDAL's ``(bands, H, W)`` or ``(H, W)``."""
    if arr.ndim == 2:
        if layout == "CHW":
            return arr[np.newaxis, :, :]
        if layout == "HWC":
            return arr[:, :, np.newaxis]
        return arr
    if arr.ndim == 3:
        if layout == "HWC":
            return np.moveaxis(arr, 0, 2)
        return arr
    return arr


def _make_mem_dataset(array: np.ndarray, layout: str) -> Any:
    """Create an in-memory GDAL dataset from a normalized ``(bands, H, W)`` array."""
    bands_first, _ = _split_hw_bands(array) if array.ndim in (2, 3) else (array, layout)
    nbands, height, width = bands_first.shape
    dtype_name = str(array.dtype)
    if dtype_name == "bool":
        bands_first = bands_first.astype(np.uint8)
        dtype_name = "uint8"
    gdt = _NP_TO_GDAL.get(dtype_name)
    if gdt is None:
        raise ValueError(f"Unsupported dtype for GDAL: {array.dtype}")
    mem_drv = gdal.GetDriverByName("MEM")
    ds = mem_drv.Create("", int(width), int(height), int(nbands), gdt)
    ds.SetMetadataItem("BENCH_LAYOUT", layout)
    for b in range(nbands):
        ds.GetRasterBand(b + 1).WriteArray(np.ascontiguousarray(bands_first[b]))
    return ds


def _estimate_tiff_subset_io(
    src_path: Path,
    xoff: int,
    yoff: int,
    xsize: int,
    ysize: int,
) -> tuple[int, int]:
    """Compute exact bytes read and pixels decoded from intersecting TIFF tiles/strips."""
    if not _HAS_TIFFFILE:
        return path_size_bytes(src_path), xsize * ysize
    try:
        with tifffile.TiffFile(src_path) as tif:
            page = tif.pages[0]
            height, width = page.imagewidth, page.imagelength  # note: shape order check below
            _ = height, width
            im_h, im_w = page.shape[:2] if page.ndim >= 2 else (page.imagelength, page.imagewidth)
            ch = page.chunks
            tile_h = ch[0] if len(ch) >= 2 else im_h
            tile_w = ch[1] if len(ch) >= 2 else im_w
            if tile_h <= 0:
                tile_h = im_h
            if tile_w <= 0:
                tile_w = im_w
            tx0 = xoff // tile_w
            tx1 = (max(xoff, xoff + xsize - 1)) // tile_w
            ty0 = yoff // tile_h
            ty1 = (max(yoff, yoff + ysize - 1)) // tile_h
            tiles_x = max(1, (im_w + tile_w - 1) // tile_w)
            tiles_y = max(1, (im_h + tile_h - 1) // tile_h)
            counts = page.databytecounts
            bytes_read = 0
            n_tiles = 0
            planar_planes = page.samplesperpixel if page.planarconfig == 2 else 1
            tiles_per_plane = tiles_x * tiles_y
            for p in range(planar_planes):
                for ty in range(ty0, min(ty1 + 1, tiles_y)):
                    for tx in range(tx0, min(tx1 + 1, tiles_x)):
                        idx = p * tiles_per_plane + ty * tiles_x + tx
                        if idx < len(counts):
                            bytes_read += int(counts[idx])
                        n_tiles += 1
            samples = page.samplesperpixel if page.planarconfig == 1 else 1
            pixels_decoded = n_tiles * tile_h * tile_w * samples
            return bytes_read or path_size_bytes(src_path), max(pixels_decoded, xsize * ysize)
    except Exception:
        return path_size_bytes(src_path), xsize * ysize


class GDALGTiffAdapter(CodecAdapter):
    """Adapter for GDAL GeoTIFF (``GTiff``) compression variants."""

    family = "tiff_gdal"
    supports_random_access = True

    def __init__(
        self,
        compression: str,
        name: str | None = None,
        supported_dtypes: tuple[str, ...] | None = None,
        supports_lossless: bool = True,
        supports_lossy: bool = False,
        supports_error_bound: bool = False,
        default_options: dict[str, Any] | None = None,
    ) -> None:
        self.compression = compression.upper()
        self.name = name or f"gtiff_{self.compression.lower()}"
        self.supported_dtypes = supported_dtypes or (
            "bool",
            "uint8",
            "int8",
            "uint16",
            "int16",
            "uint32",
            "int32",
            "float32",
            "float64",
            "complex64",
            "complex128",
        )
        self.supports_lossless = supports_lossless
        self.supports_lossy = supports_lossy
        self.supports_error_bound = supports_error_bound
        self.default_options = dict(default_options or {})

    def is_available(self) -> bool:
        if not _HAS_GDAL:
            return False
        drv = gdal.GetDriverByName("GTiff")
        if drv is None:
            return False
        col = drv.GetMetadataItem("DMD_CREATIONOPTIONLIST") or ""
        return f"<Value>{self.compression}</Value>" in col

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg):
            return False
        if array.ndim not in (2, 3):
            return False
        if self.compression in ("CCITTRLE", "CCITTFAX3", "CCITTFAX4"):
            if array.ndim != 2:
                return False
            if str(array.dtype) == "bool":
                return True
            if str(array.dtype) == "uint8":
                return bool(np.all((array == 0) | (array == 1)))
            return False
        if self.compression == "WEBP":
            if array.ndim != 3 or str(array.dtype) != "uint8":
                return False
            bands_first, _ = _split_hw_bands(array)
            return bands_first.shape[0] in (3, 4)
        return not (
            self.compression in ("LERC", "LERC_DEFLATE", "LERC_ZSTD")
            and str(array.dtype) in ("complex64", "complex128")
        )

    def _build_options(self, array: np.ndarray, mode_cfg: dict[str, Any]) -> list[str]:
        cfg = {**self.default_options, **mode_cfg}
        opts: list[str] = [f"COMPRESS={self.compression}"]
        tiled = cfg.get("tiled", True)
        if self.compression in ("CCITTRLE", "CCITTFAX3", "CCITTFAX4"):
            opts.append("NBITS=1")
            tiled = cfg.get("tiled", False)
        if tiled:
            opts.append("TILED=YES")
            bands_first, _ = _split_hw_bands(array)
            _, im_h, im_w = bands_first.shape
            bx = int(cfg.get("blockxsize", min(256, max(16, (im_w // 16) * 16))))
            by = int(cfg.get("blockysize", min(256, max(16, (im_h // 16) * 16))))
            bx = max(16, (bx // 16) * 16)
            by = max(16, (by // 16) * 16)
            opts.append(f"BLOCKXSIZE={bx}")
            opts.append(f"BLOCKYSIZE={by}")

        if "predictor" in cfg and self.compression in ("LZW", "DEFLATE", "ZSTD", "LZMA"):
            pred = int(cfg["predictor"])
            if pred == 3 and not np.issubdtype(array.dtype, np.floating) and not np.issubdtype(
                array.dtype, np.complexfloating
            ):
                pred = 2
            opts.append(f"PREDICTOR={pred}")

        if "discard_lsb" in cfg and cfg["discard_lsb"] is not None:
            opts.append(f"DISCARD_LSB={cfg['discard_lsb']}")
        if "zlevel" in cfg and self.compression in ("DEFLATE", "LERC_DEFLATE"):
            opts.append(f"ZLEVEL={int(cfg['zlevel'])}")
        if "zstd_level" in cfg and self.compression in ("ZSTD", "LERC_ZSTD"):
            opts.append(f"ZSTD_LEVEL={int(cfg['zstd_level'])}")
        if "lzma_preset" in cfg and self.compression == "LZMA":
            opts.append(f"LZMA_PRESET={int(cfg['lzma_preset'])}")
        if "max_z_error" in cfg and self.compression in ("LERC", "LERC_DEFLATE", "LERC_ZSTD"):
            opts.append(f"MAX_Z_ERROR={cfg['max_z_error']}")
        if self.compression == "WEBP":
            lossless = bool(cfg.get("webp_lossless", False))
            opts.append(f"WEBP_LOSSLESS={'TRUE' if lossless else 'FALSE'}")
            if not lossless:
                opts.append(f"WEBP_LEVEL={int(cfg.get('webp_level', cfg.get('quality', 75)))}")
        if "threads" in cfg and cfg["threads"] is not None:
            opts.append(f"NUM_THREADS={cfg['threads']}")
        if "interleave" in cfg:
            opts.append(f"INTERLEAVE={cfg['interleave']}")
        return opts

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        if not self.is_available():
            raise RuntimeError(f"{self.name} is not available")
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        _, layout = _split_hw_bands(array)
        src_ds = _make_mem_dataset(array, layout)
        if str(array.dtype) == "bool":
            src_ds.SetMetadataItem("BENCH_DTYPE", "bool")
        opts = self._build_options(array, cfg)
        drv = gdal.GetDriverByName("GTiff")

        t0 = time.perf_counter_ns()
        out_ds = drv.CreateCopy(os.fspath(dst), src_ds, options=opts)
        out_ds.FlushCache()
        out_ds = None
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        src_ds = None

        return EncodeResult(
            compressed_bytes=path_size_bytes(dst),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            cpu_ins=None,
            lib_version=_gdal_version(),
            extra={"options": opts},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        src = Path(src_path)
        t0 = time.perf_counter_ns()
        ds = gdal.Open(os.fspath(src), gdal.GA_ReadOnly)
        if ds is None:
            raise RuntimeError(f"GDAL failed to open {src}")
        layout = ds.GetMetadataItem("BENCH_LAYOUT")
        dtype_tag = ds.GetMetadataItem("BENCH_DTYPE")
        arr = ds.ReadAsArray()
        ds = None
        if dtype_tag == "bool":
            arr = arr.astype(bool)
        arr = _restore_layout(arr, layout)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            cpu_ins=None,
            lib_version=_gdal_version(),
        )

    def read_subset(
        self,
        src_path: Path | str,
        slices: tuple[slice, ...],
    ) -> SubsetResult:
        src = Path(src_path)
        t0 = time.perf_counter_ns()
        ds = gdal.Open(os.fspath(src), gdal.GA_ReadOnly)
        if ds is None:
            raise RuntimeError(f"GDAL failed to open {src}")
        layout = ds.GetMetadataItem("BENCH_LAYOUT") or ("HW" if ds.RasterCount == 1 else "CHW")
        dtype_tag = ds.GetMetadataItem("BENCH_DTYPE")
        full_shape = (
            (ds.RasterYSize, ds.RasterXSize)
            if ds.RasterCount == 1 and layout == "HW"
            else (
                (ds.RasterYSize, ds.RasterXSize, ds.RasterCount)
                if layout == "HWC"
                else (ds.RasterCount, ds.RasterYSize, ds.RasterXSize)
            )
        )
        norm = normalize_slices(full_shape, slices)
        if layout == "HW":
            ys, xs = norm[0], norm[1]
            band_list = [1]
            sub_raw = ds.GetRasterBand(1).ReadAsArray(
                int(xs.start), int(ys.start), int(xs.stop - xs.start), int(ys.stop - ys.start)
            )
            sub = sub_raw[:: ys.step, :: xs.step]
        elif layout == "HWC":
            ys, xs, cs = norm[0], norm[1], norm[2]
            band_list = list(range(cs.start + 1, cs.stop + 1, cs.step))
            sub_raw = ds.ReadAsArray(
                int(xs.start),
                int(ys.start),
                int(xs.stop - xs.start),
                int(ys.stop - ys.start),
                band_list=band_list,
            )
            if sub_raw.ndim == 2:
                sub_raw = sub_raw[np.newaxis, :, :]
            sub = np.moveaxis(sub_raw[:, :: ys.step, :: xs.step], 0, 2)
        else:
            cs, ys, xs = norm[0], norm[1], norm[2]
            band_list = list(range(cs.start + 1, cs.stop + 1, cs.step))
            sub_raw = ds.ReadAsArray(
                int(xs.start),
                int(ys.start),
                int(xs.stop - xs.start),
                int(ys.stop - ys.start),
                band_list=band_list,
            )
            if sub_raw.ndim == 2:
                sub_raw = sub_raw[np.newaxis, :, :]
            sub = sub_raw[:, :: ys.step, :: xs.step]
        ds = None
        if dtype_tag == "bool":
            sub = sub.astype(bool)
        sub = np.ascontiguousarray(sub)
        wall_ms = (time.perf_counter_ns() - t0) / 1e6
        bytes_read, pixels_decoded = _estimate_tiff_subset_io(
            src,
            int(norm[1].start if layout != "CHW" else norm[2].start),
            int(norm[0].start if layout != "CHW" else norm[1].start),
            int((norm[1].stop - norm[1].start) if layout != "CHW" else (norm[2].stop - norm[2].start)),
            int((norm[0].stop - norm[0].start) if layout != "CHW" else (norm[1].stop - norm[1].start)),
        )
        return SubsetResult(
            array=sub,
            wall_ms=wall_ms,
            bytes_read=bytes_read,
            bytes_requested=int(sub.nbytes),
            pixels_decoded=pixels_decoded,
            pixels_requested=int(sub.size),
            http_range_requests=0,
        )

    def partial_decode(
        self,
        corrupted_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> PartialResult:
        res = super().partial_decode(corrupted_path, mode_cfg)
        if res.exit_status == 0:
            return res
        # Attempt block-by-block tile/strip recovery when full read fails
        try:
            ds = gdal.Open(os.fspath(corrupted_path), gdal.GA_ReadOnly)
            if ds is None:
                return res
            band = ds.GetRasterBand(1)
            bx, by = band.GetBlockSize()
            w, h = ds.RasterXSize, ds.RasterYSize
            bx = max(1, bx)
            by = max(1, by)
            from osgeo import gdal_array

            np_dtype = gdal_array.GDALTypeCodeToNumericTypeCode(band.DataType) or np.float32
            out = np.zeros((h, w), dtype=np_dtype)
            recovered = 0
            total = w * h
            for y0 in range(0, h, by):
                ys = min(by, h - y0)
                for x0 in range(0, w, bx):
                    xs = min(bx, w - x0)
                    try:
                        blk = band.ReadAsArray(x0, y0, xs, ys)
                        if blk is not None:
                            out[y0 : y0 + ys, x0 : x0 + xs] = blk
                            recovered += xs * ys
                    except Exception:
                        pass
            ds = None
            pct = 100.0 * recovered / max(1, total)
            return PartialResult(
                exit_status=0 if recovered > 0 else 1,
                crashed=False,
                pixels_recovered_pct=pct,
                array=out if recovered > 0 else None,
                error=res.error,
            )
        except Exception as exc:
            return PartialResult(
                exit_status=1,
                crashed=False,
                pixels_recovered_pct=0.0,
                array=None,
                error=f"{type(exc).__name__}: {exc}",
            )


class GDALCOGAdapter(GDALGTiffAdapter):
    """Cloud Optimized GeoTIFF (COG) adapter with internal overviews."""

    family = "tiff_gdal"
    supports_random_access = True

    def __init__(
        self,
        compression: str = "ZSTD",
        name: str = "cog_zstd",
        default_options: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            compression=compression,
            name=name,
            supports_lossless=compression.upper() not in ("JPEG",),
            supports_lossy=compression.upper() in ("JPEG", "WEBP", "LERC", "LERC_DEFLATE", "LERC_ZSTD"),
            supports_error_bound=compression.upper() in ("LERC", "LERC_DEFLATE", "LERC_ZSTD"),
            default_options=default_options,
        )

    def is_available(self) -> bool:
        return _HAS_GDAL and gdal.GetDriverByName("COG") is not None

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        if not self.is_available():
            raise RuntimeError("GDAL COG driver is not available")
        cfg = {**self.default_options, **(mode_cfg or {})}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        _, layout = _split_hw_bands(array)
        src_ds = _make_mem_dataset(array, layout)
        if str(array.dtype) == "bool":
            src_ds.SetMetadataItem("BENCH_DTYPE", "bool")
        comp = str(cfg.get("compress", self.compression)).upper()
        opts = [
            f"COMPRESS={comp}",
            f"BLOCKSIZE={int(cfg.get('blocksize', 256))}",
            f"RESAMPLING={cfg.get('resampling', 'NEAREST')}",
        ]
        if "level" in cfg or "zstd_level" in cfg or "zlevel" in cfg:
            lvl = cfg.get("level", cfg.get("zstd_level", cfg.get("zlevel")))
            if lvl is not None:
                opts.append(f"LEVEL={int(lvl)}")
        if "predictor" in cfg:
            pred = cfg["predictor"]
            if pred in (2, "2", "STANDARD"):
                opts.append("PREDICTOR=STANDARD")
            elif pred in (3, "3", "FLOATING_POINT"):
                opts.append("PREDICTOR=FLOATING_POINT")
            elif pred in (True, "YES"):
                opts.append("PREDICTOR=YES")
        if "max_z_error" in cfg and comp.startswith("LERC"):
            opts.append(f"MAX_Z_ERROR={cfg['max_z_error']}")
        if "threads" in cfg and cfg["threads"] is not None:
            opts.append(f"NUM_THREADS={cfg['threads']}")

        drv = gdal.GetDriverByName("COG")
        t0 = time.perf_counter_ns()
        out_ds = drv.CreateCopy(os.fspath(dst), src_ds, options=opts)
        out_ds.FlushCache()
        out_ds = None
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        src_ds = None
        return EncodeResult(
            compressed_bytes=path_size_bytes(dst),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            cpu_ins=None,
            lib_version=_gdal_version(),
            extra={"options": opts},
        )

    def read_overview(self, src_path: Path | str, factor: int) -> OverviewResult:
        if factor < 1:
            raise ValueError(f"factor must be >= 1, got {factor}")
        if factor == 1:
            dec = self.decode(src_path, {})
            return OverviewResult(
                array=dec.array,
                wall_ms=dec.decode_s * 1e3,
                factor=1,
                bytes_read=path_size_bytes(src_path),
                bytes_requested=int(dec.array.nbytes),
                pixels_decoded=int(dec.array.size),
                pixels_requested=int(dec.array.size),
            )
        src = Path(src_path)
        t0 = time.perf_counter_ns()
        ds = gdal.Open(os.fspath(src), gdal.GA_ReadOnly)
        layout = ds.GetMetadataItem("BENCH_LAYOUT")
        dtype_tag = ds.GetMetadataItem("BENCH_DTYPE")
        b1 = ds.GetRasterBand(1)
        ov_count = b1.GetOverviewCount()
        target_w = max(1, ds.RasterXSize // factor)
        target_h = max(1, ds.RasterYSize // factor)
        chosen_idx = None
        for idx in range(ov_count):
            ov = b1.GetOverview(idx)
            if ov.XSize >= target_w and ov.YSize >= target_h:
                chosen_idx = idx
        if chosen_idx is not None:
            bands = [ds.GetRasterBand(b + 1).GetOverview(chosen_idx).ReadAsArray() for b in range(ds.RasterCount)]
            arr = bands[0] if ds.RasterCount == 1 else np.stack(bands, axis=0)
            ov_pixels = int(arr.size)
            # Resample/stride to exact target factor if overview level is coarser/finer
            step_y = max(1, arr.shape[-2] // target_h)
            step_x = max(1, arr.shape[-1] // target_w)
            arr = arr[::step_y, ::step_x] if arr.ndim == 2 else arr[:, ::step_y, ::step_x]
        else:
            arr = ds.ReadAsArray(buf_xsize=target_w, buf_ysize=target_h)
            ov_pixels = int(ds.RasterXSize * ds.RasterYSize * ds.RasterCount)
        ds = None
        if dtype_tag == "bool":
            arr = arr.astype(bool)
        arr = _restore_layout(arr, layout)
        wall_ms = (time.perf_counter_ns() - t0) / 1e6
        bytes_read = path_size_bytes(src)
        if _HAS_TIFFFILE and chosen_idx is not None:
            try:
                with tifffile.TiffFile(src) as tif:
                    page_idx = chosen_idx + 1
                    if page_idx < len(tif.pages):
                        bytes_read = int(sum(tif.pages[page_idx].databytecounts))
            except Exception:
                pass
        return OverviewResult(
            array=np.ascontiguousarray(arr),
            wall_ms=wall_ms,
            factor=factor,
            bytes_read=bytes_read,
            bytes_requested=int(arr.nbytes),
            pixels_decoded=ov_pixels,
            pixels_requested=int(arr.size),
            http_range_requests=0,
        )


class TIFFPixarLogAdapter(CodecAdapter):
    """TIFF PIXARLOG (11-bit log luminance + DEFLATE) via ``imagecodecs.tiff_encode``."""

    name = "tiff_pixarlog"
    family = "tiff_gdal"
    supported_dtypes = ("uint8",)
    supports_lossless = True
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and hasattr(imagecodecs, "tiff_encode") and imagecodecs.PIXARLOG.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg):
            return False
        return array.ndim == 2 or (array.ndim == 3 and array.shape[2] in (1, 3, 4))

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        level = cfg.get("level", 6)
        t0 = time.perf_counter_ns()
        encoded = imagecodecs.tiff_encode(np.ascontiguousarray(array), compression="pixarlog", level=level)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"imagecodecs {imagecodecs.__version__}",
            extra={"compression": "pixarlog"},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        arr = imagecodecs.tiff_decode(raw)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"imagecodecs {imagecodecs.__version__}",
        )


class TIFFSGILogAdapter(CodecAdapter):
    """TIFF SGILOG (LogLuv HDR) capability probe adapter."""

    name = "tiff_sgilog"
    family = "tiff_gdal"
    supported_dtypes = ("float32",)
    supports_lossless = False
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        if not _HAS_TIFFFILE:
            return False
        try:
            import io

            arr = np.ones((8, 8, 3), dtype=np.float32)
            buf = io.BytesIO()
            tifffile.imwrite(buf, arr, compression="SGILOG", photometric="LOGLUV")
            return True
        except Exception:
            return False

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        raise RuntimeError("TIFF SGILOG is not compiled into local libtiff/tifffile")

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        raise RuntimeError("TIFF SGILOG is not compiled into local libtiff/tifffile")


class TIFFJXLAdapter(CodecAdapter):
    """TIFF with JPEG XL compression via ``tifffile`` + ``imagecodecs``."""

    name = "tiff_jxl"
    family = "tiff_gdal"
    supported_dtypes = ("uint8", "uint16", "float16", "float32")
    supports_lossless = True
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_TIFFFILE and _HAS_IMAGECODECS and imagecodecs.JPEGXL.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg):
            return False
        return array.ndim == 2 or (array.ndim == 3 and array.shape[2] <= 4)

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        comp_args: dict[str, Any] = {}
        if "distance" in cfg:
            comp_args["distance"] = float(cfg["distance"])
            comp_args["lossless"] = False
        elif cfg.get("lossless") is False:
            quality = float(cfg.get("quality", 85))
            comp_args["distance"] = max(0.1, (100.0 - quality) * 0.1)
            comp_args["lossless"] = False
        elif "lossless" in cfg:
            comp_args["lossless"] = bool(cfg["lossless"])
        else:
            comp_args["lossless"] = True
        if "effort" in cfg:
            comp_args["effort"] = int(cfg["effort"])
        t0 = time.perf_counter_ns()
        tifffile.imwrite(
            dst,
            np.ascontiguousarray(array),
            compression="JPEGXL",
            compressionargs=comp_args or None,
        )
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        return EncodeResult(
            compressed_bytes=path_size_bytes(dst),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"tifffile {tifffile.__version__} / imagecodecs {imagecodecs.__version__}",
            extra={"compressionargs": comp_args},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        t0 = time.perf_counter_ns()
        arr = tifffile.imread(src_path)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"tifffile {tifffile.__version__}",
        )


class SzipAecAdapter(CodecAdapter):
    """SZIP / libaec (CCSDS 121.0 Adaptive Entropy Coding) via ``imagecodecs.aec_*``."""

    name = "szip_aec"
    family = "tiff_gdal"
    supported_dtypes = ("uint8", "int8", "uint16", "int16", "uint32", "int32")
    supports_lossless = True
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.AEC.available

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        arr = np.ascontiguousarray(array)
        bps = int(cfg.get("bitspersample", arr.dtype.itemsize * 8))
        flags = int(imagecodecs.AEC.FLAG.DATA_PREPROCESS)
        if np.issubdtype(arr.dtype, np.signedinteger):
            flags |= int(imagecodecs.AEC.FLAG.DATA_SIGNED)
        blocksize = int(cfg.get("blocksize", 16))
        rsi = int(cfg.get("rsi", 128))

        t0 = time.perf_counter_ns()
        payload = imagecodecs.aec_encode(
            arr, bitspersample=bps, flags=flags, blocksize=blocksize, rsi=rsi
        )
        encode_s = (time.perf_counter_ns() - t0) / 1e9

        meta = {
            "shape": list(arr.shape),
            "dtype": str(arr.dtype),
            "bitspersample": bps,
            "flags": flags,
            "blocksize": blocksize,
            "rsi": rsi,
            "nbytes": int(arr.nbytes),
        }
        cbytes = write_framed_payload(dst_path, payload, meta)
        return EncodeResult(
            compressed_bytes=cbytes,
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"imagecodecs {imagecodecs.__version__} (libaec)",
            extra={"bitspersample": bps, "blocksize": blocksize, "rsi": rsi},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        meta, payload = read_framed_payload(src_path)
        shape = tuple(meta["shape"])
        dtype = np.dtype(meta["dtype"])
        nbytes = int(meta["nbytes"])
        t0 = time.perf_counter_ns()
        raw_bytes = imagecodecs.aec_decode(
            payload,
            bitspersample=int(meta["bitspersample"]),
            flags=int(meta["flags"]),
            blocksize=int(meta["blocksize"]),
            rsi=int(meta["rsi"]),
            out=nbytes,
        )
        arr = np.frombuffer(raw_bytes, dtype=dtype).reshape(shape).copy()
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=arr,
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"imagecodecs {imagecodecs.__version__} (libaec)",
        )


def get_tiff_gdal_adapters() -> list[CodecAdapter]:
    """Instantiate all GeoTIFF, COG, libtiff, and libaec/SZIP adapters."""
    return [
        GDALGTiffAdapter("NONE"),
        GDALGTiffAdapter("PACKBITS"),
        GDALGTiffAdapter("CCITTRLE", supported_dtypes=("bool", "uint8")),
        GDALGTiffAdapter("CCITTFAX3", supported_dtypes=("bool", "uint8")),
        GDALGTiffAdapter("CCITTFAX4", supported_dtypes=("bool", "uint8")),
        GDALGTiffAdapter("LZW"),
        GDALGTiffAdapter("DEFLATE"),
        GDALGTiffAdapter("ZSTD", name="gtiff_zstd_1", default_options={"zstd_level": 1}),
        GDALGTiffAdapter("ZSTD", name="gtiff_zstd_9", default_options={"zstd_level": 9}),
        GDALGTiffAdapter("ZSTD", name="gtiff_zstd_22", default_options={"zstd_level": 22}),
        GDALGTiffAdapter("LZMA"),
        GDALGTiffAdapter(
            "WEBP",
            supported_dtypes=("uint8",),
            supports_lossless=True,
            supports_lossy=False,
            default_options={"webp_lossless": True},
        ),
        GDALGTiffAdapter(
            "LERC",
            supported_dtypes=("uint8", "int8", "uint16", "int16", "uint32", "int32", "float32", "float64"),
            supports_lossless=True,
            supports_lossy=True,
            supports_error_bound=True,
            default_options={"max_z_error": 0.0},
        ),
        GDALGTiffAdapter(
            "LERC_DEFLATE",
            supported_dtypes=("uint8", "int8", "uint16", "int16", "uint32", "int32", "float32", "float64"),
            supports_lossless=True,
            supports_lossy=True,
            supports_error_bound=True,
            default_options={"max_z_error": 0.0},
        ),
        GDALGTiffAdapter(
            "LERC_ZSTD",
            supported_dtypes=("uint8", "int8", "uint16", "int16", "uint32", "int32", "float32", "float64"),
            supports_lossless=True,
            supports_lossy=True,
            supports_error_bound=True,
            default_options={"max_z_error": 0.0, "zstd_level": 9},
        ),
        GDALCOGAdapter("ZSTD", name="cog_zstd", default_options={"level": 9}),
        TIFFPixarLogAdapter(),
        TIFFSGILogAdapter(),
        TIFFJXLAdapter(),
        SzipAecAdapter(),
    ]
