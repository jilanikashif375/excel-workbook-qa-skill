# Application guide

This guide describes the app's architecture and behavior. For creating a new
copy from scratch, follow `project-creation.md`. For an existing workspace,
inspect its `app.py` because the owner may have changed the implementation.

## Architecture

Keep the starter app in a single `app.py` module. It contains:

- Workbook representation and loading/validation.
- The local, validated `ExcelTableTools` query API.
- DSPy query-plan and answer signatures.
- Request-scoped LM construction and answer orchestration.
- CLI parsing, workbook management, and command handling.
- Streamlit upload and question interface.

The request path is:

1. Load complete worksheet data into pandas DataFrames and retain source
   workbook and worksheet names.
2. Build a catalog of exact table identifiers, row counts, and column names.
3. Ask DSPy to select one supported table query and filters from the catalog.
4. Validate that plan and execute it locally with pandas.
5. Give the original question and structured query evidence to the answer
   module; return the answer and provenance.

Do not split this into duplicate parsing backends or allow generated code
execution.

## Workbook representation and validation

Represent each worksheet as a small typed record containing:

- `frame`: the complete worksheet as a pandas DataFrame.
- `source`: workbook filename.
- `sheet`: worksheet name.
- `table_name`: a stable identifier such as `orders.xlsx::Orders`.

`load_workbook(path)` should:

- Accept `.xlsx`, `.xlsm`, and `.xls` extensions, case-insensitively.
- Read all worksheets, treating the first row as headers.
- Trim whitespace from header names and skip empty worksheets/rows.
- Reject duplicate normalized column names with an actionable error.
- Close the workbook reader even when parsing raises.
- Preserve original source/sheet identity for later result provenance.

`load_knowledge_base(directory)` should load supported workbook files in stable
filename order, skip Excel's temporary `~$` files, and report clear errors for
unreadable workbooks. Do not load hidden temporary files as user data.

## Query API

Expose a deterministic `ExcelTableTools` class that accepts loaded worksheet
records. It should provide a catalog operation and one query method accepting
the table identifier, operation, optional column, JSON filters, optional
grouping column, and bounded row limit.

Catalog each table with its identifier, number of data rows, and exact column
names. Match table and column names case-insensitively only if the behavior is
unambiguous; otherwise reject and list the available names.

Supported operations:

| Operation | Input | Behavior |
|---|---|---|
| `count` | filters | Return number of matching rows |
| `distinct` | column, filters | Return sorted distinct non-null values, cap at 100 and mark truncation |
| `sum` | numeric column, filters | Sum numeric-convertible matching values |
| `mean` | numeric column, filters | Mean numeric-convertible matching values |
| `min_row` | numeric column, filters | Return the minimum value and its complete row |
| `max_row` | numeric column, filters | Return the maximum value and its complete row |
| `group_count` | group column, filters | Return value/count pairs, cap at 100 and mark truncation |
| `rows` | optional limit, filters | Return a sample, with limit between 1 and 100 |

Each filter is an object containing `column` and `value`, with optional
`operator`. Support `eq`, `ne`, `contains`, `gt`, `gte`, `lt`, and `lte`.
Combine multiple filters. Text equality and literal contains checks are
case-insensitive; numeric comparisons must coerce values safely. Reject
malformed JSON, non-list filter values, unknown columns, unsupported operators,
and invalid limits with useful messages.

Numeric aggregates and extrema must ignore blanks and non-numeric cells, and
must report an error/insufficient evidence when no numeric values remain.
Empty matches must be explicit, not converted into guessed results. Include
the table, operation, matched-row count, and source workbook/sheet and row
range where applicable. Convert pandas/numpy/date values to JSON-safe values.

## DSPy pipeline

Define separate signatures for:

- **Query plan:** question + catalog -> exact table, operation, column,
  filters, and grouping column. Describe the valid operations and filter
  schema. Require the model to select only catalog entries.
- **Answer:** question + structured query evidence -> concise evidence-grounded
  answer. Require the model to state when evidence is insufficient.

Build an `ExcelSupportRAG` module that asks for a plan, passes the plan to
`ExcelTableTools`, and sends the structured result to the answer signature.
Return a `dspy.Prediction` with `answer` and a list of source strings. An empty
workbook collection should return a clear no-answer result without making an
LM call.

Use `dspy.Predict` by default. Do not add code-generating modules such as
`ProgramOfThought` for workbook queries: generated code is not an allowed query
execution path.

Implement `create_lm()` using environment configuration:

- `OPENAI_API_KEY` is required for model calls.
- `OPENAI_MODEL` may select a model; default to `gpt-oss-120b`.
- `OPENAI_BASE_URL` is optional for OpenAI-compatible providers.
- Never hard-code a real key.

Provide `answer_question(sheets, question)` that runs the request with
`dspy.context(lm=create_lm())`. Streamlit must call this function. Do not
reconfigure global DSPy settings on each Streamlit request because settings
are thread-owned. The CLI may use a separate `configure_lm()` once per process.

## Streamlit behavior

Keep the upload UI in the same `app.py`; do not add a separate Streamlit
application module. The UI should:

- Set the page title and a clear heading/instruction.
- Display a single form containing a file uploader for `.xlsx`, `.xlsm`, and
  `.xls` plus a question field and **Ask** button.
- Reject submission without a file or a non-empty question with visible
  messages.
- Read upload bytes through a temporary directory, parse them, and remove the
  temporary file. Do not persist the original upload.
- Refuse to query a workbook with no readable rows.
- Display the answer and returned sources.
- Display model, file, and validation errors explicitly using Streamlit error
  UI; do not broadly swallow exceptions.

Detect whether the module is running under Streamlit before calling the
Streamlit renderer; otherwise dispatch to the CLI.

## CLI behavior

Use `argparse` with:

- `--knowledge-dir`: workbook directory, defaulting to the app directory.
- Repeatable `--add WORKBOOK`: copy/validate a workbook into that directory
  without silently overwriting.
- `--question`: ask once and exit.
- No question: interactive line-oriented mode until EOF/Ctrl-C.

Adding workbook files without asking a question should not need an API key.
When asking, load the knowledge base, configure the CLI LM once, then answer
with sources. Print actionable errors to stderr and return a nonzero exit code
for configuration, workbook, and provider failures.

## Logging, limits, and security

- Never execute Python, SQL, shell, or formulas generated by an LM.
- Treat workbook cell text and model outputs as untrusted.
- Keep results bounded: `distinct` and `group_count` at 100; `rows` in 1–100.
- Return sources and explicit truncation information.
- Do not log secrets or workbook contents.
- Use narrow exception handling and preserve meaningful error messages.

## Existing public Python API

```python
from app import ExcelTableTools, answer_question, load_workbook

sheets = load_workbook("./orders.xlsx")
tools = ExcelTableTools(sheets)
catalog = tools.list_tables()
answer = answer_question(sheets, "What is the average amount?")
```

For full query examples, see `query-recipes.md`. For setup and runtime errors,
see `troubleshooting.md`.
