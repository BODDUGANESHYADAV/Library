"""Domain models for the library system.

These are plain dataclasses with no persistence logic, so they are trivial to
unit-test and to reason about. Persistence lives in ``database.py`` and business
rules live in ``service.py`` (see ARCHITECTURE.md for the layering rationale).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class Book:
    """A book catalogue entry.

    ``total_copies`` is how many copies the library owns; ``available_copies``
    is how many are currently on the shelf (not borrowed).
    """

    id: Optional[int]
    title: str
    author: str
    isbn: str
    total_copies: int = 1
    available_copies: int = 1

    @property
    def is_available(self) -> bool:
        return self.available_copies > 0

    @classmethod
    def from_row(cls, row) -> "Book":
        """Build a Book from a sqlite3.Row (or any mapping-like row)."""
        return cls(
            id=row["id"],
            title=row["title"],
            author=row["author"],
            isbn=row["isbn"],
            total_copies=row["total_copies"],
            available_copies=row["available_copies"],
        )


@dataclass
class Loan:
    """A record that a borrower currently holds (or held) a copy of a book."""

    id: Optional[int]
    book_id: int
    borrower: str
    borrowed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    returned_at: Optional[datetime] = None

    @property
    def is_active(self) -> bool:
        return self.returned_at is None

    @classmethod
    def from_row(cls, row) -> "Loan":
        def _parse(value):
            if not value:
                return None
            return datetime.fromisoformat(value)

        return cls(
            id=row["id"],
            book_id=row["book_id"],
            borrower=row["borrower"],
            borrowed_at=_parse(row["borrowed_at"]),
            returned_at=_parse(row["returned_at"]),
        )
