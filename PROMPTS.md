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

## Step 8 — Delete book feature

> "Feature: Delete Book. A book can only be deleted when `total_copies ==
> available_copies` — if any copy is on loan, the operation must fail with a
> clear error explaining why, and it must be transactional. Before writing any
> code: read README.md, PROJECT_REQUIREMENTS.md, ARCHITECTURE.md,
> AI_CODING_GUIDELINES.md, and HARNESS_ENGINEERING.md, then analyze which
> backend and frontend files need to change, whether the database schema or
> service API need updates, and which existing tests are affected. Produce a
> complete implementation plan — files to modify, new error handling,
> validation logic, and test cases to add — and wait for approval before
> generating code."

*Review focus:* the plan itself was the deliverable of this step. It surfaced a
real hazard before any code existed — `loans.book_id`'s foreign key has no
`ON DELETE` clause, so a raw delete would fail against any book with loan
history, even fully-returned loans — and forced an explicit decision (delete
the loan history in the same transaction as the book) instead of discovering
the bug after the fact.

*Then, once the plan was approved, as a single follow-up:*

> "Implement the approved plan: the `BookHasActiveLoansError` error and
> `delete_book` method in `service.py`, the confirmation-gated Delete button in
> both Streamlit UIs, the five new pytest tests, and every documentation
> count/AC-number this feature touches."

*Review focus:* the transactional `try/except: rollback(); raise` around the
two `DELETE` statements; the per-book-id session-state key so a ticked
confirmation checkbox never carries over to a different book; and that every
doc claiming "19 tests" or "AC-1…AC-9" was actually found and updated, not just
the obvious ones.

---

## Prompting lessons captured

- **One module per prompt** keeps review tractable.
- **Always ask for validation and error handling explicitly** — AI defaults to the
  happy path otherwise.
- **Write tests immediately after each module**, not at the end.
- **Feed the interface, not the whole repo** — enough context to be correct, not
  so much that the model drifts.
- **Plan before generating anything that touches a shared resource** (schema,
  foreign keys, cross-cutting state) — the delete-book plan caught a real
  foreign-key hazard before a single line of code was written.
