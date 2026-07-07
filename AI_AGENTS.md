# AI Agents

This project models AI assistance as a set of **specialised agent roles**, each
with a narrow job, clear inputs and outputs, and a hand-off to the next. Whether
these run as separate tool configurations or as one assistant prompted in
different modes, the discipline is the same: each role does one thing, and its
output is reviewed before the next role begins.

The roles mirror the workflow loop:

```
Code Generator → Code Review → Unit Test → Security → Documentation
```

---

## 1. Code Generator Agent

**Job:** Produce one module or function from a scoped prompt and the relevant
interface.

- **Input:** requirement + acceptance criteria + the architecture slot the code
  fills + naming conventions.
- **Output:** a single module with docstrings, type hints, input validation, and
  explicit error handling.
- **Guardrails:** one module at a time; parameterised SQL only; no new dependency
  without justification.
- **In this project:** produced `models.py`, `database.py`, `service.py`,
  `streamlit_app.py` — each from a separate prompt in `PROMPTS.md`.

## 2. Code Review Agent

**Job:** Evaluate generated code against the review checklist before it is
accepted.

- **Input:** the diff plus the requirement it claims to satisfy.
- **Output:** pass/fail with specific findings (missing edge case, unclear name,
  rule not enforced).
- **Guardrails:** reviews behaviour against requirements, not just "looks
  plausible"; a human ratifies the result.
- **Checklist:** the one in `HARNESS_ENGINEERING.md` §3.

## 3. Unit Test Agent

**Job:** Turn acceptance criteria into passing tests.

- **Input:** the acceptance criteria (AC-1…AC-11) and the service interface.
- **Output:** pytest tests covering happy paths and every error path, using the
  in-memory-database fixture.
- **Guardrails:** no acceptance criterion left without a test; tests must actually
  run green (`pytest -q`).
- **In this project:** produced `tests/test_library_service.py` (25 tests).

## 4. Security Agent

**Job:** Check each change for security and data-handling issues.

- **Input:** the diff plus the security checklist.
- **Output:** findings on injection, secret exposure, unsafe error handling, and
  dependency risk.
- **Guardrails:** SQL must be parameterised; no secrets in code or logs; errors
  are typed and do not leak internals to users.
- **Checklist:** `HARNESS_ENGINEERING.md` §4.

## 5. Documentation Agent

**Job:** Keep the written record in step with the code.

- **Input:** the accepted change and any new pattern it introduces.
- **Output:** updates to the relevant `.md` files (requirements, architecture,
  guidelines, prompts).
- **Guardrails:** documentation must describe the code that actually exists, not
  an aspiration.
- **In this project:** produced `README.md`, `PROJECT_REQUIREMENTS.md`,
  `ARCHITECTURE.md`, `AI_CODING_GUIDELINES.md`, `HARNESS_ENGINEERING.md`,
  `PROMPTS.md`, and this file.

---

## How the agents hand off

```
Requirements  ─▶  Code Generator ─▶ Code Review ─▶ Unit Test ─▶ Security ─▶ Documentation ─▶ merge
                       ▲                                   │
                       └──────────── improve ◀─────────────┘   (any gate can send it back)
```

Any agent can send the change back: a failing test, a review finding, or a
security issue returns the work to the Code Generator with specific feedback. Only
when every gate passes does the change merge.

## Why roles instead of one big prompt

Separating roles keeps each step **small, reviewable, and teachable**. A new
engineer can see exactly where generation ends and verification begins, and can
practise one role at a time. It also prevents the common failure mode where a
single sprawling prompt produces plausible-looking code with no tests, no security
review, and no documentation.
