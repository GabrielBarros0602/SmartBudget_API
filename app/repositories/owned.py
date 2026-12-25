"""Access to rows that belong to a user, always through that user."""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.mixins import OwnedMixin


class OwnedRepository[Row: OwnedMixin]:
    """Base of every repository over an owned table.

    The owner is given once, when the repository is created. No method takes one
    or works without it, so forgetting the filter is not a mistake a caller can
    make. Somebody else's row is answered like a row that does not exist.

    The session is private to this class, name mangling included: a query that a
    subclass needs is added here, with its filter, not written there without one.
    """

    model: type[Row]

    def __init__(self, db: Session, owner_id: int) -> None:
        self.__db = db
        self.__owner_id = owner_id

    def get(self, row_id: int) -> Row | None:
        # Not Session.get: it returns a row already loaded without any filter.
        return self.__db.scalar(
            select(self.model).where(self.model.id == row_id, self.model.user_id == self.__owner_id)
        )

    def add(self, row: Row) -> Row:
        """Store the row under this owner, whatever owner it came with."""
        row.user_id = self.__owner_id
        self.__db.add(row)
        self.__db.flush()
        return row

    def delete(self, row_id: int) -> bool:
        """Whether there was such a row to delete."""
        deleted = self.__db.scalar(
            delete(self.model)
            .where(self.model.id == row_id, self.model.user_id == self.__owner_id)
            .returning(self.model.id)
        )
        return deleted is not None
