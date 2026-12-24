# Excel Support RAG

A DSPy-powered assistant for questions about Excel workbooks. It loads complete
worksheets into pandas, plans a supported read-only table query, executes that
query locally, and drafts an answer from the result.

## Set up

From this directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set `OPENAI_API_KEY` in `.env`. `OPENAI_MODEL` and `OPENAI_BASE_URL` are
optional. The default model is `gpt-oss-120b`. Never commit `.env` or workbook
data.

## Use the web app

```bash
streamlit run app.py
```

Upload an `.xlsx`, `.xlsm`, or `.xls` workbook, enter a question, and select
**Ask**. The upload is read temporarily and is not saved by the web UI.

## Use the CLI

Ask a question about workbooks in the current project directory:

```bash
python app.py --question "What is the average order value?"
```

Start an interactive session with `python app.py`. Add a workbook to the
project directory with:

```bash
python app.py --add "/path/to/workbook.xlsx"
```

Choose another workbook directory with `--knowledge-dir`. CLI-added workbooks
are copied, not edited, and existing files are never silently overwritten.

## Test

```bash
python -m pip install pytest
python -m pytest -q
```

The tests use temporary workbooks and DSPy dummy models; they do not need a
live API key or a bundled sample workbook.
