"""Accounts and logins through the API, against PostgreSQL."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import User
from app.repositories.users import UserRepository

pytestmark = pytest.mark.integration

ANA = {"email": "ana@example.com", "password": "correct horse battery"}
REGISTER, LOGIN, ME = "/api/v1/auth/register", "/api/v1/auth/login", "/api/v1/auth/me"


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _signed_in(client: TestClient) -> dict[str, str]:
    client.post(REGISTER, json=ANA)
    return _bearer(client.post(LOGIN, json=ANA).json()["access_token"])


def test_an_account_can_be_created_and_used(client: TestClient) -> None:
    created = client.post(REGISTER, json=ANA)
    login = client.post(LOGIN, json=ANA)
    me = client.get(ME, headers=_bearer(login.json()["access_token"]))

    assert created.status_code == 201
    assert created.json().keys() == {"id", "email", "created_at"}
    assert login.json().keys() == {"access_token", "token_type", "expires_in"}
    assert login.json()["expires_in"] == 30 * 60
    assert me.status_code == 200
    assert me.json() == created.json()


def test_the_password_is_stored_only_as_a_hash(client: TestClient, db: Session) -> None:
    client.post(REGISTER, json=ANA)

    stored = db.scalars(select(User.password_hash)).one()

    assert stored.startswith("$argon2id$")
    assert ANA["password"] not in stored


def test_an_email_is_one_account_whatever_its_case(client: TestClient) -> None:
    client.post(REGISTER, json=ANA)
    shouted = {**ANA, "email": " ANA@Example.com "}

    again = client.post(REGISTER, json=shouted)

    assert again.status_code == 409
    assert again.json() == {"detail": "An account with this email already exists."}
    assert client.post(LOGIN, json=shouted).status_code == 200


def test_an_account_stored_with_capitals_is_found(db: Session) -> None:
    # The API stores lowercase, but nothing makes another writer do so.
    users = UserRepository(db)
    ana = users.add(User(email="Ana@Example.com", password_hash="hash"))

    assert users.by_email("ana@example.com") is ana


def test_only_a_repeated_email_is_reported_as_one(db: Session) -> None:
    with pytest.raises(IntegrityError):
        UserRepository(db).add(User(email="ana@example.com"))


def test_a_refused_login_does_not_say_what_was_wrong(client: TestClient) -> None:
    client.post(REGISTER, json=ANA)

    wrong_password = client.post(LOGIN, json={**ANA, "password": "wrong horse battery"})
    unknown_email = client.post(LOGIN, json={**ANA, "email": "nobody@example.com"})

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.content == unknown_email.content


def test_guessing_stops_even_for_somebody_with_an_account(client: TestClient) -> None:
    client.post(REGISTER, json=ANA)
    wrong = {**ANA, "password": "wrong horse battery"}

    # Nine are left. Logging in costs none, and gives none of the others back.
    answers = []
    for _ in range(9):
        answers += [client.post(LOGIN, json=body).status_code for body in (ANA, wrong)]

    assert answers == [200, 401] * 9
    # Not even the right password, or the answer would say it was guessed.
    assert client.post(LOGIN, json=ANA).status_code == 429


def test_another_address_can_still_log_in(api: FastAPI, client: TestClient) -> None:
    client.post(REGISTER, json=ANA)
    for _ in range(9):
        client.post(LOGIN, json={**ANA, "password": "wrong horse battery"})

    assert client.post(LOGIN, json=ANA).status_code == 429
    assert TestClient(api, client=("203.0.113.7", 1)).post(LOGIN, json=ANA).status_code == 200


def _login_from(api: FastAPI, address: str) -> int:
    headers = {"X-Client": address}
    return TestClient(api, headers=headers).post(LOGIN, json=ANA).status_code


def test_behind_a_proxy_the_limit_follows_the_address_it_reports(api: FastAPI) -> None:
    behind_a_proxy = get_settings().model_copy(update={"client_address_header": "X-Client"})
    api.dependency_overrides[get_settings] = lambda: behind_a_proxy

    assert [_login_from(api, "203.0.113.7") for _ in range(11)] == [401] * 10 + [429]
    assert _login_from(api, "203.0.113.8") == 401


def test_without_a_proxy_a_client_cannot_claim_an_address(api: FastAPI) -> None:
    answers = [_login_from(api, f"203.0.113.{number}") for number in range(11)]

    assert answers == [401] * 10 + [429]


def test_an_address_creates_ten_accounts_and_an_invalid_request_is_not_one(
    client: TestClient,
) -> None:
    assert client.post(REGISTER, json={**ANA, "password": "short"}).status_code == 422
    answers = [
        client.post(REGISTER, json={**ANA, "email": f"ana{number}@example.com"}).status_code
        for number in range(11)
    ]

    assert answers == [201] * 10 + [429]


@pytest.mark.parametrize("lifetime", [timedelta(seconds=-1), None], ids=["expired", "garbage"])
def test_a_token_that_is_not_valid_is_refused(
    client: TestClient, lifetime: timedelta | None
) -> None:
    owner = client.post(REGISTER, json=ANA).json()["id"]
    token = "garbage"
    if lifetime:
        claims = {"sub": str(owner), "exp": datetime.now(UTC) + lifetime}
        token = jwt.encode(claims, get_settings().secret_key.get_secret_value(), "HS256")

    response = client.get(ME, headers=_bearer(token))

    assert response.status_code == 401
    assert response.json() == {"detail": "A valid access token is required."}


def test_a_request_without_a_token_is_refused(client: TestClient) -> None:
    response = client.get(ME)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_a_deleted_account_loses_access_at_once(client: TestClient, db: Session) -> None:
    headers = _signed_in(client)
    db.execute(delete(User))
    db.commit()

    assert client.get(ME, headers=headers).status_code == 401


@pytest.mark.parametrize(
    "change",
    [
        {"password": "x" * 11},
        {"password": "x" * 129},
        {"email": "ana"},
        {"email": "ana@"},
        {"email": "ana@exa mple.com"},
        {"email": "ana\u0000@example.com"},
        {"email": "a" * 310 + "@example.com"},
    ],
    ids=["short", "long", "no at", "no domain", "space", "null byte", "long email"],
)
def test_an_invalid_registration_is_refused(client: TestClient, change: dict[str, str]) -> None:
    assert client.post(REGISTER, json=ANA | change).status_code == 422
