"""What the transaction endpoints accept and return."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import MISSING, BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.common import NO_NULL_BYTE, Amount, Day, RowId

Kind = Literal["income", "expense"]
Description = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=255, pattern=NO_NULL_BYTE),
]


class TransactionCreate(BaseModel):
    category_id: RowId
    kind: Kind
    amount: Amount
    occurred_on: Day = Field(description="Today at the latest, in São Paulo.")
    description: Description | None = None


class TransactionUpdate(BaseModel):
    """Only what is sent changes."""

    # Sending null is not the same as not sending: it is refused, except for the
    # description, which it clears.
    category_id: RowId | MISSING = MISSING
    kind: Kind | MISSING = MISSING
    amount: Amount | MISSING = MISSING
    occurred_on: Day | MISSING = Field(
        default=MISSING, description="Today at the latest, in São Paulo."
    )
    description: Description | MISSING | None = MISSING


class TransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category_id: int
    kind: Kind
    amount: Decimal
    occurred_on: date
    description: str | None
