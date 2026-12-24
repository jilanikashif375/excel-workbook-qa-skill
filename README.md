# Excel Workbook Q&A Skill

An agent skill for building and maintaining a complete DSPy-powered Excel
workbook Q&A app. It guides a coding agent to create the app files directly in
the user's workspace; this repository distributes documentation and
references, not an app template or scaffold script.

## Use the skill to create the app

Create/open an empty app project in VS Code, install the skill, and ask Copilot
to create the project:

```bash
npx skills add jilanikashif375/excel-workbook-qa-skill \
  --skill excel-workbook-qa --agent github-copilot
```

Ask the agent:

> Create the complete Excel workbook Q&A app in this workspace using the
> `excel-workbook-qa` skill. Follow its project creation reference, create the
> files directly, run the tests, and show me the setup and launch commands.

The agent should create `app.py`, `requirements.txt`, `.env.example`,
`.gitignore`, `README.md`, and `tests/test_app.py` in the open project. It
should not overwrite an existing `app.py`; use an empty project directory for
a new app.

## Run the generated app

From the project directory containing `app.py`:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set `OPENAI_API_KEY` in `.env`, then run:

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit, upload an `.xlsx`, `.xlsm`, or `.xls`
workbook, and ask a question. The skill does not provide a workbook or API key.
The app's default model is `gpt-oss-120b`; `OPENAI_MODEL` and
`OPENAI_BASE_URL` are optional configuration.

On Windows PowerShell, create and activate the environment and copy the config
file with:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

Install pytest separately and test from the generated project root:

```bash
python -m pip install pytest
python -m pytest -q
```

## Skill contents

```text
README.md
skills/
└── excel-workbook-qa/
    ├── SKILL.md
    └── references/
        ├── application-guide.md
        ├── project-creation.md
        ├── query-recipes.md
        └── troubleshooting.md
```

- [`SKILL.md`](skills/excel-workbook-qa/SKILL.md) — task workflows, creation
  contract, safety, and validation rules.
- [`project-creation.md`](skills/excel-workbook-qa/references/project-creation.md)
  — exact project tree, file requirements, application behavior, and test
  acceptance criteria.
- [`application-guide.md`](skills/excel-workbook-qa/references/application-guide.md)
  — architecture, workbook model, query API, DSPy flow, UI, and CLI.
- [`query-recipes.md`](skills/excel-workbook-qa/references/query-recipes.md)
  — Python and CLI examples for inspecting and querying workbooks.
- [`troubleshooting.md`](skills/excel-workbook-qa/references/troubleshooting.md)
  — setup and runtime issue guidance.

## Important

Installing this skill provides instructions to an agent; it does not itself
generate or run the application. The agent creates project code when asked.
Hosting this repository also does not deploy the generated app. Never commit
`.env`, API keys, or workbook data.
