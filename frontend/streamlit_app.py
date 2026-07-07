"""Streamlit front end for the AI-Controlled Library Management System.

The UI is a thin presentation layer: it never touches SQL directly. Every action
goes through ``LibraryService``, exactly like the tests do. That separation is
the point of the demo — the same reviewed, tested core powers both the tests and
the app.

Run with:
    streamlit run frontend/streamlit_app.py
"""

from __future__ import annotations

import os
import sys

import streamlit as st

# Allow `from backend...` when Streamlit runs this file directly.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import Database  # noqa: E402
from backend.service import LibraryError, LibraryService  # noqa: E402

st.set_page_config(page_title="Library System", page_icon="📚", layout="wide")


@st.cache_resource
def get_service() -> LibraryService:
    """One shared service/DB connection for the app session."""
    return LibraryService(Database())


svc = get_service()


def _seed_if_empty() -> None:
    if not svc.list_books():
        samples = [
            ("The Pragmatic Programmer", "Hunt & Thomas", "978-0201616224", 2),
            ("Clean Code", "Robert C. Martin", "978-0132350884", 3),
            ("Dune", "Frank Herbert", "978-0441013593", 2),
            ("Designing Data-Intensive Applications", "Martin Kleppmann", "978-1449373320", 1),
        ]
        for title, author, isbn, copies in samples:
            svc.add_book(title, author, isbn, total_copies=copies)


_seed_if_empty()

st.title("📚 AI-Controlled Library Management System")
st.caption("A demo of an AI-assisted, test-driven development workflow.")

# ---------------------------------------------------------------- metrics -- #
summary = svc.availability_summary()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Titles", summary["titles"])
c2.metric("Total copies", summary["total_copies"])
c3.metric("Available", summary["available_copies"])
c4.metric("Borrowed", summary["borrowed_copies"])

st.divider()

tab_catalog, tab_add, tab_borrow, tab_loans = st.tabs(
    ["🔎 Catalogue", "➕ Add book", "🔁 Borrow / Return", "📋 Active loans"]
)

# ---------------------------------------------------------------- catalogue -- #
with tab_catalog:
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

# ---------------------------------------------------------------- add ------- #
with tab_add:
    with st.form("add_book_form", clear_on_submit=True):
        title = st.text_input("Title")
        author = st.text_input("Author")
        isbn = st.text_input("ISBN")
        copies = st.number_input("Copies", min_value=1, value=1, step=1)
        submitted = st.form_submit_button("Add book")
        if submitted:
            try:
                book = svc.add_book(title, author, isbn, total_copies=int(copies))
                st.success(f"Added '{book.title}' — {book.available_copies} copy(ies) available.")
                st.rerun()
            except LibraryError as exc:
                st.error(str(exc))

# ---------------------------------------------------------------- borrow ---- #
with tab_borrow:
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

# ---------------------------------------------------------------- loans ----- #
with tab_loans:
    loans = svc.active_loans()
    if not loans:
        st.info("No books are currently out on loan.")
    else:
        book_titles = {b.id: b.title for b in svc.list_books()}
        st.dataframe(
            [
                {
                    "Loan ID": ln.id,
                    "Book": book_titles.get(ln.book_id, ln.book_id),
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
