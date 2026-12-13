"""Codec adapter registry and public exports for ``bench.codecs``."""

from __future__ import annotations

from bench.codecs.base import (
    CodecAdapter,
    DecodeResult,
    EncodeResult,
    OverviewResult,
    PartialResult,
    SubsetResult,
)
from bench.codecs.containers import get_container_adapters
from bench.codecs.image_codecs import get_image_codec_adapters
from bench.codecs.scientific_nd import get_scientific_nd_adapters
from bench.codecs.tiff_gdal import get_tiff_gdal_adapters
from bench.codecs.video_gpu_neural import get_video_gpu_neural_adapters
from bench.codecs.wavelets_rs import get_wavelets_rs_adapters

__all__ = [
    "CodecAdapter",
    "DecodeResult",
    "EncodeResult",
    "OverviewResult",
    "PartialResult",
    "SubsetResult",
    "get_adapter",
    "get_all_adapters",
    "get_available_adapters",
]


def get_all_adapters() -> list[CodecAdapter]:
    """Return all registered codec and container adapters across all 8 families."""
    adapters: list[CodecAdapter] = []
    adapters.extend(get_tiff_gdal_adapters())
    adapters.extend(get_image_codec_adapters())
    adapters.extend(get_wavelets_rs_adapters())
    adapters.extend(get_scientific_nd_adapters())
    adapters.extend(get_container_adapters())
    adapters.extend(get_video_gpu_neural_adapters())
    return adapters


def get_available_adapters() -> list[CodecAdapter]:
    """Return only adapters whose backing libraries/CLIs are available locally."""
    return [adapter for adapter in get_all_adapters() if adapter.is_available()]


def get_adapter(name: str) -> CodecAdapter | None:
    """Look up a registered adapter by exact ``name``."""
    for adapter in get_all_adapters():
        if adapter.name == name:
            return adapter
    return None
