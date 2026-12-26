"""Access to rows that belong to a user, always through that user."""

from collections.abc import Mapping, Sequence
from typing import Any, ClassVar, NamedTuple

from sqlalchemy import ColumnElement, Result, Select, and_, delete, func, select, update
from sqlalchemy.orm import Session

from app.core.errors import DomainError, NotAuthenticatedError
from app.models.mixins import OwnedMixin
from app.repositories.constraints import refusals


class Page[Row](NamedTuple):
    items: Sequence[Row]
    total: int


class OwnedRepository[Row: OwnedMixin]:
    """Base of every repository over an owned table.

    The owner is given once, when the repository is created. No method takes one
    or works without it, so forgetting the filter is not a mistake a caller can
    make. Somebody else's row is answered like a row that does not exist.

    The session is private to this class, name mangling included: a subclass runs
    a query of its own through `_read`, which adds the filter.
    """

    model: type[Row]
    # Has to leave no ties, or a row could show up in two pages or in none.
    order: ClassVar[Sequence[ColumnElement[Any]]]
    # The error for each constraint, by name, that a write may run into.
    refused_by: ClassVar[Mapping[str, type[DomainError]]] = {}

    def __init__(self, db: Session, owner_id: int) -> None:
        self.__db = db
        self.__owner_id = owner_id

    def get(self, row_id: int) -> Row | None:
        # Not Session.get: it returns a row already loaded without any filter.
        return self.__db.scalar(
            select(self.model).where(self.model.id == row_id, self.model.user_id == self.__owner_id)
        )

    def _read[*Columns](self, statement: Select[*Columns]) -> Result[*Columns]:
        """Run a query over `model`, joined to others or not, on the owner's rows."""
        return self.__db.execute(statement.where(self.model.user_id == self.__owner_id))

    def page(self, limit: int, offset: int, *where: ColumnElement[bool]) -> Page[Row]:
        """The owner's rows that also meet every condition in `where`."""
        owned = and_(self.model.user_id == self.__owner_id, *where)
        rows = select(self.model).where(owned).order_by(*self.order).limit(limit).offset(offset)
        total = select(func.count()).select_from(self.model).where(owned)
        return Page(self.__db.scalars(rows).all(), self.__db.scalars(total).one())

    def add(self, row: Row) -> Row:
        """Store the row under this owner, whatever owner it came with."""
        row.user_id = self.__owner_id
        self.__db.add(row)
        # The owner had an account when the request began, and may have deleted it.
        owner = f"fk_{self.model.__tablename__}_user_id_users"
        with refusals({**self.refused_by, owner: NotAuthenticatedError}):
            self.__db.flush()
        return row

    def update(self, row_id: int, changes: Mapping[str, Any]) -> Row | None:
        """Change the row, which stays under this owner whatever the changes say."""
        # One statement: between reading and writing, another request could delete it.
        with refusals(self.refused_by):
            return self.__db.scalar(
                update(self.model)
                .where(self.model.id == row_id, self.model.user_id == self.__owner_id)
                .values({**changes, "user_id": self.__owner_id})
                .returning(self.model)
            )

    def delete(self, row_id: int) -> bool:
        """Whether there was such a row to delete."""
        with refusals(self.refused_by):
            deleted = self.__db.scalar(
                delete(self.model)
                .where(self.model.id == row_id, self.model.user_id == self.__owner_id)
                .returning(self.model.id)
            )
        return deleted is not None
