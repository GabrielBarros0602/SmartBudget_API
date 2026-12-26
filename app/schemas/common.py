"""Pieces the schemas share."""

import re
from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, Field, PlainSerializer, WithJsonSchema

BIGINT_MAX = 2**63 - 1

# Beyond a BIGINT the database fails, instead of finding nothing.
RowId = Annotated[int, Field(ge=1, le=BIGINT_MAX)]

# PostgreSQL text cannot hold a null byte.
NO_NULL_BYTE = r"^[^\x00]+$"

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


def _day(value: object) -> date:
    return date.fromisoformat(f"{value}")


# Pydantic alone also reads a number as the seconds since 1970, so 0 was a date.
Day = Annotated[date, BeforeValidator(_day)]


def _first_day(value: object) -> date:
    return date.fromisoformat(f"{value}-01")


# Written as YYYY-MM, held as the month's first day, as the database does.
Month = Annotated[
    date,
    BeforeValidator(_first_day),
    WithJsonSchema({"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}$", "examples": ["2026-12"]}),
]


def _year_and_month(first_day: date) -> str:
    return first_day.isoformat()[:7]


MonthRead = Annotated[date, PlainSerializer(_year_and_month)]


class PageQuery(BaseModel):
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=BIGINT_MAX)


class MonthPageQuery(PageQuery):
    month: Month | None = None


class PageRead[Item](BaseModel):
    items: list[Item]
    total: int = Field(description="How many there are in every page together.")
