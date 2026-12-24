"""DSPy-powered question answering and analysis for Excel workbooks."""
# python app.py --add "/path/to/Excel guide.xlsx"
# python app.py --question "How do I freeze the top row?"

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from dotenv import load_dotenv

try:
    import dspy
except ImportError as exc:
    raise ImportError(
        "DSPy is required. Install project dependencies with: "
        "python -m pip install -r requirements.txt"
    ) from exc


SUPPORTED_EXTENSIONS = {".xlsx", ".xlsm", ".xls"}
NO_ANSWER = "I couldn't find relevant information in the Excel knowledge base."

load_dotenv(Path(__file__).with_name(".env"))


@dataclass(frozen=True)
class ExcelSheet:
    """A complete worksheet and its source location."""

    frame: pd.DataFrame
    source: str
    sheet: str

    @property
    def table_name(self) -> str:
        return f"{self.source}::{self.sheet}"


def load_workbook(path: str | Path) -> list[ExcelSheet]:
    """Read each worksheet as structured rows without truncating it into chunks."""
    workbook_path = Path(path)
    if workbook_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported Excel file type: {workbook_path.suffix}")

    try:
        excel_file = pd.ExcelFile(workbook_path)
    except (OSError, ValueError, ImportError, zipfile.BadZipFile) as exc:
        raise ValueError(f"Could not open Excel workbook '{workbook_path}': {exc}") from exc

    try:
        sheets: list[ExcelSheet] = []
        for sheet_name in excel_file.sheet_names:
            frame = pd.read_excel(excel_file, sheet_name=sheet_name)
            if frame.empty or len(frame.columns) == 0:
                continue

            frame.columns = [str(column).strip() for column in frame.columns]
            frame = frame.dropna(how="all")
            if frame.columns.duplicated().any():
                duplicates = frame.columns[frame.columns.duplicated()].tolist()
                raise ValueError(
                    f"Worksheet '{sheet_name}' in '{workbook_path.name}' has duplicate "
                    f"column names: {duplicates}"
                )
            if not frame.empty:
                sheets.append(
                    ExcelSheet(frame=frame, source=workbook_path.name, sheet=str(sheet_name))
                )
        return sheets
    finally:
        excel_file.close()


def load_knowledge_base(directory: str | Path) -> list[ExcelSheet]:
    """Load supported workbooks from a directory in stable path order."""
    knowledge_dir = Path(directory)
    if not knowledge_dir.is_dir():
        return []

    sheets: list[ExcelSheet] = []
    for path in sorted(knowledge_dir.iterdir()):
        if (
            path.is_file()
            and path.suffix.lower() in SUPPORTED_EXTENSIONS
            and not path.name.startswith("~$")
        ):
            sheets.extend(load_workbook(path))
    return sheets


def _is_missing(value: Any) -> bool:
    return bool(pd.isna(value))


def _json_value(value: Any) -> Any:
    if _is_missing(value):
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and not pd.notna(value):
        return None
    return value


class ExcelTableTools:
    """Safe, bounded queries over the complete in-memory worksheets."""

    def __init__(self, sheets: list[ExcelSheet]):
        self.sheets = sheets
        self.sources: list[str] = []

    def list_tables(self) -> str:
        """List workbook tables, row counts, and column names before querying."""
        catalog = [
            {
                "table": sheet.table_name,
                "rows": len(sheet.frame),
                "columns": list(sheet.frame.columns),
            }
            for sheet in self.sheets
        ]
        return json.dumps(catalog, ensure_ascii=False)

    def _find_sheet(self, table_name: str) -> ExcelSheet:
        requested = table_name.strip().casefold()
        matches = [sheet for sheet in self.sheets if sheet.table_name.casefold() == requested]
        if len(matches) != 1:
            available = ", ".join(sheet.table_name for sheet in self.sheets)
            raise ValueError(f"Unknown table '{table_name}'. Available tables: {available}")
        return matches[0]

    @staticmethod
    def _find_column(frame: pd.DataFrame, column: str) -> str:
        requested = column.strip().casefold()
        matches = [str(name) for name in frame.columns if str(name).strip().casefold() == requested]
        if len(matches) != 1:
            available = ", ".join(str(name) for name in frame.columns)
            raise ValueError(f"Unknown column '{column}'. Available columns: {available}")
        return matches[0]

    @staticmethod
    def _apply_filters(frame: pd.DataFrame, filters: str) -> pd.DataFrame:
        try:
            conditions = json.loads(filters)
        except json.JSONDecodeError as exc:
            raise ValueError("filters must be a JSON list of filter objects") from exc
        if not isinstance(conditions, list):
            raise ValueError("filters must be a JSON list of filter objects")

        result = frame
        for condition in conditions:
            if not isinstance(condition, dict) or not {"column", "value"} <= condition.keys():
                raise ValueError("Each filter needs 'column' and 'value' fields")
            column = ExcelTableTools._find_column(result, str(condition["column"]))
            operation = str(condition.get("operator", "eq")).strip().casefold()
            value = condition["value"]
            values = result[column]
            if operation == "eq":
                mask = values.map(
                    lambda cell: not _is_missing(cell)
                    and str(cell).strip().casefold() == str(value).strip().casefold()
                )
            elif operation == "ne":
                mask = values.map(
                    lambda cell: not _is_missing(cell)
                    and str(cell).strip().casefold() != str(value).strip().casefold()
                )
            elif operation == "contains":
                mask = values.astype("string").str.contains(
                    str(value), case=False, na=False, regex=False
                )
            elif operation in {"gt", "gte", "lt", "lte"}:
                numeric_values = pd.to_numeric(values, errors="coerce")
                try:
                    numeric_target = float(value)
                except (TypeError, ValueError) as exc:
                    raise ValueError(
                        f"Filter value for '{column}' must be numeric for {operation}"
                    ) from exc
                comparisons = {
                    "gt": numeric_values > numeric_target,
                    "gte": numeric_values >= numeric_target,
                    "lt": numeric_values < numeric_target,
                    "lte": numeric_values <= numeric_target,
                }
                mask = comparisons[operation]
            else:
                raise ValueError(
                    f"Unsupported filter operator '{operation}'. Use eq, ne, contains, "
                    "gt, gte, lt, or lte."
                )
            result = result[mask]
        return result

    @staticmethod
    def _row_records(frame: pd.DataFrame) -> list[dict[str, Any]]:
        records = []
        for index, row in frame.iterrows():
            record = {"excel_row": int(index) + 2}
            record.update({str(key): _json_value(value) for key, value in row.items()})
            records.append(record)
        return records

    def query_excel(
        self,
        table_name: str,
        operation: str,
        column: str = "",
        filters: str = "[]",
        group_by: str = "",
        limit: int = 20,
    ) -> str:
        """Query a sheet using distinct, count, min_row, max_row, sum, mean, group_count, or rows.

        Filters are a JSON list, for example:
        [{"column":"Department","operator":"eq","value":"Sales"}].
        Operators: eq, ne, contains, gt, gte, lt, lte. Numeric operations ignore
        non-numeric and blank values. min_row/max_row return the full matching row.
        """
        sheet = self._find_sheet(table_name)
        operation = operation.strip().casefold()
        allowed = {"distinct", "count", "min_row", "max_row", "sum", "mean", "group_count", "rows"}
        if operation not in allowed:
            raise ValueError(f"Unsupported operation '{operation}'. Use: {', '.join(sorted(allowed))}")
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")

        matching = self._apply_filters(sheet.frame, filters)
        if matching.empty:
            result: dict[str, Any] = {
                "table": sheet.table_name,
                "operation": operation,
                "matched_rows": 0,
                "result": "No rows matched the filters.",
            }
        elif operation == "count":
            result = {"matched_rows": len(matching), "result": len(matching)}
        elif operation == "distinct":
            resolved = self._find_column(matching, column)
            values = [_json_value(value) for value in matching[resolved].dropna().unique()]
            values.sort(key=lambda value: str(value).casefold())
            result = {
                "matched_rows": len(matching),
                "column": resolved,
                "values": values[:100],
                "truncated": len(values) > 100,
            }
        elif operation in {"min_row", "max_row"}:
            resolved = self._find_column(matching, column)
            numeric = pd.to_numeric(matching[resolved], errors="coerce").dropna()
            if numeric.empty:
                raise ValueError(f"Column '{resolved}' has no numeric values in the matching rows")
            selected_index = numeric.idxmin() if operation == "min_row" else numeric.idxmax()
            selected = matching.loc[[selected_index]]
            result = {
                "matched_rows": len(matching),
                "column": resolved,
                "value": _json_value(matching.at[selected_index, resolved]),
                "row": self._row_records(selected)[0],
            }
        elif operation in {"sum", "mean"}:
            resolved = self._find_column(matching, column)
            numeric = pd.to_numeric(matching[resolved], errors="coerce").dropna()
            if numeric.empty:
                raise ValueError(f"Column '{resolved}' has no numeric values in the matching rows")
            aggregate = numeric.sum() if operation == "sum" else numeric.mean()
            result = {
                "matched_rows": len(matching),
                "column": resolved,
                "numeric_values": len(numeric),
                "result": _json_value(aggregate),
            }
        elif operation == "group_count":
            resolved = self._find_column(matching, group_by or column)
            counts = matching[resolved].dropna().value_counts()
            grouped = [
                {"value": _json_value(value), "count": int(count)}
                for value, count in counts.items()
            ]
            result = {
                "matched_rows": len(matching),
                "group_by": resolved,
                "counts": grouped[:100],
                "truncated": len(grouped) > 100,
            }
        else:
            result = {
                "matched_rows": len(matching),
                "rows": self._row_records(matching.head(limit)),
                "truncated": len(matching) > limit,
            }

        if not matching.empty:
            first_row = int(matching.index.min()) + 2
            last_row = int(matching.index.max()) + 2
            source = f"{sheet.source} — {sheet.sheet}, rows {first_row}-{last_row}"
            if source not in self.sources:
                self.sources.append(source)
            result["source"] = source
        result.setdefault("table", sheet.table_name)
        result["operation"] = operation
        return json.dumps(result, ensure_ascii=False, default=str)


class ExcelSupportAnswer(dspy.Signature):
    """Answer only from verified worksheet query results; do not infer missing data."""

    question = dspy.InputField(desc="The user's question about workbook data or Excel support")
    evidence = dspy.InputField(desc="Verified structured result returned by a worksheet query")
    answer = dspy.OutputField(
        desc="A concise answer supported only by the evidence; state if it is insufficient."
    )


class ExcelQueryPlan(dspy.Signature):
    """Translate a workbook question into exactly one supported read-only table query.

    Choose a table and exact column names from the supplied catalog. Use count for
    counts, distinct for complete value lists, min_row/max_row for an extreme and
    its full record, sum/mean for numeric aggregates, group_count for grouped
    totals, and rows for a small sample. Filters must be a JSON list of objects
    with column, value, and optional operator (eq, ne, contains, gt, gte, lt, lte).
    Use [] when no filters are needed. Do not invent tables or columns.
    """

    question = dspy.InputField()
    catalog = dspy.InputField(desc="Available worksheet table names, row counts, and columns")
    table_name = dspy.OutputField(desc="Exact table identifier from the catalog")
    operation = dspy.OutputField(
        desc="One of: distinct, count, min_row, max_row, sum, mean, group_count, rows"
    )
    column = dspy.OutputField(desc="Exact data column name; blank only when not applicable")
    filters = dspy.OutputField(desc="Valid JSON list of row filter objects")
    group_by = dspy.OutputField(desc="Exact column to group by; blank unless using group_count")


class ExcelSupportRAG(dspy.Module):
    """DSPy query planner and answerer backed by safe pandas worksheet operations."""

    def __init__(self, sheets: list[ExcelSheet]):
        super().__init__()
        self.table_tools = ExcelTableTools(sheets)
        self.plan_query = dspy.Predict(ExcelQueryPlan)
        self.generate_answer = dspy.Predict(ExcelSupportAnswer)

    def forward(self, question: str) -> Any:
        if not self.table_tools.sheets:
            return dspy.Prediction(answer=NO_ANSWER, sources=[])
        self.table_tools.sources.clear()
        catalog = self.table_tools.list_tables()
        plan = self.plan_query(question=question, catalog=catalog)
        query_result = self.table_tools.query_excel(
            table_name=plan.table_name.strip(),
            operation=plan.operation.strip(),
            column=plan.column.strip(),
            filters=plan.filters.strip() or "[]",
            group_by=plan.group_by.strip(),
        )
        result = self.generate_answer(question=question, evidence=query_result)
        return dspy.Prediction(
            answer=result.answer,
            sources=list(self.table_tools.sources),
        )


def add_workbook(source: str | Path, knowledge_dir: str | Path) -> Path:
    """Copy a workbook into the knowledge directory without silently overwriting."""
    source_path = Path(source).expanduser().resolve()
    if not source_path.is_file():
        raise FileNotFoundError(f"Excel workbook not found: {source_path}")
    if source_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported Excel file type: {source_path.suffix}")

    destination_dir = Path(knowledge_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / source_path.name
    if source_path == destination.resolve():
        return destination
    if destination.exists():
        raise FileExistsError(
            f"'{destination}' already exists; remove or rename it before adding this workbook."
        )
    shutil.copy2(source_path, destination)
    return destination


def create_lm() -> dspy.LM:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Set OPENAI_API_KEY before asking questions. "
            "DSPy uses the OpenAI-compatible LM set by OPENAI_MODEL and OPENAI_BASE_URL."
        )
    model = os.environ.get("OPENAI_MODEL", "gpt-oss-120b")
    base_url = os.environ.get("OPENAI_BASE_URL")
    return dspy.LM(
        model,
        api_key=api_key,
        api_base=base_url,
        temperature=0,
    )


def configure_lm() -> None:
    dspy.settings.configure(lm=create_lm())


def answer_question(sheets: list[ExcelSheet], question: str) -> Any:
    """Answer one question with a request-scoped LM configuration."""
    with dspy.context(lm=create_lm()):
        return ExcelSupportRAG(sheets)(question=question)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ask Excel questions using DSPy and complete-sheet pandas tools."
    )
    parser.add_argument(
        "--knowledge-dir",
        default=str(Path(__file__).resolve().parent),
        help="Directory containing Excel workbooks (defaults to the project directory)",
    )
    parser.add_argument(
        "--add",
        action="append",
        default=[],
        metavar="WORKBOOK",
        help="Copy an Excel workbook into the knowledge directory (repeatable)",
    )
    parser.add_argument("--question", help="Ask one question, then exit")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        added_workbooks: list[Path] = []
        for workbook in args.add:
            added_workbooks.append(add_workbook(workbook, args.knowledge_dir))

        sheets = load_knowledge_base(args.knowledge_dir)
        if not sheets:
            raise RuntimeError(
                f"No readable Excel rows found in '{args.knowledge_dir}'. "
                "Add .xlsx, .xlsm, or .xls workbooks with --add."
            )
        for workbook in added_workbooks:
            print(f"Added {workbook}")
        if added_workbooks and not args.question:
            print(f"Loaded {len(sheets)} Excel worksheets from '{args.knowledge_dir}'.")
            return 0

        configure_lm()
        analyst = ExcelSupportRAG(sheets)

        if args.question:
            questions = iter([args.question])
        else:
            print("Excel support is ready. Enter a question, or Ctrl-C to exit.")
            questions = iter(sys.stdin.readline, "")

        for question in questions:
            question = question.strip()
            if not question:
                continue
            result = analyst(question=question)
            print(f"\n{result.answer}")
            if result.sources:
                print("Sources:")
                for source in result.sources:
                    print(f"- {source}")
            if not args.question:
                print()
        return 0
    except dspy.LMError as exc:
        status = f", HTTP {exc.status}" if exc.status else ""
        print(
            f"Language model request failed ({exc.code}{status}): {exc}",
            file=sys.stderr,
        )
        return 2
    except (FileNotFoundError, FileExistsError, OSError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


def run_streamlit_app() -> None:
    """Render the upload-and-question interface using the existing Excel pipeline."""
    import streamlit as st

    st.set_page_config(page_title="Excel Q&A", page_icon="📊")
    st.title("Ask your Excel workbook")
    st.write(
        "Upload an Excel file, ask a question about its data, and get an answer with sources."
    )

    with st.form("excel_question_form"):
        uploaded_file = st.file_uploader(
            "Excel workbook",
            type=["xlsx", "xlsm", "xls"],
            help="Supported formats: .xlsx, .xlsm, and .xls",
        )
        question = st.text_input(
            "Your question",
            placeholder="For example: What's the average order value?",
        )
        submitted = st.form_submit_button("Ask")

    if not submitted:
        return
    if uploaded_file is None:
        st.error("Choose an Excel workbook to continue.")
        return
    if not question.strip():
        st.error("Enter a question about the workbook.")
        return

    try:
        suffix = Path(uploaded_file.name).suffix.lower()
        with tempfile.TemporaryDirectory() as temporary_directory:
            workbook_path = Path(temporary_directory) / f"upload{suffix}"
            workbook_path.write_bytes(uploaded_file.getvalue())
            sheets = load_workbook(workbook_path)

        if not sheets:
            raise ValueError("The workbook has no readable rows.")

        result = answer_question(sheets, question.strip())
        st.subheader("Answer")
        st.write(result.answer)
        if result.sources:
            st.caption("Sources")
            for source in result.sources:
                st.write(f"- {source}")
    except dspy.LMError as exc:
        status = f", HTTP {exc.status}" if exc.status else ""
        st.error(f"Language model request failed ({exc.code}{status}): {exc}")
    except (OSError, ValueError, RuntimeError) as exc:
        st.error(str(exc))


if __name__ == "__main__":
    from streamlit.runtime.scriptrunner import get_script_run_ctx

    if get_script_run_ctx(suppress_warning=True) is not None:
        run_streamlit_app()
    else:
        raise SystemExit(main())
