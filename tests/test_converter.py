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
