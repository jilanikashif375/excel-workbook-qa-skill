# Excel Workbook Q&A Skill

A reusable agent skill that can scaffold or maintain a DSPy-powered Excel Q&A app.

## Create a new app with an agent

Install the skill into an empty project directory:

```bash
npx skills add jilanikashif375/excel-workbook-qa-skill \
  --skill excel-workbook-qa --agent github-copilot
```

Then ask the agent to create the Excel Q&A app in that workspace. The skill
includes a safe scaffold script and a complete starter template; it refuses to
overwrite existing files. Or run the script directly:

```bash
python .agents/skills/excel-workbook-qa/scripts/scaffold_project.py --target .
```

After scaffolding, install Python dependencies, copy `.env.example` to `.env`,
set `OPENAI_API_KEY`, and launch `streamlit run app.py`. The template does not
include a workbook or API credentials; upload your own workbook in the app.

## Use the template without an agent

Clone this repository and run the scaffold script from the cloned folder:

```bash
git clone https://github.com/jilanikashif375/excel-workbook-qa-skill.git
cd excel-workbook-qa-skill
python skills/excel-workbook-qa/scripts/scaffold_project.py \
  --target ../excel-workbook-qa-app
```

## Bundle contents

- `skills/excel-workbook-qa/SKILL.md` — end-to-end operating and development guidance.
- `skills/excel-workbook-qa/templates/excel-workbook-qa/` — app source, `requirements.txt`, README, `.env.example`, `.gitignore`, and tests; no workbook or secret.
- `skills/excel-workbook-qa/scripts/scaffold_project.py` — safely copy the starter project without overwriting existing files.
- `skills/excel-workbook-qa/scripts/query_workbook.py` — inspect workbook tables and run validated app queries without an API key.
- `skills/excel-workbook-qa/references/query-recipes.md` — copyable Python and CLI recipes, including model-backed Q&A.
