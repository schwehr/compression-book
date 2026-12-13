"""Generate structured multi-model independent LLM review checklists in reviews/."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from pathlib import Path

TEMPLATE = """# Independent Review: {target_rel}

- **Reviewer Model ID:** `{model_id}`
- **Target Artifact:** `{target_rel}`
- **Generated (UTC):** {timestamp}
- **Status:** Pending Review

## 1. Audit Checklist

- [ ] **Factual & Specification Accuracy:** All constants, bit layouts, tags, dates, patents, and CVE IDs verified against primary normative sources or upstream source code.
- [ ] **100% Clickable Primary Reference Links:** Every primary paper, spec, patent, CVE, and repository carries a working DOI/URL link (no unlinked claims).
- [ ] **`(verify)` Clearance:** Remaining `(verify)` tags audited (`count = {verify_count}`); none silently glossed over.
- [ ] **Mathematical & Derivational Rigor:** Equations, edge cases, signs, norms, and dimensional bounds checked independently.
- [ ] **Empirical Alignment (`bench/results/`):** All reported ratios, throughputs, memory numbers, and metric divergences match measured results (or are explicitly tagged *Literature-Synthesized*).
- [ ] **Novice-to-Expert Clarity:** Layer 1 intuition and Layer 2 worked examples precede Layer 3 `[*]` proofs; acronyms defined on first use.

## 2. Findings & Required Corrections

| Severity (`P0`/`P1`/`P2`) | Location / Line | Issue Description | Primary Source / Evidence |
| :--- | :--- | :--- | :--- |
| _None yet_ | — | — | — |

## 3. Reconciliation Note (Copy to `LEDGER.md` After Resolution)

- **Resolved By:** _TBD_
- **Resolution Basis:** _Primary specification / upstream code / reproducible rerun_
- **Follow-Up Commit SHA:** _TBD_
"""


def generate_review_files(
    root: Path,
    model_id: str,
    targets: list[Path],
    output_dir: Path | None = None,
    overwrite: bool = False,
) -> list[Path]:
    """Create review checklist markdown files under reviews/<model_id>/."""
    base_out = (output_dir or (root / "reviews")) / model_id
    base_out.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    timestamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    for target in targets:
        rel = target.relative_to(root).as_posix()
        slug = rel.replace("/", "__").rsplit(".", 1)[0]
        out_path = base_out / f"{slug}.review.md"
        if out_path.exists() and not overwrite:
            continue
        text = target.read_text(encoding="utf-8") if target.is_file() else ""
        verify_count = text.lower().count("(verify)")
        content = TEMPLATE.format(
            target_rel=rel,
            model_id=model_id,
            timestamp=timestamp,
            verify_count=verify_count,
        )
        out_path.write_text(content, encoding="utf-8")
        created.append(out_path)
    return created


def discover_default_targets(root: Path) -> list[Path]:
    """Discover research dossiers and book .qmd files eligible for review."""
    targets: list[Path] = []
    research_dir = root / "research"
    if research_dir.is_dir():
        targets.extend(sorted(research_dir.glob("r-*.md")))
    book_dir = root / "book"
    if book_dir.is_dir():
        for sub in ("front-matter", "chapters", "appendices"):
            d = book_dir / sub
            if d.is_dir():
                targets.extend(sorted(d.glob("*.qmd")))
    return targets


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate multi-model LLM review checklists.")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Repository root.")
    parser.add_argument("--model", required=True, help="Reviewer model identifier (e.g. claude-opus, gpt-5, gemini-2.5-pro).")
    parser.add_argument(
        "--targets",
        nargs="*",
        type=Path,
        default=None,
        help="Specific target paths (relative to --root or absolute). Defaults to research/ and book/ files.",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing review files.")
    args = parser.parse_args(argv)
    root = args.root.resolve()

    if args.targets:
        targets = [(t if t.is_absolute() else (root / t)).resolve() for t in args.targets]
    else:
        targets = discover_default_targets(root)

    created = generate_review_files(root, model_id=args.model, targets=targets, overwrite=args.overwrite)
    print(f"Generated {len(created)} review checklist(s) in reviews/{args.model}/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
