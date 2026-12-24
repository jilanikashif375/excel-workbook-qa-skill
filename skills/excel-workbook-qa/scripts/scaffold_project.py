"""Copy the bundled Excel Q&A starter project without overwriting user files."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create the Excel Q&A starter project in a target directory."
    )
    parser.add_argument(
        "--target",
        type=Path,
        default=Path.cwd(),
        help="Target directory (defaults to the current working directory)",
    )
    args = parser.parse_args(argv)

    skill_root = Path(__file__).resolve().parent.parent
    template = skill_root / "templates" / "excel-workbook-qa"
    if not template.is_dir():
        parser.error(f"Starter template is missing: {template}")

    target = args.target.expanduser().resolve()
    if target.exists() and not target.is_dir():
        parser.error(f"Target is not a directory: {target}")
    if (target / "app.py").exists() or (target / "app.py").is_symlink():
        parser.error(f"{target} already contains app.py; refusing to overwrite the app.")

    files = sorted(path for path in template.rglob("*") if path.is_file())
    if not files:
        parser.error(f"Starter template is empty: {template}")

    conflicts: set[Path] = set()
    for path in files:
        destination = target / path.relative_to(template)
        if destination.exists() or destination.is_symlink():
            conflicts.add(destination)

        parent = destination.parent
        while parent != target:
            if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
                conflicts.add(parent)
            parent = parent.parent

    if conflicts:
        names = ", ".join(str(path.relative_to(target)) for path in sorted(conflicts))
        parser.error(f"Refusing to overwrite existing paths: {names}")

    for source in files:
        destination = target / source.relative_to(template)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        print(f"Created {destination}")

    print("\nNext: create .venv, install requirements.txt, copy .env.example to .env, then run streamlit run app.py.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
