# Excel Workbook Q&A Skill

A reusable agent skill for using, troubleshooting, and maintaining the DSPy-powered Excel Q&A app.

## Install

From the Excel Q&A app repository, run:

```bash
npx skills add jilanikashif375/excel-workbook-qa-skill \
  --skill excel-workbook-qa --agent github-copilot
```

The skill expects the target workspace to contain the app files, including
`app.py` and `tests/test_app.py`. This repository distributes the skill only;
it does not include the application source or workbook data.

## Contents

- `skills/excel-workbook-qa/SKILL.md` — end-to-end operating and development guidance.
- `skills/excel-workbook-qa/scripts/query_workbook.py` — inspect workbook tables and run validated app queries without an API key.
- `skills/excel-workbook-qa/references/query-recipes.md` — copy/paste Python and CLI recipes, including model-backed Q&A.
