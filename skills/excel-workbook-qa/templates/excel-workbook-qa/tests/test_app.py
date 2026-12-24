import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
import dspy

from app import (
    NO_ANSWER,
    ExcelSheet,
    ExcelSupportRAG,
    ExcelTableTools,
    answer_question,
    add_workbook,
    configure_lm,
    main,
    load_knowledge_base,
    load_workbook,
)


def _make_workbook(path: Path) -> None:
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        pd.DataFrame(
            {
                "Topic": ["Freeze panes", "Formulas"],
                "Instructions": ["Select View, then Freeze Top Row", "Use SUM to add cells"],
            }
        ).to_excel(writer, sheet_name="Guides", index=False)
        pd.DataFrame(
            {"Issue": ["#VALUE!"], "Fix": ["Check the formula arguments"]}
        ).to_excel(writer, sheet_name="Troubleshooting", index=False)


def test_load_workbook_loads_complete_sheets_with_locations(tmp_path: Path) -> None:
    workbook = tmp_path / "help.xlsx"
    _make_workbook(workbook)

    sheets = load_workbook(workbook)

    assert len(sheets) == 2
    assert {sheet.sheet for sheet in sheets} == {
        "Guides",
        "Troubleshooting",
    }
    formula_sheet = next(sheet for sheet in sheets if sheet.sheet == "Guides")
    assert formula_sheet.source == "help.xlsx"
    assert len(formula_sheet.frame) == 2
    assert formula_sheet.frame.iloc[1]["Instructions"] == "Use SUM to add cells"


def test_table_tools_answer_count_distinct_and_min_from_full_sheet() -> None:
    sheet = ExcelSheet(
        frame=pd.DataFrame(
            {
                "Full Name": ["Lee", "Avery", "Morgan", "Jordan"],
                "Department": ["Sales", "Sales", "IT", "Finance"],
                "Annual Salary": [52_000, 41_429, 75_000, 60_000],
                "Country": ["China", "China", "Canada", "China"],
            }
        ),
        source="employees.xlsx",
        sheet="People",
    )
    tools = ExcelTableTools([sheet])

    china_count = json.loads(
        tools.query_excel(
            "employees.xlsx::People",
            "count",
            filters='[{"column":"Country","value":"china"}]',
        )
    )
    departments = json.loads(
        tools.query_excel("employees.xlsx::People", "distinct", column="Department")
    )
    minimum = json.loads(
        tools.query_excel(
            "employees.xlsx::People",
            "min_row",
            column="Annual Salary",
            filters='[{"column":"Department","value":"sales"}]',
        )
    )

    assert china_count["result"] == 3
    assert set(departments["values"]) == {"Sales", "IT", "Finance"}
    assert minimum["value"] == 41_429
    assert minimum["row"]["Full Name"] == "Avery"
    assert minimum["row"]["excel_row"] == 3
    assert minimum["source"] == "employees.xlsx — People, rows 2-3"


def test_table_filters_support_multiple_conditions_and_group_counts() -> None:
    sheet = ExcelSheet(
        frame=pd.DataFrame(
            {
                "Department": ["Sales", "Sales", "Sales", "IT"],
                "Country": ["China", "Canada", "China", "China"],
            }
        ),
        source="employees.xlsx",
        sheet="People",
    )
    result = json.loads(
        ExcelTableTools([sheet]).query_excel(
            "employees.xlsx::People",
            "group_count",
            group_by="Department",
            filters=(
                '[{"column":"Department","value":"Sales"},'
                '{"column":"Country","value":"China"}]'
            ),
        )
    )

    assert result["matched_rows"] == 2
    assert result["counts"] == [{"value": "Sales", "count": 2}]


def test_dspy_analyst_plans_query_and_returns_sources() -> None:
    sheet = ExcelSheet(
        frame=pd.DataFrame({"Department": ["Sales", "IT"]}),
        source="guide.xlsx",
        sheet="People",
    )
    rag = ExcelSupportRAG([sheet])

    dummy_lm = dspy.utils.DummyLM(
        [
            {
                "table_name": "guide.xlsx::People",
                "operation": "distinct",
                "column": "Department",
                "filters": "[]",
                "group_by": "",
            },
            {"answer": "Departments are IT and Sales."},
        ]
    )
    with dspy.context(lm=dummy_lm):
        result = rag(question="List the departments")

    assert result.answer == "Departments are IT and Sales."
    assert result.sources == ["guide.xlsx — People, rows 2-3"]


def test_empty_knowledge_base_returns_no_answer_without_model_call() -> None:
    rag = ExcelSupportRAG([])

    result = rag(question="anything")

    assert result.answer == NO_ANSWER
    assert result.sources == []


def test_configure_lm_uses_environment_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}
    lm = object()

    def create_lm(model: str, **kwargs: object) -> object:
        captured["model"] = model
        captured.update(kwargs)
        return lm

    def configure(*, lm: object) -> None:
        captured["configured_lm"] = lm

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://example.test/v1")
    monkeypatch.setattr(
        "app.dspy",
        SimpleNamespace(
            LM=create_lm,
            settings=SimpleNamespace(configure=configure),
        ),
    )

    configure_lm()

    assert captured == {
        "model": "test-model",
        "api_key": "test-key",
        "api_base": "https://example.test/v1",
        "temperature": 0,
        "configured_lm": lm,
    }


def test_answer_question_uses_request_scoped_lm(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sheet = ExcelSheet(
        frame=pd.DataFrame({"Department": ["Sales", "IT"]}),
        source="guide.xlsx",
        sheet="People",
    )
    dummy_lm = dspy.utils.DummyLM(
        [
            {
                "table_name": "guide.xlsx::People",
                "operation": "distinct",
                "column": "Department",
                "filters": "[]",
                "group_by": "",
            },
            {"answer": "Departments are IT and Sales."},
        ]
    )

    def reject_global_configuration() -> None:
        raise RuntimeError("Global DSPy configuration must not be changed per request")

    monkeypatch.setattr("app.create_lm", lambda: dummy_lm)
    monkeypatch.setattr("app.configure_lm", reject_global_configuration)

    result = answer_question([sheet], "List the departments")

    assert result.answer == "Departments are IT and Sales."
    assert result.sources == ["guide.xlsx — People, rows 2-3"]


def test_add_workbook_copies_file_and_refuses_overwrite(tmp_path: Path) -> None:
    workbook = tmp_path / "source.xlsx"
    _make_workbook(workbook)
    knowledge_dir = tmp_path / "knowledge"

    added = add_workbook(workbook, knowledge_dir)

    assert added.is_file()
    assert len(load_knowledge_base(knowledge_dir)) == 2
    with pytest.raises(FileExistsError, match="already exists"):
        add_workbook(workbook, knowledge_dir)


def test_cli_add_only_indexes_without_configuring_language_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    workbook = tmp_path / "source.xlsx"
    _make_workbook(workbook)
    knowledge_dir = tmp_path / "knowledge"

    def fail_if_configured() -> None:
        pytest.fail("adding workbooks should not require an LLM")

    monkeypatch.setattr("app.configure_lm", fail_if_configured)

    exit_code = main(["--knowledge-dir", str(knowledge_dir), "--add", str(workbook)])

    assert exit_code == 0
    assert "Loaded 2 Excel worksheets" in capsys.readouterr().out


def test_cli_reports_provider_error_without_traceback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    workbook = tmp_path / "source.xlsx"
    _make_workbook(workbook)

    class FailingAnalyst:
        def __init__(self, sheets: list[ExcelSheet]) -> None:
            pass

        def __call__(self, **kwargs: str) -> None:
            raise dspy.LMInvalidRequestError("unsupported request", status=400)

    monkeypatch.setattr("app.configure_lm", lambda: None)
    monkeypatch.setattr("app.ExcelSupportRAG", FailingAnalyst)

    exit_code = main(
        ["--knowledge-dir", str(tmp_path), "--question", "Find the lowest salary"]
    )

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "Language model request failed (invalid_request, HTTP 400)" in captured.err
    assert "Traceback" not in captured.err
