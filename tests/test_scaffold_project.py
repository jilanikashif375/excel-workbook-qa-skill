from __future__ import annotations

import subprocess
import sys
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCAFFOLD_SCRIPT = (
    REPOSITORY_ROOT
    / "skills"
    / "excel-workbook-qa"
    / "scripts"
    / "scaffold_project.py"
)


def test_scaffold_copies_complete_app_without_workbook(tmp_path: Path) -> None:
    target = tmp_path / "new-app"

    result = subprocess.run(
        [sys.executable, str(SCAFFOLD_SCRIPT), "--target", str(target)],
        check=True,
        capture_output=True,
        text=True,
    )

    assert (target / "app.py").is_file()
    assert (target / "requirements.txt").is_file()
    assert (target / ".env.example").is_file()
    assert (target / "tests" / "test_app.py").is_file()
    assert (target / "tests" / "conftest.py").is_file()
    assert not list(target.glob("*.xlsx"))
    assert "Next:" in result.stdout


def test_scaffold_refuses_to_overwrite_an_existing_app(tmp_path: Path) -> None:
    target = tmp_path / "existing-app"
    target.mkdir()
    app_file = target / "app.py"
    app_file.write_text("user-owned file\n", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(SCAFFOLD_SCRIPT), "--target", str(target)],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2
    assert "refusing to overwrite" in result.stderr.lower()
    assert app_file.read_text(encoding="utf-8") == "user-owned file\n"
    assert not (target / "requirements.txt").exists()


def test_scaffold_preflights_parent_path_conflicts(tmp_path: Path) -> None:
    target = tmp_path / "new-app"
    target.mkdir()
    tests_path = target / "tests"
    tests_path.write_text("user-owned file\n", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(SCAFFOLD_SCRIPT), "--target", str(target)],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2
    assert "tests" in result.stderr
    assert tests_path.read_text(encoding="utf-8") == "user-owned file\n"
    assert not (target / "app.py").exists()
    assert not (target / "README.md").exists()
