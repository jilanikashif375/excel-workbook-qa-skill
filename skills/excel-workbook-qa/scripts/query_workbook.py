"""Inspect or query a workbook through the app's existing ExcelTableTools."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


OPERATIONS = (
    "count",
    "distinct",
    "min_row",
    "max_row",
    "sum",
    "mean",
    "group_count",
    "rows",
)


def _find_app_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "app.py").is_file():
            return candidate
    raise FileNotFoundError(
        "Could not find app.py. Run this helper from the Excel Q&A app directory."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inspect or run a validated local query through the Excel Q&A app."
    )
    parser.add_argument("workbook", type=Path, help="Workbook path, relative to the current directory")
    parser.add_argument("--list-tables", action="store_true", help="Print table names and columns")
    parser.add_argument("--sheet", help="Exact worksheet name")
    parser.add_argument("--operation", choices=OPERATIONS, help="Validated table operation")
    parser.add_argument("--column", default="", help="Exact column name for the operation")
    parser.add_argument(
        "--filters",
        default="[]",
        help='JSON list of filters, for example [{"column":"Region","value":"East"}]',
    )
    parser.add_argument("--group-by", default="", help="Exact column for group_count")
    parser.add_argument("--limit", type=int, default=20, help="Row limit for rows (1-100)")
    args = parser.parse_args(argv)

    try:
        filters = json.loads(args.filters)
    except json.JSONDecodeError as exc:
        parser.error(f"--filters must be valid JSON: {exc}")
    if not isinstance(filters, list):
        parser.error("--filters must be a JSON list")

    try:
        app_root = _find_app_root(Path.cwd())
    except FileNotFoundError as exc:
        parser.error(str(exc))
    sys.path.insert(0, str(app_root))

    from app import ExcelTableTools, load_workbook

    workbook_path = args.workbook.expanduser()
    if not workbook_path.is_absolute():
        workbook_path = Path.cwd() / workbook_path
    sheets = load_workbook(workbook_path)
    tools = ExcelTableTools(sheets)

    if args.list_tables:
        result = json.loads(tools.list_tables())
    else:
        if not args.sheet:
            parser.error("--sheet is required unless --list-tables is used")
        if not args.operation:
            parser.error("--operation is required unless --list-tables is used")
        result = json.loads(
            tools.query_excel(
                table_name=f"{workbook_path.name}::{args.sheet}",
                operation=args.operation,
                column=args.column,
                filters=json.dumps(filters),
                group_by=args.group_by,
                limit=args.limit,
            )
        )

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
