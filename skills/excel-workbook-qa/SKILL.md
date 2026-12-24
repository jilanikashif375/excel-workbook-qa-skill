---
name: excel-workbook-qa
description: Use this repository's DSPy Excel app to set up, run, ask questions, troubleshoot, test, or change its CLI and Streamlit interface.
---

# Excel Workbook Q&A App

This skill describes the Python application in the app workspace. It is guidance for an agent, not the application itself: installing it with `npx skills add` does not install Python dependencies, start `app.py`, or host the web app. Work from the application repository, where `app.py` and `requirements.txt` exist.

## 1. Understand the project

- `app.py` is the single application entry point. It contains workbook loading, safe pandas query tools, DSPy query planning and answer generation, the CLI, and Streamlit UI.
- `README.md` is the project setup and usage reference.
- `tests/test_app.py` covers workbook loading, query behavior, DSPy flow, model configuration, and CLI errors.
- `tests/excel_question_set.json` contains expected workbook query cases.
- The skills distribution repository contains this skill and its README only; it does not contain `app.py`, the workbook, or application dependencies.

## 2. Install the application requirements

From the app repository root, create and activate a virtual environment, then install the packages listed in `requirements.txt`:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The requirements provide:

- `dspy` for structured query planning and answer generation.
- `pandas` for reading worksheets and executing local calculations.
- `openpyxl` for `.xlsx` and `.xlsm` workbooks; `xlrd` for `.xls`.
- `openai` for the configured OpenAI-compatible language model.
- `python-dotenv` for loading the root `.env` file.
- `streamlit` for the browser interface.

`pytest` is used by the tests but is not in `requirements.txt`; install it separately when running tests:

```bash
python -m pip install pytest
```

## 3. Configure the language model

Set `OPENAI_API_KEY` in the app repository's root `.env` file or in the process environment. Optional settings are `OPENAI_MODEL` and `OPENAI_BASE_URL`.

```dotenv
OPENAI_API_KEY=your-key
OPENAI_MODEL=gpt-oss-120b
OPENAI_BASE_URL=https://your-openai-compatible-endpoint/v1
```

The app loads `.env` from the directory containing `app.py`. Exported environment variables take precedence over values in `.env`. The model defaults to `gpt-oss-120b`; `OPENAI_BASE_URL` is optional. Asking a question requires `OPENAI_API_KEY`; do not commit keys or paste them into logs, tests, or skill files.

## 4. Choose how to run it

### Browser interface

From the app repository root, run:

```bash
streamlit run app.py
```

In the browser:

1. Upload one `.xlsx`, `.xlsm`, or `.xls` workbook.
2. Enter a question about its data.
3. Select **Ask**.
4. Read the answer and any reported workbook, worksheet, and row-range sources.

The uploaded workbook is read through a temporary file and is not copied into the app's workbook directory. The Streamlit UI requires an uploaded workbook; it does not automatically use the bundled workbook.

### Command line

Ask one question using workbooks in the default project directory:

```bash
python app.py --question "How many employees are in China?"
```

Start an interactive question session:

```bash
python app.py
```

Use another workbook directory:

```bash
python app.py --knowledge-dir ./support-files --question "What is the average order value?"
```

Add a workbook to the selected directory:

```bash
python app.py --add "/path/to/workbook.xlsx"
```

The default CLI workbook directory is the project directory. The CLI loads supported workbooks from that directory at startup. `--add` copies and validates a workbook and can run without an API key when no question is requested. It refuses to overwrite a file with the same name.

## 5. Work with workbook data accurately

- Supported extensions are `.xlsx`, `.xlsm`, and `.xls`. The first row is used for column headers. Empty worksheets are skipped; duplicate column names are rejected.
- Use the exact table and column names from `ExcelTableTools.list_tables()`. Do not invent sheet names, headers, or values.
- `ExcelQueryPlan` chooses a supported read-only operation. `ExcelSupportRAG` executes it locally against the worksheet with pandas; `ExcelSupportAnswer` drafts an answer from the returned structured evidence.
- Map user requests to the existing operations:

  | Request | Operation |
  |---|---|
  | Count matching rows | `count` |
  | Average | `mean` |
  | Total | `sum` |
  | Unique values | `distinct` |
  | Counts by category | `group_count` |
  | Full row at a numeric minimum/maximum | `min_row` / `max_row` |
  | Small record sample | `rows` |

- Supported filters are `eq`, `ne`, `contains`, `gt`, `gte`, `lt`, and `lte`. Multiple filters are combined. Text equality and literal contains checks are case-insensitive. Numeric comparisons coerce values to numbers.
- Numeric aggregates and extrema ignore non-numeric and blank cells. If no rows match or no usable numeric values remain, report that rather than guessing.
- `distinct` and `group_count` return up to 100 values. `rows` defaults to 20 rows and is bounded to 1–100.
- Report the returned sources. Distinguish complete aggregate results from limited samples or truncated value lists. Do not claim the model independently verified data; the local structured query is the evidence.
- Never execute model-generated Python, SQL, shell commands, or arbitrary code. Use only the validated query operations in `ExcelTableTools`.

## 6. Preserve DSPy and Streamlit behavior

- The CLI calls `configure_lm()` to configure DSPy settings for its process.
- Streamlit must call `answer_question()`, which scopes its LM with `dspy.context()`. Do not call `dspy.settings.configure()` on each Streamlit submission: settings are thread-owned, and reconfiguration on later reruns can fail.
- Preserve the shared `app.py` backend rather than creating duplicate query or model logic in another Streamlit module.
- Keep uploaded workbooks unchanged and preserve the existing no-silent-overwrite behavior.
- Keep errors visible for missing API configuration, unsupported or invalid workbooks, empty workbooks, and language-model failures. Do not hide them behind empty or fabricated answers.

## 7. Test changes end to end

Before changing behavior, read the relevant section of `app.py`, its tests, and `README.md`. Add focused regression coverage in `tests/test_app.py`; use `tests/excel_question_set.json` for the expected workbook query cases.

Run the test suite from the app root with the app environment active:

```bash
python -m pytest -q
```

The current tests exercise local workbook and query behavior and do not require a live model API key. Preserve both the CLI and Streamlit workflows when changing shared code.

## 8. Keep skill use and app hosting separate

- `npx skills add jilanikashif375/excel-workbook-qa-skill --skill excel-workbook-qa --agent github-copilot` installs agent guidance; it does not launch or deploy this app.
- Run the app separately with `streamlit run app.py`.
- Hosting the skill repository on GitHub or listing it on skills.sh does not host the Python app. Deploy the application separately if it needs a public web URL, and configure its API key using the hosting provider's secret settings.
