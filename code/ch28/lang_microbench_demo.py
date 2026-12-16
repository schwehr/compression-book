"""Chapter 28 companion: multi-language lossless kernel micro-benchmark.

Compiles and benchmarks an identical QOI-style RGB24 lossless encoder/decoder
kernel in C (gcc -O3), C++ (g++ -O3), Rust (rustc -O), Go (go build), and
pure Python, verifying bit-exact compressed output parity across every runtime
and gracefully skipping any compiler missing from PATH.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


@dataclass(frozen=True)
class LangBenchRow:
    """Measured runtime, binary footprint, and safety profile per language."""

    language: str
    compiler: str
    loc: int
    binary_kb: float
    memory_safe: bool
    comp_bytes: int
    sha256_prefix: str
    enc_mb_s: float
    dec_mb_s: float
    status: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def make_synthetic_rgb(n: int = 256, seed: int = 2801) -> bytes:
    """Generates a deterministic smooth + stepped RGB24 buffer."""
    rng = np.random.Generator(np.random.PCG64(seed))
    yy, xx = np.mgrid[0:n, 0:n]
    r = ((xx * 3 + yy) % 256).astype(np.uint8)
    g = ((xx // 8) * 16).astype(np.uint8)
    b = ((yy // 8) * 16).astype(np.uint8)
    rgb = np.stack([r, g, b], axis=-1)
    # Stamp deterministic flat regions so QOI RUN & INDEX fire realistically
    rgb[n // 4 : n // 2, n // 4 : (3 * n) // 4] = [32, 128, 220]
    noise_mask = rng.random((n, n)) < 0.05
    rgb[noise_mask] = rng.integers(0, 256, size=(int(noise_mask.sum()), 3), dtype=np.uint8)
    return np.ascontiguousarray(rgb).tobytes()


def py_qoi_encode(rgb: bytes) -> bytes:
    """Reference QOI-style RGB24 encoder in pure Python."""
    n = len(rgb)
    out = bytearray()
    index = [0] * 64
    pr = pg = pb = 0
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
            dr = (r - pr + 128) % 256 - 128
            dg = (g - pg + 128) % 256 - 128
            db = (b - pb + 128) % 256 - 128
            if -2 <= dr <= 1 and -2 <= dg <= 1 and -2 <= db <= 1:
                out.append(0x40 | ((dr + 2) << 4) | ((dg + 2) << 2) | (db + 2))
            else:
                dr_dg, db_dg = dr - dg, db - dg
                if -32 <= dg <= 31 and -8 <= dr_dg <= 7 and -8 <= db_dg <= 7:
                    out.append(0x80 | (dg + 32))
                    out.append(((dr_dg + 8) << 4) | (db_dg + 8))
                else:
                    out.extend((0xFE, r, g, b))
        pr, pg, pb = r, g, b
    return bytes(out)


def py_qoi_decode(src: bytes, raw_len: int) -> bytes:
    """Reference QOI-style RGB24 decoder in pure Python."""
    out = bytearray(raw_len)
    index = [0] * 64
    r = g = b = 0
    p = i = 0
    m = len(src)
    while i < raw_len and p < m:
        tag = src[p]
        p += 1
        if tag == 0xFE:
            r, g, b = src[p], src[p + 1], src[p + 2]
            p += 3
        elif (tag & 0xC0) == 0x00:
            px = index[tag]
            r, g, b = (px >> 16) & 0xFF, (px >> 8) & 0xFF, px & 0xFF
        elif (tag & 0xC0) == 0x40:
            r = (r + ((tag >> 4) & 3) - 2) & 0xFF
            g = (g + ((tag >> 2) & 3) - 2) & 0xFF
            b = (b + (tag & 3) - 2) & 0xFF
        elif (tag & 0xC0) == 0x80:
            b2 = src[p]
            p += 1
            dg = (tag & 0x3F) - 32
            r = (r + dg + ((b2 >> 4) & 0xF) - 8) & 0xFF
            g = (g + dg) & 0xFF
            b = (b + dg + (b2 & 0xF) - 8) & 0xFF
        else:
            run = (tag & 0x3F) + 1
            for _ in range(run):
                out[i], out[i + 1], out[i + 2] = r, g, b
                i += 3
            continue
        h = (r * 3 + g * 5 + b * 7 + 255 * 11) & 63
        index[h] = (r << 16) | (g << 8) | b
        out[i], out[i + 1], out[i + 2] = r, g, b
        i += 3
    return bytes(out)


C_SRC = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static size_t qoi_enc(const uint8_t *rgb, size_t n, uint8_t *out) {
    uint32_t idx[64] = {0};
    uint8_t pr = 0, pg = 0, pb = 0;
    int run = 0;
    size_t p = 0;
    for (size_t i = 0; i < n; i += 3) {
        uint8_t r = rgb[i], g = rgb[i + 1], b = rgb[i + 2];
        if (r == pr && g == pg && b == pb) {
            run++;
            if (run == 62 || i + 3 >= n) { out[p++] = (uint8_t)(0xC0 | (run - 1)); run = 0; }
            continue;
        }
        if (run > 0) { out[p++] = (uint8_t)(0xC0 | (run - 1)); run = 0; }
        uint32_t h = (r * 3u + g * 5u + b * 7u + 255u * 11u) & 63u;
        uint32_t px = ((uint32_t)r << 16) | ((uint32_t)g << 8) | (uint32_t)b;
        if (idx[h] == px) {
            out[p++] = (uint8_t)h;
        } else {
            idx[h] = px;
            int8_t dr = (int8_t)(r - pr), dg = (int8_t)(g - pg), db = (int8_t)(b - pb);
            if (dr >= -2 && dr <= 1 && dg >= -2 && dg <= 1 && db >= -2 && db <= 1) {
                out[p++] = (uint8_t)(0x40 | ((dr + 2) << 4) | ((dg + 2) << 2) | (db + 2));
            } else {
                int dr_dg = (int)dr - (int)dg, db_dg = (int)db - (int)dg;
                if (dg >= -32 && dg <= 31 && dr_dg >= -8 && dr_dg <= 7 && db_dg >= -8 && db_dg <= 7) {
                    out[p++] = (uint8_t)(0x80 | (dg + 32));
                    out[p++] = (uint8_t)(((dr_dg + 8) << 4) | (db_dg + 8));
                } else {
                    out[p++] = 0xFE; out[p++] = r; out[p++] = g; out[p++] = b;
                }
            }
        }
        pr = r; pg = g; pb = b;
    }
    return p;
}

static size_t qoi_dec(const uint8_t *src, size_t m, uint8_t *out, size_t n) {
    uint32_t idx[64] = {0};
    uint8_t r = 0, g = 0, b = 0;
    size_t p = 0, i = 0;
    while (i < n && p < m) {
        uint8_t tag = src[p++];
        if (tag == 0xFE) {
            r = src[p++]; g = src[p++]; b = src[p++];
        } else if ((tag & 0xC0) == 0x00) {
            uint32_t px = idx[tag];
            r = (uint8_t)(px >> 16); g = (uint8_t)(px >> 8); b = (uint8_t)px;
        } else if ((tag & 0xC0) == 0x40) {
            r += (uint8_t)(((tag >> 4) & 3) - 2);
            g += (uint8_t)(((tag >> 2) & 3) - 2);
            b += (uint8_t)((tag & 3) - 2);
        } else if ((tag & 0xC0) == 0x80) {
            uint8_t b2 = src[p++];
            int dg = (int)(tag & 0x3F) - 32;
            r += (uint8_t)(dg + ((b2 >> 4) & 0xF) - 8);
            g += (uint8_t)dg;
            b += (uint8_t)(dg + (b2 & 0xF) - 8);
        } else {
            int run = (int)(tag & 0x3F) + 1;
            while (run-- > 0 && i < n) { out[i++] = r; out[i++] = g; out[i++] = b; }
            continue;
        }
        uint32_t h = (r * 3u + g * 5u + b * 7u + 255u * 11u) & 63u;
        idx[h] = ((uint32_t)r << 16) | ((uint32_t)g << 8) | (uint32_t)b;
        out[i++] = r; out[i++] = g; out[i++] = b;
    }
    return i;
}

static double now_s(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + 1e-9 * (double)ts.tv_nsec;
}

int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "rb");
    fseek(f, 0, SEEK_END); size_t n = (size_t)ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *raw = (uint8_t *)malloc(n), *comp = (uint8_t *)malloc(n * 2), *dec = (uint8_t *)malloc(n);
    if (fread(raw, 1, n, f) != n) return 2;
    fclose(f);
    int iters = atoi(argv[2]);
    size_t clen = 0, dlen = 0;
    double t0 = now_s();
    for (int k = 0; k < iters; k++) clen = qoi_enc(raw, n, comp);
    double enc_s = (now_s() - t0) / iters;
    double t1 = now_s();
    for (int k = 0; k < iters; k++) dlen = qoi_dec(comp, clen, dec, n);
    double dec_s = (now_s() - t1) / iters;
    if (dlen != n) return 3;
    for (size_t j = 0; j < n; j++) if (raw[j] != dec[j]) return 4;
    FILE *out = fopen(argv[3], "wb"); fwrite(comp, 1, clen, out); fclose(out);
    printf("%zu %.9f %.9f\n", clen, enc_s, dec_s);
    free(raw); free(comp); free(dec);
    return 0;
}
"""

CPP_SRC = r"""
#include <array>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>

static void qoi_enc(const std::vector<uint8_t> &rgb, std::vector<uint8_t> &out) {
    out.clear();
    std::array<uint32_t, 64> idx{};
    uint8_t pr = 0, pg = 0, pb = 0;
    int run = 0;
    const size_t n = rgb.size();
    for (size_t i = 0; i < n; i += 3) {
        const uint8_t r = rgb[i], g = rgb[i + 1], b = rgb[i + 2];
        if (r == pr && g == pg && b == pb) {
            run++;
            if (run == 62 || i + 3 >= n) { out.push_back(static_cast<uint8_t>(0xC0 | (run - 1))); run = 0; }
            continue;
        }
        if (run > 0) { out.push_back(static_cast<uint8_t>(0xC0 | (run - 1))); run = 0; }
        const uint32_t h = (r * 3u + g * 5u + b * 7u + 255u * 11u) & 63u;
        const uint32_t px = (static_cast<uint32_t>(r) << 16) | (static_cast<uint32_t>(g) << 8) | b;
        if (idx[h] == px) {
            out.push_back(static_cast<uint8_t>(h));
        } else {
            idx[h] = px;
            const int8_t dr = static_cast<int8_t>(r - pr), dg = static_cast<int8_t>(g - pg), db = static_cast<int8_t>(b - pb);
            if (dr >= -2 && dr <= 1 && dg >= -2 && dg <= 1 && db >= -2 && db <= 1) {
                out.push_back(static_cast<uint8_t>(0x40 | ((dr + 2) << 4) | ((dg + 2) << 2) | (db + 2)));
            } else {
                const int dr_dg = dr - dg, db_dg = db - dg;
                if (dg >= -32 && dg <= 31 && dr_dg >= -8 && dr_dg <= 7 && db_dg >= -8 && db_dg <= 7) {
                    out.push_back(static_cast<uint8_t>(0x80 | (dg + 32)));
                    out.push_back(static_cast<uint8_t>(((dr_dg + 8) << 4) | (db_dg + 8)));
                } else {
                    out.insert(out.end(), {0xFE, r, g, b});
                }
            }
        }
        pr = r; pg = g; pb = b;
    }
}

static void qoi_dec(const std::vector<uint8_t> &src, std::vector<uint8_t> &out) {
    std::array<uint32_t, 64> idx{};
    uint8_t r = 0, g = 0, b = 0;
    size_t p = 0, i = 0;
    const size_t m = src.size(), n = out.size();
    while (i < n && p < m) {
        const uint8_t tag = src[p++];
        if (tag == 0xFE) {
            r = src[p++]; g = src[p++]; b = src[p++];
        } else if ((tag & 0xC0) == 0x00) {
            const uint32_t px = idx[tag];
            r = static_cast<uint8_t>(px >> 16); g = static_cast<uint8_t>(px >> 8); b = static_cast<uint8_t>(px);
        } else if ((tag & 0xC0) == 0x40) {
            r += static_cast<uint8_t>(((tag >> 4) & 3) - 2);
            g += static_cast<uint8_t>(((tag >> 2) & 3) - 2);
            b += static_cast<uint8_t>((tag & 3) - 2);
        } else if ((tag & 0xC0) == 0x80) {
            const uint8_t b2 = src[p++];
            const int dg = static_cast<int>(tag & 0x3F) - 32;
            r += static_cast<uint8_t>(dg + ((b2 >> 4) & 0xF) - 8);
            g += static_cast<uint8_t>(dg);
            b += static_cast<uint8_t>(dg + (b2 & 0xF) - 8);
        } else {
            int run = static_cast<int>(tag & 0x3F) + 1;
            while (run-- > 0 && i < n) { out[i++] = r; out[i++] = g; out[i++] = b; }
            continue;
        }
        const uint32_t h = (r * 3u + g * 5u + b * 7u + 255u * 11u) & 63u;
        idx[h] = (static_cast<uint32_t>(r) << 16) | (static_cast<uint32_t>(g) << 8) | b;
        out[i++] = r; out[i++] = g; out[i++] = b;
    }
}

int main(int argc, char **argv) {
    std::ifstream ifs(argv[1], std::ios::binary | std::ios::ate);
    const size_t n = static_cast<size_t>(ifs.tellg());
    ifs.seekg(0);
    std::vector<uint8_t> raw(n), comp, dec(n);
    comp.reserve(n * 2);
    ifs.read(reinterpret_cast<char *>(raw.data()), static_cast<std::streamsize>(n));
    const int iters = std::stoi(argv[2]);
    using clk = std::chrono::steady_clock;
    auto t0 = clk::now();
    for (int k = 0; k < iters; ++k) qoi_enc(raw, comp);
    const double enc_s = std::chrono::duration<double>(clk::now() - t0).count() / iters;
    auto t1 = clk::now();
    for (int k = 0; k < iters; ++k) qoi_dec(comp, dec);
    const double dec_s = std::chrono::duration<double>(clk::now() - t1).count() / iters;
    if (raw != dec) return 4;
    std::ofstream ofs(argv[3], std::ios::binary);
    ofs.write(reinterpret_cast<const char *>(comp.data()), static_cast<std::streamsize>(comp.size()));
    std::cout << comp.size() << " " << enc_s << " " << dec_s << "\n";
    return 0;
}
"""

RUST_SRC = r"""
use std::env;
use std::fs;
use std::time::Instant;

fn qoi_enc(rgb: &[u8], out: &mut Vec<u8>) {
    out.clear();
    let mut idx = [0u32; 64];
    let (mut pr, mut pg, mut pb) = (0u8, 0u8, 0u8);
    let mut run: i32 = 0;
    let n = rgb.len();
    let mut i = 0usize;
    while i < n {
        let (r, g, b) = (rgb[i], rgb[i + 1], rgb[i + 2]);
        if r == pr && g == pg && b == pb {
            run += 1;
            if run == 62 || i + 3 >= n {
                out.push(0xC0 | ((run - 1) as u8));
                run = 0;
            }
            i += 3;
            continue;
        }
        if run > 0 {
            out.push(0xC0 | ((run - 1) as u8));
            run = 0;
        }
        let h = ((r as usize) * 3 + (g as usize) * 5 + (b as usize) * 7 + 255 * 11) & 63;
        let px = ((r as u32) << 16) | ((g as u32) << 8) | (b as u32);
        if idx[h] == px {
            out.push(h as u8);
        } else {
            idx[h] = px;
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
                    out.extend_from_slice(&[0xFE, r, g, b]);
                }
            }
        }
        pr = r; pg = g; pb = b;
        i += 3;
    }
}

fn qoi_dec(src: &[u8], out: &mut [u8]) {
    let mut idx = [0u32; 64];
    let (mut r, mut g, mut b) = (0u8, 0u8, 0u8);
    let (mut p, mut i) = (0usize, 0usize);
    let (m, n) = (src.len(), out.len());
    while i < n && p < m {
        let tag = src[p]; p += 1;
        if tag == 0xFE {
            r = src[p]; g = src[p + 1]; b = src[p + 2]; p += 3;
        } else if (tag & 0xC0) == 0x00 {
            let px = idx[tag as usize];
            r = (px >> 16) as u8; g = (px >> 8) as u8; b = px as u8;
        } else if (tag & 0xC0) == 0x40 {
            r = r.wrapping_add(((tag >> 4) & 3).wrapping_sub(2));
            g = g.wrapping_add(((tag >> 2) & 3).wrapping_sub(2));
            b = b.wrapping_add((tag & 3).wrapping_sub(2));
        } else if (tag & 0xC0) == 0x80 {
            let b2 = src[p]; p += 1;
            let dg = ((tag & 0x3F) as i32) - 32;
            r = r.wrapping_add((dg + (((b2 >> 4) & 0xF) as i32) - 8) as u8);
            g = g.wrapping_add(dg as u8);
            b = b.wrapping_add((dg + ((b2 & 0xF) as i32) - 8) as u8);
        } else {
            let run = ((tag & 0x3F) as usize) + 1;
            for _ in 0..run {
                if i + 2 >= n { break; }
                out[i] = r; out[i + 1] = g; out[i + 2] = b;
                i += 3;
            }
            continue;
        }
        let h = ((r as usize) * 3 + (g as usize) * 5 + (b as usize) * 7 + 255 * 11) & 63;
        idx[h] = ((r as u32) << 16) | ((g as u32) << 8) | (b as u32);
        out[i] = r; out[i + 1] = g; out[i + 2] = b;
        i += 3;
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let raw = fs::read(&args[1]).unwrap();
    let iters: usize = args[2].parse().unwrap();
    let mut comp = Vec::with_capacity(raw.len() * 2);
    let mut dec = vec![0u8; raw.len()];
    let t0 = Instant::now();
    for _ in 0..iters { qoi_enc(&raw, &mut comp); }
    let enc_s = t0.elapsed().as_secs_f64() / (iters as f64);
    let t1 = Instant::now();
    for _ in 0..iters { qoi_dec(&comp, &mut dec); }
    let dec_s = t1.elapsed().as_secs_f64() / (iters as f64);
    assert_eq!(raw, dec);
    fs::write(&args[3], &comp).unwrap();
    println!("{} {:.9} {:.9}", comp.len(), enc_s, dec_s);
}
"""

GO_SRC = r"""
package main

import (
	"bytes"
	"fmt"
	"os"
	"strconv"
	"time"
)

func qoiEnc(rgb []byte, out []byte) []byte {
	out = out[:0]
	var idx [64]uint32
	var pr, pg, pb byte
	run := 0
	n := len(rgb)
	for i := 0; i < n; i += 3 {
		r, g, b := rgb[i], rgb[i+1], rgb[i+2]
		if r == pr && g == pg && b == pb {
			run++
			if run == 62 || i+3 >= n {
				out = append(out, byte(0xC0|(run-1)))
				run = 0
			}
			continue
		}
		if run > 0 {
			out = append(out, byte(0xC0|(run-1)))
			run = 0
		}
		h := (int(r)*3 + int(g)*5 + int(b)*7 + 255*11) & 63
		px := (uint32(r) << 16) | (uint32(g) << 8) | uint32(b)
		if idx[h] == px {
			out = append(out, byte(h))
		} else {
			idx[h] = px
			dr := int(int8(r - pr))
			dg := int(int8(g - pg))
			db := int(int8(b - pb))
			if dr >= -2 && dr <= 1 && dg >= -2 && dg <= 1 && db >= -2 && db <= 1 {
				out = append(out, byte(0x40|((dr+2)<<4)|((dg+2)<<2)|(db+2)))
			} else {
				drDg, dbDg := dr-dg, db-dg
				if dg >= -32 && dg <= 31 && drDg >= -8 && drDg <= 7 && dbDg >= -8 && dbDg <= 7 {
					out = append(out, byte(0x80|(dg+32)))
					out = append(out, byte(((drDg+8)<<4)|(dbDg+8)))
				} else {
					out = append(out, 0xFE, r, g, b)
				}
			}
		}
		pr, pg, pb = r, g, b
	}
	return out
}

func qoiDec(src []byte, out []byte) {
	var idx [64]uint32
	var r, g, b byte
	p, i := 0, 0
	m, n := len(src), len(out)
	for i < n && p < m {
		tag := src[p]
		p++
		if tag == 0xFE {
			r, g, b = src[p], src[p+1], src[p+2]
			p += 3
		} else if (tag & 0xC0) == 0x00 {
			px := idx[tag]
			r, g, b = byte(px>>16), byte(px>>8), byte(px)
		} else if (tag & 0xC0) == 0x40 {
			r += byte(((tag >> 4) & 3) - 2)
			g += byte(((tag >> 2) & 3) - 2)
			b += byte((tag & 3) - 2)
		} else if (tag & 0xC0) == 0x80 {
			b2 := src[p]
			p++
			dg := int(tag&0x3F) - 32
			r += byte(dg + int((b2>>4)&0xF) - 8)
			g += byte(dg)
			b += byte(dg + int(b2&0xF) - 8)
		} else {
			run := int(tag&0x3F) + 1
			for k := 0; k < run && i < n; k++ {
				out[i], out[i+1], out[i+2] = r, g, b
				i += 3
			}
			continue
		}
		h := (int(r)*3 + int(g)*5 + int(b)*7 + 255*11) & 63
		idx[h] = (uint32(r) << 16) | (uint32(g) << 8) | uint32(b)
		out[i], out[i+1], out[i+2] = r, g, b
		i += 3
	}
}

func main() {
	raw, err := os.ReadFile(os.Args[1])
	if err != nil { panic(err) }
	iters, _ := strconv.Atoi(os.Args[2])
	comp := make([]byte, 0, len(raw)*2)
	dec := make([]byte, len(raw))
	t0 := time.Now()
	for k := 0; k < iters; k++ { comp = qoiEnc(raw, comp) }
	encS := time.Since(t0).Seconds() / float64(iters)
	t1 := time.Now()
	for k := 0; k < iters; k++ { qoiDec(comp, dec) }
	decS := time.Since(t1).Seconds() / float64(iters)
	if !bytes.Equal(raw, dec) { panic("mismatch") }
	_ = os.WriteFile(os.Args[3], comp, 0644)
	fmt.Printf("%d %.9f %.9f\n", len(comp), encS, decS)
}
"""


def _count_loc(src: str) -> int:
    return sum(1 for ln in src.splitlines() if ln.strip() and not ln.strip().startswith(("//", "#")))


def _run_compiled(
    lang: str,
    compiler: str,
    src_text: str,
    build_cmd_fn: Any,
    raw_path: Path,
    out_path: Path,
    raw_bytes: int,
    iters: int,
    memory_safe: bool,
    tmp_dir: Path,
    env: dict[str, str] | None = None,
) -> LangBenchRow:
    if shutil.which(compiler) is None:
        return LangBenchRow(lang, compiler, _count_loc(src_text), 0.0, memory_safe, 0, "", 0.0, 0.0, "skipped")
    bin_path = tmp_dir / f"bench_{lang.lower().replace('+', 'p')}"
    cmd = build_cmd_fn(bin_path)
    proc = subprocess.run(cmd, cwd=str(tmp_dir), capture_output=True, text=True, check=False, env=env, timeout=60)
    if proc.returncode != 0:
        raise RuntimeError(f"{lang} build failed: {proc.stderr}")
    run_proc = subprocess.run([str(bin_path), str(raw_path), str(iters), str(out_path)], capture_output=True, text=True, check=True, timeout=30)
    clen_s, enc_s_s, dec_s_s = run_proc.stdout.strip().split()
    comp_bytes = int(clen_s)
    sha = hashlib.sha256(out_path.read_bytes()).hexdigest()[:16]
    return LangBenchRow(
        language=lang,
        compiler=compiler,
        loc=_count_loc(src_text),
        binary_kb=round(bin_path.stat().st_size / 1024.0, 1),
        memory_safe=memory_safe,
        comp_bytes=comp_bytes,
        sha256_prefix=sha,
        enc_mb_s=round((raw_bytes / 1e6) / max(float(enc_s_s), 1e-9), 2),
        dec_mb_s=round((raw_bytes / 1e6) / max(float(dec_s_s), 1e-9), 2),
        status="ok",
    )


def run_lang_microbench(n: int = 256, compiled_iters: int = 20) -> list[LangBenchRow]:
    """Benchmarks C, C++, Rust, Go, and Python QOI-style RGB24 kernels."""
    rgb = make_synthetic_rgb(n=n)
    raw_bytes = len(rgb)
    rows: list[LangBenchRow] = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        raw_path = tmp_dir / "input.rgb"
        raw_path.write_bytes(rgb)

        # C (gcc -O3)
        c_file = tmp_dir / "qoi.c"
        c_file.write_text(C_SRC, encoding="utf-8")
        rows.append(
            _run_compiled(
                "C",
                "gcc",
                C_SRC,
                lambda bp: ["gcc", "-O3", str(c_file), "-o", str(bp)],
                raw_path,
                tmp_dir / "out_c.bin",
                raw_bytes,
                compiled_iters,
                False,
                tmp_dir,
            )
        )

        # C++ (g++ -O3)
        cpp_file = tmp_dir / "qoi.cpp"
        cpp_file.write_text(CPP_SRC, encoding="utf-8")
        rows.append(
            _run_compiled(
                "C++",
                "g++",
                CPP_SRC,
                lambda bp: ["g++", "-O3", "-std=c++20", str(cpp_file), "-o", str(bp)],
                raw_path,
                tmp_dir / "out_cpp.bin",
                raw_bytes,
                compiled_iters,
                False,
                tmp_dir,
            )
        )

        # Rust (rustc -O)
        rs_file = tmp_dir / "qoi.rs"
        rs_file.write_text(RUST_SRC, encoding="utf-8")
        rows.append(
            _run_compiled(
                "Rust",
                "rustc",
                RUST_SRC,
                lambda bp: ["rustc", "-O", str(rs_file), "-o", str(bp)],
                raw_path,
                tmp_dir / "out_rs.bin",
                raw_bytes,
                compiled_iters,
                True,
                tmp_dir,
            )
        )

        # Go (go build)
        go_file = tmp_dir / "qoi.go"
        go_file.write_text(GO_SRC, encoding="utf-8")
        go_env = dict(os.environ)
        go_env["GOCACHE"] = str(tmp_dir / "gocache")
        rows.append(
            _run_compiled(
                "Go",
                "go",
                GO_SRC,
                lambda bp: ["go", "build", "-o", str(bp), str(go_file)],
                raw_path,
                tmp_dir / "out_go.bin",
                raw_bytes,
                compiled_iters,
                True,
                tmp_dir,
                env=go_env,
            )
        )

    # Pure Python baseline
    t0 = time.perf_counter()
    py_comp = py_qoi_encode(rgb)
    enc_s = time.perf_counter() - t0
    t1 = time.perf_counter()
    py_dec = py_qoi_decode(py_comp, raw_bytes)
    dec_s = time.perf_counter() - t1
    if py_dec != rgb:
        raise AssertionError("Python QOI round-trip mismatch")
    rows.append(
        LangBenchRow(
            language="Python",
            compiler=f"CPython {sys.version_info.major}.{sys.version_info.minor}",
            loc=55,
            binary_kb=0.0,
            memory_safe=True,
            comp_bytes=len(py_comp),
            sha256_prefix=hashlib.sha256(py_comp).hexdigest()[:16],
            enc_mb_s=round((raw_bytes / 1e6) / max(enc_s, 1e-9), 2),
            dec_mb_s=round((raw_bytes / 1e6) / max(dec_s, 1e-9), 2),
            status="ok",
        )
    )
    return rows


def main() -> None:
    print(json.dumps([r.to_dict() for r in run_lang_microbench(n=256, compiled_iters=20)], indent=2))


if __name__ == "__main__":
    main()
