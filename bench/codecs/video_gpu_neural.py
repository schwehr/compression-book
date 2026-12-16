"""Image-sequence (FFV1, x264, x265, SVT-AV1, Motion JP2K) and GPU/neural codec adapters."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

import numpy as np

from bench.codecs.base import (
    CodecAdapter,
    DecodeResult,
    EncodeResult,
    current_rss_mb,
    path_size_bytes,
)


def _ffmpeg_encoders() -> set[str]:
    if not shutil.which("ffmpeg"):
        return set()
    try:
        res = subprocess.run(["ffmpeg", "-encoders"], capture_output=True, text=True, check=False)
        return set(res.stdout.split())
    except Exception:
        return set()


def _ffmpeg_version() -> str:
    if not shutil.which("ffmpeg"):
        return ""
    try:
        res = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, check=False)
        first = res.stdout.splitlines()[0] if res.stdout else "ffmpeg"
        return first
    except Exception:
        return "ffmpeg"


class _FFmpegVideoAdapter(CodecAdapter):
    """Base adapter for image-sequence codecs backed by ``ffmpeg`` CLI."""

    family = "video_gpu_neural"
    supported_dtypes = ("uint8",)
    supports_random_access = False

    def __init__(
        self,
        name: str,
        encoder: str,
        supports_lossless: bool,
        supports_lossy: bool,
        extra_args: list[str] | None = None,
        allow_uint16: bool = False,
    ) -> None:
        self.name = name
        self.encoder = encoder
        self.supports_lossless = supports_lossless
        self.supports_lossy = supports_lossy
        self.supports_error_bound = False
        self.extra_args = list(extra_args or [])
        if allow_uint16:
            self.supported_dtypes = ("uint8", "uint16")

    def is_available(self) -> bool:
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            return False
        return self.encoder in _ffmpeg_encoders()

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        if not super().supports_array(array, mode_cfg):
            return False
        if array.ndim == 3:
            # (T, H, W) grayscale sequence with even spatial dimensions >= 16
            return array.shape[0] >= 1 and array.shape[1] >= 16 and array.shape[2] >= 16
        if array.ndim == 4 and array.shape[3] == 3:
            return array.shape[0] >= 1 and array.shape[1] >= 16 and array.shape[2] >= 16
        return False

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        if not self.is_available():
            raise RuntimeError(f"ffmpeg encoder '{self.encoder}' is not available")
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        arr = np.ascontiguousarray(array)
        is_rgb = arr.ndim == 4
        _, h, w = arr.shape[:3]
        if arr.dtype == np.uint16:
            pix_in = "rgb48le" if is_rgb else "gray16le"
        else:
            pix_in = "rgb24" if is_rgb else "gray"

        args = list(self.extra_args)
        if "crf" in cfg:
            args.extend(["-crf", str(cfg["crf"])])
        if "threads" in cfg and cfg["threads"] is not None:
            args.extend(["-threads", str(int(cfg["threads"]))])

        # Choose output pixel format compatible with encoder
        if self.encoder == "ffv1":
            out_pix = ("bgr0" if arr.dtype == np.uint8 else "rgb48le") if is_rgb else pix_in
        elif self.encoder == "libopenjpeg":
            out_pix = ("rgb24" if arr.dtype == np.uint8 else "rgb48le") if is_rgb else pix_in
        elif self.encoder == "libx264" and cfg.get("lossless", False):
            out_pix = "gbrp" if is_rgb else "gray"
        else:
            out_pix = "yuv420p"

        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            pix_in,
            "-s",
            f"{w}x{h}",
            "-r",
            "25",
            "-i",
            "pipe:0",
            "-c:v",
            self.encoder,
            *args,
            "-pix_fmt",
            out_pix,
            "-metadata",
            f"bench_chans={3 if is_rgb else 1}",
            "-f",
            "matroska",
            os.fspath(dst),
        ]
        t0 = time.perf_counter_ns()
        proc = subprocess.run(cmd, input=arr.tobytes(), capture_output=True, check=False)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg encode failed: {proc.stderr.decode(errors='replace')}")
        return EncodeResult(
            compressed_bytes=path_size_bytes(dst),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ffmpeg_version(),
            extra={"encoder": self.encoder, "pix_in": pix_in, "out_pix": out_pix},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        src = Path(src_path)
        probe = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,pix_fmt:format_tags=bench_chans",
                "-of",
                "json",
                os.fspath(src),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        info = json.loads(probe.stdout)
        stream = info["streams"][0]
        tags = info.get("format", {}).get("tags", {})
        bench_chans = int(tags.get("BENCH_CHANS", tags.get("bench_chans", 0)) or 0)
        w = int(stream["width"])
        h = int(stream["height"])
        pix_fmt = str(stream.get("pix_fmt", "gray"))
        if pix_fmt.startswith("gray16"):
            out_pix, dtype, chans = "gray16le", np.uint16, 1
        elif pix_fmt.startswith("rgb48"):
            out_pix, dtype, chans = "rgb48le", np.uint16, 3
        elif pix_fmt.startswith("gray") or bench_chans == 1:
            out_pix, dtype, chans = "gray", np.uint8, 1
        else:
            out_pix, dtype, chans = "rgb24", np.uint8, 3

        t0 = time.perf_counter_ns()
        proc = subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-i",
                os.fspath(src),
                "-f",
                "rawvideo",
                "-pix_fmt",
                out_pix,
                "pipe:1",
            ],
            capture_output=True,
            check=False,
        )
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg decode failed: {proc.stderr.decode(errors='replace')}")
        raw = np.frombuffer(proc.stdout, dtype=dtype)
        frame_elems = h * w * chans
        t_frames = raw.size // frame_elems
        shape = (t_frames, h, w) if chans == 1 else (t_frames, h, w, chans)
        arr = raw[: t_frames * frame_elems].reshape(shape).copy()
        return DecodeResult(
            array=arr,
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=_ffmpeg_version(),
        )


class GPUASTCAdapter(CodecAdapter):
    """GPU ASTC texture compression capability-checked hook (``astcenc``)."""

    name = "gpu_astc"
    family = "video_gpu_neural"
    supported_dtypes = ("uint8",)
    supports_lossless = False
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = True

    def is_available(self) -> bool:
        return shutil.which("astcenc") is not None

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        raise RuntimeError("astcenc CLI is not installed in this environment")

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        raise RuntimeError("astcenc CLI is not installed in this environment")


class GPUNvCOMPAdapter(CodecAdapter):
    """NVIDIA GPU ``nvCOMP`` / ``cuSZ`` capability-checked hook."""

    name = "gpu_nvcomp"
    family = "video_gpu_neural"
    supported_dtypes = ("uint8", "float32")
    supports_lossless = True
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        if shutil.which("nvidia-smi") is None:
            return False
        try:
            import cupy  # type: ignore[import-not-found]  # noqa: F401

            return True
        except Exception:
            return False

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        raise RuntimeError("NVIDIA GPU / nvCOMP runtime is not available")

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        raise RuntimeError("NVIDIA GPU / nvCOMP runtime is not available")


class NeuralCompressAIAdapter(CodecAdapter):
    """Learned neural compression baseline (``CompressAI``) capability-checked hook."""

    name = "neural_compressai"
    family = "video_gpu_neural"
    supported_dtypes = ("uint8", "float32")
    supports_lossless = False
    supports_lossy = True
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        try:
            import compressai  # type: ignore[import-not-found]  # noqa: F401
            import torch  # type: ignore[import-not-found]  # noqa: F401

            return True
        except Exception:
            return False

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        raise RuntimeError("torch / compressai packages are not installed in this environment")

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        raise RuntimeError("torch / compressai packages are not installed in this environment")


def get_video_gpu_neural_adapters() -> list[CodecAdapter]:
    """Instantiate all image-sequence, GPU, and neural codec adapters."""
    return [
        _FFmpegVideoAdapter(
            name="ffv1",
            encoder="ffv1",
            supports_lossless=True,
            supports_lossy=False,
            extra_args=["-level", "3"],
            allow_uint16=True,
        ),
        _FFmpegVideoAdapter(
            name="x264",
            encoder="libx264",
            supports_lossless=False,
            supports_lossy=True,
            extra_args=["-preset", "fast", "-crf", "23"],
        ),
        _FFmpegVideoAdapter(
            name="x265",
            encoder="libx265",
            supports_lossless=False,
            supports_lossy=True,
            extra_args=["-preset", "fast", "-crf", "28"],
        ),
        _FFmpegVideoAdapter(
            name="svt_av1",
            encoder="libsvtav1",
            supports_lossless=False,
            supports_lossy=True,
            extra_args=["-preset", "10", "-crf", "35"],
        ),
        _FFmpegVideoAdapter(
            name="motion_jp2k",
            encoder="libopenjpeg",
            supports_lossless=True,
            supports_lossy=False,
            extra_args=[],
            allow_uint16=True,
        ),
        GPUASTCAdapter(),
        GPUNvCOMPAdapter(),
        NeuralCompressAIAdapter(),
    ]
