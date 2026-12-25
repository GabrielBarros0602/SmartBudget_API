"""What the report endpoints return."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import MonthRead


class CategoryTotalsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    category_id: int
    name: str
    income: Decimal
    expense: Decimal


class MonthlyReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    month: MonthRead
    income: Decimal
    expense: Decimal
    balance: Decimal = Field(description="Income minus expense, so it can be negative.")
    categories: list[CategoryTotalsRead] = Field(
        description="Only those with a transaction in the month, by name."
    )
