"""PDF export helpers using reportlab."""
from __future__ import annotations

from io import BytesIO
import re
from typing import List

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


_MD_CLEAN_RE = re.compile(r"[`*_>#-]+")


def _markdown_to_plain(md_text: str) -> List[str]:
    lines = []
    for raw in md_text.splitlines():
        cleaned = _MD_CLEAN_RE.sub("", raw).strip()
        if cleaned:
            lines.append(cleaned)
        else:
            lines.append("")
    return lines


def create_pdf_bytes(markdown_text: str, title: str = "DuckDoc Summary") -> bytes:
    """Create a PDF from markdown-ish text and return bytes."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=LETTER, title=title)
    styles = getSampleStyleSheet()
    story = []

    lines = _markdown_to_plain(markdown_text)
    for line in lines:
        if not line:
            story.append(Spacer(1, 10))
            continue
        story.append(Paragraph(line, styles["BodyText"]))
        story.append(Spacer(1, 6))

    doc.build(story)
    return buffer.getvalue()
