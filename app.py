"""Streamlit app for DuckDoc Summarizer."""
from __future__ import annotations

import atexit
import base64
import json
import os
import re
import shutil
import tempfile
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Tuple

import streamlit as st
import streamlit.components.v1 as components

from chunking import chunk_text
from extractors import extract_text_pdf, get_pdf_page_count, ocr_pdf
from llm_client import OpenAIClientWrapper
from pdf_export import create_pdf_bytes
from prompts import chat_messages_for
from qa import retrieve_chunks
from summarizer import summarize_document
from ui_styles import APP_CSS

MAX_PDFS = 10
MAX_TOTAL_SIZE = 75 * 1024 * 1024
MAX_PAGES_PER_PDF = 200
MIN_TEXT_LEN = 500
OCR_MAX_PAGES = 30


@st.cache_resource
def get_client() -> OpenAIClientWrapper:
    return OpenAIClientWrapper()


def init_state() -> None:
    if "temp_dir" not in st.session_state:
        st.session_state.temp_dir = None
    if "docs" not in st.session_state:
        st.session_state.docs = []
    if "upload_sig" not in st.session_state:
        st.session_state.upload_sig = None
    if "combined_text" not in st.session_state:
        st.session_state.combined_text = ""
    if "doc_text_by_file" not in st.session_state:
        st.session_state.doc_text_by_file = {}
    if "doc_chunks" not in st.session_state:
        st.session_state.doc_chunks = []
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []
    if "selected_sig" not in st.session_state:
        st.session_state.selected_sig = None
    if "last_summary" not in st.session_state:
        st.session_state.last_summary = ""
    if "processing_warning" not in st.session_state:
        st.session_state.processing_warning = []
    if "processed" not in st.session_state:
        st.session_state.processed = False


def ensure_temp_dir() -> str:
    if st.session_state.temp_dir and os.path.isdir(st.session_state.temp_dir):
        return st.session_state.temp_dir
    temp_dir = tempfile.mkdtemp(prefix="duckdoc_")
    atexit.register(lambda: shutil.rmtree(temp_dir, ignore_errors=True))
    st.session_state.temp_dir = temp_dir
    return temp_dir


def cleanup_temp_dir() -> None:
    temp_dir = st.session_state.get("temp_dir")
    if temp_dir and os.path.isdir(temp_dir):
        shutil.rmtree(temp_dir, ignore_errors=True)
    st.session_state.temp_dir = None
    st.session_state.docs = []
    st.session_state.upload_sig = None
    st.session_state.combined_text = ""
    st.session_state.doc_text_by_file = {}
    st.session_state.doc_chunks = []
    st.session_state.chat_messages = []
    st.session_state.selected_sig = None
    st.session_state.last_summary = ""
    st.session_state.processing_warning = []
    st.session_state.processed = False


def sanitize_filename(name: str) -> str:
    base = os.path.basename(name)
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return safe or "document.pdf"


def _unique_path(directory: str, filename: str) -> str:
    base, ext = os.path.splitext(filename)
    candidate = os.path.join(directory, filename)
    counter = 1
    while os.path.exists(candidate):
        candidate = os.path.join(directory, f"{base}_{counter}{ext}")
        counter += 1
    return candidate


def save_uploaded_file(uploaded_file, temp_dir: str) -> str:
    filename = sanitize_filename(uploaded_file.name)
    path = _unique_path(temp_dir, filename)
    with open(path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return path


def extract_pdfs_from_zip(uploaded_file, temp_dir: str, remaining_slots: int) -> List[str]:
    pdf_paths: List[str] = []
    buffer = BytesIO(uploaded_file.getbuffer())
    with zipfile.ZipFile(buffer) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            if not info.filename.lower().endswith(".pdf"):
                continue
            if remaining_slots <= 0:
                break
            raw_name = os.path.basename(info.filename)
            filename = sanitize_filename(raw_name)
            path = _unique_path(temp_dir, filename)
            with zf.open(info) as src, open(path, "wb") as dst:
                dst.write(src.read())
            pdf_paths.append(path)
            remaining_slots -= 1
    return pdf_paths


def build_doc_records(paths: List[str]) -> Tuple[List[Dict], List[str]]:
    docs: List[Dict] = []
    errors: List[str] = []
    for path in paths:
        try:
            pages = get_pdf_page_count(path)
        except Exception:
            errors.append(f"Failed to read PDF pages: {os.path.basename(path)}")
            continue
        if pages > MAX_PAGES_PER_PDF:
            errors.append(f"{os.path.basename(path)} has {pages} pages (max {MAX_PAGES_PER_PDF}).")
            try:
                os.remove(path)
            except Exception:
                pass
            continue
        docs.append(
            {
                "name": os.path.basename(path),
                "path": path,
                "size": os.path.getsize(path),
                "pages": pages,
                "text": None,
                "text_len": 0,
            }
        )
    return docs, errors


def process_uploads(uploaded_files) -> Tuple[List[Dict], List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []
    docs: List[Dict] = []

    temp_dir = ensure_temp_dir()

    all_paths: List[str] = []
    for uploaded in uploaded_files:
        name = uploaded.name.lower()
        if name.endswith(".pdf"):
            if len(all_paths) >= MAX_PDFS:
                warnings.append("Only the first 10 PDFs were accepted.")
                break
            all_paths.append(save_uploaded_file(uploaded, temp_dir))
        elif name.endswith(".zip"):
            remaining = MAX_PDFS - len(all_paths)
            if remaining <= 0:
                warnings.append("Only the first 10 PDFs were accepted.")
                break
            extracted_paths = extract_pdfs_from_zip(uploaded, temp_dir, remaining)
            all_paths.extend(extracted_paths)
        else:
            warnings.append(f"Skipped unsupported file: {uploaded.name}")

    if not all_paths:
        errors.append("No PDF files found in the upload.")
        return [], errors, warnings

    docs, page_errors = build_doc_records(all_paths)
    errors.extend(page_errors)

    if len(docs) > MAX_PDFS:
        warnings.append("Only the first 10 PDFs were accepted.")
        docs = docs[:MAX_PDFS]

    return docs, errors, warnings


def ensure_texts(docs: List[Dict], use_ocr: bool) -> List[str]:
    low_text_docs = []
    for doc in docs:
        if doc.get("text") is not None and not use_ocr:
            if doc.get("text_len", 0) < MIN_TEXT_LEN:
                low_text_docs.append(doc["name"])
            continue

        text = extract_text_pdf(doc["path"])
        if len(text) < MIN_TEXT_LEN and use_ocr:
            text = ocr_pdf(doc["path"], max_pages=OCR_MAX_PAGES)
        doc["text"] = text
        doc["text_len"] = len(text)
        if doc["text_len"] < MIN_TEXT_LEN:
            low_text_docs.append(doc["name"])

    return low_text_docs


def combine_text(docs: List[Dict]) -> str:
    parts = []
    for doc in docs:
        label = f"[Document: {doc['name']}]"
        text = doc.get("text") or ""
        parts.append(f"{label}\n{text}")
    return "\n\n".join(parts)


def build_doc_chunks(docs: List[Dict], max_chars: int = 8000, overlap: int = 800) -> List[Dict]:
    chunks: List[Dict] = []
    for doc in docs:
        doc_text = doc.get("text") or ""
        for idx, chunk in enumerate(chunk_text(doc_text, max_chars=max_chars, overlap=overlap), start=1):
            chunks.append(
                {
                    "id": f"{doc['name']}-{idx}",
                    "filename": doc["name"],
                    "text": chunk,
                }
            )
    return chunks


def build_excerpts(chunks: List[Dict]) -> Tuple[str, List[str]]:
    excerpts = []
    sources = []
    for chunk in chunks:
        filename = chunk.get("filename", "document")
        sources.append(filename)
        excerpts.append(f"[{filename}]\n{chunk.get('text', '')}")
    sources_unique = sorted(set(sources))
    return "\n\n".join(excerpts), sources_unique


def build_chat_messages(history: List[Dict[str, str]], question: str, excerpts: str) -> List[Dict[str, str]]:
    base = chat_messages_for(question, excerpts)
    system = base[0]
    user = base[1]
    return [system, *history, user]


def process_selected_docs(selected_docs: List[Dict], use_ocr: bool) -> List[str]:
    low_text_docs = ensure_texts(selected_docs, use_ocr=use_ocr)
    st.session_state.doc_text_by_file = {
        doc["name"]: doc.get("text", "") for doc in selected_docs
    }
    st.session_state.doc_chunks = build_doc_chunks(selected_docs)
    st.session_state.combined_text = combine_text(selected_docs)
    st.session_state.processed = True
    return low_text_docs


def load_avatar_data_url(filename: str) -> str | None:
    image_path = Path(__file__).resolve().parent / "assets" / filename
    if not image_path.exists():
        return None
    suffix = image_path.suffix.lower()
    if suffix in {".jpg", ".jpeg"}:
        mime = "image/jpeg"
    elif suffix == ".png":
        mime = "image/png"
    else:
        mime = "application/octet-stream"
    data = base64.b64encode(image_path.read_bytes()).decode("utf-8")
    return f"data:{mime};base64,{data}"


def render_copy_button(text: str, key: str) -> None:
    payload = json.dumps(text)
    html = f"""
<div style="text-align:right; margin-top:6px;">
  <button id="copy-{key}" style="background:#ffffffcc;border:1px solid #e1d6a8;border-radius:999px;padding:4px 10px;font-size:12px;cursor:pointer;display:inline-flex;align-items:center;gap:6px;">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#5a5133" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <rect x="9" y="9" width="13" height="13" rx="2"></rect>
      <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
    </svg>
    <span>Copy</span>
  </button>
</div>
<script>
const btn = document.getElementById("copy-{key}");
if (btn) {{
  btn.addEventListener("click", () => {{
    navigator.clipboard.writeText({payload});
  }});
}}
</script>
"""
    components.html(html, height=40)


def main() -> None:
    st.set_page_config(page_title="DuckDoc Summarizer", layout="wide")
    st.markdown(APP_CSS, unsafe_allow_html=True)

    init_state()

    st.title("DuckDoc Summarizer")
    st.caption("A friendly duck bot study assistant for PDFs. No history is saved.")
    duck_avatar = load_avatar_data_url("duck-icon.png")
    user_avatar = load_avatar_data_url("avatar-duck.jpg")

    uploaded_files = st.file_uploader(
        "Upload PDFs or a ZIP of PDFs",
        type=["pdf", "zip"],
        accept_multiple_files=True,
    )

    if uploaded_files:
        total_size = sum(f.size for f in uploaded_files)
        if total_size > MAX_TOTAL_SIZE:
            st.error("Total upload size exceeds 75MB. Please upload fewer or smaller files.")
            return

        upload_sig = tuple(sorted((f.name, f.size) for f in uploaded_files))
        if upload_sig != st.session_state.upload_sig:
            cleanup_temp_dir()
            st.session_state.upload_sig = upload_sig
            docs, errors, warnings = process_uploads(uploaded_files)
            st.session_state.docs = docs
            if errors:
                for err in errors:
                    st.error(err)
            if warnings:
                for warn in warnings:
                    st.warning(warn)

    docs = st.session_state.docs
    selected_docs: List[Dict] = []

    if docs:
        st.subheader("Select documents")
        for doc in docs:
            label = f"{doc['name']} ({doc['pages']} pages)"
            if st.checkbox(label, key=f"select_{doc['name']}"):
                selected_docs.append(doc)

        selected_sig = tuple(sorted([d["name"] for d in selected_docs]))
        if selected_sig != st.session_state.selected_sig:
            st.session_state.selected_sig = selected_sig
            st.session_state.doc_text_by_file = {}
            st.session_state.doc_chunks = []
            st.session_state.chat_messages = []
            st.session_state.last_summary = ""
            st.session_state.combined_text = ""
            st.session_state.processing_warning = []
            st.session_state.processed = False

        if selected_docs:
            st.subheader("Document processing")
            if not st.session_state.processed:
                try:
                    with st.spinner("Reading and chunking PDFs..."):
                        low_text_docs = process_selected_docs(selected_docs, use_ocr=False)
                        st.session_state.processing_warning = low_text_docs
                except Exception as exc:
                    st.session_state.processed = False
                    st.error(f"Failed to process documents: {exc}")

            if st.session_state.processing_warning:
                st.warning(
                    "Some PDFs appear to be scanned or have very little text: "
                    + ", ".join(st.session_state.processing_warning)
                )
                use_ocr = st.checkbox("Try OCR (scanned PDF)")
                st.caption("OCR can be slow and is capped to the first 30 pages.")
                if use_ocr and st.button("Reprocess with OCR"):
                    try:
                        with st.spinner("Running OCR and reprocessing..."):
                            low_text_docs = process_selected_docs(selected_docs, use_ocr=True)
                            st.session_state.processing_warning = low_text_docs
                    except Exception as exc:
                        st.session_state.processed = False
                        st.error(f"Failed to OCR documents: {exc}")

            if st.session_state.doc_chunks:
                st.success("Documents processed. You can chat below.")

            with st.expander("Summary options (optional)", expanded=False):
                goal = st.text_input(
                    "Your study goal",
                    placeholder="e.g., main ideas and key definitions",
                )
                mode = st.radio(
                    "Mode",
                    ["Quick Overview", "Exam Mode", "Presentation Mode"],
                    horizontal=True,
                )
                length = st.radio("Length", ["short", "medium", "detailed"], horizontal=True)
                extras = {
                    "key_terms": st.checkbox("Key terms + definitions"),
                    "outline": st.checkbox("Outline"),
                    "flashcards": st.checkbox("Flashcards"),
                    "practice_questions": st.checkbox("Practice questions"),
                }

                if st.button("Generate study summary"):
                    if not st.session_state.doc_chunks:
                        st.error("Please process documents first.")
                    else:
                        try:
                            with st.spinner("Summarizing with DuckDoc..."):
                                client = get_client()
                                summary = summarize_document(
                                    st.session_state.combined_text,
                                    goal or "general understanding",
                                    mode,
                                    length,
                                    extras,
                                    client,
                                )
                                st.session_state.last_summary = summary
                                st.session_state.chat_messages.append(
                                    {"role": "assistant", "content": summary}
                                )
                        except Exception as exc:
                            st.error(f"Failed to summarize: {exc}")

            if st.session_state.last_summary:
                pdf_bytes = create_pdf_bytes(st.session_state.last_summary)
                st.download_button(
                    "Download last summary as PDF",
                    data=pdf_bytes,
                    file_name="duckdoc_summary.pdf",
                    mime="application/pdf",
                )
    else:
        st.info("Upload PDFs to start chatting with DuckDoc.")

    st.subheader("DuckDoc chat")
    for idx, msg in enumerate(st.session_state.chat_messages):
        if msg["role"] == "assistant":
            avatar = duck_avatar
        elif msg["role"] == "user":
            avatar = user_avatar
        else:
            avatar = None
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                render_copy_button(msg["content"], key=f"history-{idx}")

    prompt = st.chat_input("Ask DuckDoc about your documents")
    if prompt:
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar=user_avatar):
            st.markdown(prompt)

        if not st.session_state.doc_chunks:
            if st.session_state.processed:
                response = "No readable text was found. Try OCR or upload different PDFs."
            else:
                response = "Please upload and process documents before asking questions."
            with st.chat_message("assistant", avatar=duck_avatar):
                st.markdown(response)
                render_copy_button(response, key="assistant-error")
            st.session_state.chat_messages.append({"role": "assistant", "content": response})
        else:
            with st.chat_message("assistant", avatar=duck_avatar):
                with st.spinner("Thinking..."):
                    top_chunks = retrieve_chunks(prompt, st.session_state.doc_chunks, top_k=6)
                    if not top_chunks:
                        response = "I could not find relevant passages in the selected documents."
                    else:
                        excerpts, sources = build_excerpts(top_chunks)
                        history = st.session_state.chat_messages[:-1][-8:]
                        messages = build_chat_messages(history, prompt, excerpts)
                        try:
                            client = get_client()
                            response = client.chat(messages, max_tokens=700)
                        except Exception as exc:
                            response = f"Failed to answer: {exc}"
                        if sources and "Sources:" not in response:
                            response = f"{response}\n\nSources: {', '.join(sources)}"
                    st.markdown(response)
                    render_copy_button(response, key="assistant-latest")
                    st.session_state.chat_messages.append({"role": "assistant", "content": response})

    if st.button("Delete uploaded files"):
        cleanup_temp_dir()
        st.rerun()


if __name__ == "__main__":
    main()
