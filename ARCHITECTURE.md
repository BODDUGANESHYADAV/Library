# Architecture

## 1. Design goals

- **Small, well-defined layers** so any single piece can be generated, reviewed,
  and tested in isolation.
- **One place for business rules** (`LibraryService`) so the UI and the tests
  exercise exactly the same code path.
- **Swappable persistence** so the storage engine can change without touching
  business logic.

## 2. Component overview

```
+---------------------------+
|  Streamlit UI             |   frontend/streamlit_app.py
|  (presentation only)      |
+-------------+-------------+
              | calls
              v
+---------------------------+
|  LibraryService           |   backend/service.py
|  (all business rules,     |
|   validation, errors)     |
+-------------+-------------+
              | uses
              v
+---------------------------+
|  Database (SQLite)        |   backend/database.py
|  (connection + schema)    |
+-------------+-------------+
              | rows -> objects
              v
+---------------------------+
|  Models: Book, Loan       |   backend/models.py
|  (plain dataclasses)      |
+---------------------------+
```

The **tests** (`tests/`) attach to `LibraryService` directly, using an in-memory
SQLite database — the same entry point the UI uses, which is why passing tests
give real confidence in the running app.

## 3. Responsibilities per layer

**Models (`models.py`)** — `Book` and `Loan` dataclasses plus derived properties
(`is_available`, `is_active`) and `from_row` converters. No I/O, no rules.

**Database (`database.py`)** — opens the SQLite connection, enables foreign keys,
and creates the schema. Accepts `":memory:"` for tests. Knows nothing about
borrowing rules.

**Service (`service.py`)** — the core. Validates input, enforces business rules,
runs the SQL, commits transactions, and raises typed errors. This is the only
layer that both the UI and the tests depend on.

**Frontend (`streamlit_app.py`)** — renders tabs for catalogue, add, borrow/return,
and active loans; caches a single service instance; and translates
`LibraryError` into user-facing messages. Contains no SQL.

## 4. Data model

**books**

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | autoincrement |
| title | TEXT | required |
| author | TEXT | required |
| isbn | TEXT | unique |
| total_copies | INTEGER | owned copies |
| available_copies | INTEGER | on the shelf |

**loans**

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | autoincrement |
| book_id | INTEGER FK → books.id | |
| borrower | TEXT | required |
| borrowed_at | TEXT (ISO) | set on borrow |
| returned_at | TEXT (ISO), nullable | null = still out |

Availability is derived by keeping `available_copies` in sync on every
borrow/return, and cross-checked by `availability_summary()` aggregating the
`books` table.

`loans.book_id` is a foreign key to `books.id` with no `ON DELETE` clause, and
`PRAGMA foreign_keys = ON` is set on every connection — so `delete_book` must
delete a book's `loans` rows *before* its `books` row, in the same transaction,
or SQLite rejects the delete with a foreign-key-constraint error.

## 5. AI-assisted workflow (how the code was produced)

Each layer was built as one reviewed increment, following the loop:

```
Use Case → Requirements → Architecture → AI Prompt →
Generate One Module → Review Code → Generate Unit Tests →
Run Validation → Improve Code → Document Best Practices
```

Order of construction: **models → database → service → tests → frontend → docs.**
Each module was generated from a scoped prompt (see `PROMPTS.md`), reviewed
against the checklist in `HARNESS_ENGINEERING.md`, and only accepted once its
tests were green.

## 6. Validation layer

Validation is layered so failures surface early and specifically:

1. **Input validation** in `LibraryService` (types, emptiness, ranges) → raises
   `ValidationError`.
2. **State validation** in `LibraryService` (does the book exist? is a copy
   available? is there an active loan? are all copies back on the shelf, for
   deletion?) → raises `BookNotFoundError`, `BookUnavailableError`,
   `BookHasActiveLoansError`, or `LibraryError`.
3. **Schema constraints** in SQLite (unique ISBN, foreign keys) as the last line
   of defence.
4. **Test validation** in `tests/` asserting every acceptance criterion, run as
   the CI quality gate.

## 7. Extension points

- Swap `Database` for a Postgres-backed class implementing the same connection
  surface; the service and UI stay unchanged.
- Add a REST layer (e.g. FastAPI) as a second presentation layer alongside
  Streamlit, both calling the same `LibraryService`.
- Add due dates/fines by extending the `loans` table and the service, with new
  acceptance criteria and tests written first.
