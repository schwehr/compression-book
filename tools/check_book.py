"""Validate Quarto .qmd chapters, front matter, and appendices against STYLE_GUIDE.md."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._common import discover_book_qmds, parse_front_matter, strip_code_blocks  # noqa: E402

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)(?:\s+\{#[^}]+\})?\s*$", re.MULTILINE)
CALLOUT_RE = re.compile(r":::\s*\{\.callout-(?:note|tip|warning|important|caution)")

REQUIRED_CHAPTER_HEADING_PATTERNS = [
    ("intuition", re.compile(r"core\s+intuition|intuition", re.IGNORECASE)),
    ("worked_example", re.compile(r"worked\s+example", re.IGNORECASE)),
    ("benchmark", re.compile(r"benchmark\s+spotlight", re.IGNORECASE)),
    ("media_hardware", re.compile(r"media,\s*hardware", re.IGNORECASE)),
    ("failure_security", re.compile(r"failure,\s*security", re.IGNORECASE)),
    ("try_it", re.compile(r"try\s+it\s+yourself", re.IGNORECASE)),
    ("takeaways", re.compile(r"key\s+takeaways", re.IGNORECASE)),
    ("exercises", re.compile(r"exercises", re.IGNORECASE)),
    ("references", re.compile(r"references", re.IGNORECASE)),
]

REQUIRED_EXERCISE_TIERS = ["novice", "intermediate", "expert"]


def count_prose_words(body: str) -> int:
    """Count approximate prose words outside fenced code blocks."""
    cleaned = strip_code_blocks(body)
    return len(re.findall(r"\b[\w'-]+\b", cleaned))


def check_chapter_file(
    path: Path,
    min_words: int = 4000,
    max_words: int = 10000,
    check_word_count: bool = True,
) -> list[str]:
    """Validate a single book/chapters/chNN-*.qmd file and return error strings."""
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    try:
        meta, body = parse_front_matter(text)
    except ValueError as exc:
        return [f"{path.name}: invalid YAML front matter ({exc})"]

    if meta is None:
        errors.append(f"{path.name}: missing YAML front matter")
    else:
        if not meta.get("title"):
            errors.append(f"{path.name}: YAML front matter missing 'title'")
        if not meta.get("subtitle"):
            errors.append(f"{path.name}: YAML front matter missing 'subtitle'")

    if "**In this chapter.**" not in body and "**In this chapter:**" not in body:
        errors.append(f"{path.name}: missing '**In this chapter.**' abstract block")

    headings = [m.group(2).strip() for m in HEADING_RE.finditer(strip_code_blocks(body))]
    for label, pattern in REQUIRED_CHAPTER_HEADING_PATTERNS:
        if not any(pattern.search(h) for h in headings):
            errors.append(f"{path.name}: missing required section heading matching '{label}'")

    lower_headings = [h.lower() for h in headings]
    for tier in REQUIRED_EXERCISE_TIERS:
        if not any(tier in h for h in lower_headings):
            errors.append(f"{path.name}: missing '{tier.title()}' exercise subsection")

    if not CALLOUT_RE.search(body):
        errors.append(f"{path.name}: missing recurring Quarto callout block (::: {{.callout-...}})")

    if check_word_count:
        words = count_prose_words(body)
        if words < min_words or words > max_words:
            errors.append(
                f"{path.name}: prose word count {words} outside target [{min_words}, {max_words}]"
            )
    return errors


def check_generic_qmd(path: Path, require_front_matter: bool = True) -> list[str]:
    """Validate front-matter, appendix, or root .qmd files."""
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    try:
        meta, body = parse_front_matter(text)
    except ValueError as exc:
        return [f"{path.name}: invalid YAML front matter ({exc})"]

    if require_front_matter:
        if meta is None:
            errors.append(f"{path.name}: missing YAML front matter")
        elif not meta.get("title") and not re.search(
            r"^#\s+.+", strip_code_blocks(body), re.MULTILINE
        ):
            errors.append(f"{path.name}: missing 'title' in YAML front matter or body H1 heading")
    if not body.strip():
        errors.append(f"{path.name}: empty document body")
    return errors


def check_book(
    root: Path,
    min_words: int = 4000,
    max_words: int = 10000,
    skip_word_count: bool = False,
) -> list[str]:
    """Run structural checks across all discovered .qmd files in the repository."""
    files = discover_book_qmds(root)
    errors: list[str] = []

    for p in files["index"]:
        errors.extend(check_generic_qmd(p, require_front_matter=False))
    for p in files["references"]:
        errors.extend(check_generic_qmd(p, require_front_matter=False))
    for p in files["front_matter"]:
        errors.extend(check_generic_qmd(p, require_front_matter=True))
    for p in files["appendices"]:
        errors.extend(check_generic_qmd(p, require_front_matter=True))
    for p in files["chapters"]:
        errors.extend(
            check_chapter_file(
                p,
                min_words=min_words,
                max_words=max_words,
                check_word_count=not skip_word_count,
            )
        )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Quarto book .qmd files.")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Repository root.")
    parser.add_argument("--min-words", type=int, default=4000)
    parser.add_argument("--max-words", type=int, default=10000)
    parser.add_argument(
        "--skip-word-count",
        action="store_true",
        help="Skip chapter word-count bounds check.",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()

    errors = check_book(
        root,
        min_words=args.min_words,
        max_words=args.max_words,
        skip_word_count=args.skip_word_count,
    )
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    files = discover_book_qmds(root)
    total = sum(len(v) for v in files.values())
    print(f"OK: checked {total} .qmd file(s) with 0 errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
