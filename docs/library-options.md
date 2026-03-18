# PDF-to-Markdown Library Options

Evaluated 2026-03-18. Three approaches considered for a personal Python (uv) tool that converts folders of PDFs to Markdown, with Claude API verification.

---

## Context & Requirements

- **Use case:** Personal productivity — convert business PDFs (slide decks, reports, workshop materials) to Markdown for note-taking and PM-tuned Claude workflows
- **Interface:** CLI, folder-based batch processing
- **Agentic layer:** Claude API verification pass — confidence scoring and flagging of suspect sections (not rewriting)
- **Constraints:** Pure Python only (no Java), uv-managed, personal use

---

## Approach A — marker-pdf + Claude verification

**Library:** [marker-pdf](https://github.com/datalab-to/marker) (~25K stars, GPL-3.0 + commercial license)

Uses marker-pdf with its built-in `--use_llm` Claude backend for extraction and LLM-assisted cleanup, then a separate Claude batch summary verification pass.

### Pros
- Best overall Markdown fidelity of any open-source tool
- Claude integration is natively wired in via `--llm_service=marker.services.claude.ClaudeService`
- Handles equations, inline math, links, and code blocks well
- Supports PDF, DOCX, PPTX, and more

### Cons
- Requires PyTorch + heavy ML model downloads (several GB)
- Slow on CPU (~11s/document); GPU recommended for practical use
- GPL-3.0 license — cannot open-source or share the tool without GPL compliance; commercial license required above $5M revenue/funding
- Overkill for typical business documents (slide decks, reports)

### Best suited for
Complex, mixed-content PDFs at scale where Markdown accuracy is the top priority and GPU is available.

---

## Approach B — pymupdf4llm + Claude verification

**Library:** [pymupdf4llm](https://github.com/pymupdf/pymupdf4llm) (~1.4K stars, AGPL-3.0)

Fast heuristic extraction (no ML), then Claude API reviews the batch and produces a confidence/flagging report.

### Pros
- Tiny, fast install — `uv add pymupdf4llm`, no PyTorch required
- Blazing fast: ~0.12s/page (90x faster than marker)
- Preserves embedded hyperlinks (unique among tested tools)
- Good for clean, well-structured PDFs
- AGPL fine for personal use

### Cons
- Purely heuristic — no ML fallback for messy or complex layouts
- Weakest table detection of the three options
- AGPL license restricts future sharing or publishing without open-sourcing your tool
- Less future-proof as document variety grows over time

### Best suited for
Simple, consistently structured PDFs where speed matters and table/layout complexity is low.

---

## Approach C — docling + Claude verification ⭐ Recommended

**Library:** [docling](https://github.com/docling-project/docling) (~30K stars, MIT)

IBM's docling for extraction (CPU-capable, ML-powered), Claude API for the batch verification report.

### Pros
- **MIT license** — most permissive; can publish, share, or build on this tool without restrictions
- Best-in-class table extraction (TableFormer model — handles complex merged cells and headerless tables)
- Spatial layout analysis via DocLayNet handles mixed business layouts (headers, multi-column, tables, images)
- CPU-capable — no GPU required; runs on a laptop
- Actively developed; IBM-backed, now under LF AI & Data Foundation
- Outputs clean Markdown natively; also exports JSON with bounding boxes for precise Claude verification
- Supports PDF, DOCX, PPTX, XLSX, HTML, images

### Cons
- Requires PyTorch + HuggingFace model downloads (~1-2 GB on first run, one-time cost)
- Moderately slower than pymupdf4llm (but fast enough for personal batch use)
- Python 3.10+ required

### Best suited for
Business documents with mixed layouts and tables, personal tools intended to evolve and possibly be shared, and workflows where Claude needs structured metadata (element types, bounding boxes) to produce precise verification output.

---

## Summary Comparison

| | marker-pdf | pymupdf4llm | docling |
|---|---|---|---|
| Stars | ~25K | ~1.4K | ~30K |
| License | GPL-3.0 ⚠️ | AGPL-3.0 ⚠️ | **MIT ✅** |
| PyTorch required | Yes (heavy) | No | Yes (lighter) |
| GPU needed | Recommended | No | No |
| Speed | Slow (~11s/doc) | Very fast (0.12s/page) | Moderate |
| Table accuracy | Good | Heuristic/moderate | **Best-in-class** |
| Multi-column | Good | Moderate | Good |
| Built-in LLM pass | Yes (Claude native) | No | No |
| Output quality | Excellent | Good | Excellent |
| Future-proof | Limited (license) | Limited (license) | **Yes** |

---

## Decision

**Approach C (docling) selected.** See `docs/superpowers/specs/` for the full design spec.
