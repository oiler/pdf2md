# pdf2md Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a personal CLI tool that converts all PDFs in an `input/` folder to Markdown using docling, then runs a Claude API verification pass and writes a `batch-report.md` to `output/`.

**Architecture:** Two-stage pipeline — Stage 1 converts each PDF to Markdown via docling; Stage 2 calls Claude once per converted file to score confidence and flag issues, aggregating results into a single batch report. The CLI is the orchestrator and the only user-facing interface.

**Tech Stack:** Python 3.11+, uv, docling, anthropic SDK, python-dotenv, rich

---

## File Map

| File | Responsibility |
|---|---|
| `pyproject.toml` | uv project config, dependencies, script entry point |
| `.env` | `ANTHROPIC_API_KEY` (gitignored) |
| `.gitignore` | ignore input/, output/, .env, __pycache__, .venv |
| `src/pdf2md/__init__.py` | empty package marker |
| `src/pdf2md/converter.py` | `convert_pdf(path) -> str` — docling extraction |
| `src/pdf2md/verifier.py` | `verify_file(filename, markdown) -> dict` — Claude API call |
| `src/pdf2md/cli.py` | `main()` — scan, orchestrate, write report, handle exit codes |
| `tests/__init__.py` | empty |
| `tests/test_converter.py` | unit + integration tests for converter |
| `tests/test_verifier.py` | unit tests for verifier (mocked Anthropic client) |
| `tests/test_cli.py` | unit tests for CLI logic (scanning, exit codes, report writing) |

---

## Task 1: Project Scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `.env` (template)
- Create: `src/pdf2md/__init__.py`
- Create: `tests/__init__.py`
- Create: `input/.gitkeep`
- Create: `output/.gitkeep`

- [ ] **Step 1: Initialize uv project**

```bash
cd /Users/jrf1039/files/projects/pdf2md
uv init --name pdf2md --python 3.11
```

Expected: creates `pyproject.toml`, `.python-version`, `hello.py` (delete hello.py)

- [ ] **Step 2: Delete the generated hello.py**

```bash
rm hello.py
```

- [ ] **Step 3: Add dependencies**

```bash
uv add docling anthropic python-dotenv rich
uv add --dev pytest pytest-mock
```

- [ ] **Step 4: Configure pyproject.toml**

Replace the generated `pyproject.toml` with:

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

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/pdf2md"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

- [ ] **Step 5: Create package and test directories**

```bash
mkdir -p src/pdf2md tests
touch src/pdf2md/__init__.py tests/__init__.py
```

- [ ] **Step 6: Create input/ and output/ folders**

```bash
mkdir -p input output
echo "" > input/.gitkeep
echo "" > output/.gitkeep
```

- [ ] **Step 7: Create .gitignore**

```
.env
.venv/
__pycache__/
*.pyc
input/*.pdf
output/*.md
.python-version
```

- [ ] **Step 8: Create .env template**

```bash
echo "ANTHROPIC_API_KEY=sk-ant-your-key-here" > .env
```

- [ ] **Step 9: Verify uv can install the project**

```bash
uv sync
```

Expected: resolves dependencies, no errors.

- [ ] **Step 10: Commit scaffold**

```bash
git init
git add pyproject.toml .gitignore src/ tests/ input/.gitkeep output/.gitkeep docs/
git commit -m "feat: initial project scaffold"
```

---

## Task 2: Converter Module (TDD)

**Files:**
- Create: `src/pdf2md/converter.py`
- Create: `tests/test_converter.py`

- [ ] **Step 1: Write failing tests for converter**

Create `tests/test_converter.py`:

```python
import pytest
from pathlib import Path
from pdf2md.converter import convert_pdf


def test_convert_pdf_raises_for_missing_file():
    with pytest.raises(FileNotFoundError):
        convert_pdf(Path("nonexistent.pdf"))


def test_convert_pdf_raises_for_non_pdf():
    with pytest.raises(ValueError, match="must be a PDF"):
        convert_pdf(Path("examples/not-a-pdf.txt"))


def test_convert_pdf_returns_string_for_valid_pdf():
    """Integration test — requires the example PDF to exist."""
    example = next(Path("examples").glob("*.pdf"), None)
    if example is None:
        pytest.skip("No example PDF found in examples/")
    result = convert_pdf(example)
    assert isinstance(result, str)
    assert len(result) > 0
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_converter.py -v
```

Expected: `ImportError` — `pdf2md.converter` does not exist yet.

- [ ] **Step 3: Implement converter.py**

Create `src/pdf2md/converter.py`:

```python
from pathlib import Path
from docling.document_converter import DocumentConverter


def convert_pdf(pdf_path: Path) -> str:
    """Convert a PDF file to Markdown using docling.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        Markdown string.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file is not a PDF.
    """
    if not pdf_path.exists():
        raise FileNotFoundError(f"File not found: {pdf_path}")
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"File must be a PDF: {pdf_path}")

    converter = DocumentConverter()
    result = converter.convert(str(pdf_path))
    return result.document.export_to_markdown()
```

- [ ] **Step 4: Run tests — expect the first two to pass, third may be slow (first run downloads models)**

```bash
uv run pytest tests/test_converter.py::test_convert_pdf_raises_for_missing_file tests/test_converter.py::test_convert_pdf_raises_for_non_pdf -v
```

Expected: both PASS.

- [ ] **Step 5: Run the integration test (will download models on first run — this is expected and one-time)**

```bash
uv run pytest tests/test_converter.py::test_convert_pdf_returns_string_for_valid_pdf -v -s
```

Expected: PASS. If models are not yet cached, huggingface_hub will print download progress — this is normal.

- [ ] **Step 6: Commit**

```bash
git add src/pdf2md/converter.py tests/test_converter.py
git commit -m "feat: add PDF converter using docling"
```

---

## Task 3: Verifier Module (TDD)

**Files:**
- Create: `src/pdf2md/verifier.py`
- Create: `tests/test_verifier.py`

- [ ] **Step 1: Write failing tests for verifier**

Create `tests/test_verifier.py`:

```python
import pytest
from unittest.mock import MagicMock, patch
from pdf2md.verifier import verify_file, SYSTEM_PROMPT


def make_mock_client(response_text: str):
    """Helper to build a mocked Anthropic client."""
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text=response_text)]
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_message
    return mock_client


def test_verify_file_returns_dict_with_required_keys():
    response = "## report.md — Confidence: High\nNo issues detected."
    mock_client = make_mock_client(response)

    result = verify_file("report.md", "# Title\nSome content.", client=mock_client)

    assert "filename" in result
    assert "confidence" in result
    assert "raw" in result


def test_verify_file_passes_filename_in_result():
    mock_client = make_mock_client("## my-doc.md — Confidence: Medium\n- Issue here.")
    result = verify_file("my-doc.md", "content", client=mock_client)
    assert result["filename"] == "my-doc.md"


def test_verify_file_calls_claude_with_system_prompt():
    mock_client = make_mock_client("## f.md — Confidence: High\nNo issues detected.")
    verify_file("f.md", "content", client=mock_client)

    call_kwargs = mock_client.messages.create.call_args.kwargs
    assert call_kwargs["system"] == SYSTEM_PROMPT
    assert call_kwargs["model"] == "claude-sonnet-4-6"


def test_system_prompt_is_non_empty_string():
    assert isinstance(SYSTEM_PROMPT, str)
    assert len(SYSTEM_PROMPT) > 50
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_verifier.py -v
```

Expected: `ImportError` — `pdf2md.verifier` does not exist yet.

- [ ] **Step 3: Implement verifier.py**

Create `src/pdf2md/verifier.py`:

```python
from anthropic import Anthropic

SYSTEM_PROMPT = """You are a Markdown quality reviewer. You have been given a Markdown file that was
automatically converted from a PDF. Your job is to assess the quality of the conversion and flag
any sections that look suspect.

Scoring rubric:
- High: Content reads cleanly, tables are well-formed, structure matches a business document,
  no obvious artifacts.
- Medium: One or more sections have suspect formatting, possible table misalignment, or minor
  reading-order anomalies, but the majority of content looks correct.
- Low: Widespread garbling, likely scanned/image-based PDF with poor OCR, or structure is
  largely unrecognizable.

Rules:
- Do NOT rewrite or correct any content — observation only.
- Flag specific sections with page number or section title when identifiable.
- Note the type of issue: table misalignment, garbled text, reading-order issue, OCR artifact,
  header/footer bleed, truncated content.

Output format (use exactly this structure):
## <filename> — Confidence: <High|Medium|Low>
<"No issues detected." if High with no flags, otherwise a bulleted list of issues>
"""

USER_PROMPT_TEMPLATE = """Review this converted Markdown file and assess its quality.

Filename: {filename}

--- BEGIN MARKDOWN ---
{markdown}
--- END MARKDOWN ---
"""


def verify_file(filename: str, markdown: str, client: Anthropic | None = None) -> dict:
    """Send a converted Markdown file to Claude for quality verification.

    Args:
        filename: The source filename (used in the prompt and report).
        markdown: The converted Markdown content.
        client: Optional Anthropic client (injected for testing).

    Returns:
        dict with keys: filename, confidence, raw (full Claude response text).
    """
    if client is None:
        client = Anthropic()

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": USER_PROMPT_TEMPLATE.format(
                    filename=filename, markdown=markdown
                ),
            }
        ],
    )

    raw = message.content[0].text
    confidence = _parse_confidence(raw)

    return {"filename": filename, "confidence": confidence, "raw": raw}


def _parse_confidence(text: str) -> str:
    """Extract confidence level from Claude's response."""
    for level in ("High", "Medium", "Low"):
        if f"Confidence: {level}" in text:
            return level
    return "Unknown"
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_verifier.py -v
```

Expected: all 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/pdf2md/verifier.py tests/test_verifier.py
git commit -m "feat: add Claude verification module"
```

---

## Task 4: CLI — Scaffolding, API Key Check, Folder Scan (TDD)

**Files:**
- Create: `src/pdf2md/cli.py`
- Create: `tests/test_cli.py`

- [ ] **Step 1: Write failing tests for CLI utilities**

Create `tests/test_cli.py`:

```python
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from pdf2md.cli import scan_input, build_report


def test_scan_input_returns_only_pdfs(tmp_path):
    (tmp_path / "a.pdf").touch()
    (tmp_path / "b.pdf").touch()
    (tmp_path / "notes.txt").touch()
    result = scan_input(tmp_path)
    names = {p.name for p in result}
    assert names == {"a.pdf", "b.pdf"}


def test_scan_input_returns_empty_list_for_empty_folder(tmp_path):
    result = scan_input(tmp_path)
    assert result == []


def test_scan_input_raises_for_missing_folder():
    with pytest.raises(FileNotFoundError):
        scan_input(Path("/nonexistent/folder"))


def test_build_report_formats_results():
    results = [
        {"filename": "doc1.md", "confidence": "High", "raw": "## doc1.md — Confidence: High\nNo issues detected."},
        {"filename": "doc2.md", "confidence": "Medium", "raw": "## doc2.md — Confidence: Medium\n- Table misaligned on page 2."},
    ]
    report = build_report(results, file_count=2)
    assert "pdf2md Verification Report" in report
    assert "Files processed: 2" in report
    assert "doc1.md" in report
    assert "doc2.md" in report
    assert "No issues detected." in report
    assert "Table misaligned" in report


def test_build_report_includes_date():
    results = [{"filename": "f.md", "confidence": "High", "raw": "## f.md — Confidence: High\nNo issues."}]
    report = build_report(results, file_count=1)
    import re
    assert re.search(r"\d{4}-\d{2}-\d{2}", report)
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_cli.py -v
```

Expected: `ImportError` — `pdf2md.cli` does not exist yet.

- [ ] **Step 3: Implement cli.py with scan_input and build_report**

Create `src/pdf2md/cli.py`:

```python
import sys
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.progress import track

from pdf2md.converter import convert_pdf
from pdf2md.verifier import verify_file

console = Console()

REPORT_FILENAME = "batch-report.md"


def scan_input(input_dir: Path) -> list[Path]:
    """Return all .pdf files in input_dir.

    Raises:
        FileNotFoundError: If input_dir does not exist.
    """
    if not input_dir.exists():
        raise FileNotFoundError(f"Input folder not found: {input_dir}")
    return sorted(input_dir.glob("*.pdf"))


def build_report(results: list[dict], file_count: int) -> str:
    """Assemble the batch-report.md content from per-file verification results."""
    today = date.today().isoformat()
    lines = [
        "# pdf2md Verification Report",
        f"Generated: {today} | Files processed: {file_count}",
        "",
    ]
    for result in results:
        lines.append("---")
        lines.append("")
        lines.append(result["raw"])
        lines.append("")
    return "\n".join(lines)


def _check_api_key() -> bool:
    """Check for ANTHROPIC_API_KEY. Prompt user to skip if missing.

    Returns:
        True if verification should proceed, False if user chose to skip.
        Exits with code 2 if user does not skip.
    """
    import os

    if os.environ.get("ANTHROPIC_API_KEY"):
        return True

    console.print(
        "\n[bold red]Error:[/bold red] ANTHROPIC_API_KEY is not set.\n"
        "Verification is required to run pdf2md.\n\n"
        "Set it in your .env file or environment, then re-run.\n"
    )
    response = input("Skip verification this time? [y/N]: ").strip().lower()
    if response == "y":
        console.print("[yellow]Proceeding without verification.[/yellow]\n")
        return False
    sys.exit(2)


def main() -> None:
    load_dotenv()

    import argparse

    parser = argparse.ArgumentParser(description="Convert PDFs to Markdown.")
    parser.add_argument("--input", type=Path, default=Path("input"), help="Input folder (default: input/)")
    parser.add_argument("--output", type=Path, default=Path("output"), help="Output folder (default: output/)")
    args = parser.parse_args()

    input_dir: Path = args.input
    output_dir: Path = args.output

    run_verification = _check_api_key()

    # Scan input folder
    try:
        pdfs = scan_input(input_dir)
    except FileNotFoundError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(2)

    if not pdfs:
        console.print(f"[yellow]No PDF files found in {input_dir}/[/yellow]")
        sys.exit(2)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Stage 1: Convert
    converted: list[tuple[str, Path]] = []  # (filename, output_path)
    failed = 0

    for pdf_path in track(pdfs, description="Converting PDFs..."):
        output_path = output_dir / (pdf_path.stem + ".md")
        try:
            markdown = convert_pdf(pdf_path)
            output_path.write_text(markdown, encoding="utf-8")
            converted.append((pdf_path.name, output_path))
            console.print(f"[green]✓[/green] converted: {pdf_path.name}")
        except Exception as e:
            console.print(f"[red]✗[/red] failed: {pdf_path.name} — {e}")
            failed += 1

    if not converted:
        console.print("[bold red]All conversions failed.[/bold red]")
        sys.exit(1)

    # Stage 2: Verify
    if run_verification:
        results = []
        for original_name, md_path in track(converted, description="Verifying..."):
            md_filename = md_path.name
            markdown = md_path.read_text(encoding="utf-8")
            try:
                result = verify_file(md_filename, markdown)
                results.append(result)
                console.print(f"[green]✓[/green] verified: {md_filename} — {result['confidence']}")
            except Exception as e:
                console.print(f"[red]✗[/red] verification failed: {md_filename} — {e}")
                results.append({"filename": md_filename, "confidence": "Unknown", "raw": f"## {md_filename} — Confidence: Unknown\nVerification error: {e}"})

        report = build_report(results, file_count=len(converted))
        report_path = output_dir / REPORT_FILENAME
        report_path.write_text(report, encoding="utf-8")
        console.print(f"\n[green]✓[/green] verification report saved: {report_path}")

    # Summary
    total = len(pdfs)
    success = len(converted)
    summary_parts = [f"{success}/{total} files converted"]
    if failed:
        summary_parts.append(f"{failed} failed")
    if run_verification:
        summary_parts.append("1 report generated")
    else:
        console.print("[yellow]Reminder: verification was skipped.[/yellow]")

    console.print(f"\n[bold]Done.[/bold] {', '.join(summary_parts)}.")
```

- [ ] **Step 4: Run CLI unit tests**

```bash
uv run pytest tests/test_cli.py -v
```

Expected: all 5 tests PASS.

- [ ] **Step 5: Run the full test suite**

```bash
uv run pytest -v
```

Expected: all tests pass (integration test may be slow if models weren't cached yet).

- [ ] **Step 6: Commit**

```bash
git add src/pdf2md/cli.py tests/test_cli.py
git commit -m "feat: add CLI with folder scan, orchestration, and report assembly"
```

---

## Task 5: Install and Smoke Test

**Files:**
- No new files — validates the whole pipeline end-to-end.

- [ ] **Step 1: Install the package in editable mode**

```bash
uv pip install -e .
```

Expected: installs `pdf2md` as a CLI command.

- [ ] **Step 2: Copy the example PDF into input/**

```bash
cp "examples/AJP earned revenue accelerator session #2_ Market and customer understanding.pdf" input/
```

- [ ] **Step 3: Set your API key in .env**

Edit `.env` and replace the placeholder with your real `ANTHROPIC_API_KEY`.

- [ ] **Step 4: Run the tool**

```bash
uv run pdf2md
```

Expected output (approximately):
```
Converting PDFs... ━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100%
✓ converted: AJP earned revenue accelerator session #2_...pdf
Verifying... ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100%
✓ verified: AJP earned revenue accelerator session #2_....md — High

✓ verification report saved: output/batch-report.md

Done. 1/1 files converted, 1 report generated.
```

- [ ] **Step 5: Inspect the output**

```bash
ls output/
# Should show: the .md file and batch-report.md
cat output/batch-report.md
```

Verify the report is well-formed and the confidence score makes sense.

- [ ] **Step 6: Test the missing API key prompt**

```bash
ANTHROPIC_API_KEY="" uv run pdf2md
```

Expected: prints the error message and `Skip verification this time? [y/N]:` prompt. Enter `N` and verify it exits with code 2:

```bash
echo $?  # should print 2
```

- [ ] **Step 7: Clean up input/ for next use**

```bash
rm input/*.pdf
```

- [ ] **Step 8: Final commit**

```bash
git add -A
git commit -m "feat: end-to-end pdf2md pipeline complete"
```

---

## Exit Code Reference

| Code | Meaning |
|---|---|
| `0` | Success — all files converted; report generated (or user opted to skip verification) |
| `1` | All conversions failed |
| `2` | Startup error — empty input folder, missing API key with no skip chosen |
