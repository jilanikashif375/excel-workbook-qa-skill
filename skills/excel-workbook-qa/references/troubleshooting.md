# Troubleshooting

Use the exact error and inspect the target project's files before diagnosing.
Do not mask provider or workbook errors with fabricated answers.

## Skill installed, but there is no app

This is expected. `npx skills add` installs agent instructions and reference
documents; it does not create or start an app. Open the target project in a
coding agent that supports skills, then ask:

> Create the complete Excel workbook Q&A app in this workspace using the
> `excel-workbook-qa` skill. Follow its project creation reference, create the
> files directly, run the tests, and show me setup and launch commands.

If `app.py` already exists, the skill should inspect and maintain it rather
than replace it.

## Python or package installation problems

Check that Python 3.10+ is installed and that the virtual environment is
activated. From the app root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Install pytest separately for tests with `python -m pip install pytest`.
Do not modify dependency versions just to silence an unrelated environment
issue.

## `OPENAI_API_KEY` is missing

The natural-language question flow requires an OpenAI-compatible provider key.
Copy `.env.example` to `.env`, set `OPENAI_API_KEY`, and restart Streamlit.
`OPENAI_MODEL` and `OPENAI_BASE_URL` are optional. Never paste a secret into
chat, commit it, or put it in a recorded command.

Deterministic `ExcelTableTools` calls do not require a model key.

## DSPy reports thread-owned settings

Streamlit may execute a submission in a different thread from earlier code.
Do not call `dspy.settings.configure()` on every submission. The UI should call
`answer_question(sheets, question)`, which configures the LM using
`dspy.context(lm=...)` for that request. Keep the CLI's one-time LM setup
separate.

## Workbook is rejected or has no readable rows

- Supported extensions are `.xlsx`, `.xlsm`, and `.xls`.
- Check that the workbook opens in a spreadsheet application and is not
  truncated or corrupt.
- The first row supplies headers. Empty worksheets are skipped.
- Duplicate headers after whitespace trimming are rejected; rename them so
  each column is unique.
- If all sheets are empty or contain no data rows, use a workbook with a
  header row and readable records.

## Unknown table or column

Inspect the app's table catalog first, then use an exact name from it. Avoid
guessing worksheet or header spelling. For existing apps, use the app's
documented catalog API or UI; this skill intentionally has no separate query
helper script.

## Query returns no rows or has no numeric values

Check the source workbook values and filter operators. Multiple filters are
combined. Numeric aggregates and extrema ignore values that cannot be
converted to numbers. If no rows or usable numeric values remain, report that
the workbook did not provide enough evidence; do not infer an answer.

## Provider or network error

Read the complete error code and HTTP status. Verify the API key, model name,
provider endpoint, account access, and network connectivity. Set
`OPENAI_BASE_URL` only when the provider requires an OpenAI-compatible custom
endpoint. Do not retry indefinitely or replace a failure with a
success-shaped response.

## CLI reports that no workbooks were found

The CLI scans its selected knowledge directory, defaulting to the app
directory. Add a workbook with `--add` or select a directory with
`--knowledge-dir`. `--add` should copy rather than edit the original workbook
and refuse to silently overwrite an existing file.

## Tests

Run the app tests from the project root:

```bash
python -m pip install pytest
python -m pytest -q
```

Tests should create temporary workbooks and use DSPy dummy models. They should
not require a live API key. If a failure depends on a provider response,
reproduce it separately without sharing secrets or customer workbook data.
