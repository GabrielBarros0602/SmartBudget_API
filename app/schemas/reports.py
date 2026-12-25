"""What the report endpoints return."""

from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer


def _year_and_month(first_day: date) -> str:
    return first_day.isoformat()[:7]


class CategoryTotalsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    category_id: int
    name: str
    income: Decimal
    expense: Decimal


class MonthlyReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    month: Annotated[date, PlainSerializer(_year_and_month)]
    income: Decimal
    expense: Decimal
    balance: Decimal = Field(description="Income minus expense, so it can be negative.")
    categories: list[CategoryTotalsRead] = Field(
        description="Only those with a transaction in the month, by name."
    )
