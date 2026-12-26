"""What the budget endpoints accept and return."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import Amount, Month, MonthRead, RowId


class BudgetCreate(BaseModel):
    category_id: RowId
    month: Month
    limit_amount: Amount


class BudgetUpdate(BaseModel):
    # A budget of another category or month is another budget.
    limit_amount: Amount


class BudgetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category_id: int
    month: MonthRead
    limit_amount: Decimal
    spent: Decimal = Field(description="The month's expenses in the category.")
    status: Literal["ok", "warning", "reached"] = Field(
        description="`warning` from 80% of the limit, `reached` from 100%."
    )
