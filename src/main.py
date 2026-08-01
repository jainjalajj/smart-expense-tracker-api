"""
FastAPI application — Smart Expense Tracker API.

Route registration order matters:
  GET /expenses/total  must be registered BEFORE  GET /expenses/{id}
so that FastAPI does not try to parse the literal string "total" as a UUID.
"""

from contextlib import asynccontextmanager
from typing import Optional
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Query, status

import src.storage as storage
from src.models import Expense, ExpenseCreate


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load persisted expenses from disk on startup."""
    storage.load_from_disk()
    yield


app = FastAPI(
    title="Smart Expense Tracker",
    description="REST API to manage personal expenses (take-home assignment).",
    version="1.0.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.post(
    "/expenses",
    response_model=Expense,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new expense",
)
def create_expense(payload: ExpenseCreate) -> Expense:
    """
    Add a new expense.

    - **title**: non-empty string
    - **amount**: float, must be > 0
    - **category**: non-empty string
    - **date**: ISO 8601 date string (e.g. "2026-08-01")
    """
    expense = Expense(id=uuid4(), **payload.model_dump())
    return storage.add_expense(expense)


@app.get(
    "/expenses/total",
    summary="Get total expense amount",
)
def get_total(
    category: Optional[str] = Query(
        default=None, description="Scope the total to this category"
    ),
) -> dict:
    """
    Return the total sum of all expenses.

    Supply `?category=<name>` to restrict the sum to a single category.
    An unknown category returns a total of 0.0 — it is not an error.
    """
    total = storage.get_total(category)
    result: dict = {"total": total}
    if category is not None:
        result["category"] = category
    return result


@app.get(
    "/expenses",
    response_model=list[Expense],
    summary="List all expenses",
)
def list_expenses(
    category: Optional[str] = Query(
        default=None, description="Filter results to this category"
    ),
) -> list[Expense]:
    """
    Return all expenses.

    Supply `?category=<name>` to filter by category (case-insensitive).
    Returns an empty list — not a 404 — when no expenses match.
    """
    return storage.list_expenses(category)


@app.delete(
    "/expenses/{expense_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an expense",
)
def delete_expense(expense_id: UUID) -> None:
    """
    Delete an expense by its UUID.

    Returns **204 No Content** on success.
    Returns **404 Not Found** if no expense with that id exists.
    """
    deleted = storage.delete_expense(expense_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Expense with id '{expense_id}' not found.",
        )
