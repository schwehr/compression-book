"""Multidimensional and geospatial container adapters (HDF5, NetCDF-4, Zarr v2/v3, COG, GRIB2)."""

from __future__ import annotations

import os
import shutil
import time
from pathlib import Path
from typing import Any

import numpy as np

from bench.codecs.base import (
    CodecAdapter,
    DecodeResult,
    EncodeResult,
    PartialResult,
    SubsetResult,
    current_rss_mb,
    normalize_slices,
    path_size_bytes,
)
from bench.codecs.tiff_gdal import (
    GDALCOGAdapter,
    _make_mem_dataset,
    _restore_layout,
    _split_hw_bands,
)

try:
    import h5py
    import hdf5plugin

    _HAS_H5PY = True
except Exception:
    h5py = None
    hdf5plugin = None
    _HAS_H5PY = False

try:
    import numcodecs
    import zarr

    _HAS_ZARR = True
except Exception:
    zarr = None
    numcodecs = None
    _HAS_ZARR = False

try:
    from osgeo import gdal, osr

    gdal.UseExceptions()
    _HAS_GDAL = True
except Exception:
    gdal = None
    osr = None
    _HAS_GDAL = False


def _default_chunks(shape: tuple[int, ...], target: int = 64) -> tuple[int, ...]:
    """Compute a balanced N-D chunk shape bounded by ``shape``."""
    return tuple(min(int(dim), target) for dim in shape)


class HDF5Adapter(CodecAdapter):
    """HDF5 chunked container adapter via ``h5py`` + ``hdf5plugin``."""

    name = "hdf5_zstd"
    family = "containers"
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
    supports_lossy = True
    supports_error_bound = True
    supports_random_access = True

    def __init__(self, default_filter: str = "zstd", name: str | None = None) -> None:
        self.default_filter = default_filter.lower()
        self.name = name or f"hdf5_{self.default_filter}"
        self.supports_lossy = self.default_filter in ("sz3", "zfp", "sperr")
        self.supports_error_bound = self.supports_lossy
        self.supports_lossless = not self.supports_lossy

    def is_available(self) -> bool:
        return _HAS_H5PY

    def _filter_kwargs(self, cfg: dict[str, Any]) -> dict[str, Any]:
        filt = str(cfg.get("filter", self.default_filter)).lower()
        if filt == "none":
            return {}
        if filt == "gzip":
            return {"compression": "gzip", "compression_opts": int(cfg.get("level", 4))}
        if filt == "lzf":
            return {"compression": "lzf"}
        if filt == "zstd":
            return dict(hdf5plugin.Zstd(clevel=int(cfg.get("level", 5))))
        if filt == "blosc2":
            return dict(hdf5plugin.Blosc2(cname="zstd", clevel=int(cfg.get("level", 5))))
        if filt == "bitshuffle":
            return dict(hdf5plugin.Bitshuffle(nelems=0, lz4=True))
        if filt == "sz3":
            return dict(hdf5plugin.SZ3(absolute=float(cfg.get("abs_err", 1e-2))))
        if filt == "zfp":
            return dict(hdf5plugin.Zfp(accuracy=float(cfg.get("abs_err", 1e-2))))
        if filt == "sperr":
            return dict(hdf5plugin.Sperr(pwe=float(cfg.get("abs_err", 1e-2))))
        return dict(hdf5plugin.Zstd(clevel=5))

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
        chunks = tuple(cfg.get("chunks") or _default_chunks(arr.shape))
        fkw = self._filter_kwargs(cfg)

        t0 = time.perf_counter_ns()
        with h5py.File(dst, "w") as fh:
            fh.create_dataset("data", data=arr, chunks=chunks, **fkw)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        return EncodeResult(
            compressed_bytes=path_size_bytes(dst),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"h5py {h5py.__version__} / hdf5plugin {hdf5plugin.version}",
            extra={"chunks": list(chunks), "filter": cfg.get("filter", self.default_filter)},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        t0 = time.perf_counter_ns()
        with h5py.File(src_path, "r") as fh:
            arr = np.ascontiguousarray(fh["data"][:])
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=arr,
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"h5py {h5py.__version__}",
        )

    def read_subset(
        self,
        src_path: Path | str,
        slices: tuple[slice, ...],
    ) -> SubsetResult:
        t0 = time.perf_counter_ns()
        with h5py.File(src_path, "r") as fh:
            ds = fh["data"]
            norm = normalize_slices(ds.shape, slices)
            sub = np.ascontiguousarray(ds[norm])
            chunks = ds.chunks or ds.shape
            bytes_read = 0
            pixels_decoded = 0
            # Estimate intersecting chunk bytes via HDF5 chunk index
            try:
                n_chunks = ds.id.get_num_chunks()
                chunk_elems = int(np.prod(chunks))
                for idx in range(n_chunks):
                    cinfo = ds.id.get_chunk_info(idx)
                    off = cinfo.chunk_offset
                    intersects = all(
                        off[d] < norm[d].stop and (off[d] + chunks[d]) > norm[d].start
                        for d in range(len(ds.shape))
                    )
                    if intersects:
                        bytes_read += int(cinfo.size)
                        pixels_decoded += chunk_elems
            except Exception:
                bytes_read = path_size_bytes(src_path)
                pixels_decoded = int(ds.size)
        wall_ms = (time.perf_counter_ns() - t0) / 1e6
        return SubsetResult(
            array=sub,
            wall_ms=wall_ms,
            bytes_read=bytes_read or path_size_bytes(src_path),
            bytes_requested=int(sub.nbytes),
            pixels_decoded=max(pixels_decoded, int(sub.size)),
            pixels_requested=int(sub.size),
        )


class NetCDF4Adapter(CodecAdapter):
    """NetCDF-4 (HDF5-backed CF container) adapter via GDAL ``NETCDF`` driver."""

    name = "netcdf4"
    family = "containers"
    supported_dtypes = ("uint8", "int16", "uint16", "int32", "uint32", "float32", "float64")
    supports_lossless = True
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = True

    def is_available(self) -> bool:
        return _HAS_GDAL and gdal.GetDriverByName("NETCDF") is not None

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
        zlevel = int(cfg.get("zlevel", cfg.get("level", 4)))
        opts = ["FORMAT=NC4", "COMPRESS=DEFLATE", f"ZLEVEL={zlevel}"]
        drv = gdal.GetDriverByName("NETCDF")
        tmp_nc = dst if dst.suffix.lower() in (".nc", ".nc4") else dst.with_suffix(".nc")
        t0 = time.perf_counter_ns()
        out_ds = drv.CreateCopy(os.fspath(tmp_nc), src_ds, options=opts)
        if out_ds is None:
            raise RuntimeError(f"GDAL NETCDF CreateCopy failed for {tmp_nc}")
        out_ds.FlushCache()
        out_ds = None
        if tmp_nc != dst:
            shutil.move(tmp_nc, dst)
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        src_ds = None
        return EncodeResult(
            compressed_bytes=path_size_bytes(dst),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"GDAL {gdal.__version__} (NetCDF-4)",
            extra={"layout": layout, "zlevel": zlevel},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        src = Path(src_path)
        t0 = time.perf_counter_ns()
        open_target = os.fspath(src) if src.suffix.lower() in (".nc", ".nc4") else f"NETCDF:{src}"
        ds = gdal.Open(open_target, gdal.GA_ReadOnly)
        layout = ds.GetMetadataItem("BENCH_LAYOUT") or ds.GetMetadataItem("NC_GLOBAL#GDAL_BENCH_LAYOUT")
        if ds.RasterCount > 0:
            arr = ds.ReadAsArray()
        else:
            subdatasets = ds.GetSubDatasets()
            if not subdatasets:
                ds = None
                raise RuntimeError(f"NetCDF-4 file {src} contains no raster bands or subdatasets")
            bands = []
            for sds_name, _ in subdatasets:
                sds = gdal.Open(sds_name, gdal.GA_ReadOnly)
                bands.append(sds.ReadAsArray())
                sds = None
            arr = np.stack(bands, axis=0)
        ds = None
        arr = _restore_layout(arr, layout)
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"GDAL {gdal.__version__} (NetCDF-4)",
        )


class ZarrAdapter(CodecAdapter):
    """Zarr v2 and Zarr v3 (including ``ShardingCodec``) directory-store adapter."""

    family = "containers"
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
    supports_random_access = True

    def __init__(self, zarr_format: int = 3, sharded: bool = True, name: str | None = None) -> None:
        self.zarr_format = zarr_format
        self.sharded = sharded and (zarr_format == 3)
        self.name = name or (
            "zarr_v3_sharded" if self.sharded else f"zarr_v{self.zarr_format}"
        )

    def is_available(self) -> bool:
        return _HAS_ZARR

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        cfg = mode_cfg or {}
        dst = Path(dst_path)
        if dst.exists():
            shutil.rmtree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        arr = np.ascontiguousarray(array)
        inner_chunks = tuple(cfg.get("chunks") or _default_chunks(arr.shape, target=64))
        clevel = int(cfg.get("level", 5))

        t0 = time.perf_counter_ns()
        if self.zarr_format == 2:
            compressor = numcodecs.Blosc(cname="zstd", clevel=clevel, shuffle=numcodecs.Blosc.BITSHUFFLE)
            z = zarr.open_array(
                os.fspath(dst),
                mode="w",
                shape=arr.shape,
                chunks=inner_chunks,
                dtype=arr.dtype,
                zarr_format=2,
                compressor=compressor,
            )
            z[:] = arr
        else:
            zstd_codec = zarr.codecs.ZstdCodec(level=clevel)
            if self.sharded:
                # Outer shard spans multiple inner chunks (2x per dim clamped to shape)
                shard_shape = tuple(min(arr.shape[i], inner_chunks[i] * 2) for i in range(arr.ndim))
                # Ensure shard_shape is an exact multiple of inner_chunks by adjusting inner_chunks if needed
                adj_inner = tuple(
                    inner_chunks[i] if shard_shape[i] % inner_chunks[i] == 0 else shard_shape[i]
                    for i in range(arr.ndim)
                )
                sharding = zarr.codecs.ShardingCodec(
                    chunk_shape=adj_inner,
                    codecs=[zarr.codecs.BytesCodec(), zstd_codec],
                )
                z = zarr.open_array(
                    os.fspath(dst),
                    mode="w",
                    shape=arr.shape,
                    chunks=shard_shape,
                    dtype=arr.dtype,
                    zarr_format=3,
                    codecs=[sharding],
                )
            else:
                z = zarr.open_array(
                    os.fspath(dst),
                    mode="w",
                    shape=arr.shape,
                    chunks=inner_chunks,
                    dtype=arr.dtype,
                    zarr_format=3,
                    codecs=[zarr.codecs.BytesCodec(), zstd_codec],
                )
            z[:] = arr
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        return EncodeResult(
            compressed_bytes=path_size_bytes(dst),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"zarr {zarr.__version__}",
            extra={"zarr_format": self.zarr_format, "sharded": self.sharded, "chunks": list(inner_chunks)},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        _ = mode_cfg
        t0 = time.perf_counter_ns()
        z = zarr.open_array(os.fspath(src_path), mode="r")
        arr = np.ascontiguousarray(z[:])
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=arr,
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"zarr {zarr.__version__}",
        )

    def read_subset(
        self,
        src_path: Path | str,
        slices: tuple[slice, ...],
    ) -> SubsetResult:
        src = Path(src_path)
        t0 = time.perf_counter_ns()
        z = zarr.open_array(os.fspath(src), mode="r")
        norm = normalize_slices(z.shape, slices)
        sub = np.ascontiguousarray(z[norm])
        wall_ms = (time.perf_counter_ns() - t0) / 1e6
        chunks = z.chunks
        # Count intersecting outer chunks/shards
        chunk_ranges = [
            range(norm[d].start // chunks[d], (max(norm[d].start, norm[d].stop - 1)) // chunks[d] + 1)
            for d in range(z.ndim)
        ]
        n_chunks = int(np.prod([len(r) for r in chunk_ranges]))
        total_chunks = int(np.prod([(z.shape[d] + chunks[d] - 1) // chunks[d] for d in range(z.ndim)]))
        total_bytes = path_size_bytes(src)
        est_bytes_read = int(total_bytes * n_chunks / max(1, total_chunks))
        pixels_decoded = n_chunks * int(np.prod(chunks))
        return SubsetResult(
            array=sub,
            wall_ms=wall_ms,
            bytes_read=max(est_bytes_read, int(sub.nbytes)),
            bytes_requested=int(sub.nbytes),
            pixels_decoded=max(pixels_decoded, int(sub.size)),
            pixels_requested=int(sub.size),
        )

    def partial_decode(
        self,
        corrupted_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> PartialResult:
        res = super().partial_decode(corrupted_path, mode_cfg)
        if res.exit_status == 0:
            return res
        # Recover intact chunks individually
        try:
            z = zarr.open_array(os.fspath(corrupted_path), mode="r")
            out = np.zeros(z.shape, dtype=z.dtype)
            chunks = z.chunks
            grid = [range(0, z.shape[d], chunks[d]) for d in range(z.ndim)]
            recovered = 0
            import itertools

            for starts in itertools.product(*grid):
                sl = tuple(slice(s, min(s + chunks[d], z.shape[d])) for d, s in enumerate(starts))
                try:
                    blk = z[sl]
                    out[sl] = blk
                    recovered += int(np.prod([x.stop - x.start for x in sl]))
                except Exception:
                    pass
            pct = 100.0 * recovered / max(1, int(z.size))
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


class GRIB2Adapter(CodecAdapter):
    """WMO GRIB2 meteorological container adapter via GDAL ``GRIB`` driver."""

    name = "grib2"
    family = "containers"
    supported_dtypes = ("float32", "float64")
    supports_lossless = False
    supports_lossy = False
    supports_error_bound = False
    supports_random_access = False

    def is_available(self) -> bool:
        if not _HAS_GDAL:
            return False
        drv = gdal.GetDriverByName("GRIB")
        return drv is not None and drv.GetMetadataItem("DCAP_CREATECOPY") == "YES"

    def supports_array(self, array: np.ndarray, mode_cfg: dict[str, Any] | None = None) -> bool:
        return super().supports_array(array, mode_cfg) and array.ndim in (2, 3)

    def encode(
        self,
        array: np.ndarray,
        dst_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> EncodeResult:
        _ = mode_cfg
        dst = Path(dst_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        _, layout = _split_hw_bands(array)
        src_ds = _make_mem_dataset(array, layout)
        # GRIB2 CreateCopy requires valid geotransform and spatial reference
        src_ds.SetGeoTransform([0.0, 0.1, 0.0, 10.0, 0.0, -0.1])
        srs = osr.SpatialReference()
        srs.ImportFromEPSG(4326)
        src_ds.SetProjection(srs.ExportToWkt())

        drv = gdal.GetDriverByName("GRIB")
        t0 = time.perf_counter_ns()
        out_ds = drv.CreateCopy(os.fspath(dst), src_ds, options=[])
        out_ds.FlushCache()
        out_ds = None
        encode_s = (time.perf_counter_ns() - t0) / 1e9
        src_ds = None
        return EncodeResult(
            compressed_bytes=path_size_bytes(dst),
            encode_s=encode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"GDAL {gdal.__version__} (g2clib)",
            extra={"layout": layout, "dtype": str(array.dtype)},
        )

    def decode(
        self,
        src_path: Path | str,
        mode_cfg: dict[str, Any] | None = None,
    ) -> DecodeResult:
        cfg = mode_cfg or {}
        t0 = time.perf_counter_ns()
        ds = gdal.Open(os.fspath(src_path), gdal.GA_ReadOnly)
        arr = ds.ReadAsArray()
        ds = None
        target_dtype = cfg.get("dtype")
        if target_dtype:
            arr = arr.astype(np.dtype(target_dtype))
        decode_s = (time.perf_counter_ns() - t0) / 1e9
        return DecodeResult(
            array=np.ascontiguousarray(arr),
            decode_s=decode_s,
            peak_rss_mb=current_rss_mb(),
            lib_version=f"GDAL {gdal.__version__} (g2clib)",
        )


def get_container_adapters() -> list[CodecAdapter]:
    """Instantiate all multidimensional and geospatial container adapters."""
    return [
        HDF5Adapter(default_filter="zstd", name="hdf5_zstd"),
        HDF5Adapter(default_filter="bitshuffle", name="hdf5_bitshuffle"),
        NetCDF4Adapter(),
        ZarrAdapter(zarr_format=2, sharded=False, name="zarr_v2"),
        ZarrAdapter(zarr_format=3, sharded=False, name="zarr_v3"),
        ZarrAdapter(zarr_format=3, sharded=True, name="zarr_v3_sharded"),
        GDALCOGAdapter("LERC_ZSTD", name="cog_lerc_zstd", default_options={"max_z_error": 0.0, "level": 9}),
        GRIB2Adapter(),
    ]
