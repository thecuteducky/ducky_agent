<img width="1854" height="592" alt="image" src="https://github.com/user-attachments/assets/ea5ca362-aba1-4751-96dc-fa9f98680b1b" />

# DuckDoc Summarizer

DuckDoc Summarizer is a Python-only Streamlit MVP powered by an LLM. It creates a friendly Duck agent that chats with your uploaded PDFs and helps you study with clear, structured answers.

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

## Run The App (Terminal)

From the `duckdoc_summarizer` directory:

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

## Stateless Behavior

DuckDoc does not persist data. Uploads are stored in a temporary directory for the current session and can be deleted with the "Delete uploaded files" button. Refreshing the page resets the session.
