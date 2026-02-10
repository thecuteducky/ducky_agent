# DuckDoc Summarizer

DuckDoc Summarizer is a Python-only Streamlit MVP that summarizes PDFs into study-friendly Markdown. It is stateless and does not store history or documents beyond the current session.

## Setup

1. Create and activate a virtual environment.
2. Install dependencies.
3. Set your OpenAI API key.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Set your API key (and optional model):

```bash
setx OPENAI_API_KEY "your_key_here"
setx OPENAI_MODEL "gpt-4o-mini"
```

```bash
export OPENAI_API_KEY="your_key_here"
export OPENAI_MODEL="gpt-4o-mini"
```

Run the app from the `duckdoc_summarizer` directory:

```bash
streamlit run app.py
```

## Usage

- Upload multiple PDFs, or a ZIP file containing PDFs.
- Select which documents to analyze.
- Chat live with DuckDoc using only your uploaded documents.
- Optionally generate a study summary and export it as PDF.

## API Key Note

For best results, use your own `OPENAI_API_KEY`. This project does not ship with any keys.

## Roadmap

Enhancements are planned soon, including a memory-enabled chatbot and other improvements.

## Limits

- Max 10 PDFs total.
- Max total upload size: 75MB.
- Max 200 pages per PDF.
- OCR is optional and capped to the first 30 pages.

## OCR Notes

OCR requires external tools:
- Poppler (for `pdf2image`)
- Tesseract OCR (for `pytesseract`)

If OCR is enabled, it can be slow for large scans.

## Stateless Behavior

DuckDoc does not persist data. Uploads are stored in a temporary directory for the current session and can be deleted with the "Delete uploaded files" button. Refreshing the page resets the session.
