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
