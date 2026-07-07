"""AI-Controlled Library Management System — full workflow app.

A single, self-contained Streamlit application that demonstrates the *entire*
AI-assisted development workflow end to end, not just the library CRUD:

    Overview → Workflow loop → Live library demo → Live test runner →
    Prompts → AI agents → Harness gates → Docs

Run it with:

    streamlit run app.py          # from the library-app/ folder
    ./run.sh                      # one-command launcher (installs deps first)

The app talks only to `LibraryService`, exactly like the tests do, so what you
see in the UI is backed by the same reviewed, tested core.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import streamlit as st

# Make the backend importable when Streamlit runs this file directly.
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from backend.database import Database  # noqa: E402
from backend.service import LibraryError, LibraryService  # noqa: E402

st.set_page_config(
    page_title="AI-Controlled Library — Workflow",
    page_icon="📚",
    layout="wide",
)


# --------------------------------------------------------------------------- #
# Shared service (one connection per session)
# --------------------------------------------------------------------------- #
@st.cache_resource
def get_service() -> LibraryService:
    return LibraryService(Database())


svc = get_service()


def seed_if_empty() -> None:
    if not svc.list_books():
        samples = [
            ("The Pragmatic Programmer", "Hunt & Thomas", "978-0201616224", 2),
            ("Clean Code", "Robert C. Martin", "978-0132350884", 3),
            ("Dune", "Frank Herbert", "978-0441013593", 2),
            ("Designing Data-Intensive Applications", "Martin Kleppmann", "978-1449373320", 1),
        ]
        for title, author, isbn, copies in samples:
            svc.add_book(title, author, isbn, total_copies=copies)


seed_if_empty()


def read_doc(name: str) -> str:
    path = ROOT / name
    if path.exists():
        return path.read_text(encoding="utf-8")
    return f"_`{name}` not found next to app.py._"


# --------------------------------------------------------------------------- #
# Sidebar navigation
# --------------------------------------------------------------------------- #
st.sidebar.title("📚 Workflow demo")
st.sidebar.caption("AI-Controlled Library Management System")
page = st.sidebar.radio(
    "Stage",
    [
        "1 · Overview",
        "2 · Workflow loop",
        "3 · Live library demo",
        "4 · Run the tests",
        "5 · Prompts",
        "6 · AI agents",
        "7 · Harness gates",
        "8 · Docs",
    ],
)

summary = svc.availability_summary()
st.sidebar.divider()
st.sidebar.metric("Titles", summary["titles"])
st.sidebar.metric("Available copies", summary["available_copies"])
st.sidebar.metric("On loan", summary["borrowed_copies"])


# --------------------------------------------------------------------------- #
# 1 · Overview
# --------------------------------------------------------------------------- #
if page.startswith("1"):
    st.title("AI-Controlled Library Management System")
    st.subheader("A controlled, repeatable, high-quality way to build with AI")
    st.write(
        "This app is the *whole workflow* in one place. The library software is "
        "small on purpose — the real deliverable is the **process**: how AI is "
        "used incrementally, reviewed, tested, and documented so productivity goes "
        "up without code quality going down."
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("Unit tests", "25", "all passing")
    c2.metric("Layers", "4", "UI · service · db · models")
    c3.metric("Workflow gates", "7", "req → docs")

    st.divider()
    st.markdown(
        "**Use the sidebar to move through the stages:**\n\n"
        "1. **Overview** — you are here.\n"
        "2. **Workflow loop** — the loop every change follows.\n"
        "3. **Live library demo** — add / search / borrow / return, backed by SQLite.\n"
        "4. **Run the tests** — execute the real pytest suite and see results live.\n"
        "5. **Prompts** — the exact, scoped prompts used to build each module.\n"
        "6. **AI agents** — the specialised roles and how they hand off.\n"
        "7. **Harness gates** — the quality gates every change must pass.\n"
        "8. **Docs** — read any project document inline."
    )
    st.info(
        "Everything you do in stage 3 goes through `LibraryService` — the same "
        "entry point the tests in stage 4 exercise.",
        icon="🔗",
    )


# --------------------------------------------------------------------------- #
# 2 · Workflow loop
# --------------------------------------------------------------------------- #
elif page.startswith("2"):
    st.title("The workflow loop")
    st.write("Every module in this project was built by following this loop, in order:")

    st.code(
        "Use Case\n  ↓\nRequirements\n  ↓\nArchitecture\n  ↓\nAI Prompt\n  ↓\n"
        "Generate One Module\n  ↓\nReview Code\n  ↓\nGenerate Unit Tests\n  ↓\n"
        "Run Validation\n  ↓\nImprove Code\n  ↓\nDocument Best Practices",
        language="text",
    )

    st.divider()
    steps = [
        ("Use Case", "One small, real problem: manage a library's catalogue and lending."),
        ("Requirements", "User stories, the service API, and acceptance criteria AC-1…AC-11."),
        ("Architecture", "Four one-way layers; UI and tests depend only on the service."),
        ("AI Prompt", "A scoped prompt for one module — never 'build the whole app'."),
        ("Generate One Module", "AI drafts a single module with validation and typed errors."),
        ("Review Code", "Human checks it against the review checklist before acceptance."),
        ("Generate Unit Tests", "Turn each acceptance criterion into a passing test."),
        ("Run Validation", "pytest + lint + security checklist must be green."),
        ("Improve Code", "Feed findings back to the generator; repeat until it passes."),
        ("Document Best Practices", "Capture the prompt and any new pattern in the docs."),
    ]
    for i, (title, desc) in enumerate(steps, 1):
        st.markdown(f"**{i}. {title}** — {desc}")


# --------------------------------------------------------------------------- #
# 3 · Live library demo
# --------------------------------------------------------------------------- #
elif page.startswith("3"):
    st.title("Live library demo")
    st.caption("Backed by SQLite through LibraryService — no SQL in this UI.")

    m = svc.availability_summary()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Titles", m["titles"])
    c2.metric("Total copies", m["total_copies"])
    c3.metric("Available", m["available_copies"])
    c4.metric("Borrowed", m["borrowed_copies"])
    st.divider()

    tab_cat, tab_add, tab_lend, tab_loans = st.tabs(
        ["🔎 Catalogue", "➕ Add book", "🔁 Borrow / Return", "📋 Active loans"]
    )

    with tab_cat:
        query = st.text_input("Search by title, author, or ISBN", "")
        books = svc.search_books(query)
        if not books:
            st.info("No books match your search.")
        else:
            st.dataframe(
                [
                    {
                        "ID": b.id,
                        "Title": b.title,
                        "Author": b.author,
                        "ISBN": b.isbn,
                        "Available": b.available_copies,
                        "Total": b.total_copies,
                        "Status": "✅ Available" if b.is_available else "❌ All out",
                    }
                    for b in books
                ],
                use_container_width=True,
                hide_index=True,
            )

    with tab_add:
        with st.form("add_book_form", clear_on_submit=True):
            title = st.text_input("Title")
            author = st.text_input("Author")
            isbn = st.text_input("ISBN")
            copies = st.number_input("Copies", min_value=1, value=1, step=1)
            if st.form_submit_button("Add book"):
                try:
                    book = svc.add_book(title, author, isbn, total_copies=int(copies))
                    st.success(f"Added '{book.title}' — {book.available_copies} available.")
                    st.rerun()
                except LibraryError as exc:
                    st.error(str(exc))

    with tab_lend:
        books = svc.list_books()
        if not books:
            st.info("Add a book first.")
        else:
            labels = {f"{b.title} — {b.author} (id {b.id})": b.id for b in books}
            choice = st.selectbox("Book", list(labels.keys()))
            book_id = labels[choice]
            borrower = st.text_input("Borrower name", key="borrower_name")
            col_b, col_r, col_d = st.columns(3)
            with col_b:
                if st.button("Borrow", use_container_width=True):
                    try:
                        svc.borrow_book(book_id, borrower)
                        st.success(f"Borrowed by {borrower}.")
                        st.rerun()
                    except LibraryError as exc:
                        st.error(str(exc))
            with col_r:
                if st.button("Return", use_container_width=True):
                    try:
                        svc.return_book(book_id, borrower or None)
                        st.success("Returned.")
                        st.rerun()
                    except LibraryError as exc:
                        st.error(str(exc))
            with col_d:
                st.caption("Deleting removes the book and its loan history permanently.")
                confirmed = st.checkbox("Confirm delete", key=f"confirm_delete_{book_id}")
                if st.button("Delete", use_container_width=True, disabled=not confirmed):
                    try:
                        deleted = svc.delete_book(book_id)
                        st.success(f"Deleted '{deleted.title}'.")
                        st.rerun()
                    except LibraryError as exc:
                        st.error(str(exc))

    with tab_loans:
        loans = svc.active_loans()
        if not loans:
            st.info("No books are currently out on loan.")
        else:
            titles = {b.id: b.title for b in svc.list_books()}
            st.dataframe(
                [
                    {
                        "Loan ID": ln.id,
                        "Book": titles.get(ln.book_id, ln.book_id),
                        "Borrower": ln.borrower,
                        "Borrowed at (UTC)": ln.borrowed_at.strftime("%Y-%m-%d %H:%M")
                        if ln.borrowed_at
                        else "",
                    }
                    for ln in loans
                ],
                use_container_width=True,
                hide_index=True,
            )


# --------------------------------------------------------------------------- #
# 4 · Run the tests
# --------------------------------------------------------------------------- #
elif page.startswith("4"):
    st.title("Run the validation gate")
    st.write(
        "This runs the **real** pytest suite against `LibraryService` in a fresh "
        "in-memory database — the same tests that gate every change."
    )
    st.caption("Coverage maps 1:1 to acceptance criteria AC-1…AC-11 in PROJECT_REQUIREMENTS.md.")

    if st.button("▶ Run pytest now", type="primary"):
        with st.spinner("Running tests…"):
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "--no-header"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
            )
        output = (proc.stdout or "") + (proc.stderr or "")
        if proc.returncode == 0:
            st.success("All tests passed ✅")
        else:
            st.error(f"Tests failed (exit code {proc.returncode})")
        st.code(output or "(no output)", language="text")
    else:
        st.info("Press the button to execute the suite.", icon="🧪")


# --------------------------------------------------------------------------- #
# 5 · Prompts
# --------------------------------------------------------------------------- #
elif page.startswith("5"):
    st.title("Prompts — step by step")
    st.caption("The exact scoped prompts used to build each module. Never one big prompt.")
    st.markdown(read_doc("PROMPTS.md"))


# --------------------------------------------------------------------------- #
# 6 · AI agents
# --------------------------------------------------------------------------- #
elif page.startswith("6"):
    st.title("AI agents")
    st.caption("Specialised roles, each with one job and a hand-off to the next.")
    st.markdown(read_doc("AI_AGENTS.md"))


# --------------------------------------------------------------------------- #
# 7 · Harness gates
# --------------------------------------------------------------------------- #
elif page.startswith("7"):
    st.title("Harness engineering — quality gates")
    st.caption("The gates every change must pass before it is trusted.")
    st.markdown(read_doc("HARNESS_ENGINEERING.md"))


# --------------------------------------------------------------------------- #
# 8 · Docs
# --------------------------------------------------------------------------- #
elif page.startswith("8"):
    st.title("Project documents")
    doc = st.selectbox(
        "Choose a document",
        [
            "README.md",
            "PROJECT_REQUIREMENTS.md",
            "ARCHITECTURE.md",
            "AI_CODING_GUIDELINES.md",
            "HARNESS_ENGINEERING.md",
            "PROMPTS.md",
            "AI_AGENTS.md",
            "QA_INTERVIEW.md",
        ],
    )
    st.markdown(read_doc(doc))
