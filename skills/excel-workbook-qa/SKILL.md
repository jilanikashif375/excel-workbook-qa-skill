---
name: excel-workbook-qa
description: Use this repository's DSPy Excel app to set up dependencies, inspect and query workbooks, get model-backed answers, troubleshoot, or change the CLI and Streamlit app.
---

# Excel Workbook Q&A App

This skill is an agent guide and code toolkit for the Python app. It is not the app: `npx skills add` installs agent guidance only. The app code must be present in the workspace.

## End-to-end setup

1. Run commands from the directory containing `app.py`, `requirements.txt`, and `Product-Sales-Region.xlsx`.
2. Create and activate the Python environment, then install all app dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

3. Configure model access in the app root `.env` file or exported environment:

   ```dotenv
   OPENAI_API_KEY=your-key
   OPENAI_MODEL=gpt-oss-120b
   OPENAI_BASE_URL=https://your-openai-compatible-endpoint/v1
   ```

   `OPENAI_API_KEY` is required only for model-backed questions. The model defaults to `gpt-oss-120b`; `OPENAI_BASE_URL` is optional. `app.py` loads `.env`, and exported variables take precedence. Never commit credentials.

4. Choose the interface:

   - Web: `streamlit run app.py`; upload an `.xlsx`, `.xlsm`, or `.xls`, enter a question, and select **Ask**.
   - One CLI question: `python app.py --question "How many employees are in China?"`.
   - Interactive CLI: `python app.py`.

5. To test changes, install the test-only dependency and run the suite:

   ```bash
   python -m pip install pytest
   python -m pytest -q
   ```

   `pytest` is not listed in `requirements.txt`; the app requirements themselves are `dspy`, `pandas`, `openpyxl`, `xlrd`, `openai`, `python-dotenv`, and `streamlit`.

## Run a query with code

The bundled `scripts/query_workbook.py` calls `load_workbook()` and `ExcelTableTools` from the existing `app.py`; it does not reimplement workbook parsing or query logic. Run it from the app root with the app environment active:

```bash
# See exact sheet and column names; no API key required.
python .agents/skills/excel-workbook-qa/scripts/query_workbook.py \
  Product-Sales-Region.xlsx --list-tables

# Calculate average TotalPrice for online purchases in the East; no API key required.
python .agents/skills/excel-workbook-qa/scripts/query_workbook.py \
  Product-Sales-Region.xlsx \
  --sheet Sheet1 \
  --operation mean \
  --column TotalPrice \
  --filters '[{"column":"PaymentMethod","value":"Online"},{"column":"Region","value":"East"}]'
```

The second command corresponds to a case in `tests/excel_question_set.json`; it should return a mean of `2728.968658333333` across 60 numeric values. Use the script's `--help` for all operations and options.

For code to run a model-backed natural-language question or more query examples, read `references/query-recipes.md`. The in-process natural-language API is `answer_question(sheets, question)`; the CLI and Streamlit UI already call the shared pipeline.

## Understand and answer workbook questions

- `load_workbook()` reads complete worksheets from `.xlsx`, `.xlsm`, and `.xls`. The first row supplies headers; empty sheets are skipped and duplicate column names are rejected.
- Use `ExcelTableTools.list_tables()` or the query script's `--list-tables` before selecting a sheet or column. Use exact catalog names.
- `ExcelQueryPlan` selects a supported read-only operation; `ExcelSupportRAG` executes it locally with pandas; `ExcelSupportAnswer` drafts an answer only from the structured result.
- Map requests to: `count`, `distinct`, `sum`, `mean`, `group_count`, `min_row`, `max_row`, or `rows`. Filters support `eq`, `ne`, `contains`, `gt`, `gte`, `lt`, and `lte`; multiple filters are combined.
- Numeric operations ignore non-numeric and blank values. Empty matches or no usable numeric values are not a basis for guessing.
- `distinct` and `group_count` return up to 100 values; `rows` defaults to 20 and is bounded to 1–100. Clearly label truncated lists and samples.
- Preserve the returned workbook, sheet, and row-range source. Do not claim the model independently verified data.
- Never execute model-generated Python, SQL, shell commands, or arbitrary code. Use the app's validated tools.

## CLI workbook management

The CLI loads supported workbooks from the project directory by default. Choose another directory with `--knowledge-dir`. To add a workbook without asking a question:

```bash
python app.py --knowledge-dir ./support-files --add "/path/to/workbook.xlsx"
```

`--add` validates and copies the workbook, does not require an API key on its own, and refuses to overwrite an existing file with the same name. The Streamlit UI is different: users upload a workbook for that question, it is read through a temporary file, and it is not copied into the CLI knowledge directory.

## Change and troubleshoot the app

- `app.py` is the single source for the CLI, Streamlit UI, workbook loading, DSPy configuration, and query logic. Do not create a duplicate backend.
- The CLI calls `configure_lm()` once for its process. Streamlit questions must go through `answer_question()`, which scopes the LM with `dspy.context()`. Do not call `dspy.settings.configure()` on every Streamlit submission; DSPy settings are thread-owned.
- Keep uploaded workbooks unmodified. Keep errors visible for missing API keys, unsupported/corrupt workbooks, duplicate headers, empty workbooks, and provider failures; never return fabricated success-shaped answers.
- For query changes, use `tests/test_app.py` and `tests/excel_question_set.json` as regression references. Avoid tests that call a live model; local query tests use pandas and DSPy dummy models.
- If imports fail, activate the intended `.venv` and install `requirements.txt`. If workbook loading fails, check the extension, file integrity, headers, and whether any worksheet has data. If a model call fails, check the key, model name, and optional base URL.

## Skill distribution is separate

`npx skills add jilanikashif375/excel-workbook-qa-skill --skill excel-workbook-qa --agent github-copilot` installs this skill bundle. It does not install app dependencies, execute a query, start Streamlit, or deploy the Python application. Run `streamlit run app.py` separately; deploy the app separately if it needs a public web URL.
