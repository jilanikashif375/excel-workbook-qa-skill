---
name: excel-workbook-qa
description: Scaffold a complete DSPy Excel Q&A app in a new workspace, or use, troubleshoot, test, and extend an existing app.
---

# Excel Workbook Q&A

This skill supports both **creating** the app and **working on** an existing copy. It includes a complete app template, a safe scaffold script, and query recipes. Installing the skill with `npx skills add` does not itself create or run the app; the scaffold script or an agent following this skill does that.

## 1. Select the workflow

- If the target workspace already contains `app.py`, preserve it and use the existing-app workflow. Do not scaffold over it.
- If `app.py` is absent and the user wants the app created, run the bundled `scripts/scaffold_project.py` with the target directory. The script copies the app template and refuses to overwrite existing files.
- The template includes the app source, dependencies, README, `.env.example`, `.gitignore`, and data-independent tests. It intentionally contains no workbook or API credentials.
- If the target has conflicting files, stop and report the exact conflicts. Do not overwrite or delete user files; offer a new target directory.

The scaffold script is inside the installed skill directory. With the `skills` CLI, that is commonly `.agents/skills/excel-workbook-qa/scripts/scaffold_project.py`. For a target directory:

```bash
python .agents/skills/excel-workbook-qa/scripts/scaffold_project.py --target ./excel-workbook-qa
```

If running from a cloned skill-distribution repository instead, the path is `skills/excel-workbook-qa/scripts/scaffold_project.py`.

## 2. Install and configure a scaffolded app

Change to the target directory that now contains `app.py` and `requirements.txt`:

```bash
cd ./excel-workbook-qa
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set `OPENAI_API_KEY`. Optional values are `OPENAI_MODEL` and `OPENAI_BASE_URL`; the default model is `gpt-oss-120b`. The app loads `.env` beside `app.py`, and exported variables take precedence. Never commit `.env`, keys, or workbook data.

Run the app:

```bash
streamlit run app.py
```

Upload an `.xlsx`, `.xlsm`, or `.xls` workbook, enter a question, and select **Ask**. The generated app has no bundled workbook: users supply their own upload. Uploads are read through a temporary file and are not saved by the web UI.

For the CLI:

```bash
python app.py --question "What is the average order value?"
python app.py
python app.py --add "/path/to/workbook.xlsx"
```

The CLI loads supported workbooks from the project directory by default; use `--knowledge-dir ./support-files` to select another directory. `--add` copies and validates files without silently overwriting. Adding a workbook without a question does not require an API key.

## 3. Use the app's code to inspect and query data

The included `scripts/query_workbook.py` imports `load_workbook()` and `ExcelTableTools` from the target app. It does not duplicate workbook parsing or execute generated code. From the app root, inspect a supplied workbook:

```bash
python .agents/skills/excel-workbook-qa/scripts/query_workbook.py \
  ./my-workbook.xlsx --list-tables
```

Then use exact names from the table catalog:

```bash
python .agents/skills/excel-workbook-qa/scripts/query_workbook.py \
  ./my-workbook.xlsx \
  --sheet Orders \
  --operation mean \
  --column Amount \
  --filters '[{"column":"Region","value":"East"},{"column":"Channel","value":"Online"}]'
```

Use `--help` for all options. These deterministic queries need app dependencies but no model API key. For in-process Python and model-backed examples, read `references/query-recipes.md`.

## 4. Query and answer rules

- `load_workbook()` supports `.xlsx`, `.xlsm`, and `.xls`. The first row supplies headers; empty worksheets are skipped and duplicate column names are rejected.
- Inspect the catalog before choosing a table or column. Do not invent names or values.
- `ExcelQueryPlan` selects one read-only operation; `ExcelSupportRAG` executes it locally with pandas; `ExcelSupportAnswer` answers from that structured evidence.
- Supported operations: `count`, `distinct`, `sum`, `mean`, `group_count`, `min_row`, `max_row`, and `rows`.
- Supported filters: `eq`, `ne`, `contains`, `gt`, `gte`, `lt`, and `lte`. Multiple filters are combined. Text equality and literal contains checks are case-insensitive; numeric comparisons coerce values to numbers.
- Numeric aggregates and extrema ignore non-numeric and blank values. Empty matches or no usable numeric values are not a basis for guessing.
- `distinct` and `group_count` return up to 100 values; `rows` defaults to 20 and is bounded to 1–100. Mark samples and truncated results clearly.
- Preserve the returned workbook, sheet, and row-range sources. Never claim the model independently verified data.
- Never execute model-generated Python, SQL, shell commands, or arbitrary code. Use only `ExcelTableTools`.

## 5. Maintain and test an existing app

- `app.py` is the single source for the CLI, Streamlit UI, workbook loading, DSPy configuration, and query logic. Preserve this architecture and avoid a duplicate backend.
- The CLI calls `configure_lm()` once per process. Streamlit questions use `answer_question()` with `dspy.context()`. Do not call `dspy.settings.configure()` for every Streamlit submission; DSPy settings are thread-owned.
- Preserve uploads unchanged, refuse silent workbook overwrites, and surface configuration, workbook, and provider errors. Do not return fabricated or success-shaped fallback answers.
- App dependencies are the entries in `requirements.txt`: `dspy`, `pandas`, `openpyxl`, `xlrd`, `openai`, `python-dotenv`, and `streamlit`. `pytest` is test-only and must be installed separately.
- Run tests from the app root:

  ```bash
  python -m pip install pytest
  python -m pytest -q
  ```

- The scaffold tests use generated temporary workbooks and DSPy dummy models; they do not require a live API key. In the original development workspace, also use `tests/excel_question_set.json` when it is present.

## 6. Keep skill installation, app creation, and hosting distinct

- `npx skills add jilanikashif375/excel-workbook-qa-skill --skill excel-workbook-qa --agent github-copilot` installs agent guidance and bundled scaffold/code files.
- Creating the project requires running the scaffold script (or having the agent run it). Installing the skill alone does not copy an app into the workspace.
- Starting the local app requires `streamlit run app.py`. Hosting the skill repository does not deploy the app; deploy the generated app separately if it needs a public URL, and set its API key using the host's secret settings.
