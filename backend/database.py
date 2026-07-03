"""Thin SQLite persistence layer.

Kept deliberately small: it only knows how to open a connection and create the
schema. All business rules live in ``service.py`` so that the data layer stays
easy to swap (e.g. for Postgres) and easy to test with an in-memory database
(``Database(":memory:")``).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Union

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "library.db"


class Database:
    def __init__(self, path: Union[str, Path] = DEFAULT_DB_PATH):
        self.path = str(path)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._create_schema()

    def _create_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                title           TEXT    NOT NULL,
                author          TEXT    NOT NULL,
                isbn            TEXT    NOT NULL UNIQUE,
                total_copies    INTEGER NOT NULL DEFAULT 1,
                available_copies INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS loans (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id     INTEGER NOT NULL,
                borrower    TEXT    NOT NULL,
                borrowed_at TEXT    NOT NULL,
                returned_at TEXT,
                FOREIGN KEY (book_id) REFERENCES books (id)
            );
            """
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
