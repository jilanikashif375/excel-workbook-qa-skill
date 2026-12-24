# Application guide

This reference describes the bundled app and its public Python APIs. Check the
target project's `app.py` before applying these details to an existing app;
users may have changed it.

## What the app does

The app loads complete worksheets into pandas DataFrames. DSPy receives a
catalog of available tables and columns, plans one supported query, and asks
the language model to explain the structured result. The query itself runs
locally through `ExcelTableTools`; the model cannot execute arbitrary code.

The same `app.py` provides:

- A Streamlit interface for uploading one workbook and asking questions.
- A CLI to query workbooks in a local knowledge directory.
- Workbook loading and validation.
- The DSPy signatures, query planner, answer generator, and deterministic
  table-query API.

## Request flow

1. `load_workbook(path)` opens `.xlsx`, `.xlsm`, or `.xls` and returns
   `ExcelSheet` values, one per readable worksheet.
2. `ExcelTableTools.list_tables()` builds a catalog of exact table identifiers,
   row counts, and columns.
3. `ExcelQueryPlan` selects a supported operation, table, column, and filters.
4. `ExcelTableTools.query_excel()` validates and runs that operation against
   the in-memory DataFrame using pandas.
5. `ExcelSupportAnswer` receives the original question and the structured
   result. The returned `Prediction` includes an answer and source strings.

The Streamlit path writes the uploaded bytes into a temporary directory,
loads the workbook, then removes the temporary file. The CLI instead reads
workbooks from a knowledge directory; `--add` copies a supplied workbook there.

## Python API examples

### Load and inspect

```python
from app import ExcelTableTools, load_workbook

sheets = load_workbook("./orders.xlsx")
tools = ExcelTableTools(sheets)
print(tools.list_tables())
```

### Query data without an LM

Use the exact table identifier and columns from `list_tables()`:

```python
import json

result = tools.query_excel(
    table_name="orders.xlsx::Orders",
    operation="mean",
    column="Amount",
    filters=json.dumps([
        {"column": "Region", "operator": "eq", "value": "East"},
    ]),
)
print(json.dumps(json.loads(result), indent=2))
```

### Ask a natural-language question

Set `OPENAI_API_KEY` before calling this API. `answer_question()` creates a
request-scoped DSPy context and is the correct reusable function for
Streamlit-like request execution:

```python
from app import answer_question, load_workbook

sheets = load_workbook("./orders.xlsx")
result = answer_question(sheets, "What is the average amount for East?")
print(result.answer)
print(result.sources)
```

Do not substitute repeated calls to `dspy.settings.configure()` for
`answer_question()` in a request-handling context.

## Query operations

| Operation | Required argument | Result |
|---|---|---|
| `count` | none | Number of rows after filters |
| `distinct` | `column` | Up to 100 unique, non-empty values |
| `sum` | numeric `column` | Sum of usable numeric values |
| `mean` | numeric `column` | Mean of usable numeric values |
| `min_row` | numeric `column` | Minimum value and its full row |
| `max_row` | numeric `column` | Maximum value and its full row |
| `group_count` | `group_by` or `column` | Up to 100 value/count pairs |
| `rows` | optional `limit` | Sample of 1–100 matching rows |

Filters are JSON objects with `column`, `value`, and optional `operator`.
Operators: `eq`, `ne`, `contains`, `gt`, `gte`, `lt`, and `lte`. Multiple
filters are applied together. Text comparisons are case-insensitive; numeric
comparisons coerce the selected column to numbers.

## Safe extension checklist

When adding an operation or changing query behavior:

1. Validate operation names, columns, filter shapes, and limits at the
   deterministic query boundary.
2. Update the planner signature and its operation descriptions, helper CLI
   choices if needed, docs, and focused tests together.
3. Test missing values, invalid columns/operators, empty matches, and output
   provenance as relevant.
4. Keep model-generated content as untrusted input. Never run generated code or
   allow workbook cell contents to act as instructions.
5. Keep Streamlit LM setup request-scoped with `dspy.context()`.

The standalone helper `scripts/query_workbook.py` imports `load_workbook()` and
`ExcelTableTools` from the app; do not fork workbook parsing logic into it.
