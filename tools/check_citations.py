"""Validate (verify) tokens, BibTeX key parity, primary-source links, and HTTP/DOI reachability."""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

import requests

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._common import (  # noqa: E402
    VERIFY_RE,
    discover_bibtex_files,
    discover_book_qmds,
    parse_bibtex_file,
    strip_code_blocks,
    strip_fenced_code,
)

CITE_BRACKET_RE = re.compile(r"\[([^\[\]\n]*@[A-Za-z0-9_.:-]+[^\[\]\n]*)\]")
CITE_KEY_RE = re.compile(r"@([A-Za-z0-9_.:-]+)")
MD_HTTP_LINK_RE = re.compile(r"\[[^\]]+\]\((https?://(?:\([^)\s]*\)|[^)\s])+)\)")
BARE_DOI_URL_RE = re.compile(r"https?://doi\.org/(?:\([^)\s\]\"'`]*\)|[^)\s\]\"'`])+")
DOI_VALUE_RE = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/)?10\.\d{4,9}/\S+$", re.IGNORECASE)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)
CROSSREF_STOPWORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "from",
        "using",
        "via",
        "into",
        "over",
        "under",
        "about",
        "international",
        "conference",
        "journal",
        "proceedings",
        "ieee",
        "acm",
    }
)


def _normalize_doi(raw: str) -> str | None:
    cleaned = raw.strip().rstrip(".,;:)")
    m = re.match(r"^(?:https?://(?:dx\.)?doi\.org/)?(10\.\d{4,9}/\S+)$", cleaned, re.IGNORECASE)
    return m.group(1) if m else None


def _significant_tokens(text: str) -> set[str]:
    cleaned = re.sub(r"[{}]", " ", text.lower())
    tokens = set(re.findall(r"[a-z0-9]{3,}", cleaned))
    return tokens - CROSSREF_STOPWORDS


def extract_citation_keys(text: str) -> set[str]:
    """Extract Pandoc [@key] citation keys from Markdown/Quarto prose."""
    cleaned = strip_code_blocks(text)
    keys: set[str] = set()
    for bracket in CITE_BRACKET_RE.finditer(cleaned):
        for key_match in CITE_KEY_RE.finditer(bracket.group(1)):
            key = key_match.group(1)
            if not key.startswith(("sec-", "fig-", "tbl-", "eq-")):
                keys.add(key)
    return keys


def count_verify_tokens(paths: list[Path], root: Path) -> dict[str, int]:
    """Count (verify) tokens outside fenced code blocks per file."""
    counts: dict[str, int] = {}
    for p in paths:
        cleaned = strip_fenced_code(p.read_text(encoding="utf-8"))
        n = len(VERIFY_RE.findall(cleaned))
        if n > 0:
            counts[p.relative_to(root).as_posix()] = n
    return counts


def _check_primary_source_section(dossier_path: Path, root: Path) -> list[str]:
    """Verify every item in Primary Sources sections of a research dossier has a clickable link."""
    errors: list[str] = []
    text = strip_code_blocks(dossier_path.read_text(encoding="utf-8"))
    lines = text.splitlines()
    in_primary = False
    primary_level = 0
    rel = dossier_path.relative_to(root).as_posix()

    for lineno, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        h_match = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if h_match:
            level = len(h_match.group(1))
            title = h_match.group(2).lower()
            if "primary source" in title:
                in_primary = True
                primary_level = level
            elif in_primary and level <= primary_level:
                in_primary = False
            continue

        if not in_primary or not stripped:
            continue

        is_bullet = bool(re.match(r"^(?:[-*+]|\d+\.)\s+", stripped))
        is_table_row = stripped.startswith("|") and not re.match(r"^\|[\s:|-]+\|$", stripped)
        if is_table_row and any(
            hdr in stripped.lower() for hdr in ("| source", "| title", "| reference", "| id |")
        ):
            continue

        if (is_bullet or is_table_row) and not (
            MD_HTTP_LINK_RE.search(stripped) or BARE_DOI_URL_RE.search(stripped)
        ):
            errors.append(
                f"{rel}:{lineno}: primary source entry lacks clickable [Title](https://...) or DOI URL"
            )
    return errors


def _load_url_cache(cache_path: Path) -> dict[str, dict[str, Any]]:
    if not cache_path.exists():
        return {}
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def _save_url_cache(cache_path: Path, cache: dict[str, dict[str, Any]]) -> None:
    cache_path.write_text(json.dumps(cache, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def check_url_liveness(
    urls: set[str],
    cache_path: Path,
    ttl_seconds: int = 7 * 86400,
    timeout: float = 12.0,
    session: requests.Session | None = None,
) -> tuple[list[str], list[str]]:
    """Check HTTP/DOI reachability with local JSON caching. Returns (errors, warnings)."""
    cache = _load_url_cache(cache_path)
    now = time.time()
    errors: list[str] = []
    warnings: list[str] = []
    owns_session = session is None
    sess = session or requests.Session()
    headers = {"User-Agent": "compression-book-link-checker/1.0 (+https://github.com/schwehr/compression-book)"}

    try:
        for url in sorted(urls):
            cached = cache.get(url)
            if cached and (now - cached.get("checked_at", 0)) < ttl_seconds:
                status = cached.get("status", 0)
                ok = cached.get("ok", False)
                if not ok:
                    msg = f"URL failed (cached status={status}): {url}"
                    if status in (403, 429):
                        warnings.append(msg)
                    else:
                        errors.append(msg)
                continue

            status = 0
            ok = False
            err_detail = ""
            try:
                resp = sess.head(url, allow_redirects=True, timeout=timeout, headers=headers)
                status = resp.status_code
                if status in (403, 405, 406, 501):
                    resp = sess.get(url, allow_redirects=True, timeout=timeout, headers=headers, stream=True)
                    status = resp.status_code
                    resp.close()
                ok = 200 <= status < 400
            except requests.RequestException as exc:
                err_detail = str(exc)

            cache[url] = {"status": status, "ok": ok, "checked_at": now, "error": err_detail}
            if not ok:
                detail = f"status={status}" if status else err_detail
                msg = f"URL unreachable ({detail}): {url}"
                if status in (403, 429):
                    warnings.append(msg)
                else:
                    errors.append(msg)
    finally:
        if owns_session:
            sess.close()
        _save_url_cache(cache_path, cache)

    return errors, warnings


def check_doi_titles(
    doi_expectations: list[tuple[str, str, str]],
    cache_path: Path,
    ttl_seconds: int = 30 * 86400,
    timeout: float = 12.0,
    session: requests.Session | None = None,
    crossref_base_url: str = "https://api.crossref.org/works",
) -> tuple[list[str], list[str]]:
    """Verify DOI Crossref metadata titles/authors match cited text. Returns (errors, warnings)."""
    cache = _load_url_cache(cache_path)
    now = time.time()
    errors: list[str] = []
    warnings: list[str] = []
    owns_session = session is None
    sess = session or requests.Session()
    headers = {"User-Agent": "compression-book-link-checker/1.0 (+https://github.com/schwehr/compression-book)"}

    try:
        for location, doi, context_text in doi_expectations:
            cache_key = f"crossref:{doi.lower()}"
            cached = cache.get(cache_key)
            meta_title = ""
            meta_authors: list[str] = []
            fetch_ok = False
            if cached and (now - cached.get("checked_at", 0)) < ttl_seconds:
                meta_title = str(cached.get("title", ""))
                meta_authors = list(cached.get("authors", []))
                fetch_ok = bool(cached.get("ok", False))
            else:
                url = f"{crossref_base_url.rstrip('/')}/{doi}"
                try:
                    resp = sess.get(url, timeout=timeout, headers=headers)
                    if resp.status_code == 200:
                        msg = resp.json().get("message", {})
                        titles = msg.get("title") or []
                        meta_title = str(titles[0]) if titles else ""
                        meta_authors = [
                            str(a.get("family", "")).strip()
                            for a in (msg.get("author") or [])
                            if a.get("family")
                        ]
                        fetch_ok = bool(meta_title)
                    else:
                        warnings.append(f"Crossref lookup status={resp.status_code} for {doi} ({location})")
                except (requests.RequestException, ValueError) as exc:
                    warnings.append(f"Crossref lookup failed for {doi} ({location}): {exc}")
                cache[cache_key] = {
                    "ok": fetch_ok,
                    "title": meta_title,
                    "authors": meta_authors,
                    "checked_at": now,
                }

            if not fetch_ok or not meta_title:
                continue

            expected_tokens = _significant_tokens(meta_title) | _significant_tokens(" ".join(meta_authors))
            ctx_tokens = _significant_tokens(context_text)
            if expected_tokens and ctx_tokens and not (expected_tokens & ctx_tokens):
                errors.append(
                    f"{location}: DOI '{doi}' resolves to unrelated Crossref title '{meta_title}'"
                )
    finally:
        if owns_session:
            sess.close()
        _save_url_cache(cache_path, cache)

    return errors, warnings


def run_citation_checks(
    root: Path,
    require_primary_links: bool = False,
    check_urls: bool = False,
    check_doi_titles_flag: bool = False,
    allow_verify: bool = False,
    cache_file: Path | None = None,
    session: requests.Session | None = None,
    scope: str = "all",
    crossref_base_url: str = "https://api.crossref.org/works",
) -> tuple[list[str], list[str], dict[str, int]]:
    """Run all citation, BibTeX parity, primary-link, and (verify) checks."""
    errors: list[str] = []
    warnings: list[str] = []
    urls_to_check: set[str] = set()
    doi_expectations: list[tuple[str, str, str]] = []

    qmds = discover_book_qmds(root)
    all_qmds = [p for group in qmds.values() for p in group] if scope in ("all", "book") else []
    research_dir = root / "research"
    research_files = (
        sorted(research_dir.glob("r-*.md"))
        if scope in ("all", "research") and research_dir.is_dir()
        else []
    )

    verify_counts = count_verify_tokens(all_qmds + research_files, root)
    if verify_counts and not allow_verify:
        total_v = sum(verify_counts.values())
        details = ", ".join(f"{k}:{v}" for k, v in verify_counts.items())
        errors.append(f"Found {total_v} unresolved (verify) token(s): {details}")

    # Load BIBLIOGRAPHY.bib if present
    master_bib_path = root / "BIBLIOGRAPHY.bib"
    master_keys: set[str] = set()
    if scope in ("all", "book") and master_bib_path.exists():
        for entry in parse_bibtex_file(master_bib_path):
            master_keys.add(entry.key)

    # Check paired .bibtex files and entry links
    bib_files = discover_bibtex_files(root) if scope in ("all", "book") else []
    for bib_path in bib_files:
        rel_bib = bib_path.relative_to(root).as_posix()
        try:
            entries = parse_bibtex_file(bib_path)
        except ValueError as exc:
            errors.append(f"{rel_bib}: {exc}")
            continue
        for entry in entries:
            link = entry.primary_link
            if require_primary_links:
                if not link:
                    errors.append(f"{rel_bib}: entry '@{entry.key}' missing url or doi field")
                elif "doi" in entry.fields and not DOI_VALUE_RE.match(entry.fields["doi"].strip()):
                    if not entry.fields.get("url", "").startswith(("http://", "https://")):
                        errors.append(f"{rel_bib}: entry '@{entry.key}' has malformed doi '{entry.fields['doi']}'")
                elif not link.startswith(("http://", "https://")):
                    errors.append(f"{rel_bib}: entry '@{entry.key}' has non-HTTP link '{link}'")
            if link and link.startswith(("http://", "https://")):
                urls_to_check.add(link)
            doi_val = _normalize_doi(entry.fields.get("doi", "") or entry.fields.get("url", ""))
            if doi_val:
                ctx = f"{entry.fields.get('title', '')} {entry.fields.get('author', '')}".strip()
                if ctx:
                    doi_expectations.append((f"{rel_bib}:@{entry.key}", doi_val, ctx))

    # Check QMD paired .bibtex and [@key] parity
    qmd_targets = (qmds["chapters"] + qmds["appendices"]) if scope in ("all", "book") else []
    for qmd in qmd_targets:
        rel_qmd = qmd.relative_to(root).as_posix()
        paired_bib = qmd.with_suffix(".bibtex")
        if not paired_bib.exists():
            errors.append(f"{rel_qmd}: missing paired .bibtex file ({paired_bib.name})")
            paired_keys: set[str] = set()
        else:
            paired_keys = {e.key for e in parse_bibtex_file(paired_bib)}

        cited_keys = extract_citation_keys(qmd.read_text(encoding="utf-8"))
        for key in sorted(cited_keys):
            if key not in paired_keys:
                errors.append(f"{rel_qmd}: citation '[@{key}]' missing from {paired_bib.name}")
            if master_bib_path.exists() and key not in master_keys:
                errors.append(f"{rel_qmd}: citation '[@{key}]' missing from BIBLIOGRAPHY.bib")

    # Check research dossiers
    for doc in research_files:
        rel_doc = doc.relative_to(root).as_posix()
        if require_primary_links:
            errors.extend(_check_primary_source_section(doc, root))
        text = strip_code_blocks(doc.read_text(encoding="utf-8"))
        for m in MD_HTTP_LINK_RE.finditer(text):
            urls_to_check.add(m.group(1).rstrip(".,;:"))
        for m in BARE_DOI_URL_RE.finditer(text):
            urls_to_check.add(m.group(0).rstrip(".,;:"))
        for lineno, raw_line in enumerate(text.splitlines(), start=1):
            for m in BARE_DOI_URL_RE.finditer(raw_line):
                doi_val = _normalize_doi(m.group(0))
                if doi_val:
                    line_ctx = re.sub(r"https?://\S+", " ", raw_line)
                    doi_expectations.append((f"{rel_doc}:{lineno}", doi_val, line_ctx))

    cache_path = cache_file or (root / ".url_cache.json")
    if check_urls and urls_to_check:
        url_errs, url_warns = check_url_liveness(urls_to_check, cache_path=cache_path, session=session)
        errors.extend(url_errs)
        warnings.extend(url_warns)

    if check_doi_titles_flag and doi_expectations:
        doi_errs, doi_warns = check_doi_titles(
            doi_expectations,
            cache_path=cache_path,
            session=session,
            crossref_base_url=crossref_base_url,
        )
        errors.extend(doi_errs)
        warnings.extend(doi_warns)

    return errors, warnings, verify_counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate citations, primary links, and (verify) tags.")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Repository root.")
    parser.add_argument(
        "--require-primary-links",
        action="store_true",
        help="Require url/doi on every BibTeX entry and clickable links in research Primary Sources.",
    )
    parser.add_argument(
        "--check-urls",
        action="store_true",
        help="Verify HTTP/DOI reachability with local JSON caching.",
    )
    parser.add_argument(
        "--check-doi-titles",
        action="store_true",
        help="Verify DOI Crossref metadata titles/authors match the citing context.",
    )
    parser.add_argument(
        "--allow-verify",
        action="store_true",
        help="Report (verify) token counts without failing.",
    )
    parser.add_argument("--cache-file", type=Path, default=None, help="Path to JSON URL cache.")
    parser.add_argument(
        "--scope",
        choices=("all", "book", "research"),
        default="all",
        help="Scope of files to check.",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()

    errors, warnings, verify_counts = run_citation_checks(
        root,
        require_primary_links=args.require_primary_links,
        check_urls=args.check_urls,
        check_doi_titles_flag=args.check_doi_titles,
        allow_verify=args.allow_verify,
        cache_file=args.cache_file,
        scope=args.scope,
    )
    for w in warnings:
        print(f"WARNING: {w}", file=sys.stderr)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    total_v = sum(verify_counts.values())
    print(f"OK: citation and primary-link checks passed ((verify) count={total_v}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
