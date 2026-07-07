"""Business logic for the library system.

This is the single place where the six core use cases live:
    - add_book
    - search_books
    - borrow_book
    - return_book
    - delete_book
    - availability tracking (get_book / list_books / active_loans)

Every method validates its inputs and raises a specific, typed error on failure.
The Streamlit UI and the tests both talk to this class and nothing else, which
keeps the surface area small and well covered (see HARNESS_ENGINEERING.md).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from .database import Database
from .models import Book, Loan


class LibraryError(Exception):
    """Base class for all library errors."""


class BookNotFoundError(LibraryError):
    """Raised when a book id does not exist."""


class BookUnavailableError(LibraryError):
    """Raised when trying to borrow a book with no available copies."""


class BookHasActiveLoansError(LibraryError):
    """Raised when trying to delete a book that still has copies on loan."""


class ValidationError(LibraryError):
    """Raised when user-supplied input fails validation."""


class LibraryService:
    def __init__(self, db: Optional[Database] = None):
        self.db = db or Database()

    # ------------------------------------------------------------------ #
    # Catalogue management
    # ------------------------------------------------------------------ #
    def add_book(
        self,
        title: str,
        author: str,
        isbn: str,
        total_copies: int = 1,
    ) -> Book:
        """Add a new book, or add copies to an existing ISBN."""
        title = (title or "").strip()
        author = (author or "").strip()
        isbn = (isbn or "").strip()

        if not title:
            raise ValidationError("Title is required.")
        if not author:
            raise ValidationError("Author is required.")
        if not isbn:
            raise ValidationError("ISBN is required.")
        if total_copies < 1:
            raise ValidationError("total_copies must be at least 1.")

        existing = self._find_by_isbn(isbn)
        if existing:
            # Same ISBN already catalogued: increase stock instead of duplicating.
            new_total = existing.total_copies + total_copies
            new_available = existing.available_copies + total_copies
            self.db.conn.execute(
                "UPDATE books SET total_copies = ?, available_copies = ? WHERE id = ?",
                (new_total, new_available, existing.id),
            )
            self.db.conn.commit()
            return self.get_book(existing.id)

        cur = self.db.conn.execute(
            """INSERT INTO books (title, author, isbn, total_copies, available_copies)
               VALUES (?, ?, ?, ?, ?)""",
            (title, author, isbn, total_copies, total_copies),
        )
        self.db.conn.commit()
        return self.get_book(cur.lastrowid)

    def search_books(self, query: str = "") -> List[Book]:
        """Case-insensitive search across title, author, and ISBN.

        An empty query returns the full catalogue.
        """
        query = (query or "").strip()
        if not query:
            rows = self.db.conn.execute(
                "SELECT * FROM books ORDER BY title"
            ).fetchall()
        else:
            like = f"%{query}%"
            rows = self.db.conn.execute(
                """SELECT * FROM books
                   WHERE title LIKE ? OR author LIKE ? OR isbn LIKE ?
                   ORDER BY title""",
                (like, like, like),
            ).fetchall()
        return [Book.from_row(r) for r in rows]

    def list_books(self) -> List[Book]:
        return self.search_books("")

    def get_book(self, book_id: int) -> Book:
        row = self.db.conn.execute(
            "SELECT * FROM books WHERE id = ?", (book_id,)
        ).fetchone()
        if row is None:
            raise BookNotFoundError(f"No book with id {book_id}.")
        return Book.from_row(row)

    # ------------------------------------------------------------------ #
    # Borrowing
    # ------------------------------------------------------------------ #
    def borrow_book(self, book_id: int, borrower: str) -> Loan:
        borrower = (borrower or "").strip()
        if not borrower:
            raise ValidationError("Borrower name is required.")

        book = self.get_book(book_id)  # raises BookNotFoundError
        if not book.is_available:
            raise BookUnavailableError(f"'{book.title}' has no available copies.")

        borrowed_at = datetime.now(timezone.utc).isoformat()
        cur = self.db.conn.execute(
            "INSERT INTO loans (book_id, borrower, borrowed_at) VALUES (?, ?, ?)",
            (book_id, borrower, borrowed_at),
        )
        self.db.conn.execute(
            "UPDATE books SET available_copies = available_copies - 1 WHERE id = ?",
            (book_id,),
        )
        self.db.conn.commit()
        return self._get_loan(cur.lastrowid)

    def return_book(self, book_id: int, borrower: Optional[str] = None) -> Loan:
        """Return an active loan for the given book.

        If ``borrower`` is given, the matching active loan is returned; otherwise
        the oldest active loan for the book is closed.
        """
        self.get_book(book_id)  # validates existence

        if borrower:
            row = self.db.conn.execute(
                """SELECT * FROM loans
                   WHERE book_id = ? AND borrower = ? AND returned_at IS NULL
                   ORDER BY borrowed_at LIMIT 1""",
                (book_id, borrower.strip()),
            ).fetchone()
        else:
            row = self.db.conn.execute(
                """SELECT * FROM loans
                   WHERE book_id = ? AND returned_at IS NULL
                   ORDER BY borrowed_at LIMIT 1""",
                (book_id,),
            ).fetchone()

        if row is None:
            raise LibraryError("No active loan found for this book.")

        returned_at = datetime.now(timezone.utc).isoformat()
        self.db.conn.execute(
            "UPDATE loans SET returned_at = ? WHERE id = ?",
            (returned_at, row["id"]),
        )
        self.db.conn.execute(
            "UPDATE books SET available_copies = available_copies + 1 WHERE id = ?",
            (book_id,),
        )
        self.db.conn.commit()
        return self._get_loan(row["id"])

    def delete_book(self, book_id: int) -> Book:
        """Delete a book, but only once every copy is back on the shelf.

        Deleting also deletes the book's (closed) loan history, in the same
        transaction, since nothing should reference a catalogue entry that no
        longer exists.
        """
        book = self.get_book(book_id)  # raises BookNotFoundError
        on_loan = book.total_copies - book.available_copies
        if on_loan > 0:
            raise BookHasActiveLoansError(
                f"Cannot delete '{book.title}': {on_loan} of {book.total_copies} "
                f"copies are still on loan."
            )

        try:
            self.db.conn.execute("DELETE FROM loans WHERE book_id = ?", (book_id,))
            self.db.conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            self.db.conn.commit()
        except Exception:
            self.db.conn.rollback()
            raise
        return book

    # ------------------------------------------------------------------ #
    # Availability tracking
    # ------------------------------------------------------------------ #
    def active_loans(self) -> List[Loan]:
        rows = self.db.conn.execute(
            "SELECT * FROM loans WHERE returned_at IS NULL ORDER BY borrowed_at"
        ).fetchall()
        return [Loan.from_row(r) for r in rows]

    def availability_summary(self) -> dict:
        row = self.db.conn.execute(
            """SELECT
                 COUNT(*)                         AS titles,
                 COALESCE(SUM(total_copies), 0)   AS total_copies,
                 COALESCE(SUM(available_copies),0) AS available_copies
               FROM books"""
        ).fetchone()
        total = row["total_copies"]
        available = row["available_copies"]
        return {
            "titles": row["titles"],
            "total_copies": total,
            "available_copies": available,
            "borrowed_copies": total - available,
        }

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #
    def _find_by_isbn(self, isbn: str) -> Optional[Book]:
        row = self.db.conn.execute(
            "SELECT * FROM books WHERE isbn = ?", (isbn,)
        ).fetchone()
        return Book.from_row(row) if row else None

    def _get_loan(self, loan_id: int) -> Loan:
        row = self.db.conn.execute(
            "SELECT * FROM loans WHERE id = ?", (loan_id,)
        ).fetchone()
        return Loan.from_row(row)
