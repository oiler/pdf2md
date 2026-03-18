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
    # Suffix check precedes existence check so tests can pass a non-PDF path
    # without needing a real file on disk.
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"File must be a PDF: {pdf_path}")
    if not pdf_path.exists():
        raise FileNotFoundError(f"File not found: {pdf_path}")

    converter = DocumentConverter()
    result = converter.convert(str(pdf_path))
    return result.document.export_to_markdown()
