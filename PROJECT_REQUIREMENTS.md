# Project Requirements

## 1. Use case

A small library needs to manage its book catalogue and lending. Staff can add
books, search the catalogue, lend a copy to a borrower, and take it back. At any
moment the system must accurately report how many copies of each title are
available.

The system is intentionally small so that the **engineering process** around it —
requirements, architecture, incremental AI-assisted coding, review, testing, and
validation — is the focus rather than feature breadth.

## 2. Actors

- **Librarian / staff** — adds books, searches, lends and receives returns.
- **Borrower** — the person a copy is lent to (represented only by a name in this
  demo; no separate login).

## 3. User stories

1. As a librarian, I can **add a book** with a title, author, ISBN, and number of
   copies, so it appears in the catalogue.
2. As a librarian, I can **search** by title, author, or ISBN so I can find a book
   quickly.
3. As a librarian, I can **borrow** (lend out) an available copy to a named
   borrower, which reduces the available count by one.
4. As a librarian, I can **return** a borrowed copy, which increases the available
   count by one and closes the loan.
5. As a librarian, I can **see availability** — per title and in aggregate — and a
   list of every copy currently on loan.
6. As a librarian, I can **delete a book** from the catalogue once every copy has
   been returned, so retired or erroneous entries don't clutter the system.

## 4. Business rules

- A book is identified in the catalogue by a unique **ISBN**. Adding an existing
  ISBN increases stock rather than creating a duplicate entry.
- `available_copies` can never exceed `total_copies` or drop below zero.
- Borrowing is only allowed when `available_copies > 0`.
- Returning is only allowed when there is an active (not-yet-returned) loan for
  that book.
- All text inputs are trimmed; empty title, author, ISBN, or borrower is rejected.
- `total_copies` must be at least 1.
- A book can be deleted only when `total_copies == available_copies` (no copy
  currently on loan). Deleting a book also deletes its historical loan records,
  in the same transaction, since nothing should reference a catalogue entry that
  no longer exists.

## 5. Service API (the contract the UI and tests depend on)

`LibraryService` is the public interface. Everything else is an implementation
detail.

| Method | Inputs | Returns | Errors |
|--------|--------|---------|--------|
| `add_book(title, author, isbn, total_copies=1)` | strings + int | `Book` | `ValidationError` |
| `search_books(query="")` | string | `list[Book]` | — (empty query returns all) |
| `list_books()` | — | `list[Book]` | — |
| `get_book(book_id)` | int | `Book` | `BookNotFoundError` |
| `borrow_book(book_id, borrower)` | int + string | `Loan` | `BookNotFoundError`, `BookUnavailableError`, `ValidationError` |
| `return_book(book_id, borrower=None)` | int + string | `Loan` | `BookNotFoundError`, `LibraryError` |
| `delete_book(book_id)` | int | `Book` (the deleted book's data) | `BookNotFoundError`, `BookHasActiveLoansError` |
| `active_loans()` | — | `list[Loan]` | — |
| `availability_summary()` | — | `dict` | — |

## 6. Acceptance criteria

Each criterion maps to a test in `tests/test_library_service.py`.

- **AC-1** Adding a book returns it with a generated `id` and matching available
  copies.
- **AC-2** Adding the same ISBN twice increases stock and does not duplicate the
  catalogue entry.
- **AC-3** Empty title / author / ISBN, or `total_copies < 1`, raises
  `ValidationError`.
- **AC-4** Search matches title, author, or ISBN case-insensitively; empty query
  returns all; no match returns an empty list.
- **AC-5** Borrowing decrements availability and records an active loan.
- **AC-6** Borrowing with no copies left raises `BookUnavailableError`.
- **AC-7** Borrowing a non-existent book raises `BookNotFoundError`; empty
  borrower raises `ValidationError`.
- **AC-8** Returning restores availability and closes the loan; returning with no
  active loan raises an error.
- **AC-9** `active_loans()` and `availability_summary()` accurately reflect state
  after a sequence of borrows and returns.
- **AC-10** Deleting a book with no active loans removes the book and all of its
  (closed) loan history in one atomic operation.
- **AC-11** Deleting a book with any copy currently on loan raises
  `BookHasActiveLoansError` naming how many copies are out, and leaves the book
  record unchanged; deleting a non-existent book raises `BookNotFoundError`.

## 7. Out of scope (intentionally)

Authentication, roles/permissions, due dates and fines, reservations, multi-branch
inventory, and a REST/HTTP layer. These are natural next exercises for engineers
practising the same workflow.
