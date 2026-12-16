"""Unit tests for Chapter 28 multi-language compression kernel micro-benchmark."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lang_microbench_demo import run_lang_microbench


def test_cross_language_bit_exact_parity() -> None:
    rows = run_lang_microbench(n=128, compiled_iters=10)
    ok_rows = [r for r in rows if r.status == "ok"]
    assert any(r.language == "Python" for r in ok_rows)

    # Every compiled and interpreted runtime must emit bit-identical QOI bytes
    prefixes = {r.sha256_prefix for r in ok_rows}
    sizes = {r.comp_bytes for r in ok_rows}
    assert len(prefixes) == 1
    assert len(sizes) == 1

    # Native compiled runtimes must outperform pure CPython substantially on pixel loops
    py_row = next(r for r in ok_rows if r.language == "Python")
    native_rows = [r for r in ok_rows if r.language in ("C", "C++", "Rust", "Go")]
    assert len(native_rows) >= 1
    for nr in native_rows:
        assert nr.enc_mb_s > py_row.enc_mb_s * 5.0
        assert nr.dec_mb_s > py_row.dec_mb_s * 5.0
