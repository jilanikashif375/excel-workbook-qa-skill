# Code recipes for Excel Workbook Q&A

Run examples from the app project root with its virtual environment active. Deterministic queries need no API key; model-backed DSPy calls do.

## Inspect a workbook with the bundled helper

```bash
python .agents/skills/excel-workbook-qa/scripts/query_workbook.py \
  ./my-workbook.xlsx --list-tables
```

The output lists exact table identifiers, row counts, and column names. A table identifier looks like `my-workbook.xlsx::Orders`.

## Query a supplied workbook

Replace the sheet and headers with names from the catalog:

```bash
python .agents/skills/excel-workbook-qa/scripts/query_workbook.py \
  ./my-workbook.xlsx \
  --sheet Orders \
  --operation mean \
  --column Amount \
  --filters '[{"column":"Region","value":"East"},{"column":"Channel","value":"Online"}]'
```

Other operations are `count`, `distinct`, `sum`, `group_count`, `min_row`, `max_row`, and `rows`. Use `--help` for parameters and limits.

## Run a deterministic query in Python

```python
import json
from app import ExcelTableTools, load_workbook

sheets = load_workbook("./my-workbook.xlsx")
tools = ExcelTableTools(sheets)
print(tools.list_tables())  # Check the exact names before querying.

raw_result = tools.query_excel(
    table_name="my-workbook.xlsx::Orders",
    operation="sum",
    column="Amount",
    filters=json.dumps([
        {"column": "Region", "value": "East"},
        {"column": "Channel", "value": "Online"},
    ]),
)
print(json.dumps(json.loads(raw_result), indent=2))
```

`query_excel()` validates table names, columns, operations, filters, and limits. It returns JSON with the result and source information.

## Use in-memory sample data

This isolated example demonstrates the existing query API without needing a workbook file:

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
result = ExcelTableTools([sheet]).query_excel(
    table_name="demo.xlsx::Orders",
    operation="mean",
    column="Amount",
    filters='[{"column":"Region","value":"East"},{"column":"Channel","value":"Online"}]',
)
print(json.loads(result)["result"])  # 210.0
```

The values above are fabricated example input only; never present them as workbook data.

## Ask a model-backed natural-language question

Set `OPENAI_API_KEY` first. The example uses `answer_question()` so the LM configuration is request-scoped:

```python
from app import answer_question, load_workbook

sheets = load_workbook("./my-workbook.xlsx")
result = answer_question(sheets, "What is the average amount for online orders in the East?")
print(result.answer)
for source in result.sources:
    print(source)
```

Do not replace `answer_question()` in Streamlit with per-request `dspy.settings.configure()`.
