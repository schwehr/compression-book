# Agent Governance (`AGENTS.md`)

This repository builds the Quarto book *Compression for Raster Images and Multidimensional Matrices* and its companion deterministic benchmark suite (`bench/`), companion code (`code/`), and verification tooling (`tools/`, `tests/`). All human contributors and AI agents MUST follow these rules.

## 1. Core Truthfulness & Primary-Source Rules

1. **Zero Fabrication**: Never invent a date, patent number, CVE identifier, standard clause, benchmark result, file path, or bibliographic detail.
2. **`(verify)` Lifecycle**: Mark any unverified number, date, patent, CVE, or literature claim inline with `(verify)` during drafting. Phase 7 release requires `0` remaining `(verify)` tokens (`python tools/check_citations.py`).
3. **100% Clickable Primary Reference Links**:
   - Normative specifications (ISO/IEC, ITU-T/R, CCSDS, OGC, DICOM, IAU FITS, RFCs) and upstream source repositories (`libtiff`, `GDAL`, `OpenJPEG`, `OpenJPH`, `libjxl`, `zstd`, `zfp`, `SZ3`, `LERC`, `libaec`, etc.) outrank secondary summaries.
   - Every primary citation in `research/`, `book/`, and `.bibtex` files MUST carry a direct clickable `https://doi.org/...`, RFC/standard URL, CVE advisory URL, patent URL, or upstream repository URL.
   - Run `python tools/check_citations.py --require-primary-links --check-urls` to verify BibTeX key parity, zero `(verify)` tokens (at release), and live HTTP/DOI reachability (cached locally in `.url_cache.json`, gitignored).
4. **Measured vs. Literature-Synthesized Separation**: Never mix locally measured benchmark results with literature-reported hardware/proprietary numbers without explicit labeling (`Measured` vs. `Literature-Synthesized` with primary citation).

## 2. `LEDGER.md` Maintenance Protocol

Every significant agent action, Phase 0 feasibility spike, Owner Decision (`D1`–`D10`) update, benchmark run, multi-model verification reconciliation, and git commit MUST be appended chronologically to `LEDGER.md`.

Each entry MUST follow this structured format:
```markdown
| ISO-8601 Timestamp | Agent / Model ID | Phase & Task ID | Action & Decision Summary | Files Modified | Verification Command & Result | Git Commit SHA |
```

Do not overwrite or rewrite historical entries in `LEDGER.md`; append new rows chronologically.

## 3. Atomic Git Check-In Hygiene

- Commit every major deliverable unit atomically once its phase-local checks pass:
  - Phase 0 scaffold (`AGENTS.md`, `LEDGER.md`, `_quarto.yml`, `STYLE_GUIDE.md`, `TABLE_OF_CONTENTS.md`, `tools/`, CI).
  - Each completed Phase 1 research dossier batch.
  - Each `bench/` subsystem (`corpus/`, `codecs/`, `metrics/`, `probes/`, `harness/`) + its `tests/`.
  - Phase 3 benchmark result summaries (`bench/results/`) and generated `figures/`.
  - Each completed chapter or appendix batch (`book/chapters/`, `book/front-matter/`, `book/appendices/`) + `code/` snippets.
  - Each multi-model review pass (`reviews/<model-id>/`).
- Never commit multi-GB `--full` downloaded/generated rasters (`data/raw/`, `bench/cache/`) or Quarto render artifacts (`_book/`, `.quarto/`).
- Record every commit SHA in `LEDGER.md` alongside the verification command that passed before committing.

## 4. Quarto `.qmd` & `.bibtex` Conventions

1. **Book Structure**: Configured in `_quarto.yml`. Every front-matter (`book/front-matter/fmNN-*.qmd`), chapter (`book/chapters/chNN-*.qmd`), and appendix (`book/appendices/app-X-*.qmd`) MUST be registered in `_quarto.yml` when created (`tools/check_xrefs.py` enforces parity).
2. **Paired `.bibtex` Files**: Every `chNN-slug.qmd` and `app-X-slug.qmd` MUST have a paired `.bibtex` file in the same directory containing `url` or `doi` fields on every primary entry. Run `python tools/build_bibliography.py` to regenerate root `BIBLIOGRAPHY.bib`.
3. **Chapter Template**: Follow `STYLE_GUIDE.md` strictly (YAML front matter, 120–180-word abstract, numbered `#sec-` anchors, 4-layer novice-to-expert progression, `[*]` advanced proofs, required sections, recurring Quarto callout blocks, and 3-tier exercises).
4. **Empirical Consistency**: Any chapter table or callout quoting `bench/results/` MUST include `<!-- bench:query ... -->` metadata validated by `python tools/check_bench_consistency.py`.
5. **Render Targets**: Verify both HTML and PDF (`pdflatex`) via `~/.local/bin/quarto render` (or `quarto render` in CI).

## 5. Multi-Model Independent LLM Verification (`reviews/`)

Major deliverables undergo independent verification across **at least 2–3 distinct LLM model families** at Phase 1 (research dossiers), Phase 3 (empirical benchmark interpretations & figures), Phases 4–6 (chapters & appendices), and Phase 7 (full manuscript audit):
- Reviewers inspect the target artifact plus primary sources / `bench/results/` independently without inheriting the author's reasoning trace.
- Reports are saved to `reviews/<model-id>/<phase-or-slug>.review.md` (scaffolded via `tools/generate_reviews.py`).
- Disagreements are resolved strictly against normative specs, upstream source code, or reproducible `bench/` reruns—never by majority vote—and recorded in `LEDGER.md`.

## 6. Local Toolchain Paths

- Python virtual environment: `.venv/bin/python` (created with `--system-site-packages` to preserve system GDAL 3.13.2 `osgeo`)
- Quarto CLI: `~/.local/bin/quarto` (installed in `~/.local/opt/quarto`)
- Linter & tests: `.venv/bin/ruff check tools tests`, `.venv/bin/pytest`
