"""Shared pytest fixtures.

Every test gets a fresh in-memory SQLite database, so tests are isolated,
fast, and leave no files behind.
"""

import os
import sys

import pytest

# Make the project root importable when running `pytest` from anywhere.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import Database  # noqa: E402
from backend.service import LibraryService  # noqa: E402


@pytest.fixture
def service():
    db = Database(":memory:")
    svc = LibraryService(db)
    yield svc
    db.close()
