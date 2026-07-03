# Prompts — Step by Step

This file records the **exact, scoped prompts** used to build the system, one
module at a time. The point is to show that the code was produced through a
controlled sequence of small requests — never a single "build the whole project"
prompt. An engineer learning the workflow can replay these prompts in order.

Each step follows: **prompt → generate one module → review → test → improve.**

---

## Step 0 — Framing (no code yet)

> "We are building a small Library Management System to demonstrate a controlled
> AI-assisted development workflow. Before any code: confirm the use case, the
> five features (add, search, borrow, return, track availability), and the
> business rules. Do not write code yet."

*Output reviewed into* `PROJECT_REQUIREMENTS.md`.

---

## Step 1 — Architecture

> "Given these requirements, propose a layered architecture with plain-dataclass
> models, a thin SQLite persistence layer, and a single service class holding all
> business rules, so the UI and tests both depend only on the service. Keep it
> small. Explain the responsibility of each layer. No implementation yet."

*Output reviewed into* `ARCHITECTURE.md`.

---

## Step 2 — Models module

> "Write `backend/models.py`: `Book` and `Loan` dataclasses. `Book` has id, title,
> author, isbn, total_copies, available_copies, plus an `is_available` property
> and a `from_row` classmethod. `Loan` has id, book_id, borrower, borrowed_at,
> returned_at, plus `is_active` and `from_row`. No I/O, no business rules, add
> docstrings and type hints."

*Review focus:* pure data only, no persistence leaking in.

---

## Step 3 — Persistence module

> "Write `backend/database.py`: a `Database` class that opens a SQLite connection
> (accepting `':memory:'` for tests), enables foreign keys, sets `row_factory` to
> `sqlite3.Row`, and creates a `books` table (unique isbn) and a `loans` table
> (FK to books). It should not contain any borrowing logic. Support use as a
> context manager."

*Review focus:* schema matches the data model in `ARCHITECTURE.md`; no rules here.

---

## Step 4 — Service module (generate one method group at a time)

> "Write `backend/service.py` with a `LibraryService` class and a typed error
> hierarchy (`LibraryError` base, plus `BookNotFoundError`,
> `BookUnavailableError`, `ValidationError`). Implement `add_book` first: trim and
> validate inputs, and if the ISBN already exists, increase stock instead of
> duplicating. Use parameterised SQL only."

Then, as separate follow-up prompts against the same file:

> "Add `search_books` (case-insensitive across title/author/isbn; empty query
> returns all), `list_books`, and `get_book` (raises `BookNotFoundError`)."

> "Add `borrow_book`: validate borrower, require an available copy (else
> `BookUnavailableError`), insert a loan, and decrement `available_copies` in one
> committed transaction."

> "Add `return_book` (close the matching or oldest active loan and increment
> availability) and the tracking methods `active_loans` and
> `availability_summary`."

*Review focus:* parameterised SQL, typed errors, availability never goes out of
range.

---

## Step 5 — Unit tests

> "Write pytest tests in `tests/` for `LibraryService`, one group per acceptance
> criterion AC-1…AC-9 in PROJECT_REQUIREMENTS.md. Use a fixture that gives each
> test a fresh in-memory database. Cover the happy path and every error:
> validation failures, borrowing when unavailable, borrowing a missing book,
> returning with no active loan. Parametrise the validation cases."

*Then:* run `pytest -q`, confirm green, fix any gap before moving on.

---

## Step 6 — Frontend

> "Write `frontend/streamlit_app.py`: a Streamlit UI that talks **only** to
> `LibraryService` (no SQL). Provide metrics for titles/total/available/borrowed,
> and tabs for catalogue+search, add book, borrow/return, and active loans. Seed a
> few sample books on first run. Catch `LibraryError` and show the message."

*Review focus:* no business logic or SQL in the UI; errors surfaced cleanly.

---

## Step 7 — Documentation

> "Write the README plus AI_CODING_GUIDELINES, HARNESS_ENGINEERING, and AI_AGENTS
> so a new engineer can reproduce this exact workflow. Keep them concrete and tied
> to the code that exists."

---

## Prompting lessons captured

- **One module per prompt** keeps review tractable.
- **Always ask for validation and error handling explicitly** — AI defaults to the
  happy path otherwise.
- **Write tests immediately after each module**, not at the end.
- **Feed the interface, not the whole repo** — enough context to be correct, not
  so much that the model drifts.
