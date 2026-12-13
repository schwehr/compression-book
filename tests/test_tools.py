"""Unit and integration tests for repository QA tools in tools/."""

from __future__ import annotations

import http.server
import json
import threading
from pathlib import Path

import pandas as pd

from tools.build_bibliography import main as bib_main
from tools.check_bench_consistency import main as bench_main
from tools.check_book import main as book_main
from tools.check_citations import main as cite_main
from tools.check_citations import run_citation_checks
from tools.check_xrefs import main as xref_main
from tools.generate_reviews import main as review_main

REPO_ROOT = Path(__file__).resolve().parent.parent


def _valid_chapter_text(extra_cite: str = "shannon1948", extra_verify: str = "") -> str:
    filler = " ".join(["compression"] * 20)
    return f"""---
title: "Chapter 1: Why Compression Works"
subtitle: "Part I — Foundations"
---

**In this chapter.** Learn why compression works across images and arrays. {extra_verify}

## 1.1 Core Intuition & Concrete Problem {{#sec-ch01-intuition}}

See @sec-ch01-worked and [@{extra_cite}]. {filler}

::: {{.callout-note title="Intuition Check"}}
Redundancy allows shorter descriptions.
:::

## 1.2 Worked Example {{#sec-ch01-worked}}

Hand-compress an 8x8 block.

## Benchmark Spotlight {{#sec-ch01-benchmark}}

<!-- bench:query file="bench_results.parquet" filter="codec=='ZSTD'" metric="ratio" agg="median" expected="2.5" tol="0.05" -->

## Media, Hardware & Access {{#sec-ch01-media}}

Disk vs. RAM tradeoffs.

## Failure, Security & Lineage {{#sec-ch01-failure}}

Truncation behavior.

## Try It Yourself {{#sec-ch01-try}}

Run the Python example.

## Key Takeaways {{#sec-ch01-takeaways}}

- Redundancy enables lossless coding.

## Exercises {{#sec-ch01-exercises}}

### Novice
Explain entropy intuitively.

### Intermediate
Compress a ramp in Python.

### Expert
Prove Kraft-McMillan.

## References {{#sec-ch01-references}}

::: {{#refs}}
:::
"""


def _write_minimal_repo(tmp_path: Path) -> None:
    (tmp_path / "book" / "front-matter").mkdir(parents=True)
    (tmp_path / "book" / "chapters").mkdir(parents=True)
    (tmp_path / "book" / "appendices").mkdir(parents=True)
    (tmp_path / "research").mkdir(parents=True)
    (tmp_path / "bench" / "results").mkdir(parents=True)

    (tmp_path / "_quarto.yml").write_text(
        """project:
  type: book
book:
  title: "Test Book"
  chapters:
    - index.qmd
    - book/chapters/ch01-test.qmd
    - book/references.qmd
""",
        encoding="utf-8",
    )
    (tmp_path / "index.qmd").write_text("# Preface {.unnumbered}\n\nWelcome.\n", encoding="utf-8")
    (tmp_path / "book" / "references.qmd").write_text("# References\n\n::: {#refs}\n:::\n", encoding="utf-8")
    (tmp_path / "book" / "chapters" / "ch01-test.qmd").write_text(
        _valid_chapter_text(), encoding="utf-8"
    )
    (tmp_path / "book" / "chapters" / "ch01-test.bibtex").write_text(
        """@article{shannon1948,
  author = {Shannon, Claude E.},
  title = {A Mathematical Theory of Communication},
  year = {1948},
  doi = {10.1002/j.1538-7305.1948.tb01338.x}
}
""",
        encoding="utf-8",
    )
    df = pd.DataFrame({"codec": ["ZSTD", "ZSTD"], "ratio": [2.4, 2.6]})
    df.to_parquet(tmp_path / "bench" / "results" / "bench_results.parquet", index=False)


def test_repo_root_scaffold_passes_all_tools() -> None:
    """All QA tools pass cleanly on the live Phase 0 repository scaffold."""
    assert bib_main(["--root", str(REPO_ROOT), "--check"]) == 0
    assert book_main(["--root", str(REPO_ROOT)]) == 0
    assert xref_main(["--root", str(REPO_ROOT)]) == 0
    assert cite_main(["--root", str(REPO_ROOT), "--scope", "book", "--require-primary-links"]) == 0
    assert bench_main(["--root", str(REPO_ROOT)]) == 0


def test_build_bibliography_merge_and_conflict(tmp_path: Path) -> None:
    _write_minimal_repo(tmp_path)
    assert bib_main(["--root", str(tmp_path)]) == 0
    assert bib_main(["--root", str(tmp_path), "--check"]) == 0
    merged = (tmp_path / "BIBLIOGRAPHY.bib").read_text(encoding="utf-8")
    assert "shannon1948" in merged

    # Conflicting duplicate key in another .bibtex must fail
    (tmp_path / "book" / "appendices" / "app-a-test.bibtex").write_text(
        """@article{shannon1948,
  author = {Shannon, C. E.},
  title = {Different Title},
  year = {1949},
  url = {https://example.org/other}
}
""",
        encoding="utf-8",
    )
    assert bib_main(["--root", str(tmp_path)]) == 1


def test_check_book_validates_template_and_words(tmp_path: Path) -> None:
    _write_minimal_repo(tmp_path)
    assert book_main(["--root", str(tmp_path), "--min-words", "10", "--max-words", "500"]) == 0
    # Default min-words=4000 catches short draft
    assert book_main(["--root", str(tmp_path)]) == 1
    # Missing required section fails even with --skip-word-count
    (tmp_path / "book" / "chapters" / "ch01-test.qmd").write_text(
        "---\ntitle: Test\nsubtitle: Part I\n---\n\nShort text without sections.\n",
        encoding="utf-8",
    )
    assert book_main(["--root", str(tmp_path), "--skip-word-count"]) == 1


def test_check_xrefs_parity_and_broken_ref(tmp_path: Path) -> None:
    _write_minimal_repo(tmp_path)
    assert xref_main(["--root", str(tmp_path)]) == 0

    # Unregistered chapter fails
    (tmp_path / "book" / "chapters" / "ch02-extra.qmd").write_text(
        "---\ntitle: Extra\n---\nBody\n", encoding="utf-8"
    )
    assert xref_main(["--root", str(tmp_path)]) == 1
    (tmp_path / "book" / "chapters" / "ch02-extra.qmd").unlink()

    # Broken @fig- reference fails
    p = tmp_path / "book" / "chapters" / "ch01-test.qmd"
    p.write_text(p.read_text(encoding="utf-8") + "\nSee @fig-missing.\n", encoding="utf-8")
    assert xref_main(["--root", str(tmp_path)]) == 1


def test_check_citations_verify_parity_and_url_cache(tmp_path: Path) -> None:
    _write_minimal_repo(tmp_path)
    assert bib_main(["--root", str(tmp_path)]) == 0
    assert cite_main(["--root", str(tmp_path), "--require-primary-links"]) == 0

    # (verify) fails unless --allow-verify is set
    p = tmp_path / "book" / "chapters" / "ch01-test.qmd"
    p.write_text(_valid_chapter_text(extra_verify="Date 1948 (verify)."), encoding="utf-8")
    assert cite_main(["--root", str(tmp_path), "--require-primary-links"]) == 1
    assert cite_main(["--root", str(tmp_path), "--require-primary-links", "--allow-verify"]) == 0

    # Missing primary link in research dossier fails --require-primary-links
    dossier = tmp_path / "research" / "r-sample.md"
    dossier.write_text(
        "## Primary Sources Catalog\n\n- Unlinked paper without URL\n", encoding="utf-8"
    )
    assert cite_main(["--root", str(tmp_path), "--require-primary-links", "--allow-verify"]) == 1

    # Local HTTP server test for --check-urls + JSON cache
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_HEAD(self) -> None:
            self.send_response(200 if self.path == "/ok" else 404)
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        dossier.write_text(
            f"## Primary Sources Catalog\n\n- [Local Spec](http://127.0.0.1:{port}/ok)\n",
            encoding="utf-8",
        )
        # Clean chapter without (verify) and bib using local URL
        p.write_text(_valid_chapter_text(extra_cite="local2026"), encoding="utf-8")
        (tmp_path / "book" / "chapters" / "ch01-test.bibtex").write_text(
            f"""@misc{{local2026,
  title = {{Local Spec}},
  url = {{http://127.0.0.1:{port}/ok}}
}}
""",
            encoding="utf-8",
        )
        assert bib_main(["--root", str(tmp_path)]) == 0
        cache_file = tmp_path / ".url_cache.json"
        assert (
            cite_main(
                [
                    "--root",
                    str(tmp_path),
                    "--require-primary-links",
                    "--check-urls",
                    "--cache-file",
                    str(cache_file),
                ]
            )
            == 0
        )
        cache_data = json.loads(cache_file.read_text(encoding="utf-8"))
        assert cache_data[f"http://127.0.0.1:{port}/ok"]["ok"] is True

        # Broken 404 URL must fail
        dossier.write_text(
            f"## Primary Sources Catalog\n\n- [Missing Spec](http://127.0.0.1:{port}/missing)\n",
            encoding="utf-8",
        )
        assert (
            cite_main(
                [
                    "--root",
                    str(tmp_path),
                    "--require-primary-links",
                    "--check-urls",
                    "--cache-file",
                    str(cache_file),
                ]
            )
            == 1
        )
    finally:
        server.shutdown()


def test_check_bench_consistency(tmp_path: Path) -> None:
    _write_minimal_repo(tmp_path)
    assert bench_main(["--root", str(tmp_path)]) == 0

    # Mismatched expectation fails
    p = tmp_path / "book" / "chapters" / "ch01-test.qmd"
    p.write_text(
        p.read_text(encoding="utf-8").replace('expected="2.5"', 'expected="9.9"'),
        encoding="utf-8",
    )
    assert bench_main(["--root", str(tmp_path)]) == 1


def test_generate_reviews(tmp_path: Path) -> None:
    _write_minimal_repo(tmp_path)
    (tmp_path / "research" / "r-info-theory.md").write_text("# Info Theory\n(verify)\n", encoding="utf-8")
    assert review_main(["--root", str(tmp_path), "--model", "claude-opus"]) == 0
    rev = tmp_path / "reviews" / "claude-opus" / "research__r-info-theory.review.md"
    assert rev.exists()
    content = rev.read_text(encoding="utf-8")
    assert "claude-opus" in content
    assert "count = 1" in content


def test_check_doi_titles_catches_mismatch(tmp_path: Path) -> None:
    _write_minimal_repo(tmp_path)
    (tmp_path / "book" / "chapters" / "ch01-test.bibtex").write_text(
        """@article{shannon1948,
  author = {Shannon, Claude E.},
  title = {A Mathematical Theory of Communication},
  year = {1948},
  doi = {10.1000/right}
}
""",
        encoding="utf-8",
    )
    assert bib_main(["--root", str(tmp_path)]) == 0

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path.endswith("/10.1000/right"):
                payload = {
                    "message": {
                        "title": ["A Mathematical Theory of Communication"],
                        "author": [{"family": "Shannon"}],
                    }
                }
            else:
                payload = {
                    "message": {
                        "title": ["Unrelated Cheese Ripening Study"],
                        "author": [{"family": "Dairy"}],
                    }
                }
            body = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        cache_file = tmp_path / ".url_cache.json"
        errs, _, _ = run_citation_checks(
            tmp_path,
            require_primary_links=True,
            check_doi_titles_flag=True,
            cache_file=cache_file,
            crossref_base_url=f"http://127.0.0.1:{port}/works",
        )
        assert errs == []

        (tmp_path / "research" / "r-sample.md").write_text(
            "## Primary Sources Catalog\n\n- [Chimp Lossless Floating-Point](https://doi.org/10.1000/wrong)\n",
            encoding="utf-8",
        )
        errs_bad, _, _ = run_citation_checks(
            tmp_path,
            require_primary_links=True,
            check_doi_titles_flag=True,
            cache_file=cache_file,
            crossref_base_url=f"http://127.0.0.1:{port}/works",
        )
        assert len(errs_bad) == 1
        assert "Unrelated Cheese Ripening Study" in errs_bad[0]
    finally:
        server.shutdown()
