"""Deterministically merge chapter/appendix .bibtex files into BIBLIOGRAPHY.bib."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._common import BibEntry, discover_bibtex_files, parse_bibtex_file  # noqa: E402


def merge_bibliography(root: Path) -> tuple[str, list[str]]:
    """Merge all book/**/*.bibtex files and return (bibtex_text, errors)."""
    bib_files = discover_bibtex_files(root)
    by_key: dict[str, BibEntry] = {}
    errors: list[str] = []

    for bib_path in bib_files:
        try:
            entries = parse_bibtex_file(bib_path)
        except ValueError as exc:
            errors.append(f"{bib_path.relative_to(root)}: {exc}")
            continue

        for entry in entries:
            if entry.key in by_key:
                prev = by_key[entry.key]
                if prev.fields != entry.fields or prev.entry_type != entry.entry_type:
                    errors.append(
                        f"Conflicting duplicate BibTeX key '{entry.key}' in "
                        f"{prev.source_path.relative_to(root)} and "
                        f"{entry.source_path.relative_to(root)}"
                    )
            else:
                by_key[entry.key] = entry

    lines = [
        "% Master Bibliography — generated deterministically by tools/build_bibliography.py",
        "% Do not edit manually once chapter/appendix .bibtex files are added.",
        "",
    ]
    for key in sorted(by_key):
        lines.append(by_key[key].raw.strip())
        lines.append("")

    return "\n".join(lines), errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Merge .bibtex files into BIBLIOGRAPHY.bib.")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Repository root.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify BIBLIOGRAPHY.bib matches merged output without modifying it.",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()

    merged, errors = merge_bibliography(root)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    out_path = root / "BIBLIOGRAPHY.bib"
    if args.check:
        if not out_path.exists():
            print("ERROR: BIBLIOGRAPHY.bib does not exist.", file=sys.stderr)
            return 1
        current = out_path.read_text(encoding="utf-8")
        if current != merged:
            print(
                "ERROR: BIBLIOGRAPHY.bib is out of date; run tools/build_bibliography.py.",
                file=sys.stderr,
            )
            return 1
        print("OK: BIBLIOGRAPHY.bib is up to date.")
        return 0

    out_path.write_text(merged, encoding="utf-8")
    print(f"Wrote {out_path} ({len(merged.splitlines())} lines).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
