"""Accounts and logins (ADR-005)."""

from app.core.errors import InvalidCredentialsError, NotAuthenticatedError, WrongPasswordError
from app.core.security import (
    create_access_token,
    hash_password,
    password_matches,
    user_id_from,
)
from app.models import User
from app.repositories.users import UserRepository
from app.services.attempts import Attempts


class AuthService:
    def __init__(self, users: UserRepository, secret: str, attempts: Attempts, source: str) -> None:
        self._users = users
        self._secret = secret
        self._attempts = attempts
        self._source = source

    def register(self, email: str, password: str) -> User:
        # Counted even when it works: each one costs a hash and stores a row.
        self._attempts.take(self._source)
        return self._users.add(User(email=email, password_hash=hash_password(password)))

    def login(self, email: str, password: str) -> str:
        """Return an access token."""
        self._attempts.take(self._source)
        user = self._users.by_email(email)
        # Checked even when there is no account, so both refusals take as long.
        if not password_matches(password, user.password_hash if user else None) or not user:
            raise InvalidCredentialsError
        # Only this one: forgiving the others too would let somebody log in to an
        # account of their own between guesses.
        self._attempts.give_back(self._source)
        return create_access_token(user.id, self._secret)

    def change_password(self, user: User, current: str, new: str) -> None:
        self._confirm(user, current)
        self._users.set_password_hash(user.id, hash_password(new))

    def delete(self, user: User, password: str) -> None:
        """Delete the account and everything it owns, for good."""
        self._confirm(user, password)
        self._users.delete(user.id)

    def _confirm(self, user: User, password: str) -> None:
        """Ask for the password again: a stolen token must not be enough.

        Limited like a login, or that token would be a way to guess it.
        """
        self._attempts.take(self._source)
        if not password_matches(password, user.password_hash):
            raise WrongPasswordError
        self._attempts.give_back(self._source)

    def user_from_token(self, token: str) -> User:
        user_id = user_id_from(token, self._secret)
        user = self._users.get(user_id) if user_id is not None else None
        if user is None:
            raise NotAuthenticatedError
        return user
