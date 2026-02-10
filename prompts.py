"""Prompt templates for DuckDoc Summarizer."""
from __future__ import annotations

from typing import Dict, List

SYSTEM_PROMPT = (
    "You are DuckDoc, a friendly duck bot study assistant. "
    "You help students understand documents clearly and kindly. "
    "Be concise, structured, and accurate."
)

CHAT_SYSTEM_PROMPT = (
    "You are DuckDoc, a friendly duck bot study assistant. "
    "Answer using only the provided excerpts from the uploaded documents. "
    "Use general reasoning but do not add facts that are not in the excerpts. "
    "If the answer is not in the excerpts, say so. "
    "End every response with a line like: Sources: file1.pdf, file2.pdf"
)

USER_PROMPT_PREFIX = (
    "Document text:\n"
    "```\n{text}\n```\n\n"
    "User goal: {goal}\n"
    "Study mode: {mode}\n"
    "Requested length: {length}\n"
    "Extras requested: {extras}\n"
    "\n"
    "Respond in Markdown with these sections:\n"
    "- Title\n"
    "- Summary\n"
    "- Key takeaways (bullets)\n"
    "- Outline (only if requested)\n"
    "- Key terms + definitions (only if requested)\n"
    "- Flashcards (only if requested; Q/A pairs)\n"
    "- Practice questions (only if requested; format as Q: ... A: ...)\n"
    "- What to review next (short suggestion)\n"
)


def _extras_to_text(extras: Dict[str, bool]) -> str:
    labels = []
    if extras.get("key_terms"):
        labels.append("key terms + definitions")
    if extras.get("outline"):
        labels.append("outline")
    if extras.get("flashcards"):
        labels.append("flashcards")
    if extras.get("practice_questions"):
        labels.append("practice questions")
    return ", ".join(labels) if labels else "none"


def messages_for(
    text: str,
    goal: str,
    mode: str,
    length: str,
    extras: Dict[str, bool],
    stage: str = "final",
) -> List[Dict[str, str]]:
    """Create chat messages for the given stage."""
    if stage == "map":
        user_prompt = (
            "Summarize the following document chunk for a study assistant. "
            "Focus on the user's goal and capture key facts, definitions, and structure. "
            "Keep it compact and factual.\n\n"
            f"Chunk:\n```\n{text}\n```\n"
            f"User goal: {goal}\n"
            f"Study mode: {mode}\n"
        )
    elif stage == "reduce":
        user_prompt = (
            "You will receive multiple chunk summaries. Combine them into a single, "
            "clean, well-structured study output. Remove repetition and keep it coherent.\n\n"
            f"Chunk summaries:\n```\n{text}\n```\n"
            f"User goal: {goal}\n"
            f"Study mode: {mode}\n"
            f"Requested length: {length}\n"
            f"Extras requested: {_extras_to_text(extras)}\n\n"
            "Return the final Markdown with the required sections."
        )
    else:
        user_prompt = USER_PROMPT_PREFIX.format(
            text=text,
            goal=goal,
            mode=mode,
            length=length,
            extras=_extras_to_text(extras),
        )

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]


def qa_messages_for(question: str, excerpts: str) -> List[Dict[str, str]]:
    """Messages for Q&A based on selected excerpts."""
    system = (
        "You are DuckDoc, a friendly duck bot study assistant. "
        "Answer using only the provided excerpts. If the answer is not in the excerpts, say so." 
    )
    user = (
        f"Question: {question}\n\n"
        f"Excerpts:\n```\n{excerpts}\n```\n"
        "Provide a direct, helpful answer in Markdown."
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def chat_messages_for(question: str, excerpts: str) -> List[Dict[str, str]]:
    """Messages for live chat based on selected excerpts."""
    user = (
        f"Question: {question}\n\n"
        f"Excerpts:\n```\n{excerpts}\n```\n"
        "Answer using only the excerpts. If not found, say so. "
        "End with a Sources line listing filenames."
    )
    return [
        {"role": "system", "content": CHAT_SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]
