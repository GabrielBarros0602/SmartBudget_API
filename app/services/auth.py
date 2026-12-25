"""Accounts and logins (ADR-005)."""

from app.core.errors import InvalidCredentialsError, NotAuthenticatedError
from app.core.security import (
    create_access_token,
    hash_password,
    password_matches,
    user_id_from,
)
from app.models import User
from app.repositories.users import UserRepository


class AuthService:
    def __init__(self, users: UserRepository, secret: str) -> None:
        self._users = users
        self._secret = secret

    def register(self, email: str, password: str) -> User:
        return self._users.add(User(email=email, password_hash=hash_password(password)))

    def login(self, email: str, password: str) -> str:
        """Return an access token."""
        user = self._users.by_email(email)
        # Checked even when there is no account, so both refusals take as long.
        if not password_matches(password, user.password_hash if user else None) or not user:
            raise InvalidCredentialsError
        return create_access_token(user.id, self._secret)

    def user_from_token(self, token: str) -> User:
        user_id = user_id_from(token, self._secret)
        user = self._users.get(user_id) if user_id is not None else None
        if user is None:
            raise NotAuthenticatedError
        return user
