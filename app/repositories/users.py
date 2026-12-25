"""Accounts. The one table without an owner: a user is the owner."""

from sqlalchemy import func, select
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
