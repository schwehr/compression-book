"""Classic and modern 2D image codec adapters (PNG, GIF, QOI, WebP, JPEG-1, JPEG-LS, JPEG XR, AVIF, JXL, EXR, JBIG/JBIG2)."""

from __future__ import annotations

import io
import shutil
import time
from pathlib import Path
from typing import Any

import numpy as np

from bench.codecs.base import (
    CodecAdapter,
    DecodeResult,
    EncodeResult,
    current_rss_mb,
)

try:
    import imagecodecs

    _HAS_IMAGECODECS = True
except Exception:
    imagecodecs = None
    _HAS_IMAGECODECS = False

try:
    from PIL import Image

    _HAS_PIL = True
except Exception:
    Image = None
    _HAS_PIL = False


def _ic_ver(sub: str = "") -> str:
    if not _HAS_IMAGECODECS:
        return ""
    base = f"imagecodecs {imagecodecs.__version__}"
    return f"{base} ({sub})" if sub else base


class PNGAdapter(CodecAdapter):
    """PNG adapter supporting filter strategies 0–4 (NONE, SUB, UP, AVG, PAETH)."""

    name = "png"
    family = "image_codecs"
    supported_dtypes = ("uint8", "uint16")
    supports_lossless = True
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = False

    def __init__(self, filter_mode: int | str | None = None, name: str = "png") -> None:
        self.name = name
        self.filter_mode = filter_mode

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.PNG.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg):
            return False
        if array.ndim == 2:
            return True
        return array.ndim == 3 and array.shape[2] in (1, 2, 3, 4)

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        level = int(cfg.get("level", 6))
        flt = cfg.get("filter", self.filter_mode)
        filter_map = {
            0: imagecodecs.PNG.FILTER.NONE,
            "none": imagecodecs.PNG.FILTER.NONE,
            1: imagecodecs.PNG.FILTER.SUB,
            "sub": imagecodecs.PNG.FILTER.SUB,
            2: imagecodecs.PNG.FILTER.UP,
            "up": imagecodecs.PNG.FILTER.UP,
            3: imagecodecs.PNG.FILTER.AVG,
            "avg": imagecodecs.PNG.FILTER.AVG,
            4: imagecodecs.PNG.FILTER.PAETH,
            "paeth": imagecodecs.PNG.FILTER.PAETH,
        }
        ic_filter = filter_map.get(flt.lower() if isinstance(flt, str) else flt, flt)
        arr = np.ascontiguousarray(array)
        t0 = time.perf_counter_ns()
        encoded = imagecodecs.png_encode(arr, level=level, filter=ic_filter)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("libpng"),
            extra={"level": level, "filter": flt},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        arr = imagecodecs.png_decode(raw)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("libpng"),
        )


class GIFAdapter(CodecAdapter):
    """GIF (LZW) adapter for 2D ``uint8`` indexed/grayscale rasters."""

    name = "gif"
    family = "image_codecs"
    supported_dtypes = ("uint8",)
    supports_lossless = True
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.GIF.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        return super().supports_array(array, mode_cfg) and array.ndim == 2

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        _ = mode_cfg
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        arr = np.ascontiguousarray(array)
        t0 = time.perf_counter_ns()
        encoded = imagecodecs.gif_encode(arr)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("giflib"),
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        arr = imagecodecs.gif_decode(raw, asrgb=False)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("giflib"),
        )


class QOIAdapter(CodecAdapter):
    """Quite OK Image (QOI) lossless RGB/RGBA adapter."""

    name = "qoi"
    family = "image_codecs"
    supported_dtypes = ("uint8",)
    supports_lossless = True
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.QOI.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        return (
            super().supports_array(array, mode_cfg)
            and array.ndim == 3
            and array.shape[2] in (3, 4)
        )

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        _ = mode_cfg
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        arr = np.ascontiguousarray(array)
        t0 = time.perf_counter_ns()
        encoded = imagecodecs.qoi_encode(arr)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("qoi"),
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        arr = imagecodecs.qoi_decode(raw)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("qoi"),
        )


class WebPAdapter(CodecAdapter):
    """WebP adapter supporting both VP8L lossless and VP8 lossy modes."""

    name = "webp"
    family = "image_codecs"
    supported_dtypes = ("uint8",)
    supports_lossless = True
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def __init__(self, lossless: bool = True, name: str = "webp_lossless") -> None:
        self.name = name
        self.default_lossless = lossless
        self.supports_lossless = lossless
        self.supports_lossy = True

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.WEBP.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        return (
            super().supports_array(array, mode_cfg)
            and array.ndim == 3
            and array.shape[2] in (3, 4)
        )

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        lossless = bool(cfg.get("lossless", self.default_lossless))
        level = int(cfg.get("level", cfg.get("quality", 100 if lossless else 80)))
        method = int(cfg.get("method", 4))
        arr = np.ascontiguousarray(array)
        t0 = time.perf_counter_ns()
        encoded = imagecodecs.webp_encode(arr, level=level, lossless=lossless, method=method)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("libwebp"),
            extra={"lossless": lossless, "level": level, "method": method},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        arr = imagecodecs.webp_decode(raw)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("libwebp"),
        )


class JPEG1Adapter(CodecAdapter):
    """JPEG-1 (ITU-T T.81) adapter supporting 4:4:4, 4:2:0, and progressive encoding."""

    name = "jpeg1"
    family = "image_codecs"
    supported_dtypes = ("uint8",)
    supports_lossless = False
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def __init__(
        self,
        subsampling: str = "444",
        progressive: bool = False,
        name: str = "jpeg1_444",
    ) -> None:
        self.name = name
        self.default_subsampling = subsampling
        self.default_progressive = progressive

    def is_available(self) -> bool:
        return (_HAS_IMAGECODECS and imagecodecs.JPEG8.available) or _HAS_PIL

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg):
            return False
        if array.ndim == 2:
            return True
        return array.ndim == 3 and array.shape[2] == 3

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        quality = int(cfg.get("quality", cfg.get("level", 85)))
        subsampling = str(cfg.get("subsampling", self.default_subsampling))
        progressive = bool(cfg.get("progressive", self.default_progressive))
        arr = np.ascontiguousarray(array)

        if progressive and _HAS_PIL:
            sub_map = {"444": 0, "422": 1, "420": 2}
            sub_val = sub_map.get(subsampling, 0)
            pil_mode = "L" if arr.ndim == 2 else "RGB"
            img = Image.fromarray(arr, mode=pil_mode)
            buf = io.BytesIO()
            t0 = time.perf_counter_ns()
            img.save(
                buf,
                format="JPEG",
                quality=quality,
                subsampling=sub_val if arr.ndim == 3 else "keep",
                progressive=True,
                optimize=True,
            )
            encoded = buf.getvalue()
            encode_s = (time.perf_counter_ns() - t0) / 1e9
            lib_ver = f"Pillow {Image.__version__}"
        else:
            t0 = time.perf_counter_ns()
            encoded = imagecodecs.jpeg8_encode(
                arr,
                level=quality,
                subsampling=subsampling if arr.ndim == 3 else None,
            )
            encode_s = (time.perf_counter_ns() - t0) / 1e9
            lib_ver = _ic_ver("libjpeg-turbo")
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=lib_ver,
            extra={"quality": quality, "subsampling": subsampling, "progressive": progressive},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        if _HAS_IMAGECODECS and imagecodecs.JPEG8.available:
            arr = imagecodecs.jpeg8_decode(raw)
            lib_ver = _ic_ver("libjpeg-turbo")
        else:
            with Image.open(io.BytesIO(raw)) as img:
                arr = np.asarray(img)
            lib_ver = f"Pillow {Image.__version__}"
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=lib_ver,
        )


class JPEGLSAdapter(CodecAdapter):
    """JPEG-LS (ISO/IEC 14495-1 / LOCO-I) lossless & near-lossless (``NEAR``) adapter."""

    name = "jpegls"
    family = "image_codecs"
    supported_dtypes = ("uint8", "uint16")
    supports_lossless = True
    supports_lossy = True
    supports_error_bound = True
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.JPEGLS.available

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
        near = int(cfg.get("near", cfg.get("level", 0)))
        arr = np.ascontiguousarray(array)
        t0 = time.perf_counter_ns()
        encoded = imagecodecs.jpegls_encode(arr, level=near)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("charls"),
            extra={"near": near},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        arr = imagecodecs.jpegls_decode(raw)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("charls"),
        )


class JPEGXRAdapter(CodecAdapter):
    """JPEG XR (ISO/IEC 29199-2) adapter via ``imagecodecs.jpegxr_*``."""

    name = "jpegxr"
    family = "image_codecs"
    supported_dtypes = ("uint8", "uint16", "float16", "float32")
    supports_lossless = True
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.JPEGXR.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg):
            return False
        if array.ndim == 2:
            return True
        if array.ndim == 3:
            if np.issubdtype(array.dtype, np.floating):
                return array.shape[2] in (1, 3, 4)
            return 1 <= array.shape[2] <= 9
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
        level = float(cfg.get("level", 1.0))
        arr = np.ascontiguousarray(array)
        t0 = time.perf_counter_ns()
        encoded = imagecodecs.jpegxr_encode(arr, level=level)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("jxrlib"),
            extra={"level": level},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        arr = imagecodecs.jpegxr_decode(raw)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("jxrlib"),
        )


class AVIFAdapter(CodecAdapter):
    """AVIF (AV1 Image File Format) adapter via ``imagecodecs.avif_*``."""

    name = "avif"
    family = "image_codecs"
    supported_dtypes = ("uint8", "uint16")
    supports_lossless = True
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.AVIF.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg):
            return False
        return array.ndim == 2 or (array.ndim == 3 and array.shape[2] in (3, 4))

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if bool(cfg.get("lossless", False)):
            level = 100
        else:
            level = int(cfg.get("level", cfg.get("quality", 80)))
        speed = int(cfg.get("speed", 6))
        threads = int(cfg.get("threads", 1))
        arr = np.ascontiguousarray(array)
        t0 = time.perf_counter_ns()
        encoded = imagecodecs.avif_encode(arr, level=level, speed=speed, numthreads=threads)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("libavif"),
            extra={"level": level, "speed": speed},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        arr = imagecodecs.avif_decode(raw)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("libavif"),
        )


class JPEGXLAdapter(CodecAdapter):
    """JPEG XL (ISO/IEC 18181) adapter supporting Modular lossless/near-lossless & VarDCT."""

    name = "jpegxl"
    family = "image_codecs"
    supported_dtypes = ("uint8", "uint16", "float16", "float32")
    supports_lossless = True
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def __init__(self, mode: str = "modular", name: str = "jxl_modular") -> None:
        self.name = name
        self.mode = mode  # "modular" or "vardct"
        self.supports_lossless = self.mode == "modular"
        self.supports_lossy = self.mode != "modular"

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.JPEGXL.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg):
            return False
        return array.ndim == 2 or (array.ndim == 3 and array.shape[2] in (1, 2, 3, 4))

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        effort = int(cfg.get("effort", 5))
        threads = int(cfg.get("threads", 1))
        arr = np.ascontiguousarray(array)
        if self.mode == "modular":
            distance = float(cfg.get("distance", 0.0))
            lossless = bool(cfg.get("lossless", distance == 0.0))
        else:
            if "distance" in cfg:
                distance = float(cfg["distance"])
            elif "quality" in cfg:
                distance = max(0.1, (100.0 - float(cfg["quality"])) * 0.1)
            else:
                distance = 1.0
            lossless = bool(cfg.get("lossless", False))

        kwargs: dict[str, Any] = {
            "effort": effort,
            "numthreads": threads,
            "lossless": lossless,
        }
        if not lossless:
            kwargs["distance"] = distance
        if np.issubdtype(arr.dtype, np.floating):
            kwargs["perceptualheuristics"] = False

        t0 = time.perf_counter_ns()
        encoded = imagecodecs.jpegxl_encode(arr, **kwargs)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("libjxl"),
            extra={"mode": self.mode, "lossless": lossless, "distance": distance, "effort": effort},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        arr = imagecodecs.jpegxl_decode(raw)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("libjxl"),
        )


class OpenEXRAdapter(CodecAdapter):
    """OpenEXR adapter covering ``PIZ``, ``PXR24``, ``B44``, ``DWAA``, and ``DWAB``."""

    name = "openexr"
    family = "image_codecs"
    supported_dtypes = ("float16", "float32", "uint32")
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def __init__(self, compression: str = "PIZ", name: str | None = None) -> None:
        self.compression = compression.upper()
        self.name = name or f"exr_{self.compression.lower()}"
        self.supports_lossless = self.compression in ("PIZ", "ZIP", "ZIPS", "RLE", "NONE")
        self.supports_lossy = not self.supports_lossless
        if self.compression == "B44":
            self.supported_dtypes = ("float16",)

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.EXR.available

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
        level = cfg.get("level", None)
        arr = np.ascontiguousarray(array)
        t0 = time.perf_counter_ns()
        encoded = imagecodecs.exr_encode(arr, level=level, compression=self.compression)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("openexr"),
            extra={"compression": self.compression, "level": level},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        arr = imagecodecs.exr_decode(raw)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ic_ver("openexr"),
        )


class JBIGAdapter(CodecAdapter):
    """JBIG (ITU-T T.82 / ISO 11544) bi-level adapter with graceful fallback."""

    name = "jbig"
    family = "image_codecs"
    supported_dtypes = ("bool", "uint8")
    supports_lossless = True
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return bool(
            (_HAS_IMAGECODECS and hasattr(imagecodecs, "JBIG") and imagecodecs.JBIG.available)
            or (shutil.which("pbmtojbg") and shutil.which("jbgtopbm"))
        )

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        if not (_HAS_IMAGECODECS and hasattr(imagecodecs, "jbig_encode")):
            raise RuntimeError("JBIG codec is not available in this environment")
        _ = mode_cfg
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        t0 = time.perf_counter_ns()
        encoded = imagecodecs.jbig_encode(np.ascontiguousarray(array))
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(compressed_bytes=len(encoded), encode_s=encode_s, peak_rss_mb=current_rss_mb())

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        if not (_HAS_IMAGECODECS and hasattr(imagecodecs, "jbig_decode")):
            raise RuntimeError("JBIG codec is not available in this environment")
        _ = mode_cfg
        t0 = time.perf_counter_ns()
        arr = imagecodecs.jbig_decode(Path(src_path).read_bytes())
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(array=np.ascontiguousarray(arr), decode_s=decode_s, peak_rss_mb=current_rss_mb())


class JBIG2Adapter(CodecAdapter):
    """JBIG2 (ITU-T T.88 / ISO 14492) bi-level adapter with graceful fallback."""

    name = "jbig2"
    family = "image_codecs"
    supported_dtypes = ("bool", "uint8")
    supports_lossless = True
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return bool(
            (_HAS_IMAGECODECS and hasattr(imagecodecs, "JBIG2") and imagecodecs.JBIG2.available)
            or shutil.which("jbig2")
        )

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        if not (_HAS_IMAGECODECS and hasattr(imagecodecs, "jbig2_encode")):
            raise RuntimeError("JBIG2 codec is not available in this environment")
        _ = mode_cfg
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        t0 = time.perf_counter_ns()
        encoded = imagecodecs.jbig2_encode(np.ascontiguousarray(array))
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(compressed_bytes=len(encoded), encode_s=encode_s, peak_rss_mb=current_rss_mb())

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        if not (_HAS_IMAGECODECS and hasattr(imagecodecs, "jbig2_decode")):
            raise RuntimeError("JBIG2 codec is not available in this environment")
        _ = mode_cfg
        t0 = time.perf_counter_ns()
        arr = imagecodecs.jbig2_decode(Path(src_path).read_bytes())
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(array=np.ascontiguousarray(arr), decode_s=decode_s, peak_rss_mb=current_rss_mb())


def get_image_codec_adapters() -> list[CodecAdapter]:
    """Instantiate all classic and modern 2D image codec adapters."""
    return [
        PNGAdapter(filter_mode=0, name="png_filter0"),
        PNGAdapter(filter_mode=1, name="png_filter1"),
        PNGAdapter(filter_mode=2, name="png_filter2"),
        PNGAdapter(filter_mode=3, name="png_filter3"),
        PNGAdapter(filter_mode=4, name="png_filter4"),
        GIFAdapter(),
        QOIAdapter(),
        WebPAdapter(lossless=True, name="webp_lossless"),
        WebPAdapter(lossless=False, name="webp_lossy"),
        JPEG1Adapter(subsampling="444", progressive=False, name="jpeg1_444"),
        JPEG1Adapter(subsampling="420", progressive=False, name="jpeg1_420"),
        JPEG1Adapter(subsampling="420", progressive=True, name="jpeg1_progressive"),
        JPEGLSAdapter(),
        JPEGXRAdapter(),
        AVIFAdapter(),
        JPEGXLAdapter(mode="modular", name="jxl_modular"),
        JPEGXLAdapter(mode="vardct", name="jxl_vardct"),
        OpenEXRAdapter("PIZ"),
        OpenEXRAdapter("PXR24"),
        OpenEXRAdapter("B44"),
        OpenEXRAdapter("DWAA"),
        OpenEXRAdapter("DWAB"),
        JBIGAdapter(),
        JBIG2Adapter(),
    ]
