# Query recipes for the Excel Q&A app

Run these examples from the app project root with its virtual environment activated. They use functions already implemented in `app.py`; none of the deterministic examples needs an API key.

## Inspect available sheets and columns

```bash
python - <<'PY'
import json
from app import ExcelTableTools, load_knowledge_base

sheets = load_knowledge_base(".")
print(json.dumps(json.loads(ExcelTableTools(sheets).list_tables()), indent=2))
PY
```

The output contains exact table identifiers, row counts, and column names. A table identifier has the form `workbook.xlsx::Worksheet`.

## Run a deterministic aggregate

Use the bundled helper script to query the exact workbook test case for online purchases in the East:

```bash
python .agents/skills/excel-workbook-qa/scripts/query_workbook.py \
  Product-Sales-Region.xlsx \
  --sheet Sheet1 \
  --operation mean \
  --column TotalPrice \
  --filters '[{"column":"PaymentMethod","value":"Online"},{"column":"Region","value":"East"}]'
```

The expected result is `2728.968658333333` over 60 numeric values. The test case is recorded in `tests/excel_question_set.json`. Other supported operations are `count`, `distinct`, `sum`, `group_count`, `min_row`, `max_row`, and `rows`; use `--help` for the helper's arguments.

## Query a different workbook in Python

```python
import json
from app import ExcelTableTools, load_workbook

sheets = load_workbook("/path/to/sales.xlsx")
tools = ExcelTableTools(sheets)
print(tools.list_tables())  # Read the exact table and column names first.

result = tools.query_excel(
    table_name="sales.xlsx::Orders",
    operation="sum",
    column="Amount",
    filters=json.dumps([
        {"column": "Region", "value": "East"},
        {"column": "Channel", "value": "Online"},
    ]),
)
print(json.dumps(json.loads(result), indent=2))
```

Replace the example sheet and columns with names from the catalog. `load_workbook()` accepts `.xlsx`, `.xlsm`, and `.xls`.

## Ask a model-backed natural-language question

This uses the app's configured model and requires `OPENAI_API_KEY`:

```python
from app import answer_question, load_knowledge_base

sheets = load_knowledge_base(".")
result = answer_question(sheets, "What's the average order value for online purchases in the East?")
print(result.answer)
for source in result.sources:
    print(source)
```

Use `answer_question()` for request-scoped DSPy configuration. Do not replace it in Streamlit with a per-request call to global `dspy.settings.configure()`.

## Filter and operation quick reference

```python
filters = [
    {"column": "Region", "operator": "eq", "value": "East"},
    {"column": "TotalPrice", "operator": "gte", "value": 1000},
]
```

Supported operators: `eq`, `ne`, `contains`, `gt`, `gte`, `lt`, and `lte`. Multiple filters are combined. Text equality and literal contains checks are case-insensitive. Numeric comparisons coerce values to numbers.
