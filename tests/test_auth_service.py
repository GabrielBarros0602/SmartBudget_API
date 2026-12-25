"""The login rules that no response can show."""

import pytest

from app.core.errors import InvalidCredentialsError
from app.models import User
from app.repositories.users import UserRepository
from app.services import auth


class NoUsers(UserRepository):
    def __init__(self) -> None:
        pass

    def by_email(self, email: str) -> User | None:
        return None


def test_an_unknown_email_costs_a_password_check_like_a_known_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    checked: list[str | None] = []

    def password_matches(password: str, password_hash: str | None) -> bool:
        checked.append(password_hash)
        return False

    monkeypatch.setattr(auth, "password_matches", password_matches)

    with pytest.raises(InvalidCredentialsError):
        auth.AuthService(NoUsers(), "secret").login("nobody@example.com", "a password")

    assert checked == [None]
