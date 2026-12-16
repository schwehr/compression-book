"""Cross-language reproducible compression micro-benchmarks (REQ-BENCH-13)."""

from __future__ import annotations

import inspect
import json
import os
import platform
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class LangCompareResult:
    """One row of `lang_comparison.parquet` matching PLAN.md §5.3 schema."""

    dataset_id: str
    algorithm: str
    language: str
    library: str
    version: str
    simd_or_asm: str
    encode_mb_s: float
    decode_mb_s: float
    peak_rss_mb: float
    binary_kb: float
    memory_safe: bool

    def to_dict(self) -> dict[str, Any]:
        """Return dict representation for DataFrame / Parquet export."""
        return asdict(self)


def _has_avx2() -> bool:
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        return "avx2" in cpuinfo.read_text(encoding="utf-8", errors="ignore")
    return False


def _tool_version(cmd: list[str]) -> str:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=5)
        out = (proc.stdout or proc.stderr).strip().splitlines()
        return out[0].strip() if out else "unknown"
    except Exception:
        return "unknown"


# ---------------------------------------------------------------------------
# Algorithm 1: Identical QOI-style RGB24 kernel (C, C++, Rust, Go, Python)
# ---------------------------------------------------------------------------

def _py_qoi_encode(rgb: bytes) -> bytes:
    n = len(rgb)
    out = bytearray()
    index = [0] * 64  # packed 0xRRGGBB
    pr, pg, pb = 0, 0, 0
    run = 0
    for i in range(0, n, 3):
        r, g, b = rgb[i], rgb[i + 1], rgb[i + 2]
        if r == pr and g == pg and b == pb:
            run += 1
            if run == 62 or i + 3 >= n:
                out.append(0xC0 | (run - 1))
                run = 0
            continue
        if run > 0:
            out.append(0xC0 | (run - 1))
            run = 0
        h = (r * 3 + g * 5 + b * 7 + 255 * 11) & 63
        px = (r << 16) | (g << 8) | b
        if index[h] == px:
            out.append(h)
        else:
            index[h] = px
            dr = (r - pr) & 0xFF
            dg = (g - pg) & 0xFF
            db = (b - pb) & 0xFF
            if dr >= 128:
                dr -= 256
            if dg >= 128:
                dg -= 256
            if db >= 128:
                db -= 256
            if -2 <= dr <= 1 and -2 <= dg <= 1 and -2 <= db <= 1:
                out.append(0x40 | ((dr + 2) << 4) | ((dg + 2) << 2) | (db + 2))
            else:
                dr_dg = dr - dg
                db_dg = db - dg
                if -32 <= dg <= 31 and -8 <= dr_dg <= 7 and -8 <= db_dg <= 7:
                    out.append(0x80 | (dg + 32))
                    out.append(((dr_dg + 8) << 4) | (db_dg + 8))
                else:
                    out.append(0xFE)
                    out.append(r)
                    out.append(g)
                    out.append(b)
        pr, pg, pb = r, g, b
    return bytes(out)


def _py_qoi_decode(enc: bytes, n_bytes: int) -> bytes:
    out = bytearray(n_bytes)
    index = [0] * 64
    r, g, b = 0, 0, 0
    pos = 0
    ei = 0
    elen = len(enc)
    while pos < n_bytes and ei < elen:
        tag = enc[ei]
        ei += 1
        if tag == 0xFE:
            r, g, b = enc[ei], enc[ei + 1], enc[ei + 2]
            ei += 3
        elif (tag & 0xC0) == 0x00:
            px = index[tag]
            r = (px >> 16) & 0xFF
            g = (px >> 8) & 0xFF
            b = px & 0xFF
        elif (tag & 0xC0) == 0x40:
            r = (r + ((tag >> 4) & 3) - 2) & 0xFF
            g = (g + ((tag >> 2) & 3) - 2) & 0xFF
            b = (b + (tag & 3) - 2) & 0xFF
        elif (tag & 0xC0) == 0x80:
            dg = (tag & 0x3F) - 32
            b2 = enc[ei]
            ei += 1
            r = (r + dg + ((b2 >> 4) & 0x0F) - 8) & 0xFF
            g = (g + dg) & 0xFF
            b = (b + dg + (b2 & 0x0F) - 8) & 0xFF
        else:
            run = (tag & 0x3F) + 1
            for _ in range(run):
                out[pos] = r
                out[pos + 1] = g
                out[pos + 2] = b
                pos += 3
            continue
        index[(r * 3 + g * 5 + b * 7 + 255 * 11) & 63] = (r << 16) | (g << 8) | b
        out[pos] = r
        out[pos + 1] = g
        out[pos + 2] = b
        pos += 3
    return bytes(out)


# ---------------------------------------------------------------------------
# Algorithm 2: Identical Byte-Delta + RLE kernel (C, C+AVX2, C++, Rust, Go, Python, Wasm)
# ---------------------------------------------------------------------------

def _py_rle_delta_encode(src: bytes) -> bytes:
    n = len(src)
    if n == 0:
        return b""
    deltas = bytearray(n)
    prev = 0
    for i, v in enumerate(src):
        deltas[i] = (v - prev) & 0xFF
        prev = v
    out = bytearray()
    i = 0
    while i < n:
        if i + 1 < n and deltas[i] == deltas[i + 1]:
            val = deltas[i]
            run = 2
            while i + run < n and run < 129 and deltas[i + run] == val:
                run += 1
            out.append(128 + run - 2)
            out.append(val)
            i += run
        else:
            lit_start = i
            lit_len = 1
            i += 1
            while i < n and lit_len < 128:
                if i + 1 < n and deltas[i] == deltas[i + 1]:
                    break
                lit_len += 1
                i += 1
            out.append(lit_len - 1)
            out.extend(deltas[lit_start : lit_start + lit_len])
    return bytes(out)


def _py_rle_delta_decode(enc: bytes, n_bytes: int) -> bytes:
    out = bytearray(n_bytes)
    pos = 0
    ei = 0
    elen = len(enc)
    acc = 0
    while ei < elen and pos < n_bytes:
        tag = enc[ei]
        ei += 1
        if tag >= 128:
            run = tag - 128 + 2
            d = enc[ei]
            ei += 1
            for _ in range(run):
                acc = (acc + d) & 0xFF
                out[pos] = acc
                pos += 1
        else:
            lit = tag + 1
            for _ in range(lit):
                acc = (acc + enc[ei]) & 0xFF
                out[pos] = acc
                pos += 1
                ei += 1
    return bytes(out)


# ---------------------------------------------------------------------------
# Native C / C++ / Rust / Go source templates
# ---------------------------------------------------------------------------

_C_SOURCE = r"""
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <time.h>
#ifdef USE_AVX2
#include <immintrin.h>
#endif

static double now_s(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9;
}

static double peak_rss_mb(void) {
    FILE* f = fopen("/proc/self/status", "r");
    if (f) {
        char line[256];
        while (fgets(line, sizeof(line), f)) {
            unsigned long kb = 0;
            if (sscanf(line, "VmHWM: %lu kB", &kb) == 1) {
                fclose(f);
                return (double)kb / 1024.0;
            }
        }
        fclose(f);
    }
    struct rusage ru;
    getrusage(RUSAGE_SELF, &ru);
    return (double)ru.ru_maxrss / 1024.0;
}

static size_t qoi_encode(const uint8_t* rgb, size_t n, uint8_t* out) {
    uint32_t index[64] = {0};
    uint8_t pr = 0, pg = 0, pb = 0;
    size_t run = 0, op = 0;
    for (size_t i = 0; i < n; i += 3) {
        uint8_t r = rgb[i], g = rgb[i + 1], b = rgb[i + 2];
        if (r == pr && g == pg && b == pb) {
            run++;
            if (run == 62 || i + 3 >= n) {
                out[op++] = (uint8_t)(0xC0u | (run - 1));
                run = 0;
            }
            continue;
        }
        if (run > 0) {
            out[op++] = (uint8_t)(0xC0u | (run - 1));
            run = 0;
        }
        uint32_t h = (r * 3u + g * 5u + b * 7u + 255u * 11u) & 63u;
        uint32_t px = ((uint32_t)r << 16) | ((uint32_t)g << 8) | (uint32_t)b;
        if (index[h] == px) {
            out[op++] = (uint8_t)h;
        } else {
            index[h] = px;
            int8_t dr = (int8_t)(r - pr), dg = (int8_t)(g - pg), db = (int8_t)(b - pb);
            if (dr >= -2 && dr <= 1 && dg >= -2 && dg <= 1 && db >= -2 && db <= 1) {
                out[op++] = (uint8_t)(0x40 | ((dr + 2) << 4) | ((dg + 2) << 2) | (db + 2));
            } else {
                int dr_dg = dr - dg, db_dg = db - dg;
                if (dg >= -32 && dg <= 31 && dr_dg >= -8 && dr_dg <= 7 && db_dg >= -8 && db_dg <= 7) {
                    out[op++] = (uint8_t)(0x80 | (dg + 32));
                    out[op++] = (uint8_t)(((dr_dg + 8) << 4) | (db_dg + 8));
                } else {
                    out[op++] = 0xFE;
                    out[op++] = r; out[op++] = g; out[op++] = b;
                }
            }
        }
        pr = r; pg = g; pb = b;
    }
    return op;
}

static size_t qoi_decode(const uint8_t* enc, size_t elen, uint8_t* out, size_t n) {
    uint32_t index[64] = {0};
    uint8_t r = 0, g = 0, b = 0;
    size_t pos = 0, ei = 0;
    while (pos < n && ei < elen) {
        uint8_t tag = enc[ei++];
        if (tag == 0xFE) {
            r = enc[ei++]; g = enc[ei++]; b = enc[ei++];
        } else if ((tag & 0xC0u) == 0x00u) {
            uint32_t px = index[tag];
            r = (uint8_t)(px >> 16); g = (uint8_t)(px >> 8); b = (uint8_t)px;
        } else if ((tag & 0xC0u) == 0x40u) {
            r = (uint8_t)(r + ((tag >> 4) & 3) - 2);
            g = (uint8_t)(g + ((tag >> 2) & 3) - 2);
            b = (uint8_t)(b + (tag & 3) - 2);
        } else if ((tag & 0xC0u) == 0x80u) {
            int dg = (tag & 0x3F) - 32;
            uint8_t b2 = enc[ei++];
            r = (uint8_t)(r + dg + ((b2 >> 4) & 0x0F) - 8);
            g = (uint8_t)(g + dg);
            b = (uint8_t)(b + dg + (b2 & 0x0F) - 8);
        } else {
            size_t run = (size_t)(tag & 0x3F) + 1;
            for (size_t k = 0; k < run; ++k) {
                out[pos++] = r; out[pos++] = g; out[pos++] = b;
            }
            continue;
        }
        index[(r * 3u + g * 5u + b * 7u + 255u * 11u) & 63u] = ((uint32_t)r << 16) | ((uint32_t)g << 8) | b;
        out[pos++] = r; out[pos++] = g; out[pos++] = b;
    }
    return pos;
}

static size_t rle_delta_encode(const uint8_t* src, size_t n, uint8_t* deltas, uint8_t* out) {
    if (n == 0) return 0;
#ifdef USE_AVX2
    deltas[0] = src[0];
    size_t k = 1;
    for (; k + 32 <= n; k += 32) {
        __m256i cur = _mm256_loadu_si256((const __m256i*)(src + k));
        __m256i prv = _mm256_loadu_si256((const __m256i*)(src + k - 1));
        __m256i d = _mm256_sub_epi8(cur, prv);
        _mm256_storeu_si256((__m256i*)(deltas + k), d);
    }
    for (; k < n; ++k) deltas[k] = (uint8_t)(src[k] - src[k - 1]);
#else
    uint8_t prev = 0;
    for (size_t k = 0; k < n; ++k) {
        deltas[k] = (uint8_t)(src[k] - prev);
        prev = src[k];
    }
#endif
    size_t op = 0, i = 0;
    while (i < n) {
        if (i + 1 < n && deltas[i] == deltas[i + 1]) {
            uint8_t val = deltas[i];
            size_t run = 2;
            while (i + run < n && run < 129 && deltas[i + run] == val) run++;
            out[op++] = (uint8_t)(128 + run - 2);
            out[op++] = val;
            i += run;
        } else {
            size_t start = i, lit = 1;
            i++;
            while (i < n && lit < 128) {
                if (i + 1 < n && deltas[i] == deltas[i + 1]) break;
                lit++; i++;
            }
            out[op++] = (uint8_t)(lit - 1);
            memcpy(out + op, deltas + start, lit);
            op += lit;
        }
    }
    return op;
}

static size_t rle_delta_decode(const uint8_t* enc, size_t elen, uint8_t* out, size_t n) {
    size_t pos = 0, ei = 0;
    uint8_t acc = 0;
    while (ei < elen && pos < n) {
        uint8_t tag = enc[ei++];
        if (tag >= 128) {
            size_t run = (size_t)(tag - 128) + 2;
            uint8_t d = enc[ei++];
            for (size_t k = 0; k < run; ++k) { acc = (uint8_t)(acc + d); out[pos++] = acc; }
        } else {
            size_t lit = (size_t)tag + 1;
            for (size_t k = 0; k < lit; ++k) { acc = (uint8_t)(acc + enc[ei++]); out[pos++] = acc; }
        }
    }
    return pos;
}

int main(int argc, char** argv) {
    if (argc < 4) return 2;
    const char* alg = argv[1];
    const char* path = argv[2];
    int repeats = atoi(argv[3]);
    if (repeats < 1) repeats = 1;

    FILE* f = fopen(path, "rb");
    if (!f) return 3;
    fseek(f, 0, SEEK_END);
    size_t n = (size_t)ftell(f);
    fseek(f, 0, SEEK_SET);
    uint8_t* src = (uint8_t*)malloc(n);
    if (fread(src, 1, n, f) != n) { fclose(f); free(src); return 4; }
    fclose(f);

    uint8_t* enc = (uint8_t*)malloc(n * 2 + 1024);
    uint8_t* dec = (uint8_t*)malloc(n);
    uint8_t* tmp = (uint8_t*)malloc(n);
    size_t enc_len = 0;

    int is_qoi = (strcmp(alg, "qoi_like") == 0);
    enc_len = is_qoi ? qoi_encode(src, n, enc) : rle_delta_encode(src, n, tmp, enc);

    double t0 = now_s();
    for (int r = 0; r < repeats; ++r) {
        enc_len = is_qoi ? qoi_encode(src, n, enc) : rle_delta_encode(src, n, tmp, enc);
    }
    double enc_s = (now_s() - t0) / repeats;

    size_t dec_len = 0;
    t0 = now_s();
    for (int r = 0; r < repeats; ++r) {
        dec_len = is_qoi ? qoi_decode(enc, enc_len, dec, n) : rle_delta_decode(enc, enc_len, dec, n);
    }
    double dec_s = (now_s() - t0) / repeats;

    int ok = (dec_len == n) && (memcmp(src, dec, n) == 0);
    double mb = (double)n / 1e6;
    printf("{\"compressed_bytes\":%zu,\"encode_mb_s\":%.4f,\"decode_mb_s\":%.4f,\"peak_rss_mb\":%.4f,\"roundtrip_ok\":%s}\n",
           enc_len, mb / (enc_s > 1e-12 ? enc_s : 1e-12), mb / (dec_s > 1e-12 ? dec_s : 1e-12),
           peak_rss_mb(), ok ? "true" : "false");

    free(src); free(enc); free(dec); free(tmp);
    return ok ? 0 : 5;
}
"""

_CPP_SOURCE = r"""
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <sys/resource.h>
#include <vector>

static double peak_rss_mb() {
    std::ifstream st("/proc/self/status");
    std::string line;
    while (std::getline(st, line)) {
        if (line.rfind("VmHWM:", 0) == 0) {
            std::istringstream iss(line.substr(6));
            double kb = 0.0;
            if (iss >> kb) return kb / 1024.0;
        }
    }
    struct rusage ru{};
    getrusage(RUSAGE_SELF, &ru);
    return double(ru.ru_maxrss) / 1024.0;
}

static size_t qoi_encode(const uint8_t* rgb, size_t n, uint8_t* out) {
    uint32_t index[64] = {0};
    uint8_t pr = 0, pg = 0, pb = 0;
    size_t run = 0, op = 0;
    for (size_t i = 0; i < n; i += 3) {
        uint8_t r = rgb[i], g = rgb[i + 1], b = rgb[i + 2];
        if (r == pr && g == pg && b == pb) {
            run++;
            if (run == 62 || i + 3 >= n) { out[op++] = static_cast<uint8_t>(0xC0u | (run - 1)); run = 0; }
            continue;
        }
        if (run > 0) { out[op++] = static_cast<uint8_t>(0xC0u | (run - 1)); run = 0; }
        uint32_t h = (r * 3u + g * 5u + b * 7u + 255u * 11u) & 63u;
        uint32_t px = (uint32_t(r) << 16) | (uint32_t(g) << 8) | uint32_t(b);
        if (index[h] == px) {
            out[op++] = static_cast<uint8_t>(h);
        } else {
            index[h] = px;
            int8_t dr = static_cast<int8_t>(r - pr), dg = static_cast<int8_t>(g - pg), db = static_cast<int8_t>(b - pb);
            if (dr >= -2 && dr <= 1 && dg >= -2 && dg <= 1 && db >= -2 && db <= 1) {
                out[op++] = static_cast<uint8_t>(0x40 | ((dr + 2) << 4) | ((dg + 2) << 2) | (db + 2));
            } else {
                int dr_dg = dr - dg, db_dg = db - dg;
                if (dg >= -32 && dg <= 31 && dr_dg >= -8 && dr_dg <= 7 && db_dg >= -8 && db_dg <= 7) {
                    out[op++] = static_cast<uint8_t>(0x80 | (dg + 32));
                    out[op++] = static_cast<uint8_t>(((dr_dg + 8) << 4) | (db_dg + 8));
                } else {
                    out[op++] = 0xFE; out[op++] = r; out[op++] = g; out[op++] = b;
                }
            }
        }
        pr = r; pg = g; pb = b;
    }
    return op;
}

static size_t qoi_decode(const uint8_t* enc, size_t elen, uint8_t* out, size_t n) {
    uint32_t index[64] = {0};
    uint8_t r = 0, g = 0, b = 0;
    size_t pos = 0, ei = 0;
    while (pos < n && ei < elen) {
        uint8_t tag = enc[ei++];
        if (tag == 0xFE) {
            r = enc[ei++]; g = enc[ei++]; b = enc[ei++];
        } else if ((tag & 0xC0u) == 0x00u) {
            uint32_t px = index[tag];
            r = static_cast<uint8_t>(px >> 16); g = static_cast<uint8_t>(px >> 8); b = static_cast<uint8_t>(px);
        } else if ((tag & 0xC0u) == 0x40u) {
            r = static_cast<uint8_t>(r + ((tag >> 4) & 3) - 2);
            g = static_cast<uint8_t>(g + ((tag >> 2) & 3) - 2);
            b = static_cast<uint8_t>(b + (tag & 3) - 2);
        } else if ((tag & 0xC0u) == 0x80u) {
            int dg = (tag & 0x3F) - 32;
            uint8_t b2 = enc[ei++];
            r = static_cast<uint8_t>(r + dg + ((b2 >> 4) & 0x0F) - 8);
            g = static_cast<uint8_t>(g + dg);
            b = static_cast<uint8_t>(b + dg + (b2 & 0x0F) - 8);
        } else {
            size_t run = size_t(tag & 0x3F) + 1;
            for (size_t k = 0; k < run; ++k) { out[pos++] = r; out[pos++] = g; out[pos++] = b; }
            continue;
        }
        index[(r * 3u + g * 5u + b * 7u + 255u * 11u) & 63u] = (uint32_t(r) << 16) | (uint32_t(g) << 8) | b;
        out[pos++] = r; out[pos++] = g; out[pos++] = b;
    }
    return pos;
}

static size_t rle_delta_encode(const uint8_t* src, size_t n, std::vector<uint8_t>& deltas, uint8_t* out) {
    uint8_t prev = 0;
    for (size_t k = 0; k < n; ++k) { deltas[k] = static_cast<uint8_t>(src[k] - prev); prev = src[k]; }
    size_t op = 0, i = 0;
    while (i < n) {
        if (i + 1 < n && deltas[i] == deltas[i + 1]) {
            uint8_t val = deltas[i];
            size_t run = 2;
            while (i + run < n && run < 129 && deltas[i + run] == val) run++;
            out[op++] = static_cast<uint8_t>(128 + run - 2);
            out[op++] = val;
            i += run;
        } else {
            size_t start = i, lit = 1;
            i++;
            while (i < n && lit < 128) {
                if (i + 1 < n && deltas[i] == deltas[i + 1]) break;
                lit++; i++;
            }
            out[op++] = static_cast<uint8_t>(lit - 1);
            std::memcpy(out + op, deltas.data() + start, lit);
            op += lit;
        }
    }
    return op;
}

static size_t rle_delta_decode(const uint8_t* enc, size_t elen, uint8_t* out, size_t n) {
    size_t pos = 0, ei = 0;
    uint8_t acc = 0;
    while (ei < elen && pos < n) {
        uint8_t tag = enc[ei++];
        if (tag >= 128) {
            size_t run = size_t(tag - 128) + 2;
            uint8_t d = enc[ei++];
            for (size_t k = 0; k < run; ++k) { acc = static_cast<uint8_t>(acc + d); out[pos++] = acc; }
        } else {
            size_t lit = size_t(tag) + 1;
            for (size_t k = 0; k < lit; ++k) { acc = static_cast<uint8_t>(acc + enc[ei++]); out[pos++] = acc; }
        }
    }
    return pos;
}

int main(int argc, char** argv) {
    if (argc < 4) return 2;
    std::string alg = argv[1];
    std::ifstream ifs(argv[2], std::ios::binary | std::ios::ate);
    if (!ifs) return 3;
    size_t n = static_cast<size_t>(ifs.tellg());
    ifs.seekg(0);
    std::vector<uint8_t> src(n);
    ifs.read(reinterpret_cast<char*>(src.data()), static_cast<std::streamsize>(n));
    int repeats = std::max(1, std::atoi(argv[3]));

    std::vector<uint8_t> enc(n * 2 + 1024), dec(n), tmp(n);
    bool is_qoi = (alg == "qoi_like");
    size_t enc_len = is_qoi ? qoi_encode(src.data(), n, enc.data()) : rle_delta_encode(src.data(), n, tmp, enc.data());

    auto t0 = std::chrono::steady_clock::now();
    for (int r = 0; r < repeats; ++r) {
        enc_len = is_qoi ? qoi_encode(src.data(), n, enc.data()) : rle_delta_encode(src.data(), n, tmp, enc.data());
    }
    double enc_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() / repeats;

    size_t dec_len = 0;
    t0 = std::chrono::steady_clock::now();
    for (int r = 0; r < repeats; ++r) {
        dec_len = is_qoi ? qoi_decode(enc.data(), enc_len, dec.data(), n) : rle_delta_decode(enc.data(), enc_len, dec.data(), n);
    }
    double dec_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() / repeats;

    bool ok = (dec_len == n) && (src == dec);
    double mb = double(n) / 1e6;
    std::printf("{\"compressed_bytes\":%zu,\"encode_mb_s\":%.4f,\"decode_mb_s\":%.4f,\"peak_rss_mb\":%.4f,\"roundtrip_ok\":%s}\n",
                enc_len, mb / std::max(enc_s, 1e-12), mb / std::max(dec_s, 1e-12),
                peak_rss_mb(), ok ? "true" : "false");
    return ok ? 0 : 5;
}
"""

_RUST_SOURCE = r"""
use std::env;
use std::fs;
use std::time::Instant;

fn qoi_encode(rgb: &[u8], out: &mut Vec<u8>) {
    out.clear();
    let mut index = [0u32; 64];
    let (mut pr, mut pg, mut pb) = (0u8, 0u8, 0u8);
    let mut run: u8 = 0;
    let n = rgb.len();
    let mut i = 0;
    while i < n {
        let (r, g, b) = (rgb[i], rgb[i + 1], rgb[i + 2]);
        if r == pr && g == pg && b == pb {
            run += 1;
            if run == 62 || i + 3 >= n {
                out.push(0xC0 | (run - 1));
                run = 0;
            }
            i += 3;
            continue;
        }
        if run > 0 {
            out.push(0xC0 | (run - 1));
            run = 0;
        }
        let h = ((r as usize) * 3 + (g as usize) * 5 + (b as usize) * 7 + 255 * 11) & 63;
        let px = ((r as u32) << 16) | ((g as u32) << 8) | (b as u32);
        if index[h] == px {
            out.push(h as u8);
        } else {
            index[h] = px;
            let dr = r.wrapping_sub(pr) as i8 as i32;
            let dg = g.wrapping_sub(pg) as i8 as i32;
            let db = b.wrapping_sub(pb) as i8 as i32;
            if (-2..=1).contains(&dr) && (-2..=1).contains(&dg) && (-2..=1).contains(&db) {
                out.push((0x40 | ((dr + 2) << 4) | ((dg + 2) << 2) | (db + 2)) as u8);
            } else {
                let dr_dg = dr - dg;
                let db_dg = db - dg;
                if (-32..=31).contains(&dg) && (-8..=7).contains(&dr_dg) && (-8..=7).contains(&db_dg) {
                    out.push((0x80 | (dg + 32)) as u8);
                    out.push((((dr_dg + 8) << 4) | (db_dg + 8)) as u8);
                } else {
                    out.push(0xFE);
                    out.push(r); out.push(g); out.push(b);
                }
            }
        }
        pr = r; pg = g; pb = b;
        i += 3;
    }
}

fn qoi_decode(enc: &[u8], out: &mut [u8]) {
    let mut index = [0u32; 64];
    let (mut r, mut g, mut b) = (0u8, 0u8, 0u8);
    let mut pos = 0usize;
    let mut ei = 0usize;
    let n = out.len();
    let elen = enc.len();
    while pos < n && ei < elen {
        let tag = enc[ei];
        ei += 1;
        if tag == 0xFE {
            r = enc[ei]; g = enc[ei + 1]; b = enc[ei + 2];
            ei += 3;
        } else if (tag & 0xC0) == 0x00 {
            let px = index[tag as usize];
            r = (px >> 16) as u8; g = (px >> 8) as u8; b = px as u8;
        } else if (tag & 0xC0) == 0x40 {
            r = r.wrapping_add(((tag >> 4) & 3).wrapping_sub(2));
            g = g.wrapping_add(((tag >> 2) & 3).wrapping_sub(2));
            b = b.wrapping_add((tag & 3).wrapping_sub(2));
        } else if (tag & 0xC0) == 0x80 {
            let dg = ((tag & 0x3F) as i8 - 32) as u8;
            let b2 = enc[ei];
            ei += 1;
            r = r.wrapping_add(dg).wrapping_add(((b2 >> 4) & 0x0F).wrapping_sub(8));
            g = g.wrapping_add(dg);
            b = b.wrapping_add(dg).wrapping_add((b2 & 0x0F).wrapping_sub(8));
        } else {
            let run = ((tag & 0x3F) as usize) + 1;
            for _ in 0..run {
                out[pos] = r; out[pos + 1] = g; out[pos + 2] = b;
                pos += 3;
            }
            continue;
        }
        let h = ((r as usize) * 3 + (g as usize) * 5 + (b as usize) * 7 + 255 * 11) & 63;
        index[h] = ((r as u32) << 16) | ((g as u32) << 8) | (b as u32);
        out[pos] = r; out[pos + 1] = g; out[pos + 2] = b;
        pos += 3;
    }
}

fn rle_delta_encode(src: &[u8], deltas: &mut [u8], out: &mut Vec<u8>) {
    out.clear();
    let n = src.len();
    let mut prev = 0u8;
    for (d, &s) in deltas.iter_mut().zip(src.iter()) {
        *d = s.wrapping_sub(prev);
        prev = s;
    }
    let mut i = 0usize;
    while i < n {
        if i + 1 < n && deltas[i] == deltas[i + 1] {
            let val = deltas[i];
            let mut run = 2usize;
            while i + run < n && run < 129 && deltas[i + run] == val { run += 1; }
            out.push((128 + run - 2) as u8);
            out.push(val);
            i += run;
        } else {
            let start = i;
            let mut lit = 1usize;
            i += 1;
            while i < n && lit < 128 {
                if i + 1 < n && deltas[i] == deltas[i + 1] { break; }
                lit += 1; i += 1;
            }
            out.push((lit - 1) as u8);
            out.extend_from_slice(&deltas[start..start + lit]);
        }
    }
}

fn rle_delta_decode(enc: &[u8], out: &mut [u8]) {
    let mut pos = 0usize;
    let mut ei = 0usize;
    let mut acc = 0u8;
    let n = out.len();
    while ei < enc.len() && pos < n {
        let tag = enc[ei];
        ei += 1;
        if tag >= 128 {
            let run = (tag - 128) as usize + 2;
            let d = enc[ei];
            ei += 1;
            for _ in 0..run { acc = acc.wrapping_add(d); out[pos] = acc; pos += 1; }
        } else {
            let lit = tag as usize + 1;
            for _ in 0..lit { acc = acc.wrapping_add(enc[ei]); out[pos] = acc; pos += 1; ei += 1; }
        }
    }
}

fn peak_rss_mb() -> f64 {
    if let Ok(s) = fs::read_to_string("/proc/self/status") {
        for line in s.lines() {
            if let Some(rest) = line.strip_prefix("VmHWM:") {
                if let Some(kb_str) = rest.split_whitespace().next() {
                    if let Ok(kb) = kb_str.parse::<f64>() {
                        return kb / 1024.0;
                    }
                }
            }
        }
    }
    0.0
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 4 { std::process::exit(2); }
    let alg = &args[1];
    let src = fs::read(&args[2]).expect("read");
    let repeats: usize = args[3].parse().unwrap_or(1).max(1);
    let n = src.len();
    let mut enc = Vec::with_capacity(n * 2 + 1024);
    let mut dec = vec![0u8; n];
    let mut tmp = vec![0u8; n];
    let is_qoi = alg == "qoi_like";

    if is_qoi { qoi_encode(&src, &mut enc); } else { rle_delta_encode(&src, &mut tmp, &mut enc); }

    let t0 = Instant::now();
    for _ in 0..repeats {
        if is_qoi { qoi_encode(&src, &mut enc); } else { rle_delta_encode(&src, &mut tmp, &mut enc); }
    }
    let enc_s = t0.elapsed().as_secs_f64() / (repeats as f64);

    let t1 = Instant::now();
    for _ in 0..repeats {
        if is_qoi { qoi_decode(&enc, &mut dec); } else { rle_delta_decode(&enc, &mut dec); }
    }
    let dec_s = t1.elapsed().as_secs_f64() / (repeats as f64);

    let ok = src == dec;
    let mb = (n as f64) / 1e6;
    println!(
        "{{\"compressed_bytes\":{},\"encode_mb_s\":{:.4},\"decode_mb_s\":{:.4},\"peak_rss_mb\":{:.4},\"roundtrip_ok\":{}}}",
        enc.len(),
        mb / enc_s.max(1e-12),
        mb / dec_s.max(1e-12),
        peak_rss_mb(),
        if ok { "true" } else { "false" }
    );
    if !ok { std::process::exit(5); }
}
"""

_GO_SOURCE = r"""
package main

import (
	"bytes"
	"fmt"
	"os"
	"strconv"
	"strings"
	"syscall"
	"time"
)

func peakRSSMB() float64 {
	if raw, err := os.ReadFile("/proc/self/status"); err == nil {
		for _, line := range strings.Split(string(raw), "\n") {
			if strings.HasPrefix(line, "VmHWM:") {
				fields := strings.Fields(strings.TrimPrefix(line, "VmHWM:"))
				if len(fields) >= 1 {
					if kb, err := strconv.ParseFloat(fields[0], 64); err == nil {
						return kb / 1024.0
					}
				}
			}
		}
	}
	var ru syscall.Rusage
	_ = syscall.Getrusage(syscall.RUSAGE_SELF, &ru)
	return float64(ru.Maxrss) / 1024.0
}

func qoiEncode(rgb []byte, out []byte) int {
	var index [64]uint32
	var pr, pg, pb byte
	run := 0
	op := 0
	n := len(rgb)
	for i := 0; i < n; i += 3 {
		r, g, b := rgb[i], rgb[i+1], rgb[i+2]
		if r == pr && g == pg && b == pb {
			run++
			if run == 62 || i+3 >= n {
				out[op] = byte(0xC0 | (run - 1))
				op++
				run = 0
			}
			continue
		}
		if run > 0 {
			out[op] = byte(0xC0 | (run - 1))
			op++
			run = 0
		}
		h := (uint32(r)*3 + uint32(g)*5 + uint32(b)*7 + 255*11) & 63
		px := (uint32(r) << 16) | (uint32(g) << 8) | uint32(b)
		if index[h] == px {
			out[op] = byte(h)
			op++
		} else {
			index[h] = px
			dr := int(int8(r - pr))
			dg := int(int8(g - pg))
			db := int(int8(b - pb))
			if dr >= -2 && dr <= 1 && dg >= -2 && dg <= 1 && db >= -2 && db <= 1 {
				out[op] = byte(0x40 | ((dr + 2) << 4) | ((dg + 2) << 2) | (db + 2))
				op++
			} else {
				drDg := dr - dg
				dbDg := db - dg
				if dg >= -32 && dg <= 31 && drDg >= -8 && drDg <= 7 && dbDg >= -8 && dbDg <= 7 {
					out[op] = byte(0x80 | (dg + 32))
					out[op+1] = byte(((drDg + 8) << 4) | (dbDg + 8))
					op += 2
				} else {
					out[op] = 0xFE
					out[op+1] = r
					out[op+2] = g
					out[op+3] = b
					op += 4
				}
			}
		}
		pr, pg, pb = r, g, b
	}
	return op
}

func qoiDecode(enc []byte, out []byte) {
	var index [64]uint32
	var r, g, b byte
	pos := 0
	ei := 0
	n := len(out)
	elen := len(enc)
	for pos < n && ei < elen {
		tag := enc[ei]
		ei++
		if tag == 0xFE {
			r, g, b = enc[ei], enc[ei+1], enc[ei+2]
			ei += 3
		} else if (tag & 0xC0) == 0x00 {
			px := index[tag]
			r, g, b = byte(px>>16), byte(px>>8), byte(px)
		} else if (tag & 0xC0) == 0x40 {
			r += ((tag >> 4) & 3) - 2
			g += ((tag >> 2) & 3) - 2
			b += (tag & 3) - 2
		} else if (tag & 0xC0) == 0x80 {
			dg := int8(tag&0x3F) - 32
			b2 := enc[ei]
			ei++
			r += byte(int(dg) + int((b2>>4)&0x0F) - 8)
			g += byte(dg)
			b += byte(int(dg) + int(b2&0x0F) - 8)
		} else {
			run := int(tag&0x3F) + 1
			for k := 0; k < run; k++ {
				out[pos], out[pos+1], out[pos+2] = r, g, b
				pos += 3
			}
			continue
		}
		h := (uint32(r)*3 + uint32(g)*5 + uint32(b)*7 + 255*11) & 63
		index[h] = (uint32(r) << 16) | (uint32(g) << 8) | uint32(b)
		out[pos], out[pos+1], out[pos+2] = r, g, b
		pos += 3
	}
}

func rleDeltaEncode(src []byte, deltas []byte, out []byte) int {
	n := len(src)
	var prev byte
	for k := 0; k < n; k++ {
		deltas[k] = src[k] - prev
		prev = src[k]
	}
	op := 0
	i := 0
	for i < n {
		if i+1 < n && deltas[i] == deltas[i+1] {
			val := deltas[i]
			run := 2
			for i+run < n && run < 129 && deltas[i+run] == val {
				run++
			}
			out[op] = byte(128 + run - 2)
			out[op+1] = val
			op += 2
			i += run
		} else {
			start := i
			lit := 1
			i++
			for i < n && lit < 128 {
				if i+1 < n && deltas[i] == deltas[i+1] {
					break
				}
				lit++
				i++
			}
			out[op] = byte(lit - 1)
			op++
			copy(out[op:], deltas[start:start+lit])
			op += lit
		}
	}
	return op
}

func rleDeltaDecode(enc []byte, out []byte) {
	pos := 0
	ei := 0
	var acc byte
	n := len(out)
	elen := len(enc)
	for ei < elen && pos < n {
		tag := enc[ei]
		ei++
		if tag >= 128 {
			run := int(tag-128) + 2
			d := enc[ei]
			ei++
			for k := 0; k < run; k++ {
				acc += d
				out[pos] = acc
				pos++
			}
		} else {
			lit := int(tag) + 1
			for k := 0; k < lit; k++ {
				acc += enc[ei]
				out[pos] = acc
				pos++
				ei++
			}
		}
	}
}

func main() {
	if len(os.Args) < 4 {
		os.Exit(2)
	}
	alg := os.Args[1]
	src, err := os.ReadFile(os.Args[2])
	if err != nil {
		os.Exit(3)
	}
	repeats, _ := strconv.Atoi(os.Args[3])
	if repeats < 1 {
		repeats = 1
	}
	n := len(src)
	enc := make([]byte, n*2+1024)
	dec := make([]byte, n)
	tmp := make([]byte, n)
	isQoi := alg == "qoi_like"

	var encLen int
	if isQoi {
		encLen = qoiEncode(src, enc)
	} else {
		encLen = rleDeltaEncode(src, tmp, enc)
	}

	t0 := time.Now()
	for r := 0; r < repeats; r++ {
		if isQoi {
			encLen = qoiEncode(src, enc)
		} else {
			encLen = rleDeltaEncode(src, tmp, enc)
		}
	}
	encS := time.Since(t0).Seconds() / float64(repeats)

	t1 := time.Now()
	for r := 0; r < repeats; r++ {
		if isQoi {
			qoiDecode(enc[:encLen], dec)
		} else {
			rleDeltaDecode(enc[:encLen], dec)
		}
	}
	decS := time.Since(t1).Seconds() / float64(repeats)

	ok := bytes.Equal(src, dec)
	mb := float64(n) / 1e6
	if encS < 1e-12 {
		encS = 1e-12
	}
	if decS < 1e-12 {
		decS = 1e-12
	}
	fmt.Printf("{\"compressed_bytes\":%d,\"encode_mb_s\":%.4f,\"decode_mb_s\":%.4f,\"peak_rss_mb\":%.4f,\"roundtrip_ok\":%v}\n",
		encLen, mb/encS, mb/decS, peakRSSMB(), ok)
	if !ok {
		os.Exit(5)
	}
}
"""


# ---------------------------------------------------------------------------
# WebAssembly binary generator for rle_delta encode & decode (executed by Node.js)
# ---------------------------------------------------------------------------

def _uleb(val: int) -> bytes:
    out = bytearray()
    while True:
        b = val & 0x7F
        val >>= 7
        if val == 0:
            out.append(b)
            break
        out.append(b | 0x80)
    return bytes(out)


def _wasm_section(sec_id: int, payload: bytes) -> bytes:
    return bytes([sec_id]) + _uleb(len(payload)) + payload


def _build_rle_delta_wasm() -> bytes:
    """Assemble a valid WebAssembly 1.0 binary implementing rle_delta_encode and rle_delta_decode.

    Memory layout: imported/exported linear memory (up to 64 MiB = 1024 pages).
    Signature for both functions: (in_ptr: i32, in_len: i32, out_ptr: i32) -> i32 (out_len).
    For encode, caller supplies scratch delta buffer at `tmp_ptr = out_ptr + in_len * 2 + 1024`
    or we pass `(in_ptr, in_len, tmp_ptr, out_ptr) -> i32`.
    """
    # Type 0: (i32, i32, i32, i32) -> i32  [encode]
    # Type 1: (i32, i32, i32) -> i32       [decode]
    type_sec = _wasm_section(
        1,
        bytes([
            0x02,
            0x60, 0x04, 0x7F, 0x7F, 0x7F, 0x7F, 0x01, 0x7F,
            0x60, 0x03, 0x7F, 0x7F, 0x7F, 0x01, 0x7F,
        ]),
    )
    # Func section: func 0 -> type 0, func 1 -> type 1
    func_sec = _wasm_section(3, bytes([0x02, 0x00, 0x01]))
    # Memory section: 1 memory, min 256 pages (16 MiB), max 1024 pages (64 MiB)
    mem_sec = _wasm_section(5, bytes([0x01, 0x01]) + _uleb(256) + _uleb(1024))
    # Export section: memory, encode, decode
    exports = (
        bytes([0x03])
        + bytes([6]) + b"memory" + bytes([0x02, 0x00])
        + bytes([6]) + b"encode" + bytes([0x00, 0x00])
        + bytes([6]) + b"decode" + bytes([0x00, 0x01])
    )
    export_sec = _wasm_section(7, exports)

    # Helpers for Wasm opcodes
    L_GET, L_SET, L_TEE = 0x20, 0x21, 0x22
    I32_CONST = 0x41
    I32_LD8_U = 0x2D
    I32_ST8 = 0x3A
    I32_EQ, I32_NE = 0x46, 0x47
    I32_LT_U, I32_GE_U = 0x49, 0x4E
    I32_ADD, I32_SUB, I32_AND = 0x6A, 0x6B, 0x71
    BLOCK, LOOP, BR, BR_IF, IF, ELSE, END, RETURN = 0x02, 0x03, 0x0C, 0x0D, 0x04, 0x05, 0x0B, 0x0F

    def const(v: int) -> bytes:
        # Signed LEB128 for small ints
        out = bytearray([I32_CONST])
        v_rem = v
        while True:
            byte = v_rem & 0x7F
            v_rem >>= 7
            if (v_rem == 0 and (byte & 0x40) == 0) or (v_rem == -1 and (byte & 0x40) != 0):
                out.append(byte)
                break
            out.append(byte | 0x80)
        return bytes(out)

    def emit(*items: int | bytes) -> bytes:
        buf = bytearray()
        for item in items:
            if isinstance(item, int):
                buf.append(item)
            else:
                buf.extend(item)
        return bytes(buf)

    # Func 0: encode(in_ptr=0, n=1, tmp_ptr=2, out_ptr=3) -> out_len
    # Locals: k=4, prev=5, op=6, i=7, val=8, run=9, start=10, lit=11
    enc_body = bytearray()
    enc_body += emit(0x01, 0x08, 0x7F)  # 8 locals of i32
    # Delta pass: prev = 0; k = 0; while k < n: tmp[k] = (in[k] - prev) & 255; prev = in[k]; k++
    enc_body += emit(I32_CONST, 0, L_SET, 5, I32_CONST, 0, L_SET, 4)
    enc_body += emit(BLOCK, 0x40, LOOP, 0x40)
    enc_body += emit(L_GET, 4, L_GET, 1, I32_GE_U, BR_IF, 1)
    enc_body += emit(L_GET, 2, L_GET, 4, I32_ADD)
    enc_body += emit(L_GET, 0, L_GET, 4, I32_ADD, I32_LD8_U, 0, 0, L_TEE, 8)
    enc_body += emit(L_GET, 5, I32_SUB, const(255), I32_AND, I32_ST8, 0, 0)
    enc_body += emit(L_GET, 8, L_SET, 5)
    enc_body += emit(L_GET, 4, const(1), I32_ADD, L_SET, 4, BR, 0, END, END)

    # RLE pass: op = 0, i = 0
    enc_body += emit(I32_CONST, 0, L_SET, 6, I32_CONST, 0, L_SET, 7)
    enc_body += emit(BLOCK, 0x40, LOOP, 0x40)
    enc_body += emit(L_GET, 7, L_GET, 1, I32_GE_U, BR_IF, 1)
    # Check if i + 1 < n && tmp[i] == tmp[i+1]
    enc_body += emit(L_GET, 7, const(1), I32_ADD, L_GET, 1, I32_LT_U, IF, 0x40)
    enc_body += emit(
        L_GET, 2, L_GET, 7, I32_ADD, I32_LD8_U, 0, 0, L_TEE, 8,
        L_GET, 2, L_GET, 7, const(1), I32_ADD, I32_ADD, I32_LD8_U, 0, 0,
        I32_EQ, IF, 0x40,
    )
    # Run branch: run = 2; while i+run < n && run < 129 && tmp[i+run] == val: run++
    enc_body += emit(const(2), L_SET, 9, BLOCK, 0x40, LOOP, 0x40)
    enc_body += emit(L_GET, 7, L_GET, 9, I32_ADD, L_GET, 1, I32_GE_U, BR_IF, 1)
    enc_body += emit(L_GET, 9, const(129), I32_GE_U, BR_IF, 1)
    enc_body += emit(L_GET, 2, L_GET, 7, L_GET, 9, I32_ADD, I32_ADD, I32_LD8_U, 0, 0, L_GET, 8, I32_NE, BR_IF, 1)
    enc_body += emit(L_GET, 9, const(1), I32_ADD, L_SET, 9, BR, 0, END, END)
    # out[op++] = 128 + run - 2; out[op++] = val; i += run; continue outer
    enc_body += emit(L_GET, 3, L_GET, 6, I32_ADD, L_GET, 9, const(126), I32_ADD, I32_ST8, 0, 0)
    enc_body += emit(L_GET, 3, L_GET, 6, const(1), I32_ADD, I32_ADD, L_GET, 8, I32_ST8, 0, 0)
    enc_body += emit(L_GET, 6, const(2), I32_ADD, L_SET, 6)
    enc_body += emit(L_GET, 7, L_GET, 9, I32_ADD, L_SET, 7)
    enc_body += emit(BR, 2, END, END)

    # Literal branch: start = i; lit = 1; i++; while i < n && lit < 128
    enc_body += emit(L_GET, 7, L_SET, 10, const(1), L_SET, 11, L_GET, 7, const(1), I32_ADD, L_SET, 7)
    enc_body += emit(BLOCK, 0x40, LOOP, 0x40)
    enc_body += emit(L_GET, 7, L_GET, 1, I32_GE_U, BR_IF, 1)
    enc_body += emit(L_GET, 11, const(128), I32_GE_U, BR_IF, 1)
    enc_body += emit(L_GET, 7, const(1), I32_ADD, L_GET, 1, I32_LT_U, IF, 0x40)
    enc_body += emit(
        L_GET, 2, L_GET, 7, I32_ADD, I32_LD8_U, 0, 0,
        L_GET, 2, L_GET, 7, const(1), I32_ADD, I32_ADD, I32_LD8_U, 0, 0,
        I32_EQ, BR_IF, 2, END,
    )
    enc_body += emit(L_GET, 11, const(1), I32_ADD, L_SET, 11, L_GET, 7, const(1), I32_ADD, L_SET, 7, BR, 0, END, END)
    # out[op++] = lit - 1; copy k=0..lit-1: out[op+k] = tmp[start+k]; op += lit
    enc_body += emit(L_GET, 3, L_GET, 6, I32_ADD, L_GET, 11, const(1), I32_SUB, I32_ST8, 0, 0)
    enc_body += emit(L_GET, 6, const(1), I32_ADD, L_SET, 6)
    enc_body += emit(const(0), L_SET, 4, BLOCK, 0x40, LOOP, 0x40)
    enc_body += emit(L_GET, 4, L_GET, 11, I32_GE_U, BR_IF, 1)
    enc_body += emit(L_GET, 3, L_GET, 6, I32_ADD, L_GET, 4, I32_ADD)
    enc_body += emit(L_GET, 2, L_GET, 10, I32_ADD, L_GET, 4, I32_ADD, I32_LD8_U, 0, 0, I32_ST8, 0, 0)
    enc_body += emit(L_GET, 4, const(1), I32_ADD, L_SET, 4, BR, 0, END, END)
    enc_body += emit(L_GET, 6, L_GET, 11, I32_ADD, L_SET, 6, BR, 0, END, END)
    enc_body += emit(L_GET, 6, RETURN, END)

    # Func 1: decode(enc_ptr=0, elen=1, out_ptr=2) -> pos
    # Locals: pos=3, ei=4, acc=5, tag=6, count=7, d=8, k=9
    dec_body = bytearray()
    dec_body += emit(0x01, 0x07, 0x7F)  # 7 locals of i32
    dec_body += emit(const(0), L_SET, 3, const(0), L_SET, 4, const(0), L_SET, 5)
    dec_body += emit(BLOCK, 0x40, LOOP, 0x40)
    dec_body += emit(L_GET, 4, L_GET, 1, I32_GE_U, BR_IF, 1)
    dec_body += emit(L_GET, 0, L_GET, 4, I32_ADD, I32_LD8_U, 0, 0, L_SET, 6)
    dec_body += emit(L_GET, 4, const(1), I32_ADD, L_SET, 4)
    dec_body += emit(L_GET, 6, const(128), I32_GE_U, IF, 0x40)
    # Run decode
    dec_body += emit(L_GET, 6, const(126), I32_SUB, L_SET, 7)
    dec_body += emit(L_GET, 0, L_GET, 4, I32_ADD, I32_LD8_U, 0, 0, L_SET, 8)
    dec_body += emit(L_GET, 4, const(1), I32_ADD, L_SET, 4)
    dec_body += emit(const(0), L_SET, 9, BLOCK, 0x40, LOOP, 0x40)
    dec_body += emit(L_GET, 9, L_GET, 7, I32_GE_U, BR_IF, 1)
    dec_body += emit(L_GET, 5, L_GET, 8, I32_ADD, const(255), I32_AND, L_SET, 5)
    dec_body += emit(L_GET, 2, L_GET, 3, I32_ADD, L_GET, 5, I32_ST8, 0, 0)
    dec_body += emit(L_GET, 3, const(1), I32_ADD, L_SET, 3)
    dec_body += emit(L_GET, 9, const(1), I32_ADD, L_SET, 9, BR, 0, END, END)
    dec_body += emit(ELSE)
    # Literal decode
    dec_body += emit(L_GET, 6, const(1), I32_ADD, L_SET, 7)
    dec_body += emit(const(0), L_SET, 9, BLOCK, 0x40, LOOP, 0x40)
    dec_body += emit(L_GET, 9, L_GET, 7, I32_GE_U, BR_IF, 1)
    dec_body += emit(L_GET, 5, L_GET, 0, L_GET, 4, I32_ADD, I32_LD8_U, 0, 0, I32_ADD, const(255), I32_AND, L_SET, 5)
    dec_body += emit(L_GET, 4, const(1), I32_ADD, L_SET, 4)
    dec_body += emit(L_GET, 2, L_GET, 3, I32_ADD, L_GET, 5, I32_ST8, 0, 0)
    dec_body += emit(L_GET, 3, const(1), I32_ADD, L_SET, 3)
    dec_body += emit(L_GET, 9, const(1), I32_ADD, L_SET, 9, BR, 0, END, END, END)
    dec_body += emit(BR, 0, END, END)
    dec_body += emit(L_GET, 3, RETURN, END)

    code_payload = (
        bytes([0x02])
        + _uleb(len(enc_body)) + bytes(enc_body)
        + _uleb(len(dec_body)) + bytes(dec_body)
    )
    code_sec = _wasm_section(10, code_payload)
    return b"\x00asm\x01\x00\x00\x00" + type_sec + func_sec + mem_sec + export_sec + code_sec


_NODE_WASM_RUNNER = r"""
const fs = require("fs");
const wasmBytes = fs.readFileSync(process.argv[2]);
const src = fs.readFileSync(process.argv[3]);
const repeats = Math.max(1, parseInt(process.argv[4] || "3", 10));

const mod = new WebAssembly.Module(wasmBytes);
const inst = new WebAssembly.Instance(mod);
const { memory, encode, decode } = inst.exports;

const n = src.length;
const inPtr = 0;
const tmpPtr = n;
const encPtr = n * 2;
const decPtr = n * 4 + 1024;
const totalNeeded = decPtr + n + 4096;
const pagesNeeded = Math.ceil(totalNeeded / 65536);
if (memory.buffer.byteLength < pagesNeeded * 65536) {
  memory.grow(pagesNeeded - memory.buffer.byteLength / 65536);
}
const mem = new Uint8Array(memory.buffer);
mem.set(src, inPtr);

let encLen = encode(inPtr, n, tmpPtr, encPtr);
let t0 = process.hrtime.bigint();
for (let r = 0; r < repeats; r++) {
  encLen = encode(inPtr, n, tmpPtr, encPtr);
}
const encS = Number(process.hrtime.bigint() - t0) / 1e9 / repeats;

let decLen = 0;
t0 = process.hrtime.bigint();
for (let r = 0; r < repeats; r++) {
  decLen = decode(encPtr, encLen, decPtr);
}
const decS = Number(process.hrtime.bigint() - t0) / 1e9 / repeats;

let ok = decLen === n;
if (ok) {
  for (let i = 0; i < n; i++) {
    if (mem[decPtr + i] !== src[i]) { ok = false; break; }
  }
}
const mb = n / 1e6;
const rssMb = process.memoryUsage().rss / (1024 * 1024);
console.log(JSON.stringify({
  compressed_bytes: encLen,
  encode_mb_s: mb / Math.max(encS, 1e-12),
  decode_mb_s: mb / Math.max(decS, 1e-12),
  peak_rss_mb: rssMb,
  roundtrip_ok: ok
}));
if (!ok) process.exit(5);
"""


def make_test_payload(size_bytes: int = 512 * 1024, seed: int = 559677208) -> bytes:
    """Create a deterministic smooth-plus-structured RGB-aligned test payload."""
    import numpy as np

    # Ensure multiple of 3 for QOI RGB24
    n = max(3, (size_bytes // 3) * 3)
    n_px = n // 3
    rng = np.random.default_rng(seed)
    t = np.arange(n_px, dtype=np.int32)
    r = ((t // 4) + rng.integers(0, 3, size=n_px)) & 0xFF
    g = ((t // 8) + 32) & 0xFF
    b = ((t // 16) * 2) & 0xFF
    rgb = np.stack([r, g, b], axis=-1).astype(np.uint8)
    return rgb.tobytes()


def _python_peak_rss_mb() -> float:
    status = Path("/proc/self/status")
    if status.exists():
        for line in status.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("VmHWM:"):
                parts = line.split()
                if len(parts) >= 2:
                    return float(parts[1]) / 1024.0
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def _bench_python_in_proc(algorithm: str, data: bytes, repeats: int) -> dict[str, Any]:
    enc_fn = _py_qoi_encode if algorithm == "qoi_like" else _py_rle_delta_encode
    dec_fn = _py_qoi_decode if algorithm == "qoi_like" else _py_rle_delta_decode
    n = len(data)
    enc = enc_fn(data)
    t0 = time.perf_counter_ns()
    for _ in range(repeats):
        enc = enc_fn(data)
    enc_s = (time.perf_counter_ns() - t0) / 1e9 / repeats

    t1 = time.perf_counter_ns()
    dec = b""
    for _ in range(repeats):
        dec = dec_fn(enc, n)
    dec_s = (time.perf_counter_ns() - t1) / 1e9 / repeats

    if dec != data:
        raise RuntimeError(f"Python {algorithm} roundtrip mismatch!")
    mb = n / 1e6
    return {
        "compressed_bytes": len(enc),
        "encode_mb_s": mb / max(enc_s, 1e-12),
        "decode_mb_s": mb / max(dec_s, 1e-12),
        "peak_rss_mb": _python_peak_rss_mb(),
        "roundtrip_ok": True,
    }


def _bench_python(algorithm: str, data_file: Path, repeats: int) -> dict[str, Any]:
    py_script = data_file.parent / "bench_py.py"
    src_parts = [
        "import json, resource, sys, time",
        "from pathlib import Path",
        "from typing import Any",
        inspect.getsource(_py_qoi_encode),
        inspect.getsource(_py_qoi_decode),
        inspect.getsource(_py_rle_delta_encode),
        inspect.getsource(_py_rle_delta_decode),
        inspect.getsource(_python_peak_rss_mb),
        inspect.getsource(_bench_python_in_proc),
        "if __name__ == '__main__':",
        "    data = Path(sys.argv[2]).read_bytes()",
        "    print(json.dumps(_bench_python_in_proc(sys.argv[1], data, int(sys.argv[3]))))",
    ]
    py_script.write_text("\n\n".join(src_parts) + "\n", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(py_script), algorithm, str(data_file), str(repeats)],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    if proc.returncode == 0 and proc.stdout.strip():
        return json.loads(proc.stdout.strip().splitlines()[-1])
    return _bench_python_in_proc(algorithm, data_file.read_bytes(), repeats)


def run_lang_compare(
    *,
    dataset_id: str = "synthetic_rgb_ramp",
    size_bytes: int = 512 * 1024,
    repeats: int = 5,
    algorithms: tuple[str, ...] = ("qoi_like", "rle_delta"),
    seed: int = 559677208,
    output_parquet: Path | None = None,
) -> list[LangCompareResult]:
    """Compile and run reproducible C, C+AVX2, C++, Rust, Go, Python, and Wasm benchmarks."""
    payload = make_test_payload(size_bytes=size_bytes, seed=seed)
    results: list[LangCompareResult] = []
    has_avx2 = _has_avx2()

    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        data_file = tmp / "payload.bin"
        data_file.write_bytes(payload)

        # Build compiled binaries once
        binaries: list[dict[str, Any]] = []

        gcc = shutil.which("gcc")
        if gcc:
            c_src = tmp / "bench.c"
            c_src.write_text(_C_SOURCE, encoding="utf-8")
            c_bin = tmp / "bench_c"
            proc = subprocess.run([gcc, "-O3", str(c_src), "-o", str(c_bin)], capture_output=True, text=True, check=False)
            if proc.returncode == 0:
                binaries.append({
                    "language": "C",
                    "library": "gcc -O3",
                    "version": _tool_version([gcc, "--version"]),
                    "simd_or_asm": "scalar/-O3",
                    "bin": c_bin,
                    "memory_safe": False,
                })
            if has_avx2:
                c_avx_bin = tmp / "bench_c_avx2"
                proc2 = subprocess.run(
                    [gcc, "-O3", "-mavx2", "-DUSE_AVX2", str(c_src), "-o", str(c_avx_bin)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if proc2.returncode == 0:
                    binaries.append({
                        "language": "C+SIMD",
                        "library": "gcc -O3 -mavx2",
                        "version": _tool_version([gcc, "--version"]),
                        "simd_or_asm": "AVX2",
                        "bin": c_avx_bin,
                        "memory_safe": False,
                    })

        gxx = shutil.which("g++")
        if gxx:
            cpp_src = tmp / "bench.cpp"
            cpp_src.write_text(_CPP_SOURCE, encoding="utf-8")
            cpp_bin = tmp / "bench_cpp"
            proc = subprocess.run([gxx, "-O3", "-std=c++20", str(cpp_src), "-o", str(cpp_bin)], capture_output=True, text=True, check=False)
            if proc.returncode == 0:
                binaries.append({
                    "language": "C++",
                    "library": "g++ -O3",
                    "version": _tool_version([gxx, "--version"]),
                    "simd_or_asm": "scalar/-O3",
                    "bin": cpp_bin,
                    "memory_safe": False,
                })

        rustc = shutil.which("rustc")
        if rustc:
            rs_src = tmp / "bench.rs"
            rs_src.write_text(_RUST_SOURCE, encoding="utf-8")
            rs_bin = tmp / "bench_rs"
            proc = subprocess.run([rustc, "-C", "opt-level=3", str(rs_src), "-o", str(rs_bin)], capture_output=True, text=True, check=False)
            if proc.returncode == 0:
                binaries.append({
                    "language": "Rust",
                    "library": "rustc -C opt-level=3",
                    "version": _tool_version([rustc, "--version"]),
                    "simd_or_asm": "scalar/LLVM-O3",
                    "bin": rs_bin,
                    "memory_safe": True,
                })

        go_exe = shutil.which("go")
        if go_exe:
            go_src = tmp / "bench.go"
            go_src.write_text(_GO_SOURCE, encoding="utf-8")
            go_bin = tmp / "bench_go"
            env = dict(os.environ)
            env.setdefault("GOCACHE", str(tmp / "gocache"))
            proc = subprocess.run([go_exe, "build", "-o", str(go_bin), str(go_src)], env=env, capture_output=True, text=True, check=False)
            if proc.returncode == 0:
                binaries.append({
                    "language": "Go",
                    "library": "go build",
                    "version": _tool_version([go_exe, "version"]),
                    "simd_or_asm": "scalar/gc",
                    "bin": go_bin,
                    "memory_safe": True,
                })

        node_exe = shutil.which("node")
        wasm_file = tmp / "rle_delta.wasm"
        node_js = tmp / "run_wasm.js"
        if node_exe:
            wasm_file.write_bytes(_build_rle_delta_wasm())
            node_js.write_text(_NODE_WASM_RUNNER, encoding="utf-8")

        py_ver = f"Python {platform.python_version()}"
        node_ver = _tool_version([node_exe, "--version"]) if node_exe else "unavailable"

        for alg in algorithms:
            # Verify compressed size consistency across all implementations
            ref_comp_bytes: int | None = None

            for entry in binaries:
                if entry["language"] == "C+SIMD" and alg == "qoi_like":
                    # AVX2 optimization in _C_SOURCE specifically targets rle_delta
                    continue
                proc = subprocess.run(
                    [str(entry["bin"]), alg, str(data_file), str(repeats)],
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=30,
                )
                if proc.returncode != 0:
                    raise RuntimeError(f"{entry['language']} {alg} failed: {proc.stderr}")
                metrics = json.loads(proc.stdout.strip())
                if not metrics.get("roundtrip_ok", False):
                    raise RuntimeError(f"{entry['language']} {alg} failed roundtrip")
                if ref_comp_bytes is None:
                    ref_comp_bytes = int(metrics["compressed_bytes"])
                elif int(metrics["compressed_bytes"]) != ref_comp_bytes:
                    raise RuntimeError(
                        f"Compressed size mismatch for {entry['language']} {alg}: "
                        f"{metrics['compressed_bytes']} vs {ref_comp_bytes}"
                    )

                results.append(
                    LangCompareResult(
                        dataset_id=dataset_id,
                        algorithm=alg,
                        language=entry["language"],
                        library=entry["library"],
                        version=entry["version"],
                        simd_or_asm=entry["simd_or_asm"],
                        encode_mb_s=float(metrics["encode_mb_s"]),
                        decode_mb_s=float(metrics["decode_mb_s"]),
                        peak_rss_mb=float(metrics["peak_rss_mb"]),
                        binary_kb=round(entry["bin"].stat().st_size / 1024.0, 2),
                        memory_safe=bool(entry["memory_safe"]),
                    )
                )

            if node_exe and alg == "rle_delta":
                proc = subprocess.run(
                    [node_exe, str(node_js), str(wasm_file), str(data_file), str(repeats)],
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=30,
                )
                if proc.returncode != 0:
                    raise RuntimeError(f"Node/Wasm {alg} failed: {proc.stderr}")
                metrics = json.loads(proc.stdout.strip())
                if not metrics.get("roundtrip_ok", False):
                    raise RuntimeError("Node/Wasm roundtrip failed")
                if ref_comp_bytes is not None and int(metrics["compressed_bytes"]) != ref_comp_bytes:
                    raise RuntimeError(
                        f"Wasm size mismatch: {metrics['compressed_bytes']} vs {ref_comp_bytes}"
                    )
                results.append(
                    LangCompareResult(
                        dataset_id=dataset_id,
                        algorithm=alg,
                        language="WebAssembly",
                        library="Node.js Wasm",
                        version=node_ver,
                        simd_or_asm="wasm32-mvp",
                        encode_mb_s=float(metrics["encode_mb_s"]),
                        decode_mb_s=float(metrics["decode_mb_s"]),
                        peak_rss_mb=float(metrics["peak_rss_mb"]),
                        binary_kb=round(wasm_file.stat().st_size / 1024.0, 2),
                        memory_safe=True,
                    )
                )

            # Pure Python (use capped repeats/size if very large so CI stays fast)
            py_repeats = min(repeats, 2)
            py_metrics = _bench_python(alg, data_file, py_repeats)
            if ref_comp_bytes is not None and int(py_metrics["compressed_bytes"]) != ref_comp_bytes:
                raise RuntimeError(
                    f"Python {alg} size mismatch: {py_metrics['compressed_bytes']} vs {ref_comp_bytes}"
                )
            results.append(
                LangCompareResult(
                    dataset_id=dataset_id,
                    algorithm=alg,
                    language="Python",
                    library="CPython pure",
                    version=py_ver,
                    simd_or_asm="none",
                    encode_mb_s=float(py_metrics["encode_mb_s"]),
                    decode_mb_s=float(py_metrics["decode_mb_s"]),
                    peak_rss_mb=float(py_metrics["peak_rss_mb"]),
                    binary_kb=0.0,
                    memory_safe=True,
                )
            )

    if output_parquet is not None:
        write_lang_comparison_parquet(results, output_parquet)

    return results


def write_lang_comparison_parquet(results: list[LangCompareResult], dst_path: Path) -> Path:
    """Write `lang_comparison.parquet` matching PLAN.md §5.3 schema."""
    import pandas as pd

    dst_path = Path(dst_path)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([r.to_dict() for r in results])
    df.to_parquet(dst_path, index=False)
    return dst_path
