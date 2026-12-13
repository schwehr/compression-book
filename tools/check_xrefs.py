"""Validate Quarto cross-references (@sec-, @fig-, @tbl-, @eq-), local links, and _quarto.yml."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._common import discover_book_qmds, strip_code_blocks  # noqa: E402

ANCHOR_RE = re.compile(r"\{#((?:sec|fig|tbl|eq)-[A-Za-z0-9_.:-]+)")
XREF_RE = re.compile(r"(?<![A-Za-z0-9_])@((?:sec|fig|tbl|eq)-[A-Za-z0-9_:-]+)")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def _flatten_quarto_chapters(node: object) -> list[str]:
    paths: list[str] = []
    if isinstance(node, str):
        paths.append(node)
    elif isinstance(node, list):
        for item in node:
            paths.extend(_flatten_quarto_chapters(item))
    elif isinstance(node, dict):
        if "chapters" in node:
            paths.extend(_flatten_quarto_chapters(node["chapters"]))
        if "part" in node and isinstance(node["part"], str) and node["part"].endswith(".qmd"):
            paths.append(node["part"])
    return paths


def get_quarto_registered_qmds(quarto_yml: Path) -> set[str]:
    """Return all active .qmd paths listed in _quarto.yml (chapters + appendices)."""
    data = yaml.safe_load(quarto_yml.read_text(encoding="utf-8")) or {}
    book = data.get("book", {})
    registered: list[str] = []
    registered.extend(_flatten_quarto_chapters(book.get("chapters", [])))
    registered.extend(_flatten_quarto_chapters(book.get("appendices", [])))
    return {p for p in registered if p.endswith(".qmd")}


def check_xrefs(root: Path) -> list[str]:
    """Check _quarto.yml registration, internal @sec/@fig/@tbl/@eq xrefs, and local links."""
    errors: list[str] = []
    quarto_yml = root / "_quarto.yml"
    if not quarto_yml.exists():
        return ["Missing _quarto.yml at repository root"]

    registered = get_quarto_registered_qmds(quarto_yml)
    discovered = discover_book_qmds(root)
    all_qmds = [p for group in discovered.values() for p in group]
    disk_rel = {p.relative_to(root).as_posix() for p in all_qmds}

    for rel in sorted(disk_rel - registered):
        errors.append(f"Unregistered .qmd file not active in _quarto.yml: {rel}")
    for rel in sorted(registered - disk_rel):
        errors.append(f"Missing .qmd file listed in _quarto.yml: {rel}")

    anchors: set[str] = set()
    cleaned_texts: dict[Path, str] = {}
    for qmd in all_qmds:
        cleaned = strip_code_blocks(qmd.read_text(encoding="utf-8"))
        cleaned_texts[qmd] = cleaned
        for match in ANCHOR_RE.finditer(cleaned):
            anchors.add(match.group(1))

    for qmd, cleaned in cleaned_texts.items():
        rel = qmd.relative_to(root).as_posix()
        for match in XREF_RE.finditer(cleaned):
            target = match.group(1).rstrip(".,;:)")
            if target not in anchors:
                errors.append(f"{rel}: unresolved cross-reference '@{target}'")

        for match in MD_LINK_RE.finditer(cleaned):
            target = match.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_path_str = target.split("#", 1)[0]
            if not target_path_str:
                continue
            resolved = (qmd.parent / target_path_str).resolve()
            if not resolved.exists():
                errors.append(f"{rel}: broken local link target '{target}'")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Quarto xrefs and _quarto.yml parity.")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Repository root.")
    args = parser.parse_args(argv)
    root = args.root.resolve()

    errors = check_xrefs(root)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print("OK: _quarto.yml, cross-references, and local links verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
