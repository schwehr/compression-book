"""Wavelet (JPEG 2000, HTJ2K), spaceborne CCSDS, FITS, and SAR BAQ/FDBAQ codec adapters."""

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
    SubsetResult,
    current_rss_mb,
    normalize_slices,
    path_size_bytes,
    read_framed_payload,
    write_framed_payload,
)
from bench.codecs.tiff_gdal import _make_mem_dataset, _restore_layout, _split_hw_bands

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
    import astropy
    from astropy.io import fits

    _HAS_ASTROPY = True
except Exception:
    fits = None
    astropy = None
    _HAS_ASTROPY = False


class JP2OpenJPEGAdapter(CodecAdapter):
    """JPEG 2000 (ISO 15444-1) via GDAL ``JP2OpenJPEG`` (5/3 lossless, 9/7 lossy, progression orders)."""

    name = "jp2k_openjpeg"
    family = "wavelets_rs"
    supported_dtypes = ("uint8", "uint16", "int16")
    supports_lossless = True
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = True

    def __init__(
        self,
        reversible: bool = True,
        progression: str = "LRCP",
        name: str | None = None,
    ) -> None:
        self.reversible = reversible
        self.progression = progression.upper()
        self.supports_lossless = reversible
        self.supports_lossy = not reversible
        self.name = name or (
            f"jp2k_{'53' if reversible else '97'}_{self.progression.lower()}"
        )

    def is_available(self) -> bool:
        return _HAS_GDAL and gdal.GetDriverByName("JP2OpenJPEG") is not None

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        return super().supports_array(array, mode_cfg) and array.ndim in (2, 3)

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        _, layout = _split_hw_bands(array)
        src_ds = _make_mem_dataset(array, layout)
        if layout == "HWC" and src_ds.RasterCount in (3, 4):
            interps = [gdal.GCI_RedBand, gdal.GCI_GreenBand, gdal.GCI_BlueBand, gdal.GCI_AlphaBand]
            for b in range(src_ds.RasterCount):
                src_ds.GetRasterBand(b + 1).SetColorInterpretation(interps[b])

        reversible = bool(cfg.get("reversible", self.reversible))
        quality = float(cfg.get("quality", 100.0 if reversible else 25.0))
        progression = str(cfg.get("progression", self.progression)).upper()
        resolutions = int(cfg.get("resolutions", 6))
        opts = [
            "CODEC=JP2",
            f"REVERSIBLE={'YES' if reversible else 'NO'}",
            f"QUALITY={quality}",
            f"PROGRESSION={progression}",
            f"RESOLUTIONS={resolutions}",
            "WRITE_METADATA=YES",
        ]
        if "tilexsize" in cfg and "tileysize" in cfg:
            opts.append(f"TILEXSIZE={int(cfg['tilexsize'])}")
            opts.append(f"TILEYSIZE={int(cfg['tileysize'])}")

        drv = gdal.GetDriverByName("JP2OpenJPEG")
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
            lib_version=f"GDAL {gdal.__version__} (OpenJPEG)",
            extra={"reversible": reversible, "quality": quality, "progression": progression},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        t0 = time.perf_counter_ns()
        ds = gdal.Open(os.fspath(src_path), gdal.GA_ReadOnly)
        layout = ds.GetMetadataItem("BENCH_LAYOUT")
        if (
            layout is None
            and ds.RasterCount in (3, 4)
            and ds.GetRasterBand(1).GetColorInterpretation() == gdal.GCI_RedBand
        ):
            layout = "HWC"
        arr = ds.ReadAsArray()
        ds = None
        arr = _restore_layout(arr, layout)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"GDAL {gdal.__version__} (OpenJPEG)",
        )

    def read_subset(
        self,
        src_path: Path | str,
        slices: tuple[slice, ...],
    ) -> SubsetResult:
        src = Path(src_path)
        t0 = time.perf_counter_ns()
        ds = gdal.Open(os.fspath(src), gdal.GA_ReadOnly)
        layout = ds.GetMetadataItem("BENCH_LAYOUT") or ("HW" if ds.RasterCount == 1 else "CHW")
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
            sub = ds.GetRasterBand(1).ReadAsArray(
                int(xs.start), int(ys.start), int(xs.stop - xs.start), int(ys.stop - ys.start)
            )[:: ys.step, :: xs.step]
        elif layout == "HWC":
            ys, xs, cs = norm[0], norm[1], norm[2]
            blist = list(range(cs.start + 1, cs.stop + 1, cs.step))
            sub_raw = ds.ReadAsArray(
                int(xs.start), int(ys.start), int(xs.stop - xs.start), int(ys.stop - ys.start), band_list=blist
            )
            if sub_raw.ndim == 2:
                sub_raw = sub_raw[np.newaxis, :, :]
            sub = np.moveaxis(sub_raw[:, :: ys.step, :: xs.step], 0, 2)
        else:
            cs, ys, xs = norm[0], norm[1], norm[2]
            blist = list(range(cs.start + 1, cs.stop + 1, cs.step))
            sub_raw = ds.ReadAsArray(
                int(xs.start), int(ys.start), int(xs.stop - xs.start), int(ys.stop - ys.start), band_list=blist
            )
            if sub_raw.ndim == 2:
                sub_raw = sub_raw[np.newaxis, :, :]
            sub = sub_raw[:, :: ys.step, :: xs.step]
        ds = None
        sub = np.ascontiguousarray(sub)
        wall_ms = (time.perf_counter_ns() - t0) / 1e6
        total_bytes = path_size_bytes(src)
        return SubsetResult(
            array=sub,
            wall_ms=wall_ms,
            bytes_read=total_bytes,
            bytes_requested=int(sub.nbytes),
            pixels_decoded=int(sub.size),
            pixels_requested=int(sub.size),
        )

    def read_overview(self, src_path: Path | str, factor: int) -> OverviewResult:
        if factor < 1:
            raise ValueError(f"factor must be >= 1, got {factor}")
        src = Path(src_path)
        t0 = time.perf_counter_ns()
        ds = gdal.Open(os.fspath(src), gdal.GA_ReadOnly)
        layout = ds.GetMetadataItem("BENCH_LAYOUT")
        tw = max(1, ds.RasterXSize // factor)
        th = max(1, ds.RasterYSize // factor)
        arr = ds.ReadAsArray(buf_xsize=tw, buf_ysize=th)
        ds = None
        arr = _restore_layout(arr, layout)
        wall_ms = (time.perf_counter_ns() - t0) / 1e6
        return OverviewResult(
            array=np.ascontiguousarray(arr),
            wall_ms=wall_ms,
            factor=factor,
            bytes_read=path_size_bytes(src),
            bytes_requested=int(arr.nbytes),
            pixels_decoded=int(arr.size),
            pixels_requested=int(arr.size),
        )


class HTJ2KAdapter(CodecAdapter):
    """High-Throughput JPEG 2000 (ISO 15444-15 / OpenJPH) via ``imagecodecs.htj2k_*``."""

    name = "htj2k"
    family = "wavelets_rs"
    supported_dtypes = ("uint8", "uint16", "int16", "uint32", "int32", "float32")
    supports_lossless = True
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = True

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.HTJ2K.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg):
            return False
        if str(array.dtype) == "float32" and mode_cfg and mode_cfg.get("lossless") is False:
            return False
        if array.ndim == 2:
            return True
        if array.ndim == 3:
            if mode_cfg and mode_cfg.get("planar"):
                return array.shape[0] <= 16 and array.shape[1] > 16 and array.shape[2] > 16
            return array.shape[2] in (1, 3, 4) and array.shape[0] > 4 and array.shape[1] > 4
        return False

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        arr = np.ascontiguousarray(array)
        if cfg.get("lossless") is False:
            reversible = bool(cfg.get("reversible", False))
            if "level" in cfg:
                level = float(cfg["level"])
            else:
                quality = float(cfg.get("quality", 80))
                level = max(0.002, (100.0 - quality) / 1000.0)
        else:
            level = float(cfg.get("level", 0.0))
            reversible = bool(cfg.get("reversible", level == 0.0))
        prog_order = str(cfg.get("prog_order", "RPCL")).upper()
        resolutions = int(cfg.get("resolutions", 6))
        tile = cfg.get("tile", None)
        planar = bool(cfg.get("planar", False))
        rgb = bool(cfg.get("rgb", (not planar) and arr.ndim == 3 and arr.shape[2] in (3, 4) and np.issubdtype(arr.dtype, np.integer)))

        t0 = time.perf_counter_ns()
        encoded = imagecodecs.htj2k_encode(
            arr,
            level=level,
            reversible=reversible,
            prog_order=prog_order,
            resolutions=resolutions,
            tile=tile,
            tlm=True,
            planar=planar,
            rgb=rgb,
        )
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"imagecodecs {imagecodecs.__version__} (OpenJPH)",
            extra={"reversible": reversible, "level": level, "prog_order": prog_order},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        cfg = mode_cfg or {}
        raw = Path(src_path).read_bytes()
        planar = bool(cfg.get("planar", False))
        t0 = time.perf_counter_ns()
        arr = imagecodecs.htj2k_decode(raw, planar=planar)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"imagecodecs {imagecodecs.__version__} (OpenJPH)",
        )


class CCSDS121Adapter(CodecAdapter):
    """CCSDS 121.0-B-3 Lossless Data Compression (adaptive Rice/AEC via ``libaec``)."""

    name = "ccsds121_aec"
    family = "wavelets_rs"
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
            lib_version=f"imagecodecs {imagecodecs.__version__} (libaec CCSDS-121)",
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        meta, payload = read_framed_payload(src_path)
        t0 = time.perf_counter_ns()
        raw = imagecodecs.aec_decode(
            payload,
            bitspersample=int(meta["bitspersample"]),
            flags=int(meta["flags"]),
            blocksize=int(meta["blocksize"]),
            rsi=int(meta["rsi"]),
            out=int(meta["nbytes"]),
        )
        arr = np.frombuffer(raw, dtype=np.dtype(meta["dtype"])).reshape(tuple(meta["shape"])).copy()
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=arr,
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"imagecodecs {imagecodecs.__version__} (libaec CCSDS-121)",
        )


def _dwt53_1d_fwd(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Reversible integer 5/3 Le Gall wavelet lifting step along last axis."""
    even = x[..., 0::2].astype(np.int64)
    odd = x[..., 1::2].astype(np.int64)
    if odd.shape[-1] == 0:
        return even, odd
    # Predict: d[n] = odd[n] - floor((even[n] + even[n+1]) / 2)
    even_right = np.empty_like(odd)
    if even.shape[-1] > odd.shape[-1]:
        even_right[:] = even[..., 1 : odd.shape[-1] + 1]
    else:
        even_right[..., :-1] = even[..., 1:]
        even_right[..., -1] = even[..., -1]
    even_left = even[..., : odd.shape[-1]]
    high = odd - ((even_left + even_right) >> 1)

    # Update: s[n] = even[n] + floor((d[n-1] + d[n] + 2) / 4)
    d_left = np.empty_like(even)
    d_left[..., 0] = high[..., 0]
    d_left[..., 1 : high.shape[-1]] = high[..., :-1]
    if even.shape[-1] > high.shape[-1]:
        d_left[..., -1] = high[..., -1]
    d_right = np.empty_like(even)
    d_right[..., : high.shape[-1]] = high
    if even.shape[-1] > high.shape[-1]:
        d_right[..., -1] = high[..., -1]
    low = even + ((d_left + d_right + 2) >> 2)
    return low, high


def _dwt53_1d_inv(low: np.ndarray, high: np.ndarray) -> np.ndarray:
    """Exact inverse of :func:`_dwt53_1d_fwd` along last axis."""
    if high.shape[-1] == 0:
        return low.copy()
    d_left = np.empty_like(low)
    d_left[..., 0] = high[..., 0]
    d_left[..., 1 : high.shape[-1]] = high[..., :-1]
    if low.shape[-1] > high.shape[-1]:
        d_left[..., -1] = high[..., -1]
    d_right = np.empty_like(low)
    d_right[..., : high.shape[-1]] = high
    if low.shape[-1] > high.shape[-1]:
        d_right[..., -1] = high[..., -1]
    even = low - ((d_left + d_right + 2) >> 2)

    even_right = np.empty_like(high)
    if even.shape[-1] > high.shape[-1]:
        even_right[:] = even[..., 1 : high.shape[-1] + 1]
    else:
        even_right[..., :-1] = even[..., 1:]
        even_right[..., -1] = even[..., -1]
    even_left = even[..., : high.shape[-1]]
    odd = high + ((even_left + even_right) >> 1)

    out = np.empty(low.shape[:-1] + (low.shape[-1] + high.shape[-1],), dtype=np.int64)
    out[..., 0::2] = even
    out[..., 1::2] = odd
    return out


def _dwt53_2d_fwd(img: np.ndarray, levels: int = 3) -> np.ndarray:
    """In-place Mallat-layout multi-level reversible 2D 5/3 integer DWT."""
    cur = img.astype(np.int64).copy()
    h, w = cur.shape
    for _ in range(levels):
        if h < 2 or w < 2:
            break
        sub = cur[:h, :w]
        low_x, high_x = _dwt53_1d_fwd(sub)
        horiz = np.concatenate([low_x, high_x], axis=1)
        low_y, high_y = _dwt53_1d_fwd(horiz.T)
        cur[:h, :w] = np.concatenate([low_y, high_y], axis=1).T
        h = low_y.shape[1]
        w = low_x.shape[1]
    return cur


def _dwt53_2d_inv(coeff: np.ndarray, levels: int = 3) -> np.ndarray:
    """Exact inverse of :func:`_dwt53_2d_fwd`."""
    cur = coeff.astype(np.int64).copy()
    dims: list[tuple[int, int]] = []
    h, w = cur.shape
    for _ in range(levels):
        if h < 2 or w < 2:
            break
        dims.append((h, w))
        h = (h + 1) // 2
        w = (w + 1) // 2
    for h, w in reversed(dims):
        sub = cur[:h, :w]
        lh = (h + 1) // 2
        lw = (w + 1) // 2
        horiz = _dwt53_1d_inv(sub[:lh, :].T, sub[lh:, :].T).T
        cur[:h, :w] = _dwt53_1d_inv(horiz[:, :lw], horiz[:, lw:])
    return cur


def _rice_map(residuals: np.ndarray) -> np.ndarray:
    """Map signed integer residuals to non-negative integers (CCSDS 121/123 standard mapping)."""
    r = residuals.astype(np.int64)
    return np.where(r >= 0, 2 * r, -2 * r - 1).astype(np.uint32)


def _rice_unmap(mapped: np.ndarray) -> np.ndarray:
    """Inverse of :func:`_rice_map`."""
    m = mapped.astype(np.int64)
    return np.where((m & 1) == 0, m >> 1, -((m + 1) >> 1))


class CCSDS122ReferenceAdapter(CodecAdapter):
    """CCSDS 122.0-style 2D integer 5/3 DWT + AEC/Rice reference encoder."""

    name = "ccsds122_ref"
    family = "wavelets_rs"
    supported_dtypes = ("uint8", "int8", "uint16", "int16")
    supports_lossless = True
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.AEC.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        return super().supports_array(array, mode_cfg) and array.ndim == 2

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        levels = int(cfg.get("levels", 3))
        arr = np.ascontiguousarray(array)
        t0 = time.perf_counter_ns()
        coeffs = _dwt53_2d_fwd(arr, levels=levels)
        mapped = _rice_map(coeffs)
        max_val = int(mapped.max()) if mapped.size else 0
        bps = 16 if max_val < 65536 else 32
        packed = mapped.astype(np.uint16 if bps == 16 else np.uint32)
        payload = imagecodecs.aec_encode(packed, bitspersample=bps, flags=0, blocksize=16, rsi=128)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        meta = {
            "shape": list(arr.shape),
            "dtype": str(arr.dtype),
            "levels": levels,
            "bps": bps,
            "nbytes": int(packed.nbytes),
        }
        cbytes = write_framed_payload(dst_path, payload, meta)
        return EncodeResult(
            compressed_bytes=cbytes,
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"ccsds122-ref + libaec ({imagecodecs.__version__})",
            extra={"levels": levels, "bps": bps},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        meta, payload = read_framed_payload(src_path)
        shape = tuple(meta["shape"])
        bps = int(meta["bps"])
        t0 = time.perf_counter_ns()
        raw = imagecodecs.aec_decode(
            payload, bitspersample=bps, flags=0, blocksize=16, rsi=128, out=int(meta["nbytes"])
        )
        packed = np.frombuffer(raw, dtype=np.uint16 if bps == 16 else np.uint32).reshape(shape)
        coeffs = _rice_unmap(packed)
        recon = _dwt53_2d_inv(coeffs, levels=int(meta["levels"]))
        arr = recon.astype(np.dtype(meta["dtype"]))
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"ccsds122-ref + libaec ({imagecodecs.__version__})",
        )


class CCSDS123ReferenceAdapter(CodecAdapter):
    """CCSDS 123.0 Issue 1 (lossless) & Issue 2 (near-lossless) 3D predictor + AEC reference encoder."""

    name = "ccsds123_ref"
    family = "wavelets_rs"
    supported_dtypes = ("uint8", "int8", "uint16", "int16")
    supports_lossless = True
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.AEC.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        return super().supports_array(array, mode_cfg) and array.ndim in (2, 3)

    @staticmethod
    def _predict_causal_band(
        band_idx: int,
        y: int,
        recon_cube: np.ndarray,
    ) -> np.ndarray:
        """Causal spatial + previous-band predictor for row ``y`` of band ``band_idx``."""
        _, _, w = recon_cube.shape
        if band_idx == 0:
            if y == 0:
                return np.zeros(w, dtype=np.int64)
            return recon_cube[0, y - 1, :].astype(np.int64)
        prev_band = recon_cube[band_idx - 1]
        if y == 0:
            return prev_band[0, :].astype(np.int64)
        # Neighbor-oriented spatial + spectral inter-band delta
        cur_top = recon_cube[band_idx, y - 1, :].astype(np.int64)
        prev_cur = prev_band[y, :].astype(np.int64)
        prev_top = prev_band[y - 1, :].astype(np.int64)
        return prev_cur + (cur_top - prev_top)

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        max_err = int(cfg.get("max_err", cfg.get("abs_err", 0)))
        arr = np.ascontiguousarray(array)
        cube = arr[np.newaxis, :, :] if arr.ndim == 2 else arr
        z_dim, y_dim, x_dim = cube.shape
        step = 2 * max_err + 1

        t0 = time.perf_counter_ns()
        if max_err == 0:
            # Fast vectorized causal predictor for lossless Issue 1
            c64 = cube.astype(np.int64)
            pred = np.zeros_like(c64)
            if y_dim > 1:
                pred[0, 1:, :] = c64[0, :-1, :]
            if z_dim > 1:
                pred[1:, 0, :] = c64[:-1, 0, :]
                if y_dim > 1:
                    pred[1:, 1:, :] = c64[:-1, 1:, :] + (c64[1:, :-1, :] - c64[:-1, :-1, :])
            q_res = c64 - pred
        else:
            # Closed-loop causal Issue 2 predictor guaranteeing |x - x_hat| <= max_err
            c64 = cube.astype(np.int64)
            recon = np.zeros_like(c64)
            q_res = np.zeros_like(c64)
            info = np.iinfo(arr.dtype)
            for z in range(z_dim):
                for y in range(y_dim):
                    pred_row = self._predict_causal_band(z, y, recon)
                    err_row = c64[z, y, :] - pred_row
                    q_row = np.sign(err_row) * ((np.abs(err_row) + max_err) // step)
                    q_res[z, y, :] = q_row
                    recon[z, y, :] = np.clip(pred_row + q_row * step, info.min, info.max)

        mapped = _rice_map(q_res)
        max_val = int(mapped.max()) if mapped.size else 0
        bps = 16 if max_val < 65536 else 32
        packed = mapped.astype(np.uint16 if bps == 16 else np.uint32)
        payload = imagecodecs.aec_encode(packed, bitspersample=bps, flags=0, blocksize=16, rsi=128)
        encode_s = (time.perf_counter_ns() - t0) / 1e9

        meta = {
            "shape": list(arr.shape),
            "cube_shape": [z_dim, y_dim, x_dim],
            "dtype": str(arr.dtype),
            "max_err": max_err,
            "bps": bps,
            "nbytes": int(packed.nbytes),
        }
        cbytes = write_framed_payload(dst_path, payload, meta)
        return EncodeResult(
            compressed_bytes=cbytes,
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"ccsds123-ref + libaec ({imagecodecs.__version__})",
            extra={"max_err": max_err, "bps": bps},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        meta, payload = read_framed_payload(src_path)
        cube_shape = tuple(meta["cube_shape"])
        dtype = np.dtype(meta["dtype"])
        max_err = int(meta["max_err"])
        step = 2 * max_err + 1
        bps = int(meta["bps"])
        info = np.iinfo(dtype)

        t0 = time.perf_counter_ns()
        raw = imagecodecs.aec_decode(
            payload, bitspersample=bps, flags=0, blocksize=16, rsi=128, out=int(meta["nbytes"])
        )
        packed = np.frombuffer(raw, dtype=np.uint16 if bps == 16 else np.uint32).reshape(cube_shape)
        q_res = _rice_unmap(packed)
        recon = np.zeros(cube_shape, dtype=np.int64)
        z_dim, y_dim, _ = cube_shape
        for z in range(z_dim):
            for y in range(y_dim):
                pred_row = self._predict_causal_band(z, y, recon)
                recon[z, y, :] = np.clip(pred_row + q_res[z, y, :] * step, info.min, info.max)
        out = recon[0] if len(meta["shape"]) == 2 else recon
        arr = np.ascontiguousarray(out.astype(dtype))
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=arr,
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"ccsds123-ref + libaec ({imagecodecs.__version__})",
        )


class FITSAdapter(CodecAdapter):
    """IAU FITS Tiled Image Compression via ``astropy.io.fits`` (``RICE_1``, ``GZIP_1/2``, ``PLIO_1``, ``HCOMPRESS_1``)."""

    name = "fits"
    family = "wavelets_rs"
    supports_lossless = True
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = False

    def __init__(self, compression_type: str = "RICE_1", name: str | None = None) -> None:
        self.compression_type = compression_type.upper()
        self.name = name or f"fits_{self.compression_type.lower()}"
        if self.compression_type in ("GZIP_1", "GZIP_2"):
            self.supported_dtypes = ("uint8", "int16", "uint16", "int32", "float32", "float64")
        elif self.compression_type == "PLIO_1":
            self.supported_dtypes = ("uint8", "int16", "int32")
        else:
            self.supported_dtypes = ("uint8", "int16", "uint16", "int32")

    def is_available(self) -> bool:
        return _HAS_ASTROPY

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg):
            return False
        if self.compression_type == "HCOMPRESS_1" and array.ndim != 2:
            return False
        if self.compression_type == "PLIO_1" and np.any(array < 0):
            return False
        return array.ndim in (2, 3)

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        arr = np.ascontiguousarray(array)
        # astropy CompImageHDU expects signed ints or float; preserve exact dtype tag via header
        orig_dtype = str(arr.dtype)
        fits_data = arr
        if arr.dtype == np.uint16:
            # Astropy stores uint16 cleanly via BZERO=32768 automatically when passed uint16
            fits_data = arr
        t0 = time.perf_counter_ns()
        hdu = fits.CompImageHDU(
            data=fits_data,
            compression_type=self.compression_type,
            tile_shape=cfg.get("tile_shape"),
        )
        hdu.header["BDTYPE"] = orig_dtype
        hdu.writeto(dst, overwrite=True)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        return EncodeResult(
            compressed_bytes=path_size_bytes(dst),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"astropy {astropy.__version__}",
            extra={"compression_type": self.compression_type},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        t0 = time.perf_counter_ns()
        with fits.open(src_path) as hdul:
            hdu = hdul[1]
            orig_dtype = hdu.header.get("BDTYPE")
            arr = np.ascontiguousarray(hdu.data)
            if orig_dtype:
                arr = arr.astype(np.dtype(orig_dtype))
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=arr,
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"astropy {astropy.__version__}",
        )


# Standard symmetric Lloyd-Max optimal Gaussian scalar quantizer reconstruction levels (unit variance)
_GAUSS_LLOYD_MAX_LEVELS: dict[int, np.ndarray] = {
    2: np.array([-1.5104, -0.4528, 0.4528, 1.5104], dtype=np.float32),
    3: np.array([-2.1520, -1.3440, -0.7560, -0.2451, 0.2451, 0.7560, 1.3440, 2.1520], dtype=np.float32),
    4: np.array(
        [
            -2.7326, -2.0690, -1.6180, -1.2562, -0.9423, -0.6568, -0.3880, -0.1284,
            0.1284, 0.3880, 0.6568, 0.9423, 1.2562, 1.6180, 2.0690, 2.7326,
        ],
        dtype=np.float32,
    ),
}


class BAQReferenceAdapter(CodecAdapter):
    """SAR I/Q Block Adaptive Quantization (``BAQ``) and Flexible Dynamic BAQ (``FDBAQ``) simulator."""

    name = "sar_baq"
    family = "wavelets_rs"
    supported_dtypes = ("complex64", "complex128", "float32")
    supports_lossless = False
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def __init__(self, dynamic: bool = False, name: str | None = None) -> None:
        self.dynamic = dynamic
        self.name = name or ("sar_fdbaq" if dynamic else "sar_baq")

    @staticmethod
    def _quantize_block(vals: np.ndarray, bits: int) -> tuple[np.ndarray, float]:
        sigma = float(np.sqrt(np.mean(vals.astype(np.float64) ** 2)))
        if sigma < 1e-12:
            return np.zeros(vals.shape, dtype=np.uint8), 0.0
        levels = _GAUSS_LLOYD_MAX_LEVELS.get(bits)
        norm = vals / sigma
        if levels is not None:
            thresholds = 0.5 * (levels[:-1] + levels[1:])
            idx = np.digitize(norm, thresholds).astype(np.uint8)
        else:
            n_levels = 1 << bits
            clipped = np.clip((norm + 3.5) / 7.0, 0.0, 0.999999)
            idx = np.floor(clipped * n_levels).astype(np.uint8)
        return idx, sigma

    @staticmethod
    def _dequantize_block(idx: np.ndarray, sigma: float, bits: int) -> np.ndarray:
        if sigma == 0.0:
            return np.zeros(idx.shape, dtype=np.float32)
        levels = _GAUSS_LLOYD_MAX_LEVELS.get(bits)
        if levels is not None:
            return (levels[idx] * sigma).astype(np.float32)
        n_levels = 1 << bits
        return (((idx.astype(np.float32) + 0.5) / n_levels * 7.0 - 3.5) * sigma).astype(np.float32)

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        arr = np.ascontiguousarray(array)
        is_complex = np.issubdtype(arr.dtype, np.complexfloating)
        real_view = np.stack([arr.real, arr.imag], axis=-1) if is_complex else arr
        flat = real_view.astype(np.float32).ravel()
        block_size = int(cfg.get("block_size", 128))
        base_bits = int(cfg.get("bits", 3))
        n_blocks = (flat.size + block_size - 1) // block_size
        padded = np.zeros(n_blocks * block_size, dtype=np.float32)
        padded[: flat.size] = flat
        blocks = padded.reshape(n_blocks, block_size)

        t0 = time.perf_counter_ns()
        sigmas = np.sqrt(np.mean(blocks**2, axis=1)).astype(np.float16)
        block_bits = np.full(n_blocks, base_bits, dtype=np.uint8)
        if self.dynamic and n_blocks > 1:
            # Sentinel-1 FDBAQ-like dynamic bit allocation by block RMS energy quantiles
            q_low, q_high = np.quantile(sigmas.astype(np.float32), [0.33, 0.67])
            block_bits[sigmas <= q_low] = max(2, base_bits - 1)
            block_bits[sigmas >= q_high] = min(4, base_bits + 1)

        codes = np.empty(blocks.shape, dtype=np.uint8)
        for bi in range(n_blocks):
            idx, _ = self._quantize_block(blocks[bi], int(block_bits[bi]))
            codes[bi] = idx

        # Pack nibbles/codes tightly into bytes when <= 4 bits
        packed_codes = np.packbits(
            np.unpackbits(codes.ravel()[:, None], axis=1)[:, -4:].ravel()
        )
        payload = sigmas.tobytes() + block_bits.tobytes() + packed_codes.tobytes()
        encode_s = (time.perf_counter_ns() - t0) / 1e9

        meta = {
            "shape": list(arr.shape),
            "dtype": str(arr.dtype),
            "is_complex": is_complex,
            "n_elems": int(flat.size),
            "n_blocks": n_blocks,
            "block_size": block_size,
        }
        cbytes = write_framed_payload(dst_path, payload, meta)
        return EncodeResult(
            compressed_bytes=cbytes,
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version="sar-baq-ref 1.0",
            extra={"dynamic": self.dynamic, "base_bits": base_bits, "block_size": block_size},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        meta, payload = read_framed_payload(src_path)
        n_blocks = int(meta["n_blocks"])
        block_size = int(meta["block_size"])
        n_elems = int(meta["n_elems"])
        shape = tuple(meta["shape"])
        dtype = np.dtype(meta["dtype"])
        is_complex = bool(meta["is_complex"])

        t0 = time.perf_counter_ns()
        sig_bytes = n_blocks * 2
        sigmas = np.frombuffer(payload[:sig_bytes], dtype=np.float16).astype(np.float32)
        bb_end = sig_bytes + n_blocks
        block_bits = np.frombuffer(payload[sig_bytes:bb_end], dtype=np.uint8)
        packed = np.frombuffer(payload[bb_end:], dtype=np.uint8)
        unpacked_bits = np.unpackbits(packed)[: n_blocks * block_size * 4].reshape(n_blocks * block_size, 4)
        codes = (
            (unpacked_bits[:, 0] << 3)
            | (unpacked_bits[:, 1] << 2)
            | (unpacked_bits[:, 2] << 1)
            | unpacked_bits[:, 3]
        ).reshape(n_blocks, block_size)

        recon = np.empty((n_blocks, block_size), dtype=np.float32)
        for bi in range(n_blocks):
            recon[bi] = self._dequantize_block(codes[bi], float(sigmas[bi]), int(block_bits[bi]))
        flat = recon.ravel()[:n_elems]
        if is_complex:
            pairs = flat.reshape(-1, 2)
            out = (pairs[:, 0] + 1j * pairs[:, 1]).reshape(shape).astype(dtype)
        else:
            out = flat.reshape(shape).astype(dtype)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(out),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version="sar-baq-ref 1.0",
        )


def get_wavelets_rs_adapters() -> list[CodecAdapter]:
    """Instantiate all wavelet, spaceborne CCSDS, FITS, and SAR BAQ/FDBAQ adapters."""
    return [
        JP2OpenJPEGAdapter(reversible=True, progression="LRCP", name="jp2k_53_lrcp"),
        JP2OpenJPEGAdapter(reversible=True, progression="RPCL", name="jp2k_53_rpcl"),
        JP2OpenJPEGAdapter(reversible=False, progression="RLCP", name="jp2k_97_rlcp"),
        HTJ2KAdapter(),
        CCSDS121Adapter(),
        CCSDS122ReferenceAdapter(),
        CCSDS123ReferenceAdapter(),
        FITSAdapter("RICE_1"),
        FITSAdapter("GZIP_1"),
        FITSAdapter("GZIP_2"),
        FITSAdapter("PLIO_1"),
        FITSAdapter("HCOMPRESS_1"),
        BAQReferenceAdapter(dynamic=False, name="sar_baq"),
        BAQReferenceAdapter(dynamic=True, name="sar_fdbaq"),
    ]
