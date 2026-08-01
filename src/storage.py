"""
In-memory expense store with JSON file persistence.

Every mutating operation (add, delete) immediately writes to disk so that
data survives a process restart without needing a database.
"""

import json
import os
from datetime import date
from typing import Optional
from uuid import UUID

from src.models import Expense

# ---------------------------------------------------------------------------
# Runtime store
# ---------------------------------------------------------------------------

_expenses: list[Expense] = []

# Path for the persistence file (relative to wherever the process is started).
_DATA_FILE = "expenses.json"


# ---------------------------------------------------------------------------
# Disk I/O helpers
# ---------------------------------------------------------------------------


def load_from_disk() -> None:
    """Populate the in-memory store from the JSON file if it exists."""
    global _expenses
    if not os.path.exists(_DATA_FILE):
        _expenses = []
        return
    try:
        with open(_DATA_FILE, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        _expenses = [Expense.model_validate(item) for item in raw]
    except (json.JSONDecodeError, ValueError):
        # If the file is corrupt, start with an empty store rather than crash.
        _expenses = []


def save_to_disk() -> None:
    """Serialise the in-memory store to the JSON file."""
    with open(_DATA_FILE, "w", encoding="utf-8") as fh:
        json.dump(
            [
                expense.model_dump(mode="json")  # mode="json" converts date -> str, UUID -> str
                for expense in _expenses
            ],
            fh,
            indent=2,
            ensure_ascii=False,
        )


# ---------------------------------------------------------------------------
# CRUD operations
# ---------------------------------------------------------------------------


def add_expense(expense: Expense) -> Expense:
    """Append a new expense and persist immediately."""
    _expenses.append(expense)
    save_to_disk()
    return expense


def list_expenses(category: Optional[str] = None) -> list[Expense]:
    """Return all expenses, optionally filtered by category (case-insensitive)."""
    if category is None:
        return list(_expenses)
    return [e for e in _expenses if e.category.lower() == category.lower()]


def get_total(category: Optional[str] = None) -> float:
    """Return the sum of expense amounts, optionally scoped to a category."""
    return sum(e.amount for e in list_expenses(category))


def delete_expense(expense_id: UUID) -> bool:
    """
    Remove an expense by id.

    Returns True if the expense was found and deleted, False otherwise.
    """
    global _expenses
    before = len(_expenses)
    _expenses = [e for e in _expenses if e.id != expense_id]
    if len(_expenses) == before:
        return False
    save_to_disk()
    return True


def reset_store() -> None:
    """
    Reset the in-memory store to an empty list without touching the disk file.

    Used exclusively in tests to provide a clean slate before each test case.
    """
    global _expenses
    _expenses = []
