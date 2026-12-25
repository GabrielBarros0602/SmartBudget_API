"""Pieces the schemas share."""

from datetime import date
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, Field, WithJsonSchema

BIGINT_MAX = 2**63 - 1

# Beyond a BIGINT the database fails, instead of finding nothing.
RowId = Annotated[int, Field(ge=1, le=BIGINT_MAX)]

# PostgreSQL text cannot hold a null byte.
NO_NULL_BYTE = r"^[^\x00]+$"


def _first_day(value: object) -> date:
    return date.fromisoformat(f"{value}-01")


# Written as YYYY-MM, held as the month's first day, as the database does.
Month = Annotated[
    date,
    BeforeValidator(_first_day),
    WithJsonSchema({"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}$", "examples": ["2026-12"]}),
]


class PageQuery(BaseModel):
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=BIGINT_MAX)


class PageRead[Item](BaseModel):
    items: list[Item]
    total: int = Field(description="How many there are in every page together.")
