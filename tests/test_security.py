"""Passwords and tokens as ADR-005 decides them."""

from datetime import UTC, datetime, timedelta
from typing import Literal

import jwt
import pytest
from argon2 import PasswordHasher

from app.core import security
from app.core.security import (
    create_access_token,
    hash_password,
    password_matches,
    user_id_from,
)

SECRET = "a-secret-only-for-these-tests-0123456789"
IN_AN_HOUR = datetime.now(UTC) + timedelta(hours=1)


def test_only_the_right_password_matches() -> None:
    stored = hash_password("correct horse battery")

    assert password_matches("correct horse battery", stored)
    assert not password_matches("correct horse batterY", stored)


def test_the_hash_carries_the_decided_parameters() -> None:
    assert hash_password("x").startswith("$argon2id$v=19$m=65536,t=3,p=4$")


def test_nothing_matches_an_account_that_does_not_exist() -> None:
    # The empty string is what the stand-in hash was made from.
    assert not password_matches("", None)


def test_an_account_that_does_not_exist_costs_a_full_check(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    checked: list[str] = []

    class Recorder(PasswordHasher):
        def verify(self, hash: str | bytes, password: str | bytes) -> Literal[True]:
            checked.append(str(hash))
            return super().verify(hash, password)

    monkeypatch.setattr(security, "_hasher", Recorder())
    password_matches("a password", None)

    assert [stored.rsplit("$", 2)[0] for stored in checked] == ["$argon2id$v=19$m=65536,t=3,p=4"]


def test_a_password_json_can_carry_but_utf8_cannot_is_hashed() -> None:
    assert password_matches("\ud800 half a pair", hash_password("\ud800 half a pair"))


def test_a_token_names_its_user() -> None:
    assert user_id_from(create_access_token(42, SECRET), SECRET) == 42


def test_a_token_lasts_thirty_minutes() -> None:
    claims = jwt.decode(create_access_token(42, SECRET), SECRET, algorithms=["HS256"])
    lifetime = datetime.fromtimestamp(claims["exp"], UTC) - datetime.now(UTC)

    assert timedelta(minutes=29) < lifetime <= timedelta(minutes=30)


@pytest.mark.parametrize(
    "token",
    [
        pytest.param(jwt.encode({"sub": "42", "exp": 1}, SECRET, "HS256"), id="expired"),
        pytest.param(jwt.encode({"sub": "42"}, SECRET, "HS256"), id="never expires"),
        pytest.param(jwt.encode({"exp": IN_AN_HOUR}, SECRET, "HS256"), id="names nobody"),
        pytest.param(
            jwt.encode({"sub": "42", "exp": IN_AN_HOUR}, SECRET[::-1], "HS256"),
            id="signed with another secret",
        ),
        pytest.param(
            jwt.encode({"sub": "42", "exp": IN_AN_HOUR}, None, "none"),
            id="not signed",
        ),
        pytest.param("not a token", id="malformed"),
    ],
)
def test_any_other_token_names_nobody(token: str) -> None:
    assert user_id_from(token, SECRET) is None
