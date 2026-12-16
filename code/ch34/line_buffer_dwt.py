"""Companion code for Chapter 34: Streaming FPGA line-buffer 2D CDF 5/3 DWT & memory footprint."""

from __future__ import annotations

import numpy as np


def _cdf53_1d_forward_int(vec: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Reversible integer CDF 5/3 forward lifting on a 1D vector with mirrored boundaries."""
    n = vec.shape[0]
    if n < 2:
        return vec.copy(), np.zeros(0, dtype=np.int64)
    even = vec[0::2].astype(np.int64).copy()
    odd = vec[1::2].astype(np.int64).copy()
    ne = even.shape[0]
    no = odd.shape[0]

    # Predict step: d[k] = odd[k] - floor((even[k] + even[k+1]) / 2)
    right = np.empty(no, dtype=np.int64)
    for k in range(no):
        right[k] = even[k + 1] if (k + 1) < ne else even[ne - 1]
    high = odd - ((even[:no] + right) >> 1)

    # Update step: s[k] = even[k] + floor((d[k-1] + d[k] + 2) / 4)
    low = np.empty(ne, dtype=np.int64)
    for k in range(ne):
        dl = high[k - 1] if k > 0 else high[0]
        dr = high[k] if k < no else high[no - 1]
        low[k] = even[k] + ((dl + dr + 2) >> 2)
    return low, high


def _pack_1d(low: np.ndarray, high: np.ndarray) -> np.ndarray:
    return np.concatenate([low, high])


def full_frame_cdf53_2d(img: np.ndarray) -> np.ndarray:
    """Reference full-frame 2D integer CDF 5/3 DWT storing the entire image in RAM."""
    h, w = img.shape
    horiz = np.empty((h, w), dtype=np.int64)
    for r in range(h):
        low, high = _cdf53_1d_forward_int(img[r])
        horiz[r] = _pack_1d(low, high)
    out = np.empty((h, w), dtype=np.int64)
    for c in range(w):
        low, high = _cdf53_1d_forward_int(horiz[:, c])
        out[:, c] = _pack_1d(low, high)
    return out


def streaming_linebuf_cdf53_2d(img: np.ndarray) -> tuple[np.ndarray, int]:
    """Streaming FPGA-style rolling line-buffer 2D CDF 5/3 DWT (zero full-frame DRAM buffer).

    Consumes input strictly one row at a time via a bounded 4-line SRAM buffer
    (storing only `cur_even`, `cur_odd`, `next_even`, and `prev_vh`) and emits
    finished (LL|LH) and (HL|HH) output rows immediately on arrival.
    Returns `(packed_subbands, peak_bram_lines)`.
    """
    h, w = img.shape
    if h < 2 or w < 2:
        raise ValueError("Input raster must be at least 2x2")
    ne_rows = (h + 1) // 2
    no_rows = h // 2
    ll_lh = np.empty((ne_rows, w), dtype=np.int64)
    hl_hh = np.empty((no_rows, w), dtype=np.int64)

    def horiz_row(r_idx: int) -> np.ndarray:
        low, high = _cdf53_1d_forward_int(img[r_idx])
        return _pack_1d(low, high)

    # Bounded SRAM line buffers (4 lines total)
    cur_even = horiz_row(0)
    cur_odd = horiz_row(1)
    prev_vh: np.ndarray | None = None
    peak_lines = 4

    for k in range(no_rows):
        has_next_even = (2 * k + 2) < h
        next_even = horiz_row(2 * k + 2) if has_next_even else cur_even

        # Vertical predict: d_k = odd_k - floor((cur_even + next_even) / 2)
        vh = cur_odd - ((cur_even + next_even) >> 1)
        hl_hh[k] = vh

        # Vertical update on cur_even: needs prev_vh (or mirrored vh at k==0) and vh
        dl = vh if prev_vh is None else prev_vh
        vl = cur_even + ((dl + vh + 2) >> 2)
        ll_lh[k] = vl

        # Advance rolling ring by 2 rows
        prev_vh = vh
        if has_next_even:
            cur_even = next_even
            if (2 * k + 3) < h:
                cur_odd = horiz_row(2 * k + 3)

    # If height is odd, emit trailing final even row using mirrored last vh
    if h % 2 == 1:
        assert prev_vh is not None
        ll_lh[no_rows] = cur_even + ((prev_vh + prev_vh + 2) >> 2)

    return np.vstack([ll_lh, hl_hh]), peak_lines


def line_buffer_memory_ratio(width: int, height: int, lines_buffered: int = 4, bytes_per_coeff: int = 4) -> dict[str, float]:
    """Compare rolling FPGA BRAM footprint against full-frame external DRAM frame buffer."""
    bram_bytes = float(lines_buffered * width * bytes_per_coeff)
    dram_bytes = float(height * width * bytes_per_coeff)
    return {
        "bram_kib": bram_bytes / 1024.0,
        "dram_mib": dram_bytes / (1024.0 * 1024.0),
        "reduction_factor": dram_bytes / bram_bytes,
    }


if __name__ == "__main__":
    rng = np.random.default_rng(34)
    for shape in [(64, 64), (65, 73)]:
        img = rng.integers(0, 4096, size=shape, dtype=np.int64)
        ref = full_frame_cdf53_2d(img)
        stream_out, peak_lines = streaming_linebuf_cdf53_2d(img)
        exact = bool(np.array_equal(ref, stream_out))
        assert exact
        print(f"Shape {shape}: bit-exact streaming 2D CDF 5/3 vs full-frame = {exact}, BRAM lines = {peak_lines}")

    mem_4k = line_buffer_memory_ratio(width=4096, height=4096, lines_buffered=4, bytes_per_coeff=4)
    mem_8k = line_buffer_memory_ratio(width=8192, height=8192, lines_buffered=4, bytes_per_coeff=4)
    print(f"4096x4096 4-line BRAM vs DRAM: {mem_4k}")
    print(f"8192x8192 4-line BRAM vs DRAM: {mem_8k}")
