"""
Pydantic schemas for the Smart Expense Tracker API.
"""

from datetime import date
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, field_serializer, field_validator


class ExpenseCreate(BaseModel):
    """Schema for creating a new expense (no id — server assigns it)."""

    title: Annotated[str, Field(min_length=1, description="Short description of the expense")]
    amount: Annotated[float, Field(description="Monetary value of the expense (must be > 0)")]
    category: Annotated[str, Field(min_length=1, description="Expense category (e.g. Food, Travel)")]
    date: Annotated[date, Field(description="Date of the expense in ISO 8601 format (YYYY-MM-DD)")]

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("amount must be greater than 0")
        return v

    @field_validator("title", "category")
    @classmethod
    def string_must_not_be_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("field must not be blank or whitespace-only")
        return v

    @field_serializer("date")
    def serialise_date(self, v: date) -> str:
        """Serialise date to ISO 8601 string in JSON responses."""
        return v.isoformat()


class Expense(ExpenseCreate):
    """Full expense record as stored and returned by the API (includes server-assigned id)."""

    id: Annotated[UUID, Field(description="Server-assigned UUID4 identifier")]
