"""Chapter 20 companion demo: chunk amplification and Zarr v3 sharding layout."""

from __future__ import annotations

import math
import struct
import tempfile
from pathlib import Path

import numpy as np
import zarr


def chunk_amplification(
    array_shape: tuple[int, int, int],
    chunk_shape: tuple[int, int, int],
    query_shape: tuple[int, int, int],
    itemsize: int = 4,
) -> dict[str, float]:
    """Compute exact uncompressed chunk-read amplification for an axis-aligned slice."""
    chunks_touched = 1
    for c_dim, q_dim in zip(chunk_shape, query_shape, strict=True):
        chunks_touched *= math.ceil(q_dim / c_dim)
    chunk_bytes = math.prod(chunk_shape) * itemsize
    req_bytes = math.prod(query_shape) * itemsize
    read_bytes = chunks_touched * chunk_bytes
    return {
        "chunks_touched": float(chunks_touched),
        "req_bytes": float(req_bytes),
        "read_bytes": float(read_bytes),
        "read_amp": read_bytes / req_bytes,
    }


def zarr_v3_sharding_roundtrip(out_dir: Path) -> dict[str, int]:
    """Create a 32x32x32 float32 Zarr v3 array with 16^3 shards and 8^3 inner chunks."""
    arr = np.arange(32 * 32 * 32, dtype=np.float32).reshape(32, 32, 32)
    store_path = out_dir / "cube.zarr"
    shard_codec = zarr.codecs.ShardingCodec(
        chunk_shape=(8, 8, 8),
        codecs=[zarr.codecs.BytesCodec(), zarr.codecs.ZstdCodec(level=3)],
        index_location="end",
    )
    z = zarr.open_array(
        store_path,
        mode="w",
        shape=arr.shape,
        chunks=(16, 16, 16),
        dtype=arr.dtype,
        codecs=[shard_codec],
    )
    z[:] = arr
    assert np.array_equal(z[0, :, :], arr[0, :, :])
    assert np.array_equal(z[:, 5, 7], arr[:, 5, 7])

    shard_file = store_path / "c" / "0" / "0" / "0"
    raw = shard_file.read_bytes()
    # 2x2x2 = 8 inner chunks -> index is 8 * 16 bytes + 4-byte CRC32C = 132 bytes at end
    index_bytes = raw[-132:-4]
    offsets = [struct.unpack("<QQ", index_bytes[i : i + 16]) for i in range(0, len(index_bytes), 16)]
    return {
        "shard_file_bytes": len(raw),
        "inner_chunks_per_shard": len(offsets),
        "expected_index_bytes": 8 * 16 + 4,
        "first_inner_offset": offsets[0][0],
        "first_inner_nbytes": offsets[0][1],
    }


if __name__ == "__main__":
    slab = chunk_amplification((512, 512, 512), (1, 512, 512), (1, 512, 512))
    slab_t = chunk_amplification((512, 512, 512), (1, 512, 512), (512, 1, 1))
    cubic_xy = chunk_amplification((512, 512, 512), (64, 64, 64), (1, 512, 512))
    cubic_t = chunk_amplification((512, 512, 512), (64, 64, 64), (512, 1, 1))
    print("Slab XY:", slab, "\nSlab T:", slab_t)
    print("Cubic XY:", cubic_xy, "\nCubic T:", cubic_t)
    with tempfile.TemporaryDirectory() as td:
        print("Zarr v3 shard stats:", zarr_v3_sharding_roundtrip(Path(td)))
