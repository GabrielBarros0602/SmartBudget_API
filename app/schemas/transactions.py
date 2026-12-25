"""What the transaction endpoints accept and return."""

import re
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    MISSING,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    WithJsonSchema,
)

from app.schemas.common import NO_NULL_BYTE, Month, PageQuery, RowId

_AMOUNT = r"[0-9]{1,10}(\.[0-9]{1,2})?"


def _exact_amount(value: object) -> Decimal:
    # Text only: a JSON number has been through a float before it gets here.
    if not isinstance(value, str) or not re.fullmatch(_AMOUNT, value):
        raise ValueError('an amount is text with at most 10 digits and 2 decimals, like "10.50"')
    # Always two places, so that creating answers what reading will.
    return Decimal(value).quantize(Decimal("0.01"))


Amount = Annotated[
    Decimal,
    BeforeValidator(_exact_amount),
    Field(gt=0),
    WithJsonSchema({"type": "string", "pattern": f"^{_AMOUNT}$", "examples": ["10.50"]}),
]
Kind = Literal["income", "expense"]
Description = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=255, pattern=NO_NULL_BYTE),
]


class TransactionQuery(PageQuery):
    month: Month | None = None


class TransactionCreate(BaseModel):
    category_id: RowId
    kind: Kind
    amount: Amount
    occurred_on: date = Field(description="Today at the latest, in São Paulo.")
    description: Description | None = None


class TransactionUpdate(BaseModel):
    """Only what is sent changes."""

    # Sending null is not the same as not sending: it is refused, except for the
    # description, which it clears.
    category_id: RowId | MISSING = MISSING
    kind: Kind | MISSING = MISSING
    amount: Amount | MISSING = MISSING
    occurred_on: date | MISSING = Field(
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
