# pdf2md

A personal CLI tool that converts PDFs to Markdown using [docling](https://github.com/docling-project/docling) and runs a Claude API verification pass to flag conversion quality issues.

## Overview

Drop PDFs into an `input/` folder, run one command, and get:

- A `.md` file for each PDF in `output/`
- A single `output/batch-report.md` with Claude's per-file confidence score (High / Medium / Low) and flagged issues (table misalignment, OCR artifacts, reading-order problems, missing images, etc.)

Built for personal note-taking and feeding documents into Claude-based product management workflows. Verification is observation-only — Claude flags issues but does not modify the converted Markdown.

### How it works

Two-stage pipeline:

1. **Extract** — docling (CPU-capable, MIT-licensed) converts each PDF to Markdown using DocLayNet layout analysis and TableFormer table extraction.
2. **Verify** — one Claude API call per file scores quality and lists suspect sections. Results aggregate into a single batch report.

## Installation

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) for dependency management
- An [Anthropic API key](https://console.anthropic.com/)

### Setup

```bash
# Clone or navigate to the project
cd pdf2md

# Install dependencies and the CLI script
uv sync --all-groups
uv pip install -e .
```

### Configure your API key

Edit `.env` and replace the placeholder with your real key:

```
ANTHROPIC_API_KEY=sk-ant-...
```

### First-run note

On the first conversion, docling downloads ~1–2 GB of HuggingFace models to `~/.cache/huggingface/hub/`. This is a one-time cost — every run after that uses the local cache and starts immediately.

## Running

### Basic usage

```bash
# 1. Drop PDFs into input/
cp ~/Downloads/some-doc.pdf input/

# 2. Run the tool
uv run pdf2md

# 3. Read the results in output/
#    - <filename>.md   — converted Markdown
#    - batch-report.md — Claude's verification report
```

### Custom folders

```bash
uv run pdf2md --input ./my-pdfs --output ./my-markdown
```

### Sample output

```
✓ converted: my-doc.pdf
Converting PDFs... ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 0:00:07
✓ verified: my-doc.md — Medium
Verifying...       ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 0:00:10

✓ verification report saved: output/batch-report.md

Done. 1/1 files converted, 1 report generated.
```

### Workflow tips

- Empty `input/` before each batch — the tool processes every PDF it finds
- Existing files in `output/` are silently overwritten on each run
- A single PDF failing won't abort the batch; check the summary line for partial-failure counts

### If your API key is missing

The tool will prompt before doing anything:

```
Error: ANTHROPIC_API_KEY is not set.
Verification is required to run pdf2md.

Skip verification this time? [y/N]:
```

Press Enter (or `N`) to exit. Press `y` to run extraction-only with no verification report.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Success — files converted, report generated (or verification skipped by user) |
| `1` | All conversions failed |
| `2` | Startup error — empty input folder, missing API key with no skip |

## Development

```bash
# Run tests
uv run pytest -v
```

Project structure:

```
src/pdf2md/
├── converter.py    # docling extraction
├── verifier.py     # Claude API verification
└── cli.py          # folder scan, orchestration, report assembly
```

## Documentation

- [`docs/superpowers/specs/2026-03-18-pdf2md-design.md`](docs/superpowers/specs/2026-03-18-pdf2md-design.md) — design spec
- [`docs/superpowers/plans/2026-03-18-pdf2md-implementation.md`](docs/superpowers/plans/2026-03-18-pdf2md-implementation.md) — implementation plan
- [`docs/library-options.md`](docs/library-options.md) — comparison of PDF-to-Markdown libraries considered
