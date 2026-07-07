# Interview / Presentation Q&A — AI-Controlled Library Management System

A prep sheet for walking Kevin (or any technical interviewer) through the project.
It covers what the project is, why each decision was made, and — most importantly —
how it demonstrates a **controlled, repeatable, high-quality way to use AI for
coding**. Answers are written to be spoken out loud, not just read.

Use the one-line summaries as your talking points; expand with the detail as
needed.

---

## A. Framing — what this project is and why

**Q1. In one sentence, what is this project?**
It's a small Library Management System whose real deliverable is the *process*: a
controlled, repeatable, reviewed workflow for building software with AI
assistance, rather than the software itself.

**Q2. Why a library system and not something bigger?**
Because Kevin's ask was to show *process and control*, not feature breadth. A
library system has just enough real logic — availability, borrowing rules,
validation — to exercise the full workflow (requirements → architecture →
incremental AI generation → review → tests → validation → docs) while staying
small enough to finish and easy for anyone to understand.

**Q3. You said the "process is the deliverable." What does that actually mean?**
It means an engineer who has never seen this codebase can open `PROMPTS.md` to see
how each module was requested, `HARNESS_ENGINEERING.md` to see the gates every
change passed, and `AI_CODING_GUIDELINES.md` for the rules of engagement — and
then repeat the exact same loop on the next feature. We're shipping a repeatable
method, not just an app.

**Q4. How is this different from just asking AI to "build a library app"?**
That's the anti-pattern we're specifically avoiding. A single giant prompt
produces plausible-looking code with no tests, no security review, and no
documentation — and no one understands it. Here, AI generated **one module at a
time**, each from a scoped prompt, each reviewed against a checklist and covered
by tests before the next module began.

---

## B. The workflow

**Q5. Walk me through the workflow you followed.**
The loop is:

```
Use Case → Requirements → Architecture → AI Prompt →
Generate One Module → Review Code → Generate Unit Tests →
Run Validation → Improve Code → Document Best Practices
```

I wrote the use case and acceptance criteria first, designed the layered
architecture, then generated modules in dependency order — models, then the
database layer, then the service, then tests, then the UI, then the docs. Nothing
was generated until the step before it was reviewed.

**Q6. Why that order specifically?**
Dependencies flow one way. Models depend on nothing, so they came first. The
database layer depends on the model shape. The service depends on both. Tests
depend on the service's interface. The UI depends on the service. Building in that
order means every module is generated against something already reviewed and
stable — no rework from a moving foundation.

**Q7. Where does the human stay in the loop?**
At every gate. AI drafts; a human reviews against the checklist, runs the tests,
and signs off. The principle we state explicitly in the guidelines is *"AI
accelerates; the engineer is accountable."* "The AI wrote it" is never an
explanation for a defect.

---

## C. Architecture and code

**Q8. Describe the architecture.**
Four layers with one-way dependencies. Plain-dataclass **models** (`Book`,
`Loan`); a thin SQLite **database** layer that only opens the connection and
creates the schema; a **service** (`LibraryService`) that holds *all* business
rules, validation, and typed errors; and a Streamlit **frontend** that is pure
presentation. The key rule: **the UI and the tests both talk only to the
service** — never to SQL directly.

**Q9. Why put all the business rules in one service class?**
So there's a single source of truth for behaviour, and so the tests exercise
exactly the same code path the UI uses. When 25 tests pass against
`LibraryService`, that's real confidence in the running app, not a parallel
implementation that might drift.

**Q10. Why SQLite?**
It's real persistence — data survives restarts — with zero setup, and it accepts
an in-memory mode (`:memory:`) that makes tests fast and isolated. The database
layer is deliberately thin so it can be swapped for Postgres later without
touching the service or UI.

**Q11. How do you keep availability correct?**
Two ways. The service adjusts `available_copies` transactionally on every
borrow/return and refuses to borrow when none are available. And `availability_summary()`
re-derives the totals by aggregating the books table, so the tracked number can be
cross-checked against ground truth. SQLite's `UNIQUE(isbn)` and foreign keys are a
final guard.

**Q12. What happens if someone adds the same book twice?**
Adding an existing ISBN increases stock rather than creating a duplicate row.
That's an explicit business rule with a test for it.

---

## D. Testing and quality

**Q13. How is it tested?**
Twenty-five pytest unit tests, all passing, one group per acceptance criterion
(AC-1…AC-11). Each test gets a fresh in-memory database via a fixture, so tests are
isolated and the whole suite runs in well under a second. Coverage rule: **no
acceptance criterion without a test**, and every error path is tested, not just
the happy path.

**Q14. What's "harness engineering" and why does it matter?**
It's the scaffolding of gates every change must pass before it's trusted:
requirements mapping, unit tests, linting, a security check, human code review,
error/logging standards, and documentation. AI makes code cheap to produce; the
harness is what guarantees quality doesn't drop as speed goes up. It's both the
training wheels and the guardrails.

**Q15. How do you review AI-generated code?**
Treat it as a pull request from a fast but junior engineer: read it fully, verify
it matches the requirement rather than just looking plausible, check edge cases
and error paths explicitly, run lint and tests, and delete anything you can't
justify. There's a concrete checklist in `HARNESS_ENGINEERING.md`.

---

## E. Security and governance

**Q16. What security concerns did you address?**
Injection — all SQL is parameterised with `?` placeholders; string-built SQL is
rejected in review. Input validation — the service trims and validates every
user value. Safe errors — the service raises typed exceptions and the UI catches
them and shows a message instead of leaking a stack trace. Data integrity —
SQLite enforces unique ISBNs and foreign keys.

**Q17. What should engineers never trust AI with blindly?**
Secrets and credentials (never paste real keys or customer data into an unapproved
tool), security-sensitive code like auth and crypto, licensing of large verbatim
blocks, and new dependencies. Each of those needs a human with the checklist to
sign off.

**Q18. How do you handle data classification with AI tools?**
Use only team-approved tools, configured to keep code out of training data where
required. Public and internal-low code is fine to share; anything confidential or
containing customer data must not leave approved, contractually covered tools.

---

## F. AI agents

**Q19. You defined "AI agents" — what are they?**
Specialised roles, each with one narrow job and a hand-off to the next: **Code
Generator** (produces one module), **Code Review** (checks it against the
checklist), **Unit Test** (turns acceptance criteria into tests), **Security**
(injection, secrets, safe errors), and **Documentation** (keeps the docs in step).
Any role can send the work back — a failing test or a review finding returns it to
the generator with specific feedback.

**Q20. Do these have to be separate tools?**
No. They can be one assistant prompted in different modes or several tool
configs. The value is the *discipline* — each role does one thing and its output
is reviewed before the next begins — not the specific tooling.

---

## G. Training the team

**Q21. How does this train other engineers?**
It's a worked example they can replay. A new engineer reads the prompts to see how
each module was requested, the harness doc to see the gates, and the guidelines
for the rules — then runs the same loop on the next feature. The process is
documented as steps they can follow, so onboarding is "do this loop," not "absorb
tribal knowledge."

**Q22. How would you roll this out to a team that's currently "freestyle"?**
Start by observing how they use AI today and identifying the gaps — usually
missing tests, no review of AI output, and no documentation. Then introduce the
loop on one small feature as a shared reference, make the harness gates
non-negotiable in code review, and coach one role at a time. The goal is to raise
productivity *without* dropping code quality, so the gates come first.

**Q23. How do you measure success?**
Fewer defects reaching main, faster onboarding, consistent test coverage on new
work, and AI-generated changes passing review on the first pass more often. The
qualitative marker: the team moves from "we use AI sometimes" to "we use AI
predictably."

---

## H. Practical / demo questions

**Q24. How do I run it?**
From the `library-app/` folder: `pip install -r requirements.txt`, then
`pytest -q` to see the tests pass, then `streamlit run frontend/streamlit_app.py`
to open the UI. It seeds a few sample books on first run.

**Q25. What can the UI do?**
A metrics dashboard (titles, total copies, available, borrowed) and four tabs:
search the catalogue, add a book, borrow/return, and view active loans. Every
action goes through the service, so the UI is a thin, safe layer.

**Q26. What are the honest limitations?**
By design it omits authentication, roles, due dates and fines, reservations,
multi-branch inventory, and a REST layer. Those are intentional — they're the
next exercises for engineers practising the same workflow, each done requirements-
first with tests.

**Q27. What would you build next?**
A FastAPI REST layer as a second presentation surface calling the same service,
and a lint/CI config to automate the harness gates. Both would follow the same
loop: acceptance criteria and tests first, then generate, review, validate.

---

## I. Likely curveballs

**Q28. Isn't writing all these docs and tests slower than just letting AI code?**
Slower to first draft, faster over the life of the project. The docs and tests are
what let you *trust* the AI's speed — without them you pay it all back in debugging,
rework, and onboarding. The whole point is productivity *without* a quality drop.

**Q29. What if the AI produces subtly wrong code that passes your tests?**
That's exactly why review is a separate gate from testing. Tests catch what you
thought to test; review catches what you didn't — unclear logic, missing edge
cases, rules not enforced. And the tests map explicitly to written acceptance
criteria, so gaps are visible rather than accidental.

**Q30. What's the single most important idea here?**
Keep AI on a short leash: small scoped prompts, one module at a time, every change
through the same gates. Speed comes from the AI; trust comes from the harness. You
need both, and this project shows how they fit together.
