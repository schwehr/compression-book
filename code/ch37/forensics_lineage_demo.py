"""Chapter 37 companion script: EXIF/XMP/GeoTIFF provenance and blind lossy forensics."""

from __future__ import annotations

import io
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import imagecodecs
import numpy as np
from osgeo import gdal, osr
from PIL import ExifTags, Image

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from bench.probes.forensics import (  # noqa: E402
    detect_double_jpeg,
    detect_mantissa_truncation,
    detect_quantization_comb,
    estimate_jpeg_quality,
    extract_jpeg_qtables,
)

gdal.UseExceptions()

_XMP_HEADER = b"http://ns.adobe.com/xap/1.0/\x00"


def make_textured_rgb(size: int = 256, seed: int = 12345) -> np.ndarray:
    """Create deterministic rich-AC RGB uint8 image for DCT forensic analysis."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size]
    base = np.clip(
        128.0
        + 45.0 * np.sin(xx / 4.0) * np.cos(yy / 5.0)
        + 25.0 * np.sin((xx + yy) / 3.0)
        + rng.normal(0.0, 8.0, size=(size, size)),
        0,
        255,
    ).astype(np.uint8)
    return np.stack([base, np.roll(base, 3, axis=1), np.roll(base, 5, axis=0)], axis=-1)


def make_synthetic_dem(size: int = 256, seed: int = 559677208) -> np.ndarray:
    """Create continuous float32 terrain surface free of prior quantization combs."""
    rng = np.random.default_rng(seed)
    grad = np.linspace(0.0, 50.0, size * size, dtype=np.float32).reshape(size, size)
    noise = rng.normal(0.0, 0.2, size=(size, size)).astype(np.float32)
    return grad + noise


def round_mantissa_bits(arr: np.ndarray, keep_mantissa_bits: int) -> np.ndarray:
    """Simulate BitRound / DISCARD_LSB by zeroing the lowest (23 - keep_bits) float32 bits."""
    if arr.dtype != np.float32:
        raise TypeError(f"Expected float32 array, got {arr.dtype}")
    if not (0 <= keep_mantissa_bits <= 23):
        raise ValueError("keep_mantissa_bits must be in 0..23 for float32")
    drop = 23 - keep_mantissa_bits
    mask = np.uint32(~((1 << drop) - 1) & 0xFFFFFFFF)
    return (arr.view(np.uint32) & mask).view(np.float32)


def inject_xmp_app1(jpeg_bytes: bytes, xmp_xml: str) -> bytes:
    """Insert an APP1 XMP metadata segment immediately after JPEG SOI (0xFFD8)."""
    if jpeg_bytes[:2] != b"\xff\xd8":
        raise ValueError("Expected JPEG SOI marker")
    payload = _XMP_HEADER + xmp_xml.encode("utf-8")
    seg_len = len(payload) + 2
    if seg_len > 65535:
        raise ValueError("XMP segment exceeds APP1 64 KiB limit")
    app1 = b"\xff\xe1" + struct.pack(">H", seg_len) + payload
    return jpeg_bytes[:2] + app1 + jpeg_bytes[2:]


def extract_jpeg_provenance(jpeg_bytes: bytes) -> dict[str, Any]:
    """Parse JPEG EXIF tags and embedded APP1 XMP packet into structured lineage metadata."""
    exif_dict: dict[str, Any] = {}
    with Image.open(io.BytesIO(jpeg_bytes)) as im:
        exif = im.getexif()
        for tag_id, val in exif.items():
            name = ExifTags.TAGS.get(tag_id, str(tag_id))
            exif_dict[name] = str(val)

    xmp_fields: dict[str, str] = {}
    idx = 2
    n = len(jpeg_bytes)
    while idx + 4 <= n:
        if jpeg_bytes[idx] != 0xFF:
            idx += 1
            continue
        marker = jpeg_bytes[idx + 1]
        if marker in (0xD8, 0xD9, 0x00) or (0xD0 <= marker <= 0xD7):
            idx += 2
            continue
        if marker == 0xDA:  # SOS
            break
        seg_len = struct.unpack(">H", jpeg_bytes[idx + 2 : idx + 4])[0]
        body = jpeg_bytes[idx + 4 : idx + 2 + seg_len]
        if marker == 0xE1 and body.startswith(_XMP_HEADER):
            xml_text = body[len(_XMP_HEADER) :].decode("utf-8", errors="replace").strip()
            root = ET.fromstring(xml_text)
            for elem in root.iter():
                tag_short = re.sub(r"^\{[^}]+\}", "", elem.tag)
                if elem.text and elem.text.strip():
                    xmp_fields[tag_short] = elem.text.strip()
        idx += 2 + seg_len

    return {"exif": exif_dict, "xmp": xmp_fields}


def build_geotiff_with_lineage(dem: np.ndarray, vsimem_path: str = "/vsimem/ch37_lineage.tif") -> dict[str, Any]:
    """Write a ZSTD GeoTIFF with EPSG:4326 CRS, TIFFTAG_SOFTWARE, and HISTORY, then inspect it."""
    h, w = dem.shape
    drv = gdal.GetDriverByName("GTiff")
    ds = drv.Create(vsimem_path, w, h, 1, gdal.GDT_Float32, options=["COMPRESS=ZSTD", "PREDICTOR=3"])
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(4326)
    ds.SetProjection(srs.ExportToWkt())
    ds.SetGeoTransform((-122.5, 0.001, 0.0, 37.8, 0.0, -0.001))
    ds.SetMetadataItem("TIFFTAG_SOFTWARE", "GDAL 3.13.2 / ch37-lineage")
    ds.SetMetadataItem("HISTORY", "ingest=raw_sensor -> deflate_qc -> zstd_pred3_archive")
    ds.SetMetadataItem("PROVENANCE_PIPELINE", "step1:cal; step2:orthorectify; step3:compress=ZSTD")
    ds.GetRasterBand(1).WriteArray(dem)
    ds = None

    rds = gdal.Open(vsimem_path)
    meta = dict(rds.GetMetadata())
    img_struct = dict(rds.GetMetadata("IMAGE_STRUCTURE"))
    out_srs = osr.SpatialReference(wkt=rds.GetProjection())
    epsg = out_srs.GetAuthorityCode(None)
    rds = None
    gdal.Unlink(vsimem_path)
    return {
        "epsg": epsg,
        "compression": img_struct.get("COMPRESSION"),
        "metadata": meta,
    }


def run_forensic_suite() -> dict[str, Any]:
    """Run all five Chapter 37 lineage and blind forensic detectors end-to-end."""
    rgb = make_textured_rgb(256)

    # 1. Single vs. Double JPEG
    b_single = io.BytesIO()
    Image.fromarray(rgb).save(b_single, format="JPEG", quality=90)
    single_jpg = b_single.getvalue()
    qt_single = extract_jpeg_qtables(single_jpg)

    b_q65 = io.BytesIO()
    Image.fromarray(rgb).save(b_q65, format="JPEG", quality=65)
    b_double = io.BytesIO()
    with Image.open(io.BytesIO(b_q65.getvalue())) as im65:
        im65.save(b_double, format="JPEG", quality=95)
    double_jpg = b_double.getvalue()
    qt_double = extract_jpeg_qtables(double_jpg)

    with Image.open(io.BytesIO(single_jpg)) as im_s:
        single_arr = np.asarray(im_s)
    with Image.open(io.BytesIO(double_jpg)) as im_d:
        double_arr = np.asarray(im_d)

    res_single = detect_double_jpeg(single_arr, header_luma_qtable=qt_single["qtables"][0])
    res_double = detect_double_jpeg(double_arr, header_luma_qtable=qt_double["qtables"][0])

    # 2. LERC per-block quantization comb
    dem = make_synthetic_dem(256)
    lerc_bytes = imagecodecs.lerc_encode(dem, level=0.25)
    dem_lerc = imagecodecs.lerc_decode(lerc_bytes)
    comb_raw = detect_quantization_comb(dem)
    comb_lerc = detect_quantization_comb(dem_lerc)

    # 3. Float32 mantissa truncation (BitRound keeping 10 bits -> 13 trailing zero bits)
    dem_br10 = round_mantissa_bits(dem, keep_mantissa_bits=10)
    mant_raw = detect_mantissa_truncation(dem)
    mant_br10 = detect_mantissa_truncation(dem_br10)

    # 4. EXIF + XMP provenance packet extraction
    exif = Image.Exif()
    exif[0x0131] = "compression-book-ch37/1.0"
    exif[0x010E] = "Synthetic calibration tile with explicit EXIF+XMP lineage"
    b_prov = io.BytesIO()
    Image.fromarray(rgb).save(b_prov, format="JPEG", quality=92, exif=exif.tobytes())
    xmp_xml = (
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description xmlns:xmp="http://ns.adobe.com/xap/1.0/" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">'
        "<xmp:CreatorTool>ch37_forensics_pipeline</xmp:CreatorTool>"
        "<dc:creator>compression-bench</dc:creator>"
        "</rdf:Description></rdf:RDF></x:xmpmeta>"
    )
    prov_jpg = inject_xmp_app1(b_prov.getvalue(), xmp_xml)
    jpeg_prov = extract_jpeg_provenance(prov_jpg)

    # 5. GeoTIFF GDAL provenance extraction
    geotiff_prov = build_geotiff_with_lineage(dem[:64, :64])

    return {
        "single_q": estimate_jpeg_quality(qt_single["qtables"][0]),
        "double_header_q": estimate_jpeg_quality(qt_double["qtables"][0]),
        "single_double_check": res_single,
        "double_check": res_double,
        "comb_raw": comb_raw,
        "comb_lerc": comb_lerc,
        "mant_raw": mant_raw,
        "mant_br10": mant_br10,
        "jpeg_provenance": jpeg_prov,
        "geotiff_provenance": geotiff_prov,
    }


def main() -> None:
    res = run_forensic_suite()
    print(
        f"JPEG header Q: single={res['single_q']}, double_final={res['double_header_q']} | "
        f"periodicity: single={res['single_double_check']['periodicity_score']:.2f}, "
        f"double={res['double_check']['periodicity_score']:.2f} "
        f"(detected={res['double_check']['is_double_compressed']})"
    )
    print(
        f"LERC comb: raw={res['comb_raw']['comb_detected']} vs "
        f"lerc={res['comb_lerc']['comb_detected']} (mode={res['comb_lerc']['mode']}, "
        f"step={res['comb_lerc']['estimated_step']:.3f}, aligned={res['comb_lerc']['aligned_fraction']:.4f})"
    )
    print(
        f"Mantissa BitRound(10): raw_trunc={res['mant_raw']['truncated']} vs "
        f"br10_trunc={res['mant_br10']['truncated']} "
        f"(kept={res['mant_br10']['detected_kept_mantissa_bits']}, "
        f"min_tz={res['mant_br10']['trailing_zero_bits_min']})"
    )
    print("JPEG EXIF+XMP provenance:", res["jpeg_provenance"])
    print("GeoTIFF GDAL provenance:", res["geotiff_provenance"])


if __name__ == "__main__":
    main()
