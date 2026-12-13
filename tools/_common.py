"""Shared utilities for parsing Quarto YAML front matter, BibTeX, and book files."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

FRONT_MATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.DOTALL)
VERIFY_RE = re.compile(r"\(verify\)", re.IGNORECASE)
FENCED_CODE_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")


@dataclass(frozen=True)
class BibEntry:
    """Represents a single parsed BibTeX entry."""

    entry_type: str
    key: str
    fields: dict[str, str]
    raw: str
    source_path: Path

    @property
    def primary_link(self) -> str | None:
        """Return a normalized clickable primary URL from url or doi fields."""
        url = self.fields.get("url", "").strip()
        if url:
            return url
        doi = self.fields.get("doi", "").strip()
        if doi:
            if doi.startswith(("http://", "https://")):
                return doi
            return f"https://doi.org/{doi}"
        return None


def strip_fenced_code(text: str) -> str:
    """Remove fenced Markdown code blocks while keeping inline text."""
    return FENCED_CODE_RE.sub("", text)


def strip_code_blocks(text: str) -> str:
    """Remove fenced and inline Markdown code spans to avoid false positives."""
    no_fences = FENCED_CODE_RE.sub("", text)
    return INLINE_CODE_RE.sub("", no_fences)


def parse_front_matter(text: str) -> tuple[dict[str, Any] | None, str]:
    """Parse YAML front matter from a Markdown/Quarto document.

    Returns (metadata_dict, body_text). If no front matter exists, returns (None, text).
    """
    match = FRONT_MATTER_RE.match(text)
    if not match:
        return None, text
    raw_yaml = match.group(1)
    loaded = yaml.safe_load(raw_yaml)
    if loaded is None:
        loaded = {}
    if not isinstance(loaded, dict):
        raise ValueError("Front matter YAML must parse to a mapping")
    return loaded, text[match.end() :]


def _skip_ws_and_comments(text: str, idx: int) -> int:
    n = len(text)
    while idx < n:
        if text[idx].isspace():
            idx += 1
        elif text[idx] == "%":
            nl = text.find("\n", idx)
            idx = n if nl == -1 else nl + 1
        else:
            break
    return idx


def _read_balanced_braces(text: str, idx: int) -> tuple[str, int]:
    """Read {...} starting at idx (which points to '{'). Returns (inner, next_idx)."""
    depth = 0
    start = idx + 1
    n = len(text)
    while idx < n:
        ch = text[idx]
        if ch == "\\":
            idx += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start:idx], idx + 1
        idx += 1
    raise ValueError("Unbalanced braces in BibTeX")


def _read_quoted_value(text: str, idx: int) -> tuple[str, int]:
    """Read "..." starting at idx (which points to '"'). Returns (inner, next_idx)."""
    idx += 1
    start = idx
    n = len(text)
    brace_depth = 0
    while idx < n:
        ch = text[idx]
        if ch == "\\":
            idx += 2
            continue
        if ch == "{":
            brace_depth += 1
        elif ch == "}":
            brace_depth = max(0, brace_depth - 1)
        elif ch == '"' and brace_depth == 0:
            return text[start:idx], idx + 1
        idx += 1
    raise ValueError("Unterminated quoted string in BibTeX")


def _read_bibtex_value(text: str, idx: int) -> tuple[str, int]:
    n = len(text)
    parts: list[str] = []
    while idx < n:
        idx = _skip_ws_and_comments(text, idx)
        if idx >= n or text[idx] in (",", "}", ")"):
            break
        if text[idx] == "#":
            idx += 1
            continue
        if text[idx] == "{":
            val, idx = _read_balanced_braces(text, idx)
            parts.append(val)
        elif text[idx] == '"':
            val, idx = _read_quoted_value(text, idx)
            parts.append(val)
        else:
            start = idx
            while idx < n and text[idx] not in (",", "}", ")", "#", "\n", "\r"):
                idx += 1
            parts.append(text[start:idx].strip())
    return " ".join(p.strip() for p in parts if p.strip()), idx


def parse_bibtex_file(path: Path) -> list[BibEntry]:
    """Parse all BibTeX entries from a .bib or .bibtex file."""
    text = path.read_text(encoding="utf-8")
    entries: list[BibEntry] = []
    n = len(text)
    idx = 0
    while idx < n:
        at_pos = text.find("@", idx)
        if at_pos == -1:
            break
        idx = at_pos + 1
        type_start = idx
        while idx < n and (text[idx].isalpha() or text[idx] in ("_", "-")):
            idx += 1
        entry_type = text[type_start:idx].strip().lower()
        idx = _skip_ws_and_comments(text, idx)
        if idx >= n or text[idx] not in ("{", "("):
            continue
        open_delim = text[idx]
        close_delim = "}" if open_delim == "{" else ")"

        if open_delim == "{":
            body, next_idx = _read_balanced_braces(text, idx)
        else:
            end_pos = text.find(close_delim, idx + 1)
            if end_pos == -1:
                raise ValueError(f"Unbalanced parentheses in {path}")
            body, next_idx = text[idx + 1 : end_pos], end_pos + 1

        raw = text[at_pos:next_idx].strip()
        idx = next_idx

        if entry_type in ("comment", "preamble", "string"):
            continue

        comma_pos = body.find(",")
        if comma_pos == -1:
            raise ValueError(f"Malformed BibTeX entry missing key comma in {path}: {raw[:80]}")
        key = body[:comma_pos].strip()
        fields_str = body[comma_pos + 1 :]
        fields: dict[str, str] = {}

        f_idx = 0
        f_len = len(fields_str)
        while f_idx < f_len:
            f_idx = _skip_ws_and_comments(fields_str, f_idx)
            if f_idx >= f_len:
                break
            if fields_str[f_idx] == ",":
                f_idx += 1
                continue
            eq_pos = fields_str.find("=", f_idx)
            if eq_pos == -1:
                break
            field_name = fields_str[f_idx:eq_pos].strip().lower()
            val, f_idx = _read_bibtex_value(fields_str, eq_pos + 1)
            fields[field_name] = re.sub(r"\s+", " ", val).strip()
            f_idx = _skip_ws_and_comments(fields_str, f_idx)
            if f_idx < f_len and fields_str[f_idx] == ",":
                f_idx += 1

        entries.append(
            BibEntry(
                entry_type=entry_type,
                key=key,
                fields=fields,
                raw=raw,
                source_path=path,
            )
        )
    return entries


def discover_book_qmds(root: Path) -> dict[str, list[Path]]:
    """Discover existing .qmd files categorized by book role."""
    result: dict[str, list[Path]] = {
        "index": [],
        "front_matter": [],
        "chapters": [],
        "appendices": [],
        "references": [],
    }
    index_path = root / "index.qmd"
    if index_path.exists():
        result["index"].append(index_path)

    refs_path = root / "book" / "references.qmd"
    if refs_path.exists():
        result["references"].append(refs_path)

    for folder, key in [
        ("front-matter", "front_matter"),
        ("chapters", "chapters"),
        ("appendices", "appendices"),
    ]:
        directory = root / "book" / folder
        if directory.is_dir():
            result[key] = sorted(directory.glob("*.qmd"))
    return result


def discover_bibtex_files(root: Path) -> list[Path]:
    """Return all .bibtex files under book/ in deterministic sorted order."""
    book_dir = root / "book"
    if not book_dir.is_dir():
        return []
    return sorted(book_dir.rglob("*.bibtex"))
