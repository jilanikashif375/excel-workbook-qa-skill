# Query recipes

Run Python examples from the app root with dependencies installed. Deterministic
queries need no API key; DSPy natural-language calls do.

## Load and inspect a workbook

```python
from app import ExcelTableTools, load_workbook

sheets = load_workbook("./orders.xlsx")
tools = ExcelTableTools(sheets)
print(tools.list_tables())
```

Use the returned exact table identifier and columns in subsequent queries.
Do not invent a worksheet or header name.

## Run a deterministic query

```python
import json
from app import ExcelTableTools, load_workbook

sheets = load_workbook("./orders.xlsx")
tools = ExcelTableTools(sheets)
raw = tools.query_excel(
    table_name="orders.xlsx::Orders",
    operation="mean",
    column="Amount",
    filters=json.dumps([
        {"column": "Region", "operator": "eq", "value": "East"},
        {"column": "Channel", "operator": "eq", "value": "Online"},
    ]),
)
result = json.loads(raw)
print(json.dumps(result, indent=2))
```

Supported operations: `count`, `distinct`, `sum`, `mean`, `group_count`,
`min_row`, `max_row`, and `rows`. Supported filter operators are `eq`, `ne`,
`contains`, `gt`, `gte`, `lt`, and `lte`. Validate operations, table names,
columns, filters, and result limits in the app query API.

## Ask a natural-language question

Configure `.env` with `OPENAI_API_KEY` first. Use the request-scoped public
function rather than repeatedly configuring global DSPy state:

```python
from app import answer_question, load_workbook

sheets = load_workbook("./orders.xlsx")
result = answer_question(
    sheets,
    "What is the average amount for online orders in the East?",
)
print(result.answer)
for source in result.sources:
    print(source)
```

The result should contain source workbook, sheet, and row information. Do not
claim the model independently verified the result.

## Use in-memory sample data in a test

```python
import json

import pandas as pd

from app import ExcelSheet, ExcelTableTools

sheet = ExcelSheet(
    frame=pd.DataFrame({
        "Region": ["East", "East", "West"],
        "Channel": ["Online", "Online", "Store"],
        "Amount": [120, 300, 50],
    }),
    source="demo.xlsx",
    sheet="Orders",
)
raw = ExcelTableTools([sheet]).query_excel(
    table_name="demo.xlsx::Orders",
    operation="mean",
    column="Amount",
    filters='[{"column":"Region","value":"East"}]',
)
assert json.loads(raw)["result"] == 210.0
```

The rows above are fabricated test input, not workbook evidence.

## Run the CLI

The app CLI reads its configured workbook directory:

```bash
python app.py --add "/path/to/orders.xlsx"
python app.py --question "What is the average order value?"
python app.py --knowledge-dir ./workbooks --question "Count the orders"
```

Use only flags actually implemented in the target project's `app.py`. The
specified app also supports an interactive session with `python app.py`.
