# Troubleshooting

Use the exact error and target `app.py` to diagnose a failure. Do not mask
provider or workbook errors with a fabricated answer.

## Skill installed, but there is no app

That is expected: `npx skills add` installs the skill bundle; it does not
scaffold or launch the app. In the workspace where the app should be created,
ask the coding agent:

> Create the Excel workbook Q&A app in this workspace using the
> `excel-workbook-qa` skill. Create the files, run the focused tests, and show
> me the exact setup and launch commands.

Or run the installed `scripts/scaffold_project.py` with the target directory.
The script refuses to overwrite an existing `app.py` or conflicting paths.

## `OPENAI_API_KEY` is missing

The model-backed question flow requires an OpenAI-compatible provider key.
Create `.env` beside `app.py` from `.env.example`, then set `OPENAI_API_KEY`.
Optional configuration is `OPENAI_MODEL` and `OPENAI_BASE_URL`. Never paste a
secret into chat, commit it, or put it in a command that will be recorded.

Restart Streamlit after changing the environment. A deterministic
`ExcelTableTools` query does not need a model key.

## DSPy reports thread-owned settings

Streamlit can run a submission in a different thread from earlier code.
Do not call `dspy.settings.configure()` on every submission. Use the existing
`answer_question(sheets, question)` API, which installs its LM with
`dspy.context(lm=...)` for that request. Keep the CLI's one-time
`configure_lm()` behavior separate.

## Workbook is rejected or has no readable rows

- Confirm the extension is `.xlsx`, `.xlsm`, or `.xls`.
- Check that the file opens in a spreadsheet application and is not truncated
  or corrupt.
- The first worksheet row supplies column names. Empty worksheets are skipped.
- Duplicate column names after trimming whitespace are rejected; rename the
  headers to make them unique.
- If all sheets are empty or contain no data rows, use a workbook with readable
  rows and a header row.

## Unknown table or column

Run the table listing first and copy the exact table identifier and column name:

```bash
python .agents/skills/excel-workbook-qa/scripts/query_workbook.py \
  ./my-workbook.xlsx --list-tables
```

The helper is intended to run from the app project root so it can import
`app.py`. Use `--help` to see valid options.

## Query produces no match or no numeric values

Check the source workbook values and filter operators. Multiple filters are
combined, and numeric aggregate/extreme operations ignore values that cannot
be converted to numbers. Do not infer an answer when the matching data is
empty; report that the workbook did not provide enough evidence.

## Provider or network error

Read the complete error code and HTTP status. Verify the key, model name,
provider endpoint, account access, and network connectivity. Set
`OPENAI_BASE_URL` only when the provider requires a compatible custom endpoint.
Do not retry indefinitely or replace a failure with a success-shaped response.

## CLI reports that no workbooks were found

The CLI scans its selected knowledge directory, which defaults to the project
directory. Add a workbook or select a directory:

```bash
python app.py --add "/path/to/workbook.xlsx"
python app.py --knowledge-dir ./workbooks --question "Count the rows"
```

`--add` copies rather than edits the original workbook and refuses to silently
overwrite an existing destination.

## Tests

Run the suite from the app root:

```bash
python -m pip install pytest
python -m pytest -q
```

The bundled tests use temporary workbooks and dummy DSPy models, so they do not
make live provider requests. If a failure depends on a provider response,
reproduce it separately and avoid sharing secrets or customer workbook data.
