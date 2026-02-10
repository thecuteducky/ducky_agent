"""Simple keyword-overlap retrieval for Q&A."""
from __future__ import annotations

from typing import Dict, List, Tuple
import re

_WORD_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)
_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "so", "to", "of",
    "in", "on", "for", "with", "as", "by", "at", "from", "is", "are", "was", "were",
    "be", "been", "being", "this", "that", "these", "those", "it", "its", "their",
    "they", "them", "we", "you", "your", "our", "i", "me", "my", "mine", "he", "she",
    "his", "her", "hers", "do", "does", "did", "can", "could", "should", "would",
    "may", "might", "will", "just", "not", "no", "yes", "about", "into", "over",
    "under", "between", "than", "also", "there", "here", "what", "which", "who",
    "whom", "why", "how",
}


def _tokens(text: str) -> List[str]:
    return _WORD_RE.findall(text.lower())


def _filtered_tokens(text: str) -> List[str]:
    return [t for t in _tokens(text) if t not in _STOPWORDS]


def retrieve_chunks(question: str, chunks: List[Dict], top_k: int = 6) -> List[Dict]:
    """Retrieve top chunks by keyword overlap, with a fallback if scores are zero."""
    q_tokens = set(_filtered_tokens(question))
    if not q_tokens:
        return chunks[:top_k]

    scored: List[Tuple[int, Dict]] = []
    for chunk in chunks:
        c_tokens = set(_filtered_tokens(chunk.get("text", "")))
        score = len(q_tokens & c_tokens)
        scored.append((score, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = [chunk for score, chunk in scored if score > 0][:top_k]
    if not top and chunks:
        return chunks[:1]
    return top
