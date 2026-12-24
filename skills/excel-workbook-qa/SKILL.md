---
name: excel-workbook-qa
description: Use this skill to answer questions from Excel workbooks with this repository's DSPy app, or to run, change, test, or troubleshoot that app.
---

# Excel workbook Q&A

Use the app's worksheet data as the source of truth. Give concise answers supported by query results, and identify the workbook and worksheet rows used. If the workbook does not support an answer, say what is missing instead of guessing.

## Choose the right workflow

- **A user wants an answer from a workbook:** use the app's existing loading and query pipeline, or guide them to the Streamlit interface. Do not invent columns, filters, rows, or results.
- **A user wants to run the app:** follow [Running the app](#running-the-app).
- **A user wants a code change or troubleshooting:** follow [Changing the app](#changing-the-app) and preserve both the CLI and web interface.

## App behavior

- `app.py` is the single source for the CLI, Streamlit UI, workbook loading, query tools, and DSPy answer pipeline. Do not create a parallel app or duplicate backend logic.
- The upload UI accepts `.xlsx`, `.xlsm`, and `.xls`. The first worksheet row supplies column headers. Empty worksheets are skipped; duplicate column names are rejected.
- `load_workbook` returns `ExcelSheet` objects. `ExcelTableTools.list_tables()` provides the exact table and column names to use.
- `ExcelSupportRAG` plans one structured query, runs it locally through `ExcelTableTools`, and drafts an answer from the returned evidence. Never execute model-produced Python, SQL, shell commands, or other code.
- Numeric `sum`, `mean`, `min_row`, and `max_row` operations ignore non-numeric and blank values. Empty matches or unusable numeric columns are not evidence for a numeric answer.
- Query results include source information. Preserve it when presenting results; do not claim a broader source range than the result reports.

## Query selection

Use the exact table and column names from the workbook catalog.

| User asks for | Operation |
|---|---|
| Number of matching rows | `count` |
| Average or mean | `mean` |
| Total or sum | `sum` |
| Unique values or categories | `distinct` |
| Counts by category | `group_count` |
| Row with lowest/highest numeric value | `min_row` / `max_row` |
| A small sample of matching records | `rows` |

Supported filter operators are `eq`, `ne`, `contains`, `gt`, `gte`, `lt`, and `lte`. Multiple filters are applied together. Use numeric operators only with numeric values. `distinct` and `group_count` return at most 100 values; `rows` accepts a limit from 1 to 100 and defaults to 20.

If a question needs multiple separate calculations, do not imply that one query answered all of them. Run the necessary supported queries and clearly state what each result establishes.

## Running the app

From the project directory:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

In the browser, upload a supported workbook, enter a question, and select **Ask**. Alternatively, ask one CLI question:

```bash
python app.py --question "How many employees are in China?"
```

The default workbook directory is the project directory. To add a workbook to that directory:

```bash
python app.py --add "/path/to/workbook.xlsx"
```

Set `OPENAI_API_KEY` before asking questions. `OPENAI_MODEL` and `OPENAI_BASE_URL` are optional. Keep credentials in environment variables or the ignored root `.env` file; never put secrets in source, tests, or this skill.

## Changing the app

1. Read the relevant code in `app.py` and tests in `tests/test_app.py` before editing. Check `tests/excel_question_set.json` when changing expected workbook query behavior.
2. Keep workbook data processing in the existing pandas query tools. Use the catalog and validated operations; do not add arbitrary model-generated code execution.
3. Keep Streamlit model configuration request-scoped through `answer_question()` and `dspy.context()`. Do not call `dspy.settings.configure()` per Streamlit submission: DSPy settings are thread-owned and this breaks on later reruns/questions.
4. Keep `configure_lm()` for the CLI flow. Preserve the CLI while changing Streamlit behavior.
5. Keep uploaded workbooks unmodified. Uploads are read through a temporary file; `add_workbook()` must continue refusing silent overwrites.
6. Preserve explicit errors for invalid workbooks, missing configuration, and model failures. Avoid broad exception catches and success-shaped fallbacks.
7. Add focused regression tests for changed behavior, then run:

   ```bash
   python -m pytest -q
   ```

## Response standards

- State the computed value, unit, relevant filters, and source when available.
- Distinguish an exact result from a sample or truncated value list.
- If no rows match, a column is missing, or numeric values are unavailable, explain that limitation plainly.
- Do not claim the model independently verified data; the structured local query is the evidence.
