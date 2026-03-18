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
    return False  # unreachable; satisfies type checkers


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
        for _, md_path in track(converted, description="Verifying..."):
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
