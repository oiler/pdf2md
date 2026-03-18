# pdf2md — Design Spec

**Date:** 2026-03-18
**Status:** Approved

---

## Overview

A personal CLI tool that converts folders of PDF files to Markdown using docling for extraction and the Claude API for verification. Designed to support personal note-taking and PM-tuned Claude AI workflows.

---

## Goals

- Convert all PDFs in an `input/` folder to `.md` files in a single command
- Produce a Claude-generated verification report flagging quality issues per file
- Keep the tool simple, personal, and evolvable over time
- Pure Python, uv-managed, no system dependencies beyond Python 3.11+

---

## Non-Goals

- Rewriting or auto-correcting converted Markdown (verification only, no modification)
- Web interface or daemon/watch mode (CLI only)
- Supporting non-PDF formats in v1
- Multi-user or networked use

---

## Architecture

### Two-Stage Pipeline

**Stage 1 — Extract**
docling reads each `.pdf` from `input/` and writes a corresponding `.md` to `output/`. One input file → one output file, named identically (e.g., `report.pdf` → `report.md`). Existing files in `output/` are overwritten without warning.

**Stage 2 — Verify**
After all files are converted, Claude is called once per file to score and flag issues. Results are aggregated into a single `batch-report.md` written to `output/`. Claude does not rewrite content.

### Project Structure

```
pdf2md/
├── input/                          ← drop PDFs here before each run
├── output/                         ← .md files + batch-report.md written here
├── examples/                       ← sample PDFs for reference/manual testing
├── docs/
│   ├── library-options.md          ← evaluated library comparison
│   └── superpowers/specs/
│       └── 2026-03-18-pdf2md-design.md
├── src/
│   └── pdf2md/
│       ├── __init__.py
│       ├── cli.py                  ← entry point, folder scan, orchestration
│       ├── converter.py            ← docling extraction logic
│       └── verifier.py             ← Claude API verification logic
├── pyproject.toml
└── .env                            ← ANTHROPIC_API_KEY
```

---

## CLI

### Command

```bash
pdf2md
# or with overrides:
pdf2md --input ./input --output ./output
```

Installed as a script via `pyproject.toml`:
```toml
[project.scripts]
pdf2md = "pdf2md.cli:main"
```

### Run Flow

```
1. Check for ANTHROPIC_API_KEY (see API Key Handling below)
2. Scan input/ for all *.pdf files — exit with message if none found
3. For each PDF:
   a. Convert via docling → save as output/<filename>.md
   b. Print progress: "✓ converted: filename.pdf"
4. Call Claude once per converted file for verification
5. Save output/batch-report.md
6. Print: "✓ verification report saved: output/batch-report.md"
7. Print summary: "N files converted, 1 report generated"
```

### API Key Handling

Verification runs by default. If `ANTHROPIC_API_KEY` is missing at startup, the user is prompted to either exit or proceed with extraction only:

```
Error: ANTHROPIC_API_KEY is not set.
Verification is required to run pdf2md.

Set it in your .env file or environment, then re-run.

Skip verification this time? [y/N]:
```

- **N (default):** Exit with a message pointing to `.env`. No files are converted.
- **y:** Proceed with Stage 1 extraction only. Print a reminder at the end that verification was skipped.

### Error Handling

- If a single PDF fails to convert, log the error and continue with the rest of the batch
- Never abort the full run due to a single file failure
- Exit codes:
  - `0` — success (all files converted, report generated; or user opted to skip verification)
  - `1` — all conversions failed
  - `2` — startup error (empty input folder, missing key with no skip)

---

## Extraction — converter.py

**Library:** [docling](https://github.com/docling-project/docling) (MIT license)

- Processes each PDF through docling's standard pipeline (DocLayNet layout analysis, TableFormer table extraction)
- Exports to Markdown via docling's native Markdown exporter
- Model downloads (~1-2 GB) happen once on first run to `~/.cache/huggingface/hub/` — subsequent runs use the local cache; download progress is visible via standard huggingface_hub output

---

## Verification — verifier.py

**Library:** [anthropic](https://github.com/anthropics/anthropic-sdk-python) Python SDK

**API strategy:** One Claude call per file (not one call for the whole batch), results aggregated into a single `batch-report.md`. This avoids context window limits regardless of file size or batch count.

**Input to Claude per file:** The converted Markdown content, labeled with the source filename.

**Claude's task:**
- Score the file: High / Medium / Low confidence
- Flag specific sections that look suspect (broken tables, garbled text, reading-order issues, truncated content, OCR artifacts, header/footer bleed)
- Note the type of issue for each flag
- Do not rewrite or suggest corrections — observation only

**Scoring rubric (system prompt):**
- **High:** Content reads cleanly, tables are well-formed, structure matches what a business document would look like, no obvious artifacts
- **Medium:** One or more sections have suspect formatting, possible table misalignment, or minor reading-order anomalies, but the majority of content looks correct
- **Low:** Widespread garbling, likely scanned/image-based PDF with poor OCR, or structure is largely unrecognizable

**Prompt approach:** Claude is given a system prompt establishing its role as a Markdown quality reviewer (observer only, no rewrites), the scoring rubric above, and instruction to match the exact output format shown below. The user message contains the Markdown content for the file.

### batch-report.md Format

```markdown
# pdf2md Verification Report
Generated: YYYY-MM-DD | Files processed: N

---

## filename.md — Confidence: High
No issues detected.

---

## filename2.md — Confidence: Medium
- **Page 2, Table:** Column alignment suspect — "Revenue" column values
  appear shifted one column right. Verify against source PDF.
- **Page 4:** Possible reading-order issue — footer text ("Confidential")
  appears mid-paragraph.

---

## filename3.md — Confidence: Low
- **Page 1:** Document appears to be a scanned image. Text extraction
  may be incomplete or contain OCR artifacts throughout.
```

---

## Dependencies

```toml
[project]
name = "pdf2md"
version = "0.1.0"
requires-python = ">=3.11"

dependencies = [
    "docling",
    "anthropic",
    "python-dotenv",
    "rich",
]

[project.scripts]
pdf2md = "pdf2md.cli:main"
```

---

## Environment

```
# .env
ANTHROPIC_API_KEY=sk-ant-...
```

`.env` is loaded at startup via `load_dotenv()` in `cli.py:main()` before any key check.

---

## Claude Model

Use `claude-sonnet-4-6` for verification. Balances quality and cost for a personal tool.

---

## Future Considerations (out of scope for v1)

- Watch mode / auto-processing on file drop
- Per-file confidence threshold to auto-flag for manual review
- Support for DOCX, PPTX (docling supports these natively — easy to add)
- Growing the `examples/` dataset over time for manual regression testing
- A richer report format (e.g., side-by-side source page vs extracted Markdown)
