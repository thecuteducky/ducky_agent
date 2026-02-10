"""PDF extraction utilities."""
from __future__ import annotations

from typing import List

import pdfplumber
from pypdf import PdfReader


def get_pdf_page_count(path: str) -> int:
    """Return the number of pages in a PDF file."""
    reader = PdfReader(path)
    return len(reader.pages)


def extract_text_pdf(path: str) -> str:
    """Extract text from a PDF using pdfplumber, with pypdf fallback."""
    try:
        text_chunks: List[str] = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                text_chunks.append(page.extract_text() or "")
        return "\n".join(text_chunks).strip()
    except Exception:
        reader = PdfReader(path)
        text_chunks = []
        for page in reader.pages:
            text_chunks.append(page.extract_text() or "")
        return "\n".join(text_chunks).strip()


def ocr_pdf(path: str, max_pages: int = 30) -> str:
    """Run OCR on a PDF, capped to the first max_pages pages."""
    from pdf2image import convert_from_path
    import pytesseract

    images = convert_from_path(path, first_page=1, last_page=max_pages)
    text_chunks: List[str] = []
    for img in images:
        text_chunks.append(pytesseract.image_to_string(img))
    return "\n".join(text_chunks).strip()
