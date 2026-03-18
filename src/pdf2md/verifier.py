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
