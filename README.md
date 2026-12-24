# Excel Workbook Q&A Skill

An agent skill and complete starter project for creating a DSPy-powered Excel
Q&A app. The generated app has a Streamlit upload interface and a CLI; it
answers questions by planning validated pandas queries over the user's
workbook.

> **Important:** `npx skills add` installs the skill. It does not create or
> start the app on its own. After installing it, ask your coding agent to
> scaffold the project, or use the scaffold script directly.

## Fastest path: clone and create the app

Requirements: Git, Python 3.10+, and an API key for the OpenAI-compatible
language-model provider.

```bash
git clone https://github.com/jilanikashif375/excel-workbook-qa-skill.git
cd excel-workbook-qa-skill
python skills/excel-workbook-qa/scripts/scaffold_project.py \
  --target ../excel-workbook-qa-app
cd ../excel-workbook-qa-app
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Add your key to `.env` as `OPENAI_API_KEY=...`, then launch:

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit, upload an `.xlsx`, `.xlsm`, or `.xls`
workbook, and ask a question. The project includes no workbook or API key.
The default model is `gpt-oss-120b`; set `OPENAI_MODEL` and, if your provider
requires it, `OPENAI_BASE_URL` in `.env`. Never commit `.env` or workbook data.

### Windows PowerShell

Use these commands to clone the skill and scaffold a sibling app:

```powershell
git clone https://github.com/jilanikashif375/excel-workbook-qa-skill.git
Set-Location excel-workbook-qa-skill
python skills/excel-workbook-qa/scripts/scaffold_project.py --target ../excel-workbook-qa-app
Set-Location ../excel-workbook-qa-app
```

Then set up and launch it:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

Edit `.env` with a text editor before starting Streamlit.

## Use it as a Copilot skill

Create and open an empty project folder, then install the skill into it:

```bash
npx skills add jilanikashif375/excel-workbook-qa-skill --skill excel-workbook-qa --agent github-copilot
```

In VS Code, ask Copilot:

> Create the Excel workbook Q&A app in this workspace using the
> `excel-workbook-qa` skill. Create the files, run the focused tests, and show
> me the exact setup and launch commands.

The agent should use the bundled scaffold script and starter template. After it
creates the project, install dependencies, configure `.env`, and run
`streamlit run app.py` as above. Installing the skill in a workspace that
already has `app.py` is for working with that app; the skill should not
overwrite it.

## Run from the cloned skill repository

If the friend already cloned this repository, create the app in a sibling
directory:

```bash
python skills/excel-workbook-qa/scripts/scaffold_project.py \
  --target ../excel-workbook-qa-app
```

Then follow the environment, `.env`, and run commands above from
`../excel-workbook-qa-app`.

## Use the CLI or query helper

From the generated app directory, add a workbook and ask a question:

```bash
python app.py --add "/path/to/workbook.xlsx"
python app.py --question "What is the average order value?"
```

Or inspect and run a deterministic query without a model key:

```bash
# When the skill is installed in this app workspace:
python .agents/skills/excel-workbook-qa/scripts/query_workbook.py \
  ./orders.xlsx --list-tables

# When using the helper from a cloned skill repository:
python ../excel-workbook-qa-skill/skills/excel-workbook-qa/scripts/query_workbook.py \
  ./orders.xlsx --list-tables
```

See [`skills/excel-workbook-qa/SKILL.md`](skills/excel-workbook-qa/SKILL.md)
for agent workflows,
[`application-guide.md`](skills/excel-workbook-qa/references/application-guide.md)
for the app APIs and query model, and
[`troubleshooting.md`](skills/excel-workbook-qa/references/troubleshooting.md)
for common errors.

The GitHub repository hosts the skill and starter template; it does not deploy
the app to a public URL. Deploy the generated app separately if needed, and
store its API key using the hosting provider's secret settings.

## Bundle contents

- `skills/excel-workbook-qa/SKILL.md` — instructions for creating, using,
  maintaining, and testing the app.
- `skills/excel-workbook-qa/templates/excel-workbook-qa/` — app source,
  requirements, setup guide, environment example, ignore rules, and tests.
- `skills/excel-workbook-qa/scripts/scaffold_project.py` — conflict-safe
  project generator.
- `skills/excel-workbook-qa/scripts/query_workbook.py` — table listing and
  validated deterministic query helper.
- `skills/excel-workbook-qa/references/` — runnable query recipes, app
  architecture and API guide, and troubleshooting.

## Test the bundle

From the repository root:

```bash
python -m pip install pytest
python -m pytest -q
```

The scaffolded app has its own tests in
`skills/excel-workbook-qa/templates/excel-workbook-qa/tests/`.
