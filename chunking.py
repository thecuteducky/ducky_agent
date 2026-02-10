"""Utilities for text chunking."""
from __future__ import annotations

from typing import List


def chunk_text(text: str, max_chars: int = 8000, overlap: int = 800) -> List[str]:
    """Split text into overlapping chunks with simple boundary smoothing."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    chunks: List[str] = []
    start = 0
    length = len(cleaned)
    while start < length:
        end = min(start + max_chars, length)
        window = cleaned[start:end]
        # Try to break on a newline near the end of the window.
        if end < length:
            newline_pos = window.rfind("\n", max(0, len(window) - 400))
            if newline_pos != -1 and newline_pos > 0:
                end = start + newline_pos
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= length:
            break
        start = max(0, end - overlap)
        if start == end:
            start = end + 1
    return chunks
