# Project creation specification

Use this reference when the user asks for a complete app in a new workspace.
Create the project files directly; this skill intentionally distributes
instructions and references, not scripts or a pre-copied code template.
Follow the user's existing project conventions where applicable, but preserve
the required behavior below.

## 1. Inspect and plan the target

1. Confirm the target workspace and inspect its top-level files.
2. If `app.py` exists, do not overwrite it. Treat the request as app
   maintenance unless the user names a separate empty target.
3. Check for conflicts with the requested project files. Read and preserve
   existing files; do not replace them silently.
4. Create only the project files listed below. Do not add a separate backend,
   Streamlit entry point, helper script, sample workbook, or generated app
   directory unless the user explicitly asks for one.

## 2. Create this project layout

```text
excel-workbook-qa/
├── .env.example
├── .gitignore
├── README.md
├── app.py
├── requirements.txt
└── tests/
    └── test_app.py
```

### `requirements.txt`

Include one runtime dependency per line:

```text
dspy
pandas
openpyxl
xlrd
openai
python-dotenv
streamlit
```

`pytest` is test-only; explain how to install it separately in the README.
Do not pin speculative versions. If an existing project has a lockfile or
version policy, follow it.

### `.env.example`

Include placeholders only:

```dotenv
OPENAI_API_KEY=
# OPENAI_MODEL=gpt-oss-120b
# OPENAI_BASE_URL=https://your-openai-compatible-endpoint/v1
```

Never put a real credential in this file. `app.py` loads `.env` beside itself;
exported environment variables may override dotenv values.

### `.gitignore`

Ignore at least:

```gitignore
.env
.venv/
venv/
__pycache__/
.pytest_cache/
*.py[cod]
*.xlsx
*.xlsm
*.xls
~$*.xlsx
~$*.xlsm
~$*.xls
```

### `README.md`

Document:

- Python prerequisite and venv creation/activation for macOS/Linux and
  Windows PowerShell.
- Dependency installation and `pytest` installation.
- Copy `.env.example` to `.env`, set the provider API key locally, and never
  commit secrets or workbooks.
- `streamlit run app.py`, the local URL, upload formats, and how to ask.
- CLI usage for adding a workbook, one-shot questions, alternate knowledge
  directories, and interactive mode.
- Test command and the fact that unit tests do not require a live API key.
- No sample workbook is bundled; users upload or add their own.

## 3. Implement `app.py`

Keep all runtime application behavior in one `app.py`: workbook loading,
structured query operations, DSPy orchestration, CLI, and Streamlit. Use
functions/classes with clear type hints and narrow exception handling.

### Workbook API

Implement a frozen `ExcelSheet` dataclass:

- `frame: pandas.DataFrame`
- `source: str`
- `sheet: str`
- `table_name` property returning `"{source}::{sheet}"`

Implement:

- `load_workbook(path) -> list[ExcelSheet]`: support `.xlsx`, `.xlsm`, `.xls`;
  use pandas/ExcelFile; treat the first row as headers; trim headers; drop
  entirely empty rows; skip empty worksheets; reject duplicate normalized
  column names; close file handles in `finally`; convert read failures to a
  useful `ValueError` that names the workbook.
- `load_knowledge_base(directory) -> list[ExcelSheet]`: load supported files
  in stable sorted order; skip Excel lock files beginning `~$`; report
  malformed workbook errors rather than silently ignoring them.
- `add_workbook(source, knowledge_dir)`: validate source and extension, create
  destination directory if needed, copy without editing the original, and
  refuse to silently overwrite. Adding the same file already in place can be
  treated as a no-op.

### Deterministic local query API

Implement `ExcelTableTools(sheets)` with:

- `list_tables()`: JSON catalog with exact table identifiers, row counts, and
  columns.
- `query_excel(table_name, operation, column="", filters="[]",
  group_by="", limit=20)`: validate all inputs and return JSON-safe data plus
  provenance.

Operations:

- `count`: number of rows after filters.
- `distinct`: up to 100 sorted unique non-null values and a truncation flag.
- `sum` / `mean`: coerce numeric values; ignore blank/non-numeric values; fail
  clearly when none remain.
- `min_row` / `max_row`: choose an extreme by numeric value and return the
  complete source row.
- `group_count`: grouped counts, capped at 100 and marked if truncated.
- `rows`: sample rows, with limit constrained to 1–100 and an explicit
  truncation flag.

Filters are JSON lists of objects with `column`, `value`, and optional
`operator`: `eq`, `ne`, `contains`, `gt`, `gte`, `lt`, `lte`. Combine
conditions; use case-insensitive text matching and literal (not regex)
contains. Numeric comparisons coerce values safely. Reject malformed filter
JSON, wrong shapes, unknown columns, unsupported operators, and invalid limits.
Include matched row counts and source workbook/sheet/Excel row data for
non-empty results. Do not return false precision or infer values for empty
matches.

### DSPy signatures and request handling

Define two signatures:

1. `ExcelQueryPlan`: inputs are question and table catalog; outputs are exact
   table name, supported operation, exact column, JSON filters, and grouping
   column. Its instructions prohibit invented names and unsupported operations.
2. `ExcelSupportAnswer`: inputs are question and structured query evidence;
   output is a concise answer supported only by that evidence, explicitly
   noting insufficient evidence.

`ExcelSupportRAG` should:

1. Return a clear no-answer prediction without an LM call for an empty sheet
   list.
2. Get the catalog, request one plan, execute it only through
   `ExcelTableTools`, and pass structured results to the answer module.
3. Return `dspy.Prediction(answer=..., sources=...)`.

Use `dspy.Predict`; do not execute model-generated code or introduce an
unbounded query tool.

Implement `create_lm()`:

- Require `OPENAI_API_KEY`, with a clear setup error if missing.
- Default `OPENAI_MODEL` to `gpt-oss-120b`.
- Pass optional `OPENAI_BASE_URL` to DSPy's OpenAI-compatible LM.
- Never embed credentials in code.

Implement `answer_question(sheets, question)` using
`with dspy.context(lm=create_lm())`. Streamlit must call this function.
Do not call global `dspy.settings.configure()` on every web request because
DSPy settings are thread-owned. If the CLI calls `configure_lm()`, do so once
in the CLI process and keep this path separate.

### Streamlit UI

Render the UI from `app.py`:

- Set page title and a clear workbook-question heading.
- Use a form with file uploader (`xlsx`, `xlsm`, `xls`) and question input.
- Require a file and non-empty question before processing.
- Write the uploaded bytes into `TemporaryDirectory`, load the workbook, then
  remove the temporary file. Do not persist uploads.
- Reject workbooks with no readable worksheets/rows.
- Display answer and sources; display workbook/provider/config errors in the
  UI without broad exception handling.
- Detect Streamlit runtime context at module entry and call the UI only when
  under Streamlit; otherwise execute CLI `main()`.

### CLI

Use `argparse`:

- `--knowledge-dir`, defaulting to the project directory.
- Repeatable `--add WORKBOOK`.
- Optional `--question` for one-shot ask.
- Without a question, read interactive lines until EOF/Ctrl-C.

Allow adding and validating files without an API key. For questions, load
workbooks, configure the CLI LM once, answer, and print sources. Missing
workbooks/configuration, copy conflicts, and model errors must go to stderr
with a nonzero exit code.

## 4. Write focused tests

Create `tests/test_app.py` using pytest, temporary directories, pandas
DataFrames, generated `.xlsx` files, and DSPy dummy/fake models. Do not call a
live API or require secrets. Cover:

- Loading multiple worksheets, preserving names and rows, skipping empty
  sheets, and rejecting duplicate headers/unsupported or invalid files.
- Catalog and query correctness for count, filters, distinct, numeric
  aggregates, min/max rows, grouping, and bounded row samples.
- Invalid operations, columns, filter JSON/operators, limits, and no numeric
  evidence.
- Source provenance and JSON-safe values.
- Adding a workbook without modifying it and refusing overwrite.
- `answer_question()` using request-scoped DSPy context, so repeated
  Streamlit-like calls do not rely on global thread-owned configuration.
- Streamlit validation/errors where practical without making a real model call.
- CLI one-shot/interactive behavior and explicit error exit codes where
  practical.

Use a small number of tests per behavior group; avoid tests that just assert
constants or duplicate implementation details.

## 5. Install, validate, and hand off

Run from the created project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install pytest
python -m pytest -q
```

Do not install packages unless the user asked or validation reports they are
missing. On Windows use the PowerShell activation and file-copy equivalents.
After tests pass, tell the user:

1. Which files were created.
2. How to add `OPENAI_API_KEY` in `.env` without revealing it.
3. The exact `streamlit run app.py` command.
4. That they must upload their own workbook.
5. The test result and any unverified limitations.

Do not claim the server is running unless it was started and checked.
