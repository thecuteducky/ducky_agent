"""Summarization logic with map-reduce for long documents."""
from __future__ import annotations

from typing import Dict, List

from chunking import chunk_text
from llm_client import OpenAIClientWrapper
from prompts import messages_for


def _max_tokens_for_length(length: str) -> int:
    length = length.lower().strip()
    if length == "short":
        return 700
    if length == "detailed":
        return 1500
    return 1100


def summarize_document(
    text: str,
    goal: str,
    mode: str,
    length: str,
    extras: Dict[str, bool],
    client: OpenAIClientWrapper,
) -> str:
    """Summarize a document, using map-reduce if needed."""
    chunks = chunk_text(text)
    if not chunks:
        return "No readable text found in the selected documents."

    if len(chunks) == 1:
        messages = messages_for(chunks[0], goal, mode, length, extras, stage="final")
        return client.chat(messages, max_tokens=_max_tokens_for_length(length))

    chunk_summaries: List[str] = []
    for chunk in chunks:
        messages = messages_for(chunk, goal, mode, "short", extras, stage="map")
        chunk_summaries.append(client.chat(messages, max_tokens=500))

    combined = "\n\n".join(chunk_summaries)
    reduce_messages = messages_for(combined, goal, mode, length, extras, stage="reduce")
    return client.chat(reduce_messages, max_tokens=_max_tokens_for_length(length))
