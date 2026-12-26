"""What a user does to the account itself, against PostgreSQL."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Budget, Category, Transaction, User

pytestmark = pytest.mark.integration

PASSWORD, NEW, WRONG = "correct horse battery", "another horse battery", "wrong horse battery"
AUTH = "/api/v1/auth"
CHANGE, DELETE = f"{AUTH}/change-password", f"{AUTH}/delete-account"


def _login(client: TestClient, email: str, password: str) -> int:
    body = {"email": email, "password": password}
    return client.post(f"{AUTH}/login", json=body).status_code


def _account(api: FastAPI, email: str) -> TestClient:
    """A client signed in to a new account that owns one row of each kind."""
    client = TestClient(api)
    body = {"email": email, "password": PASSWORD}
    client.post(f"{AUTH}/register", json=body)
    token = client.post(f"{AUTH}/login", json=body).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    food = {"category_id": client.post("/api/v1/categories", json={"name": "Food"}).json()["id"]}
    expense = {"kind": "expense", "amount": "1.00", "occurred_on": "2026-12-01"}
    assert client.post("/api/v1/transactions", json=food | expense).status_code == 201
    limit = {"month": "2026-12", "limit_amount": "1.00"}
    assert client.post("/api/v1/budgets", json=food | limit).status_code == 201
    return client


@pytest.fixture
def ana_signed_in(api: FastAPI) -> TestClient:
    return _account(api, "ana@example.com")


def test_a_new_password_replaces_the_old_one(api: FastAPI, ana_signed_in: TestClient) -> None:
    _account(api, "bruno@example.com")

    changed = ana_signed_in.post(CHANGE, json={"current_password": PASSWORD, "new_password": NEW})

    assert changed.status_code == 204
    assert _login(ana_signed_in, "ana@example.com", PASSWORD) == 401
    assert _login(ana_signed_in, "ana@example.com", NEW) == 200
    assert _login(ana_signed_in, "bruno@example.com", PASSWORD) == 200


def test_a_deleted_account_takes_everything_it_owns_and_nothing_else(
    api: FastAPI, ana_signed_in: TestClient, db: Session
) -> None:
    _account(api, "bruno@example.com")

    assert ana_signed_in.post(DELETE, json={"password": PASSWORD}).status_code == 204

    assert db.scalars(select(User.email)).all() == ["bruno@example.com"]
    for model in (Category, Transaction, Budget):
        assert db.scalar(select(func.count()).select_from(model)) == 1
    assert ana_signed_in.get(f"{AUTH}/me").status_code == 401
    assert _login(ana_signed_in, "ana@example.com", PASSWORD) == 401


@pytest.mark.parametrize(
    ("endpoint", "body"),
    [(CHANGE, {"current_password": WRONG, "new_password": NEW}), (DELETE, {"password": WRONG})],
)
def test_a_token_without_the_password_changes_nothing_and_cannot_guess_it(
    ana_signed_in: TestClient, endpoint: str, body: dict[str, str]
) -> None:
    # Creating the account took one of the ten attempts.
    answers = [ana_signed_in.post(endpoint, json=body) for _ in range(10)]

    assert [answer.status_code for answer in answers] == [403] * 9 + [429]
    assert answers[0].json() == {"detail": "The current password is wrong."}
    assert ana_signed_in.get(f"{AUTH}/me").status_code == 200


def test_the_right_password_does_not_use_up_attempts(ana_signed_in: TestClient) -> None:
    same = {"current_password": PASSWORD, "new_password": PASSWORD}

    assert [ana_signed_in.post(CHANGE, json=same).status_code for _ in range(11)] == [204] * 11


@pytest.mark.parametrize("endpoint", [CHANGE, DELETE])
def test_nobody_reaches_an_account_without_a_token(client: TestClient, endpoint: str) -> None:
    body = {"password": PASSWORD, "current_password": PASSWORD, "new_password": NEW}

    assert client.post(endpoint, json=body).status_code == 401


def test_a_new_password_follows_the_rules_of_registration(ana_signed_in: TestClient) -> None:
    short = {"current_password": PASSWORD, "new_password": "x" * 11}

    assert ana_signed_in.post(CHANGE, json=short).status_code == 422
