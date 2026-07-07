# AI-Controlled Library Management System

A small, deliberately simple project whose real purpose is not the software
itself but the **process** used to build it: a controlled, repeatable,
high-quality way for software engineers to use AI coding tools.

The application is a Library Management System with six core features — add a
book, search books, borrow a book, return a book, delete a book, and track
availability — backed by SQLite, covered by unit tests, and driven by a
Streamlit front end.

## Why this project exists

Teams often adopt AI coding tools "freestyle": one engineer generates code,
another generates tests, someone builds a bot, and there is no shared standard,
quality gate, or governance. This repository demonstrates the opposite: a
disciplined workflow where AI accelerates the work but every step is defined,
reviewed, and validated.

The workflow the project models is:

```
Use Case → Requirements → Architecture → AI Prompt →
Generate One Module → Review Code → Generate Unit Tests →
Run Validation → Improve Code → Document Best Practices
```

## How AI is used here

AI is used **incrementally and under control**, never as a single "build the
whole thing" request. Each module is generated from a specific, scoped prompt,
then human-reviewed against a checklist, then covered with tests before the next
module begins. The exact prompts are recorded in
[`PROMPTS.md`](PROMPTS.md), and the roles AI plays are defined in
[`AI_AGENTS.md`](AI_AGENTS.md).

## Repository layout

| Path | What it holds |
|------|---------------|
| `backend/` | The working application: models, SQLite persistence, and the service layer that holds all business rules. |
| `app.py` | A guided, multi-page Streamlit app that walks through the whole workflow — overview, live demo, live test runner, prompts, agents, and docs — in one place. |
| `frontend/streamlit_app.py` | The plain library UI. A thin presentation layer that only calls the service. |
| `tests/` | Pytest unit tests, one assertion set per acceptance criterion. |
| `PROJECT_REQUIREMENTS.md` | Use case, user stories, API contract, acceptance criteria. |
| `ARCHITECTURE.md` | System design, components, data model, and the AI workflow. |
| `AI_CODING_GUIDELINES.md` | How engineers should use Copilot / Claude / Gemini responsibly. |
| `HARNESS_ENGINEERING.md` | The quality gates: tests, linting, security, review, logging. |
| `PROMPTS.md` | The exact step-by-step prompts used, not one big prompt. |
| `AI_AGENTS.md` | The agent roles: Code Generator, Unit Test, Code Review, Security, Documentation. |

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# run the test suite
pytest -q

# launch the full guided walkthrough app
streamlit run app.py

# — or just the library UI —
streamlit run frontend/streamlit_app.py
```

The app seeds a few sample books on first run and stores data in a local
`library.db` SQLite file.

## Verified working

This isn't just code that's expected to work — it's been driven end to end in a
real browser session: launch the app, add a book, confirm it in the catalogue
search, borrow it, confirm the active loan, then run the live pytest button.
Every step below reflects an actual, observed run (no console errors along the
way).

**1 · Overview** — the guided walkthrough app on launch:

![Overview page](docs/screenshots/overview.png)

**2 · Live demo, after adding and searching for a new book** — the catalogue,
metrics, and search all reflect the same `LibraryService` call:

![Catalogue search finds the newly added book](docs/screenshots/live-demo-catalogue.png)

**3 · Active loans, after borrowing that book** — availability and the loan
record update together, in the same transaction:

![Active loans table shows the new loan](docs/screenshots/active-loans.png)

**4 · The real pytest suite, run from inside the app** — the same tests that
gate every change, executed live rather than just claimed (19 passed at the
time of this screenshot; the suite has grown since — run `pytest -q` for the
current count):

![In-app pytest run: 19 passed](docs/screenshots/tests-passed.png)

## Architecture in one sentence

The **UI and the tests both talk only to `LibraryService`**, which is the single
place business rules live; persistence sits behind it and can be swapped without
touching either. That boundary is what makes the system testable, reviewable, and
safe to extend with AI assistance.

## How this trains other engineers

An engineer new to the workflow can read `PROMPTS.md` to see how each module was
requested, `HARNESS_ENGINEERING.md` to see the gates every change must pass, and
`AI_CODING_GUIDELINES.md` to see the rules of engagement — then repeat the same
loop on the next feature. The process, not the code, is the deliverable.
