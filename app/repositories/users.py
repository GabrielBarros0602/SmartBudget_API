"""Accounts. The one table without an owner: a user is the owner."""

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.errors import EmailAlreadyRegisteredError
from app.models import User
from app.repositories.constraints import refusals


class UserRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get(self, user_id: int) -> User | None:
        return self._db.get(User, user_id)

    def by_email(self, email: str) -> User | None:
        return self._db.scalar(select(User).where(func.lower(User.email) == func.lower(email)))

    def add(self, user: User) -> User:
        self._db.add(user)
        with refusals({"uq_users_email_lower": EmailAlreadyRegisteredError}):
            self._db.flush()
        return user

    # One statement each: another request may have deleted the account meanwhile.

    def set_password_hash(self, user_id: int, password_hash: str) -> None:
        self._db.execute(update(User).where(User.id == user_id).values(password_hash=password_hash))

    def delete(self, user_id: int) -> None:
        """The database deletes everything the account owns with it."""
        self._db.execute(delete(User).where(User.id == user_id))
