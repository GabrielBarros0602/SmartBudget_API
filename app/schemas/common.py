"""Pieces the schemas share."""

from typing import Annotated

from fastapi import Path
from pydantic import BaseModel, Field

BIGINT_MAX = 2**63 - 1

# Beyond a BIGINT the database fails, instead of finding nothing.
RowId = Annotated[int, Path(ge=1, le=BIGINT_MAX)]


class PageQuery(BaseModel):
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=BIGINT_MAX)


class PageRead[Item](BaseModel):
    items: list[Item]
    total: int = Field(description="How many there are in every page together.")
