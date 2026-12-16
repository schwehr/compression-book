"""Companion code for Appendix I: Tested Python, GDAL, Zarr v3, HDF5, JXL, and FITS recipes."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import h5py
import hdf5plugin
import imagecodecs
import numpy as np
import zarr
from astropy.io import fits
from osgeo import gdal
from PIL import Image

gdal.UseExceptions()


def recipe_geotiff_float32_zstd_predictor3(work_dir: Path) -> dict[str, Any]:
    """Write and verify a lossless tiled float32 GeoTIFF with PREDICTOR=3 + ZSTD."""
    h, w = 512, 512
    yy, xx = np.mgrid[0:h, 0:w]
    arr = (1200.0 + 180.0 * np.sin(xx / 40.0) * np.cos(yy / 45.0) + 0.05 * xx).astype(np.float32)

    out_path = work_dir / "dem_f32_zstd_pred3.tif"
    drv = gdal.GetDriverByName("GTiff")
    ds = drv.Create(
        str(out_path),
        w,
        h,
        1,
        gdal.GDT_Float32,
        options=["TILED=YES", "BLOCKXSIZE=256", "BLOCKYSIZE=256", "COMPRESS=ZSTD", "PREDICTOR=3", "ZSTD_LEVEL=6"],
    )
    ds.GetRasterBand(1).WriteArray(arr)
    ds = None

    rds = gdal.Open(str(out_path), gdal.GA_ReadOnly)
    back = rds.GetRasterBand(1).ReadAsArray()
    rds = None
    assert np.array_equal(arr, back)
    raw_bytes = arr.nbytes
    comp_bytes = out_path.stat().st_size
    return {"raw_bytes": raw_bytes, "comp_bytes": comp_bytes, "ratio": raw_bytes / comp_bytes, "lossless": True}


def recipe_cog_lerc_zstd(work_dir: Path, max_z_error: float = 0.05) -> dict[str, Any]:
    """Create a Cloud Optimized GeoTIFF compressed with bounded-error LERC_ZSTD."""
    h, w = 512, 512
    yy, xx = np.mgrid[0:h, 0:w]
    arr = (250.0 + 42.5 * np.sin(xx / 32.0) + 18.0 * np.cos(yy / 28.0)).astype(np.float32)

    src_path = work_dir / "src_lerc.tif"
    cog_path = work_dir / "dem_cog_lerc_zstd.tif"
    ds = gdal.GetDriverByName("GTiff").Create(str(src_path), w, h, 1, gdal.GDT_Float32)
    ds.GetRasterBand(1).WriteArray(arr)
    ds = None

    gdal.Translate(
        str(cog_path),
        str(src_path),
        format="COG",
        creationOptions=["COMPRESS=LERC_ZSTD", f"MAX_Z_ERROR={max_z_error}", "BLOCKSIZE=256"],
    )
    rds = gdal.Open(str(cog_path), gdal.GA_ReadOnly)
    ov_count = rds.GetRasterBand(1).GetOverviewCount()
    back = rds.GetRasterBand(1).ReadAsArray()
    rds = None
    max_err = float(np.max(np.abs(arr - back)))
    assert max_err <= max_z_error + 1e-4
    return {
        "raw_bytes": arr.nbytes,
        "comp_bytes": cog_path.stat().st_size,
        "ratio": arr.nbytes / cog_path.stat().st_size,
        "max_abs_err": max_err,
        "overviews": ov_count,
    }


def recipe_zarr_v3_sharded_cube(work_dir: Path) -> dict[str, Any]:
    """Write and read a Zarr v3 sharded 3D float32 cube with Zstd + CRC32C checksums."""
    tt, yy, xx = np.mgrid[0:64, 0:64, 0:64]
    cube = (20.0 + 5.0 * np.sin(tt * 0.1) * np.cos(yy * 0.1) + 0.02 * xx).astype(np.float32)

    store_path = work_dir / "cube_sharded_v3.zarr"
    codecs = [
        zarr.codecs.ShardingCodec(
            chunk_shape=(16, 16, 16),
            codecs=[
                zarr.codecs.BytesCodec(),
                zarr.codecs.ZstdCodec(level=5),
                zarr.codecs.Crc32cCodec(),
            ],
        )
    ]
    arr = zarr.open_array(
        store_path,
        mode="w",
        zarr_format=3,
        shape=cube.shape,
        chunks=(64, 64, 64),
        dtype="float32",
        codecs=codecs,
    )
    arr[:] = cube

    r_arr = zarr.open_array(store_path, mode="r")
    drill = r_arr[:, 16:32, 16:32]
    assert np.array_equal(drill, cube[:, 16:32, 16:32])
    total_bytes = sum(p.stat().st_size for p in store_path.rglob("*") if p.is_file())
    shard_files = sum(1 for p in store_path.rglob("*") if p.is_file() and p.name != "zarr.json")
    return {"raw_bytes": cube.nbytes, "store_bytes": total_bytes, "shard_files": shard_files, "exact": True}


def recipe_hdf5_blosc2_bitshuffle(work_dir: Path) -> dict[str, Any]:
    """Write and round-trip HDF5 datasets using hdf5plugin Blosc2 and Bitshuffle+LZ4."""
    rng = np.random.default_rng(101)
    yy, xx = np.mgrid[0:256, 0:256]
    arr_f32 = (500.0 + 20.0 * np.sin(xx / 18.0) + rng.normal(0.0, 0.01, size=(256, 256))).astype(np.float32)

    h5_path = work_dir / "scientific_filters.h5"
    with h5py.File(h5_path, "w") as f:
        f.create_dataset(
            "field_blosc2",
            data=arr_f32,
            chunks=(128, 128),
            **hdf5plugin.Blosc2(cname="zstd", clevel=5, filters=hdf5plugin.Blosc2.SHUFFLE),
        )
        f.create_dataset(
            "field_bitshuffle",
            data=arr_f32,
            chunks=(128, 128),
            **hdf5plugin.Bitshuffle(nelems=0, cname="lz4"),
        )

    with h5py.File(h5_path, "r") as f:
        d1 = f["field_blosc2"][:]
        d2 = f["field_bitshuffle"][:]
        assert np.array_equal(d1, arr_f32)
        assert np.array_equal(d2, arr_f32)
        b1 = int(f["field_blosc2"].id.get_storage_size())
        b2 = int(f["field_bitshuffle"].id.get_storage_size())
    return {
        "raw_bytes": arr_f32.nbytes,
        "blosc2_bytes": b1,
        "bitshuffle_bytes": b2,
        "blosc2_ratio": arr_f32.nbytes / b1,
        "bitshuffle_ratio": arr_f32.nbytes / b2,
    }


def recipe_jpeg_to_jxl_lossless_transcode() -> dict[str, Any]:
    """Transcode a baseline JPEG byte stream to JPEG XL and restore bit-identical JPEG bytes."""
    yy, xx = np.mgrid[0:128, 0:128]
    rgb = np.stack([(xx * 2) % 256, (yy * 2) % 256, ((xx + yy) * 3) % 256], axis=-1).astype(np.uint8)
    jpg_bytes = imagecodecs.jpeg8_encode(rgb, level=90)
    jxl_bytes = imagecodecs.jpegxl_encode_jpeg(jpg_bytes)
    restored_jpg = imagecodecs.jpegxl_decode_jpeg(jxl_bytes)
    assert restored_jpg == jpg_bytes
    return {
        "jpg_bytes": len(jpg_bytes),
        "jxl_bytes": len(jxl_bytes),
        "savings_pct": (1.0 - len(jxl_bytes) / len(jpg_bytes)) * 100.0,
        "bit_exact_jpg": True,
    }


def safe_inspect_raster_bounds(
    raster_path: Path, max_pixels: int = 4_000_000, max_decoded_bytes: int = 32 * 1024 * 1024
) -> dict[str, int | str]:
    """Pre-flight untrusted raster header bounds with GDAL driver allowlist + Pillow pixel check."""
    old_readdir = gdal.GetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN")
    old_vrt_py = gdal.GetConfigOption("GDAL_VRT_ENABLE_PYTHON")
    gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
    gdal.SetConfigOption("GDAL_VRT_ENABLE_PYTHON", "NO")
    try:
        ds = gdal.OpenEx(str(raster_path), gdal.OF_RASTER | gdal.OF_READONLY, allowed_drivers=["GTiff", "PNG", "JPEG"])
        if ds is None:
            raise ValueError(f"Rejected driver or unreadable header: {raster_path}")
        width = int(ds.RasterXSize)
        height = int(ds.RasterYSize)
        bands = int(ds.RasterCount)
        dtype_bytes = max(1, gdal.GetDataTypeSize(ds.GetRasterBand(1).DataType) // 8)
        ds = None
    finally:
        gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", old_readdir)
        gdal.SetConfigOption("GDAL_VRT_ENABLE_PYTHON", old_vrt_py)

    total_pixels = width * height
    total_bytes = total_pixels * bands * dtype_bytes
    if total_pixels > max_pixels or total_bytes > max_decoded_bytes:
        raise ValueError(f"Header bomb rejected: {width}x{height}x{bands} ({total_bytes} bytes)")
    return {"width": width, "height": height, "bands": bands, "decoded_bytes": total_bytes}


def recipe_safe_bounded_header_check(work_dir: Path) -> dict[str, Any]:
    """Demonstrate Pillow/GDAL header bomb rejection on oversized dimensions."""
    bomb_png = work_dir / "oversized_header.png"
    img = Image.fromarray(np.zeros((2500, 2500), dtype=np.uint8))
    img.save(bomb_png, compress_level=9)

    rejected = False
    try:
        safe_inspect_raster_bounds(bomb_png, max_pixels=4_000_000, max_decoded_bytes=16 * 1024 * 1024)
    except ValueError:
        rejected = True
    assert rejected

    # Also verify safe PNG stays well within bounds
    ok_png = work_dir / "safe_tile.png"
    Image.fromarray(np.zeros((256, 256), dtype=np.uint8)).save(ok_png)
    meta = safe_inspect_raster_bounds(ok_png, max_pixels=4_000_000, max_decoded_bytes=16 * 1024 * 1024)
    return {"bomb_file_bytes": bomb_png.stat().st_size, "bomb_rejected": rejected, "safe_meta": meta}


def recipe_fits_compressed_cube(work_dir: Path) -> dict[str, Any]:
    """Write a FITS compressed 3D int32 image cube using RICE_1 tile compression."""
    tt, yy, xx = np.mgrid[0:16, 0:64, 0:64]
    cube = (1000 + (xx * 2 + yy * 3 + tt * 5) % 200).astype(np.int32)

    raw_fits = work_dir / "cube_raw.fits"
    comp_fits = work_dir / "cube_rice1.fits"
    fits.PrimaryHDU(cube).writeto(raw_fits, overwrite=True)

    comp_hdu = fits.CompImageHDU(data=cube, compression_type="RICE_1", tile_shape=(1, 32, 32))
    fits.HDUList([fits.PrimaryHDU(), comp_hdu]).writeto(comp_fits, overwrite=True)

    with fits.open(comp_fits) as hdul:
        back = hdul[1].data
        assert np.array_equal(back, cube)
    raw_sz = raw_fits.stat().st_size
    comp_sz = comp_fits.stat().st_size
    return {"raw_fits_bytes": raw_sz, "rice_fits_bytes": comp_sz, "ratio": raw_sz / comp_sz, "exact": True}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        wd = Path(d)
        print("1. GeoTIFF f32 ZSTD+P3:", recipe_geotiff_float32_zstd_predictor3(wd))
        print("2. COG LERC_ZSTD:", recipe_cog_lerc_zstd(wd))
        print("3. Zarr v3 sharded:", recipe_zarr_v3_sharded_cube(wd))
        print("4. HDF5 Blosc2/Bshuf:", recipe_hdf5_blosc2_bitshuffle(wd))
        print("5. JPEG->JXL lossless:", recipe_jpeg_to_jxl_lossless_transcode())
        print("6. Bounded Header Check:", recipe_safe_bounded_header_check(wd))
        print("7. FITS RICE_1 Cube:", recipe_fits_compressed_cube(wd))
