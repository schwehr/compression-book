"""Scientific N-dimensional array codec adapters (Blosc2, FPZIP, Pcodec, ZFP, SZ3, MGARD, SPERR, BitRound+Zstd)."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import numpy as np

from bench.codecs.base import (
    CodecAdapter,
    DecodeResult,
    EncodeResult,
    current_rss_mb,
    read_framed_payload,
    write_framed_payload,
)

try:
    import blosc2

    _HAS_BLOSC2 = True
except Exception:
    blosc2 = None
    _HAS_BLOSC2 = False

try:
    import pcodec

    _HAS_PCODEC = True
except Exception:
    pcodec = None
    _HAS_PCODEC = False

try:
    import imagecodecs

    _HAS_IMAGECODECS = True
except Exception:
    imagecodecs = None
    _HAS_IMAGECODECS = False

try:
    import zfpy

    _HAS_ZFPY = True
except Exception:
    zfpy = None
    _HAS_ZFPY = False

try:
    import numcodecs

    _HAS_NUMCODECS = True
except Exception:
    numcodecs = None
    _HAS_NUMCODECS = False

try:
    import fpzip  # type: ignore[import-not-found]

    _HAS_FPZIP = True
except Exception:
    fpzip = None
    _HAS_FPZIP = False

try:
    import mgard  # type: ignore[import-not-found]

    _HAS_MGARD = True
except Exception:
    mgard = None
    _HAS_MGARD = False


class Blosc2Adapter(CodecAdapter):
    """Blosc2 N-D array codec covering ``LZ4``/``ZSTD``/``ZLIB`` x ``NOSHUFFLE``/``SHUFFLE``/``BITSHUFFLE``."""

    family = "scientific_nd"
    supported_dtypes = (
        "bool",
        "uint8",
        "int8",
        "uint16",
        "int16",
        "uint32",
        "int32",
        "uint64",
        "int64",
        "float16",
        "float32",
        "float64",
        "complex64",
        "complex128",
    )
    supports_lossless = True
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = False

    def __init__(
        self,
        codec: str = "ZSTD",
        shuffle: str = "BITSHUFFLE",
        name: str | None = None,
    ) -> None:
        self.codec = codec.upper()
        self.shuffle = shuffle.upper()
        self.name = name or f"blosc2_{self.codec.lower()}_{self.shuffle.lower()}"

    def is_available(self) -> bool:
        return _HAS_BLOSC2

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
        codec_map = {
            "LZ4": blosc2.Codec.LZ4,
            "ZSTD": blosc2.Codec.ZSTD,
            "ZLIB": blosc2.Codec.ZLIB,
        }
        filter_map = {
            "NOSHUFFLE": blosc2.Filter.NOFILTER,
            "NOFILTER": blosc2.Filter.NOFILTER,
            "SHUFFLE": blosc2.Filter.SHUFFLE,
            "BITSHUFFLE": blosc2.Filter.BITSHUFFLE,
        }
        clevel = int(cfg.get("clevel", cfg.get("level", 5)))
        nthreads = int(cfg.get("threads", 1))
        cparams = {
            "codec": codec_map[self.codec],
            "filters": [filter_map[self.shuffle]],
            "clevel": clevel,
            "nthreads": nthreads,
        }
        t0 = time.perf_counter_ns()
        packed = blosc2.pack_array2(arr, cparams=cparams, dparams={"nthreads": nthreads})
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(packed)
        return EncodeResult(
            compressed_bytes=len(packed),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"blosc2 {blosc2.__version__}",
            extra={"codec": self.codec, "shuffle": self.shuffle, "clevel": clevel},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        arr = blosc2.unpack_array2(raw)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"blosc2 {blosc2.__version__}",
        )


class FPZIPAdapter(CodecAdapter):
    """FPZIP floating-point compressor with graceful fallback when ``fpzip`` is absent."""

    name = "fpzip"
    family = "scientific_nd"
    supported_dtypes = ("float32", "float64")
    supports_lossless = True
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_FPZIP

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        if not _HAS_FPZIP:
            raise RuntimeError("fpzip package is not installed")
        cfg = mode_cfg or {}
        prec = int(cfg.get("precision", 0))
        arr = np.ascontiguousarray(array)
        t0 = time.perf_counter_ns()
        payload = fpzip.compress(arr, precision=prec)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        cbytes = write_framed_payload(
            dst_path, payload, {"shape": list(arr.shape), "dtype": str(arr.dtype)}
        )
        return EncodeResult(compressed_bytes=cbytes, encode_s=encode_s, peak_rss_mb=current_rss_mb())

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        if not _HAS_FPZIP:
            raise RuntimeError("fpzip package is not installed")
        _ = mode_cfg
        _, payload = read_framed_payload(src_path)
        t0 = time.perf_counter_ns()
        arr = fpzip.decompress(payload)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(array=np.ascontiguousarray(arr), decode_s=decode_s, peak_rss_mb=current_rss_mb())


class PcodecAdapter(CodecAdapter):
    """Pcodec (``pco``) lossless numerical array compressor."""

    name = "pcodec"
    family = "scientific_nd"
    supported_dtypes = ("uint16", "int16", "uint32", "int32", "uint64", "int64", "float16", "float32", "float64")
    supports_lossless = True
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return (_HAS_PCODEC) or (_HAS_IMAGECODECS and imagecodecs.PCODEC.available)

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        arr = np.ascontiguousarray(array)
        level = int(cfg.get("level", 8))
        # pcodec.standalone supports 32/64/16-bit ints/floats; imagecodecs.pcodec_encode also handles float16
        use_standalone = _HAS_PCODEC and str(arr.dtype) != "float16"
        t0 = time.perf_counter_ns()
        if use_standalone:
            payload = bytes(
                pcodec.standalone.simple_compress(arr.ravel(), pcodec.ChunkConfig(compression_level=level))
            )
            lib_ver = f"pcodec {getattr(pcodec, '__version__', '1.x')}"
        else:
            payload = imagecodecs.pcodec_encode(arr, level=level)
            lib_ver = f"imagecodecs {imagecodecs.__version__} (pcodec)"
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        cbytes = write_framed_payload(
            dst_path,
            payload,
            {"shape": list(arr.shape), "dtype": str(arr.dtype), "standalone": use_standalone},
        )
        return EncodeResult(
            compressed_bytes=cbytes,
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=lib_ver,
            extra={"level": level},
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
        use_standalone = bool(meta.get("standalone", True)) and _HAS_PCODEC
        t0 = time.perf_counter_ns()
        if use_standalone:
            arr = pcodec.standalone.simple_decompress(payload).reshape(shape)
            lib_ver = f"pcodec {getattr(pcodec, '__version__', '1.x')}"
        else:
            arr = imagecodecs.pcodec_decode(payload, shape=shape, dtype=dtype)
            lib_ver = f"imagecodecs {imagecodecs.__version__} (pcodec)"
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=lib_ver,
        )


class ZFPAdapter(CodecAdapter):
    """ZFP compressor supporting fixed-rate, fixed-precision, fixed-accuracy, and reversible modes."""

    family = "scientific_nd"
    supported_dtypes = ("int32", "int64", "float32", "float64")
    supports_random_access = False

    def __init__(self, mode: str = "accuracy", name: str | None = None) -> None:
        self.mode = mode.lower()  # "rate", "precision", "accuracy", "reversible"
        self.name = name or f"zfp_{self.mode}"
        self.supports_lossless = self.mode == "reversible"
        self.supports_lossy = self.mode != "reversible"
        self.supports_error_bound = self.mode == "accuracy"

    def is_available(self) -> bool:
        return (_HAS_IMAGECODECS and imagecodecs.ZFP.available) or _HAS_ZFPY

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg):
            return False
        if array.ndim not in (1, 2, 3, 4):
            return False
        if self.mode != "reversible" and np.issubdtype(array.dtype, np.integer):
            return False
        # ZFP 4x4 block transform has no validity mask; NaN/Inf corrupts neighboring pixels
        return bool(np.all(np.isfinite(array)))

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
        mode = str(cfg.get("mode", self.mode)).lower()

        if _HAS_IMAGECODECS and imagecodecs.ZFP.available:
            ic_modes = {
                "rate": imagecodecs.ZFP.MODE.FIXED_RATE,
                "precision": imagecodecs.ZFP.MODE.FIXED_PRECISION,
                "accuracy": imagecodecs.ZFP.MODE.FIXED_ACCURACY,
                "reversible": imagecodecs.ZFP.MODE.REVERSIBLE,
            }
            ic_mode = ic_modes[mode]
            if mode == "rate":
                level = float(cfg.get("rate", cfg.get("level", 8.0)))
            elif mode == "precision":
                level = int(cfg.get("precision", cfg.get("level", 16)))
            elif mode == "accuracy":
                level = float(
                    cfg.get("tolerance", cfg.get("abs_err", cfg.get("max_z_error", cfg.get("level", 1e-2))))
                )
            else:
                level = None
            threads = int(cfg.get("threads", 1))
            t0 = time.perf_counter_ns()
            encoded = imagecodecs.zfp_encode(
                arr, mode=ic_mode, level=level, header=True, numthreads=threads
            )
            encode_s = (time.perf_counter_ns() - t0) / 1e9
            lib_ver = f"imagecodecs {imagecodecs.__version__} (zfp)"
        else:
            kw: dict[str, Any] = {}
            if mode == "rate":
                kw["rate"] = float(cfg.get("rate", 8.0))
            elif mode == "precision":
                kw["precision"] = int(cfg.get("precision", 16))
            elif mode == "accuracy":
                kw["tolerance"] = float(
                    cfg.get("tolerance", cfg.get("abs_err", cfg.get("max_z_error", 1e-2)))
                )
            t0 = time.perf_counter_ns()
            encoded = zfpy.compress_numpy(arr, **kw)
            encode_s = (time.perf_counter_ns() - t0) / 1e9
            lib_ver = "zfpy 1.0.1"

        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=lib_ver,
            extra={"mode": mode, "cfg": cfg},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        if _HAS_IMAGECODECS and imagecodecs.ZFP.available:
            arr = imagecodecs.zfp_decode(raw)
            lib_ver = f"imagecodecs {imagecodecs.__version__} (zfp)"
        else:
            arr = zfpy.decompress_numpy(raw)
            lib_ver = "zfpy 1.0.1"
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=lib_ver,
        )


class SZ3Adapter(CodecAdapter):
    """SZ3 error-bounded lossy scientific array compressor via ``imagecodecs.sz3_*``."""

    name = "sz3"
    family = "scientific_nd"
    supported_dtypes = ("int32", "int64", "float32", "float64")
    supports_lossless = False
    supports_lossy = True
    supports_error_bound = True
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.SZ3.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        return super().supports_array(array, mode_cfg) and array.ndim in (1, 2, 3, 4)

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        arr = np.ascontiguousarray(array)
        mode_str = str(cfg.get("mode", "ABS")).upper()
        mode_map = {
            "ABS": imagecodecs.SZ3.MODE.ABS,
            "REL": imagecodecs.SZ3.MODE.REL,
            "ABS_AND_REL": imagecodecs.SZ3.MODE.ABS_AND_REL,
            "ABS_OR_REL": imagecodecs.SZ3.MODE.ABS_OR_REL,
        }
        ic_mode = mode_map[mode_str]
        abs_err = cfg.get("abs", cfg.get("abs_err", cfg.get("tolerance", cfg.get("max_z_error", 1e-2))))
        rel_err = cfg.get("rel", cfg.get("rel_err"))

        t0 = time.perf_counter_ns()
        payload = imagecodecs.sz3_encode(arr, mode=ic_mode, abs=abs_err, rel=rel_err)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        cbytes = write_framed_payload(
            dst_path,
            payload,
            {"shape": list(arr.shape), "dtype": str(arr.dtype)},
        )
        return EncodeResult(
            compressed_bytes=cbytes,
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"imagecodecs {imagecodecs.__version__} (SZ3)",
            extra={"mode": mode_str, "abs": abs_err, "rel": rel_err},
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
        t0 = time.perf_counter_ns()
        arr = imagecodecs.sz3_decode(payload, shape, dtype)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"imagecodecs {imagecodecs.__version__} (SZ3)",
        )


class MGARDAdapter(CodecAdapter):
    """MGARD hierarchical multigrid compressor with graceful fallback when absent."""

    name = "mgard"
    family = "scientific_nd"
    supported_dtypes = ("float32", "float64")
    supports_lossless = False
    supports_lossy = True
    supports_error_bound = True
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_MGARD

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        raise RuntimeError("MGARD library is not installed in this environment")

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        raise RuntimeError("MGARD library is not installed in this environment")


class SPERRAdapter(CodecAdapter):
    """SPERR (2D/3D SPECK wavelet) error-bounded compressor via ``imagecodecs.sperr_*``."""

    name = "sperr"
    family = "scientific_nd"
    supported_dtypes = ("float32", "float64")
    supports_lossless = False
    supports_lossy = True
    supports_error_bound = True
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_IMAGECODECS and imagecodecs.SPERR.available

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg) or array.ndim not in (2, 3):
            return False
        # Upstream SPERR C++ library segfaults on NaN/Inf inputs
        return bool(np.all(np.isfinite(array)))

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
        mode_str = str(cfg.get("mode", "PWE")).upper()
        mode_map = {
            "PWE": imagecodecs.SPERR.MODE.PWE,
            "PSNR": imagecodecs.SPERR.MODE.PSNR,
            "BPP": imagecodecs.SPERR.MODE.BPP,
        }
        level = float(
            cfg.get("tolerance", cfg.get("abs_err", cfg.get("max_z_error", cfg.get("level", 1e-2))))
        )
        threads = int(cfg.get("threads", 1))

        t0 = time.perf_counter_ns()
        encoded = imagecodecs.sperr_encode(
            arr, level=level, mode=mode_map[mode_str], header=True, numthreads=threads
        )
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        dst.write_bytes(encoded)
        return EncodeResult(
            compressed_bytes=len(encoded),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"imagecodecs {imagecodecs.__version__} (SPERR)",
            extra={"mode": mode_str, "level": level},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        raw = Path(src_path).read_bytes()
        t0 = time.perf_counter_ns()
        arr = imagecodecs.sperr_decode(raw, header=True)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"imagecodecs {imagecodecs.__version__} (SPERR)",
        )


class BitRoundZstdAdapter(CodecAdapter):
    """BitRound IEEE-754 mantissa truncation + Zstandard entropy coding."""

    name = "bitround_zstd"
    family = "scientific_nd"
    supported_dtypes = ("float16", "float32", "float64")
    supports_lossless = False
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        return _HAS_NUMCODECS and _HAS_IMAGECODECS and imagecodecs.ZSTD.available

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        arr = np.ascontiguousarray(array)
        default_bits = 7 if arr.dtype == np.float16 else (12 if arr.dtype == np.float32 else 20)
        keepbits = int(cfg.get("keepbits", default_bits))
        zlevel = int(cfg.get("level", 9))
        br = numcodecs.BitRound(keepbits=keepbits)

        t0 = time.perf_counter_ns()
        rounded = np.ascontiguousarray(br.encode(arr))
        payload = imagecodecs.zstd_encode(rounded.tobytes(), level=zlevel)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        cbytes = write_framed_payload(
            dst_path,
            payload,
            {"shape": list(arr.shape), "dtype": str(arr.dtype), "keepbits": keepbits},
        )
        return EncodeResult(
            compressed_bytes=cbytes,
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"numcodecs {numcodecs.__version__} + zstd",
            extra={"keepbits": keepbits, "level": zlevel},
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
        t0 = time.perf_counter_ns()
        raw = imagecodecs.zstd_decode(payload)
        arr = np.frombuffer(raw, dtype=dtype).reshape(shape).copy()
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=arr,
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"numcodecs {numcodecs.__version__} + zstd",
        )


def get_scientific_nd_adapters() -> list[CodecAdapter]:
    """Instantiate all scientific N-dimensional array codec adapters."""
    adapters: list[CodecAdapter] = []
    for cname in ("LZ4", "ZSTD", "ZLIB"):
        for shuf in ("NOSHUFFLE", "SHUFFLE", "BITSHUFFLE"):
            adapters.append(Blosc2Adapter(codec=cname, shuffle=shuf))
    adapters.extend(
        [
            FPZIPAdapter(),
            PcodecAdapter(),
            ZFPAdapter(mode="rate", name="zfp_rate"),
            ZFPAdapter(mode="precision", name="zfp_precision"),
            ZFPAdapter(mode="accuracy", name="zfp_accuracy"),
            ZFPAdapter(mode="reversible", name="zfp_reversible"),
            SZ3Adapter(),
            MGARDAdapter(),
            SPERRAdapter(),
            BitRoundZstdAdapter(),
        ]
    )
    return adapters
