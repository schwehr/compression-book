# Compression for Raster Images and Multidimensional Matrices

*From Information Theory and Analog Foundations to Cloud-Native, Scientific, and Hardware-Accelerated Systems*

An open, reproducible **Quarto** handbook—**agentically created** under the direction of Kurt Schwehr—spanning 44 chapters across 11 Parts, Front Matter `FM-1`–`FM-3`, and Appendices `A`–`K` paired with a deterministic multi-domain benchmark suite (`bench/`), companion code (`code/`), primary-source research dossiers (`research/`), and automated QA checks (`tools/`).

## Published Book & Papers

- **Online Book (GitHub Pages):** [schwehr.github.io/compression-book](https://schwehr.github.io/compression-book/)
- **Full Book PDF:** [Compression-for-Raster-Images-and-Multidimensional-Matrices.pdf](https://schwehr.github.io/compression-book/Compression-for-Raster-Images-and-Multidimensional-Matrices.pdf)
- **Companion Paper — LERC:** [PDF](https://schwehr.github.io/compression-book/papers/lerc/lerc-compression-paper.pdf) | [HTML](https://schwehr.github.io/compression-book/papers/lerc/lerc-compression-paper.html) | [Source (`papers/lerc/`)](papers/README.md)
- **Versioned PDF Releases:** [GitHub Releases](https://github.com/schwehr/compression-book/releases)

## Repository Layout

- `AGENTS.md`, `LEDGER.md` — Agent governance, chronological audit ledger, and atomic git check-in rules.
- `PRD.md`, `PLAN.md`, `TASKS.md` — Specification, architecture, and phased backlog.
- `STYLE_GUIDE.md`, `TABLE_OF_CONTENTS.md` — Chapter template, citation/link rules, and 44-chapter blueprint.
- `_quarto.yml`, `index.qmd`, `book/` — Quarto Book source (`.qmd` + `.bibtex`).
- `papers/` — Standalone Quarto research papers (`papers/lerc/`) with reproducible scripts, results, and figures.
- `research/` — 23 primary-source research dossiers (`r-*.md`) with 100% clickable primary links.
- `reviews/` — Independent multi-model LLM verification reports (`reviews/<model-id>/`).
- `bench/` — Benchmark corpus generators (`71` datasets), `6` codec adapter modules (`85` live adapters), HVS + scientific metrics, and probes.
- `code/`, `figures/`, `data/` — Companion code snippets, reproducible figures, and sample provenance.
- `tools/`, `tests/` — Book, cross-reference, citation/URL, benchmark-consistency, and review QA tools.

## Quickstart

### 1. Python Environment

```bash
python3 -m venv --system-site-packages .venv
uv pip install --python .venv/bin/python -r requirements.txt
```

`--system-site-packages` preserves system GDAL (`osgeo`) bindings alongside pinned PyPI packages (`imagecodecs`, `zarr`, `h5py`, `hdf5plugin`, `blosc2`, `zfpy==1.0.1`, `pcodec`, `pydicom`, `astropy`, `scikit-image`, `pyarrow`, `ruff`, `lizard`, `pytest`).

### 2. Quarto Book Build

```bash
quarto check
quarto render            # Builds both HTML and PDF into _book/
```

### 3. QA Checks & Tests

```bash
.venv/bin/ruff check bench code figures tests tools
.venv/bin/pytest tests code
.venv/bin/python tools/build_bibliography.py
.venv/bin/python tools/check_book.py
.venv/bin/python tools/check_xrefs.py
.venv/bin/python tools/check_citations.py --require-primary-links
.venv/bin/python tools/check_bench_consistency.py
```

## Licensing

- **Prose & Figures**: [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)
- **Code, Benchmarks & Tools**: [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0)
- **Synthetic Grids**: [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

See [LICENSE](LICENSE) and [CITATION.cff](CITATION.cff).
