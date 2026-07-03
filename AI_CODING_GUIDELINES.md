# AI Coding Guidelines

How engineers on this team should use AI coding tools (GitHub Copilot, Claude,
Gemini, Cursor, and similar) in a controlled, repeatable, high-quality way.

## 1. Core principles

1. **AI accelerates; the engineer is accountable.** You own every line you
   commit, whether you typed it or an assistant produced it. "The AI wrote it" is
   never an explanation for a defect.
2. **Scope every request.** Ask AI to produce one module, one function, or one
   test file at a time — never "build the whole project." Small increments are
   reviewable; large ones hide defects.
3. **Requirements and architecture come before prompts.** Do not prompt for code
   until the use case, acceptance criteria, and the module's place in the
   architecture are written down.
4. **Review is mandatory, not optional.** Every AI-generated change goes through
   the review checklist in `HARNESS_ENGINEERING.md` before it merges.
5. **Tests are the contract.** A feature is not done until its acceptance
   criteria have passing tests.

## 2. The standard loop

```
Use Case → Requirements → Architecture → AI Prompt →
Generate One Module → Review Code → Generate Unit Tests →
Run Validation → Improve Code → Document Best Practices
```

Never skip a step. If you find yourself pasting a giant prompt, stop and break it
into modules.

## 3. Prompting rules

- Give the assistant the **context it needs**: the relevant interface, the naming
  conventions, and the acceptance criteria — not the whole codebase.
- Ask for **explicit error handling and input validation**, not just the happy
  path.
- Ask it to **explain its choices** for anything non-trivial so review is faster.
- Prefer **typed, documented** output (docstrings, type hints).
- Record reusable prompts in `PROMPTS.md` so the whole team benefits.

## 4. What AI must never be trusted with blindly

- **Secrets and credentials** — never paste real keys, tokens, customer data, or
  proprietary code into a tool not approved for it. Follow the company data
  classification policy.
- **Security-sensitive code** — auth, crypto, input handling, SQL. AI drafts are a
  starting point; a human with the security checklist signs off.
- **Licensing** — do not accept large verbatim blocks that may carry an
  incompatible licence. Prefer generated code you understand and can attribute.
- **Dependencies** — do not add a package just because the AI imported it. Vet
  every new dependency.

## 5. Review expectations for AI-generated code

Treat AI output as a **pull request from a fast but junior engineer**:

- Read it fully; do not skim.
- Verify it matches the requirement, not just "looks plausible."
- Check edge cases and error paths explicitly.
- Run the linter and the tests before you trust it.
- Delete anything you do not understand or cannot justify.

## 6. Definition of done

A change is done when: it satisfies its acceptance criteria, has passing unit
tests, passes lint and the security checklist, has been human-reviewed, and any
new patterns are documented. See `HARNESS_ENGINEERING.md` for the enforced gates.

## 7. Approved tools and data handling

Use only team-approved AI tools with settings that keep code out of training data
where required. Classify what you share: public and internal-low code is fine;
anything confidential or containing customer data must not leave approved,
contractually covered tools.
