# Harness Engineering — Quality Gates

"Harness engineering" is the scaffolding that keeps AI-assisted development safe
and repeatable: the automated and human gates every change must pass before it is
trusted. AI can produce code quickly; the harness is what guarantees quality does
not drop as speed goes up.

## 1. The gates (in order)

| Gate | What it checks | Tooling here |
|------|----------------|--------------|
| 1. Requirements | Change maps to a written acceptance criterion | `PROJECT_REQUIREMENTS.md` |
| 2. Unit tests | Every acceptance criterion has a passing test | `pytest` |
| 3. Linting / style | Consistent, readable code | `ruff` / `flake8`, `black` (recommended) |
| 4. Security check | No injection, no secrets, safe error handling | Security checklist below |
| 5. Code review | Human sign-off against the review checklist | Pull request |
| 6. Logging & errors | Failures are typed and observable | Typed exceptions in `service.py` |
| 7. Documentation | New patterns are written down | This repo's `.md` files |

A change merges only when gates 1–7 are satisfied.

## 2. Testing

- Framework: **pytest**. Run `pytest -q` from `library-app/`.
- Each test uses a fresh **in-memory SQLite** database (`conftest.py`), so tests
  are isolated and fast (the current suite runs in well under a second).
- Tests attach to `LibraryService` — the same entry point the UI uses — so green
  tests reflect real application behaviour.
- Coverage rule: **no acceptance criterion without a test.** The mapping is listed
  in `PROJECT_REQUIREMENTS.md` (AC-1 … AC-11).

Current status: **25 tests, all passing**, covering add, search, borrow, return,
delete, availability, and every error path.

## 3. Code review checklist

Reviewer confirms each item for every change (human- or AI-authored):

- [ ] Does it satisfy the stated requirement / acceptance criterion?
- [ ] Are inputs validated and trimmed? Are empty/invalid values rejected?
- [ ] Are errors specific and typed (not bare `Exception`)?
- [ ] Are there tests for the happy path **and** the failure paths?
- [ ] No SQL string interpolation — parameters only (injection safety)?
- [ ] No secrets, keys, or customer data in code or logs?
- [ ] Naming, structure, and docstrings consistent with the codebase?
- [ ] No unexplained dependency added?
- [ ] Does the change respect the layer boundaries (UI ↛ SQL directly)?

## 4. Security checks

- **SQL injection:** all queries in `database.py`/`service.py` use parameterised
  statements (`?` placeholders). String-built SQL is rejected in review.
- **Input validation:** the service trims and validates every user-supplied
  value before use.
- **Least surprise on errors:** the service raises typed errors
  (`ValidationError`, `BookNotFoundError`, `BookUnavailableError`,
  `BookHasActiveLoansError`); the UI catches `LibraryError` and shows a message
  instead of leaking a stack trace.
- **Data integrity:** SQLite enforces `UNIQUE(isbn)` and foreign keys as a final
  guard even if a rule is missed in code.
- **Secrets:** none in this project; the pattern is that configuration and secrets
  come from the environment, never from source.

## 5. Logging and error handling

Errors are modelled as a small exception hierarchy rooted at `LibraryError`, so
callers can catch broadly (the UI) or specifically (the tests). In a production
extension, add structured logging at the service boundary (one log line per
operation with the outcome) so behaviour is observable without changing the rules.

## 6. Running the full gate locally

```bash
pip install -r requirements.txt
pytest -q                 # gate 2
ruff check .              # gate 3 (if installed)
# gates 1, 4, 5, 7 are human/process gates against the checklists above
```

## 7. Why this matters for the team

The harness is what turns "we use AI sometimes" into "we use AI predictably." A
new engineer can be productive on day one because the gates catch mistakes — human
or AI — before they reach main. The gates are the training wheels **and** the
guardrails.
