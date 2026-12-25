"""Accounts. The one table without an owner: a user is the owner."""

import psycopg
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import EmailAlreadyRegisteredError
from app.models import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get(self, user_id: int) -> User | None:
        return self._db.get(User, user_id)

    def by_email(self, email: str) -> User | None:
        return self._db.scalar(select(User).where(func.lower(User.email) == func.lower(email)))

    def add(self, user: User) -> User:
        # No check beforehand: two requests could both pass it. The unique index
        # decides, and is recognised by name.
        self._db.add(user)
        try:
            self._db.flush()
        except IntegrityError as error:
            if (
                isinstance(error.orig, psycopg.Error)
                and error.orig.diag.constraint_name == "uq_users_email_lower"
            ):
                raise EmailAlreadyRegisteredError from error
            raise
        return user
