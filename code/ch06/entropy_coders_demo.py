"""Chapter 6 companion demo: Canonical Huffman, Golomb-Rice, Range/Arithmetic, and rANS."""

from __future__ import annotations

import heapq
from collections import Counter


def canonical_huffman_codes(freqs: dict[str, int]) -> dict[str, str]:
    """Build canonical Huffman codes from symbol frequencies."""
    if len(freqs) == 1:
        only = next(iter(freqs))
        return {only: "0"}
    heap: list[tuple[int, int, object]] = []
    uid = 0
    for sym, w in sorted(freqs.items()):
        heapq.heappush(heap, (w, uid, sym))
        uid += 1
    while len(heap) > 1:
        w1, _, n1 = heapq.heappop(heap)
        w2, _, n2 = heapq.heappop(heap)
        heapq.heappush(heap, (w1 + w2, uid, (n1, n2)))
        uid += 1
    lengths: dict[str, int] = {}

    def walk(node: object, depth: int) -> None:
        if isinstance(node, str):
            lengths[node] = depth
        else:
            left, right = node  # type: ignore[misc]
            walk(left, depth + 1)
            walk(right, depth + 1)

    walk(heap[0][2], 0)
    ordered = sorted(lengths.items(), key=lambda kv: (kv[1], kv[0]))
    codes: dict[str, str] = {}
    code_val = 0
    prev_len = 0
    for sym, length in ordered:
        code_val <<= length - prev_len
        codes[sym] = format(code_val, f"0{length}b")
        code_val += 1
        prev_len = length
    return codes


def golomb_rice_encode_signed(values: list[int], k: int) -> str:
    """Zigzag-map signed integers and encode via Golomb-Rice with M = 2^k."""
    bits: list[str] = []
    mask = (1 << k) - 1
    for r in values:
        n = 2 * r if r >= 0 else -2 * r - 1
        q = n >> k
        rem = n & mask
        bits.append("1" * q + "0" + format(rem, f"0{k}b"))
    return "".join(bits)


def golomb_rice_decode_signed(bitstream: str, k: int, count: int) -> list[int]:
    """Decode `count` zigzag-mapped Golomb-Rice integers."""
    out: list[int] = []
    pos = 0
    for _ in range(count):
        q = 0
        while bitstream[pos] == "1":
            q += 1
            pos += 1
        pos += 1  # skip terminating '0'
        rem = int(bitstream[pos : pos + k], 2) if k > 0 else 0
        pos += k
        n = (q << k) + rem
        out.append(n >> 1 if (n & 1) == 0 else -((n + 1) >> 1))
    return out


def rans_encode(symbols: list[str], freq: dict[str, int], m_pow: int = 3) -> tuple[int, list[int]]:
    """Minimal byte-renormalized rANS encoder with M = 2^m_pow and L = 2^8."""
    m = 1 << m_pow
    assert sum(freq.values()) == m
    cum: dict[str, int] = {}
    acc = 0
    for s in sorted(freq):
        cum[s] = acc
        acc += freq[s]
    L = 1 << 8
    b = 1 << 8
    x = L
    out_bytes: list[int] = []
    for s in symbols:
        fs = freq[s]
        cs = cum[s]
        x_max = ((L >> m_pow) * b) * fs
        while x >= x_max:
            out_bytes.append(x & 0xFF)
            x >>= 8
        x = (x // fs) * m + cs + (x % fs)
    return x, out_bytes


def rans_decode(final_state: int, out_bytes: list[int], count: int, freq: dict[str, int], m_pow: int = 3) -> list[str]:
    """Decode `count` symbols in reverse (LIFO) order from rANS state."""
    m = 1 << m_pow
    cum: dict[str, int] = {}
    lookup: list[str] = []
    acc = 0
    for s in sorted(freq):
        cum[s] = acc
        lookup.extend([s] * freq[s])
        acc += freq[s]
    L = 1 << 8
    x = final_state
    buf = list(out_bytes)
    rev: list[str] = []
    for _ in range(count):
        r = x & (m - 1)
        s = lookup[r]
        fs = freq[s]
        cs = cum[s]
        x = fs * (x >> m_pow) + (r - cs)
        while x < L:
            x = (x << 8) | buf.pop()
        rev.append(s)
    return list(reversed(rev))


def arith_interval_abac() -> tuple[int, int]:
    """Trace integer arithmetic interval narrowing [L, L+R) for 'ABAC' in [0, 1024)."""
    freqs = {"A": (0, 4), "B": (4, 2), "C": (6, 2)}
    m = 8
    low, span = 0, 1024
    for sym in "ABAC":
        c_s, f_s = freqs[sym]
        low = low + (span * c_s) // m
        span = (span * f_s) // m
    return low, low + span


if __name__ == "__main__":
    msg = list("ABAC")
    codes = canonical_huffman_codes(Counter(msg))
    gr = golomb_rice_encode_signed([0, -1, 1, -2, 3], k=2)
    arith_lo, arith_hi = arith_interval_abac()
    st, bs = rans_encode(msg, {"A": 4, "B": 2, "C": 2}, m_pow=3)
    dec = rans_decode(st, bs, len(msg), {"A": 4, "B": 2, "C": 2}, m_pow=3)
    print("Huffman ABAC:", codes, "total bits:", sum(len(codes[c]) for c in msg))
    print("Golomb-Rice k=2 bits:", gr, "decoded:", golomb_rice_decode_signed(gr, 2, 5))
    print("Arithmetic ABAC interval:", f"[{arith_lo}, {arith_hi})")
    print("rANS state:", st, "bytes:", bs, "decoded:", "".join(dec))
