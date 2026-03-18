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
