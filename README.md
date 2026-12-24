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

- `skills/excel-workbook-qa/SKILL.md` — operating and development guidance for the app.
