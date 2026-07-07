"""Unit tests for LibraryService.

Coverage maps 1:1 to the acceptance criteria in PROJECT_REQUIREMENTS.md:
add, search, borrow, return, availability tracking, plus the error paths.
"""

import pytest

from backend.service import (
    BookHasActiveLoansError,
    BookNotFoundError,
    BookUnavailableError,
    ValidationError,
)


# ---------------------------------------------------------------- add ---- #
def test_add_book_returns_book_with_id(service):
    book = service.add_book("Dune", "Frank Herbert", "978-0441013593", total_copies=2)
    assert book.id is not None
    assert book.title == "Dune"
    assert book.total_copies == 2
    assert book.available_copies == 2
    assert book.is_available


def test_add_book_trims_whitespace(service):
    book = service.add_book("  Dune  ", "  Herbert ", "  isbn1  ")
    assert book.title == "Dune"
    assert book.author == "Herbert"
    assert book.isbn == "isbn1"


def test_add_same_isbn_increases_stock(service):
    service.add_book("Dune", "Herbert", "isbn1", total_copies=1)
    book = service.add_book("Dune", "Herbert", "isbn1", total_copies=3)
    assert book.total_copies == 4
    assert book.available_copies == 4
    assert len(service.list_books()) == 1  # not duplicated


@pytest.mark.parametrize(
    "title,author,isbn,copies",
    [
        ("", "A", "i", 1),
        ("T", "", "i", 1),
        ("T", "A", "", 1),
        ("T", "A", "i", 0),
    ],
)
def test_add_book_validation(service, title, author, isbn, copies):
    with pytest.raises(ValidationError):
        service.add_book(title, author, isbn, total_copies=copies)


# ------------------------------------------------------------- search ---- #
def test_search_by_title_author_isbn(service):
    service.add_book("Dune", "Frank Herbert", "isbn-dune")
    service.add_book("Neuromancer", "William Gibson", "isbn-neuro")

    assert len(service.search_books("dune")) == 1
    assert len(service.search_books("gibson")) == 1
    assert len(service.search_books("isbn-neuro")) == 1
    assert service.search_books("dune")[0].title == "Dune"


def test_empty_search_returns_all(service):
    service.add_book("Dune", "Herbert", "i1")
    service.add_book("Neuromancer", "Gibson", "i2")
    assert len(service.search_books("")) == 2


def test_search_no_match_returns_empty(service):
    service.add_book("Dune", "Herbert", "i1")
    assert service.search_books("nonexistent") == []


# ------------------------------------------------------------- borrow ---- #
def test_borrow_decrements_availability(service):
    book = service.add_book("Dune", "Herbert", "i1", total_copies=2)
    loan = service.borrow_book(book.id, "alice")
    assert loan.is_active
    assert loan.borrower == "alice"
    assert service.get_book(book.id).available_copies == 1


def test_borrow_until_unavailable(service):
    book = service.add_book("Dune", "Herbert", "i1", total_copies=1)
    service.borrow_book(book.id, "alice")
    with pytest.raises(BookUnavailableError):
        service.borrow_book(book.id, "bob")


def test_borrow_missing_book_raises(service):
    with pytest.raises(BookNotFoundError):
        service.borrow_book(999, "alice")


def test_borrow_requires_borrower(service):
    book = service.add_book("Dune", "Herbert", "i1")
    with pytest.raises(ValidationError):
        service.borrow_book(book.id, "  ")


# ------------------------------------------------------------- return ---- #
def test_return_restores_availability(service):
    book = service.add_book("Dune", "Herbert", "i1", total_copies=1)
    service.borrow_book(book.id, "alice")
    loan = service.return_book(book.id, "alice")
    assert not loan.is_active
    assert loan.returned_at is not None
    assert service.get_book(book.id).available_copies == 1


def test_return_without_borrower_closes_oldest(service):
    book = service.add_book("Dune", "Herbert", "i1", total_copies=2)
    service.borrow_book(book.id, "alice")
    service.borrow_book(book.id, "bob")
    service.return_book(book.id)
    assert service.get_book(book.id).available_copies == 1
    assert len(service.active_loans()) == 1


def test_return_with_no_active_loan_raises(service):
    book = service.add_book("Dune", "Herbert", "i1")
    with pytest.raises(Exception):
        service.return_book(book.id)


# ------------------------------------------------------------- delete ---- #
def test_delete_book_removes_fully_available_book(service):
    book = service.add_book("Dune", "Herbert", "i1", total_copies=2)
    deleted = service.delete_book(book.id)
    assert deleted.id == book.id
    with pytest.raises(BookNotFoundError):
        service.get_book(book.id)
    assert service.list_books() == []


def test_delete_book_removes_closed_loan_history(service):
    book = service.add_book("Dune", "Herbert", "i1", total_copies=1)
    service.borrow_book(book.id, "alice")
    service.return_book(book.id, "alice")  # closed loan row remains, available == total again
    service.delete_book(book.id)  # must not raise despite the closed loan row referencing it
    with pytest.raises(BookNotFoundError):
        service.get_book(book.id)


def test_delete_missing_book_raises_not_found(service):
    with pytest.raises(BookNotFoundError):
        service.delete_book(999)


@pytest.mark.parametrize("total_copies,borrow_count", [(2, 1), (1, 1)])
def test_delete_book_blocked_by_active_loans(service, total_copies, borrow_count):
    book = service.add_book("Dune", "Herbert", "i1", total_copies=total_copies)
    for i in range(borrow_count):
        service.borrow_book(book.id, f"borrower{i}")

    with pytest.raises(BookHasActiveLoansError) as exc_info:
        service.delete_book(book.id)
    assert f"{borrow_count} of {total_copies}" in str(exc_info.value)


def test_delete_book_failed_attempt_leaves_book_unchanged(service):
    book = service.add_book("Dune", "Herbert", "i1", total_copies=2)
    service.borrow_book(book.id, "alice")
    before = service.get_book(book.id)

    with pytest.raises(BookHasActiveLoansError):
        service.delete_book(book.id)

    after = service.get_book(book.id)
    assert after == before


# ------------------------------------------------------- availability ---- #
def test_active_loans_tracking(service):
    b1 = service.add_book("Dune", "Herbert", "i1")
    b2 = service.add_book("Neuromancer", "Gibson", "i2")
    service.borrow_book(b1.id, "alice")
    service.borrow_book(b2.id, "bob")
    assert len(service.active_loans()) == 2
    service.return_book(b1.id, "alice")
    assert len(service.active_loans()) == 1


def test_availability_summary(service):
    service.add_book("Dune", "Herbert", "i1", total_copies=3)
    service.add_book("Neuromancer", "Gibson", "i2", total_copies=2)
    service.borrow_book(1, "alice")

    summary = service.availability_summary()
    assert summary["titles"] == 2
    assert summary["total_copies"] == 5
    assert summary["available_copies"] == 4
    assert summary["borrowed_copies"] == 1
