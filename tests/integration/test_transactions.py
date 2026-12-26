"""Transactions through the API, against PostgreSQL."""

from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.dependencies import get_today
from app.core.clock import day_of
from app.models import Category, User

pytestmark = pytest.mark.integration

TRANSACTIONS = "/api/v1/transactions"
MISSING = {"detail": "There is no such transaction."}
NO_CATEGORY = {"detail": "There is no such category."}
FUTURE = {"detail": "A transaction cannot be dated after today."}
TODAY = date(2026, 7, 31)


@pytest.fixture(autouse=True)
def today(api: FastAPI) -> None:
    api.dependency_overrides[get_today] = lambda: TODAY


def _category(db: Session, owner: User, name: str = "Mercado") -> int:
    category = Category(user_id=owner.id, name=name)
    db.add(category)
    db.flush()
    return category.id


@pytest.fixture
def food(db: Session, ana: User) -> int:
    return _category(db, ana)


def _body(category_id: int, **changes: Any) -> dict[str, Any]:
    return {
        "category_id": category_id,
        "kind": "expense",
        "amount": "10.50",
        "occurred_on": "2026-07-31",
    } | changes


def _create(client: TestClient, category_id: int, **changes: Any) -> dict[str, Any]:
    response = client.post(TRANSACTIONS, json=_body(category_id, **changes))
    assert response.status_code == 201, response.text
    created: dict[str, Any] = response.json()
    return created


def _ids(client: TestClient, **query: str | int) -> list[int]:
    return [item["id"] for item in client.get(TRANSACTIONS, params=query).json()["items"]]


def test_a_transaction_can_be_recorded_read_and_deleted(as_ana: TestClient, food: int) -> None:
    created = _create(as_ana, food, description=" Feira ")
    url = f"{TRANSACTIONS}/{created['id']}"

    assert created == _body(food, id=created["id"], description="Feira")
    assert as_ana.get(url).json() == created

    assert as_ana.delete(url).status_code == 204
    assert as_ana.get(url).status_code == 404


@pytest.mark.parametrize(
    ("sent", "answered"),
    [("0.01", "0.01"), ("7", "7.00"), ("7.5", "7.50"), ("9999999999.99", "9999999999.99")],
)
def test_an_amount_comes_back_exact(
    as_ana: TestClient, food: int, sent: str, answered: str
) -> None:
    created = _create(as_ana, food, amount=sent)

    assert created["amount"] == answered
    assert as_ana.get(f"{TRANSACTIONS}/{created['id']}").json()["amount"] == answered


@pytest.mark.parametrize(
    "amount",
    ["0", "0.00", "-1", "1.005", "10000000000", "1e2", "NaN", "Infinity", "", " ", 10.5, 10, None],
    ids=repr,
)
def test_an_amount_that_is_not_exact_money_is_refused(
    as_ana: TestClient, food: int, amount: object
) -> None:
    existing = _create(as_ana, food)

    created = as_ana.post(TRANSACTIONS, json=_body(food, amount=amount))
    changed = as_ana.patch(f"{TRANSACTIONS}/{existing['id']}", json={"amount": amount})

    assert created.status_code == changed.status_code == 422


@pytest.mark.parametrize(
    "change",
    [
        {"category_id": 2**63},
        {"category_id": None},
        {"kind": "transfer"},
        {"kind": None},
        {"occurred_on": "2026-02-30"},
        {"occurred_on": None},
        {"occurred_on": 0},
        {"occurred_on": "86400"},
        {"description": "x" * 256},
        {"description": " "},
        {"description": "a\u0000b"},
    ],
    ids=str,
)
def test_an_invalid_field_is_refused(
    as_ana: TestClient, food: int, change: dict[str, object]
) -> None:
    existing = _create(as_ana, food)

    created = as_ana.post(TRANSACTIONS, json=_body(food) | change)
    changed = as_ana.patch(f"{TRANSACTIONS}/{existing['id']}", json=change)

    assert created.status_code == changed.status_code == 422


@pytest.mark.parametrize("field", ["category_id", "kind", "amount", "occurred_on"])
def test_only_the_description_is_optional(as_ana: TestClient, food: int, field: str) -> None:
    body = _body(food)
    del body[field]

    assert as_ana.post(TRANSACTIONS, json=body).status_code == 422
    assert _create(as_ana, food)["description"] is None


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"kind": "income"},
        {"amount": "99.90"},
        {"occurred_on": "2026-06-01"},
        {"description": None},
        {"amount": "1.00", "description": "Padaria"},
    ],
    ids=str,
)
def test_a_change_leaves_the_rest_as_it_was(
    as_ana: TestClient, food: int, change: dict[str, object]
) -> None:
    created = _create(as_ana, food, description="Feira")
    url = f"{TRANSACTIONS}/{created['id']}"

    changed = as_ana.patch(url, json=change)

    assert changed.status_code == 200
    assert changed.json() == created | change
    assert as_ana.get(url).json() == changed.json()


def test_a_transaction_can_move_to_another_category(
    as_ana: TestClient, db: Session, ana: User, food: int
) -> None:
    created = _create(as_ana, food)
    rent = _category(db, ana, "Aluguel")

    moved = as_ana.patch(f"{TRANSACTIONS}/{created['id']}", json={"category_id": rent})

    assert moved.json() == created | {"category_id": rent}


def test_somebody_elses_category_is_answered_like_a_missing_one(
    as_ana: TestClient, db: Session, bruno: User, food: int
) -> None:
    his = _category(db, bruno)
    existing = _create(as_ana, food)
    url = f"{TRANSACTIONS}/{existing['id']}"

    for category_id in (his, 2**63 - 1):
        created = as_ana.post(TRANSACTIONS, json=_body(category_id))
        moved = as_ana.patch(url, json={"category_id": category_id})

        assert created.status_code == moved.status_code == 404
        assert created.json() == moved.json() == NO_CATEGORY
    assert as_ana.get(url).json() == existing


def test_a_transaction_cannot_be_dated_after_today(as_ana: TestClient, food: int) -> None:
    existing = _create(as_ana, food, occurred_on=TODAY.isoformat())
    tomorrow = (TODAY + timedelta(days=1)).isoformat()

    created = as_ana.post(TRANSACTIONS, json=_body(food, occurred_on=tomorrow))
    moved = as_ana.patch(f"{TRANSACTIONS}/{existing['id']}", json={"occurred_on": tomorrow})

    assert created.status_code == moved.status_code == 422
    assert created.json() == moved.json() == FUTURE
    assert _ids(as_ana) == [existing["id"]]


def test_today_is_the_day_it_is_now(api: FastAPI, as_ana: TestClient, food: int) -> None:
    api.dependency_overrides.clear()
    today = day_of(datetime.now(UTC))

    _create(as_ana, food, occurred_on=today.isoformat())
    # Two days, not one: midnight may pass during the test.
    later = _body(food, occurred_on=(today + timedelta(days=2)).isoformat())

    assert as_ana.post(TRANSACTIONS, json=later).json() == FUTURE


def test_the_list_starts_with_the_latest(as_ana: TestClient, food: int) -> None:
    days = ["2026-07-10", "2026-07-20", "2026-07-10", "2026-06-30"]
    first, latest, second, oldest = [_create(as_ana, food, occurred_on=day)["id"] for day in days]

    # On the same day, the one recorded last comes first.
    assert _ids(as_ana) == [latest, second, first, oldest]
    assert _ids(as_ana, limit=2, offset=1) == [second, first]


def test_a_month_goes_from_its_first_to_its_last_day(as_ana: TestClient, food: int) -> None:
    days = ["2024-01-31", "2024-02-01", "2024-02-29", "2024-03-01"]
    _, first, last, _ = [_create(as_ana, food, occurred_on=day)["id"] for day in days]

    february = as_ana.get(TRANSACTIONS, params={"month": "2024-02", "limit": 1}).json()

    assert _ids(as_ana, month="2024-02") == [last, first]
    assert february["total"] == 2
    assert _ids(as_ana, month="9999-12") == []


@pytest.mark.parametrize("month", ["2026-13", "2026-7", "2026-07-01", "0000-01", "july", ""])
def test_a_month_that_is_not_one_is_refused(as_ana: TestClient, month: str) -> None:
    assert as_ana.get(TRANSACTIONS, params={"month": month}).status_code == 422


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_somebody_elses_transaction_is_answered_like_a_missing_one(
    as_ana: TestClient, as_bruno: TestClient, food: int, method: str
) -> None:
    hers = _create(as_ana, food)
    body = {"amount": "1.00"} if method == "PATCH" else None

    somebody_elses = as_bruno.request(method, f"{TRANSACTIONS}/{hers['id']}", json=body)
    missing = as_bruno.request(method, f"{TRANSACTIONS}/{2**63 - 1}", json=body)

    assert somebody_elses.status_code == missing.status_code == 404
    assert somebody_elses.json() == missing.json() == MISSING
    assert as_ana.get(f"{TRANSACTIONS}/{hers['id']}").json() == hers
    assert as_bruno.get(TRANSACTIONS).json() == {"items": [], "total": 0}
    assert _ids(as_bruno, month="2026-07") == []


@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", ""), ("POST", ""), ("GET", "/1"), ("PATCH", "/1"), ("DELETE", "/1")],
)
def test_every_endpoint_needs_a_token(client: TestClient, method: str, path: str) -> None:
    body = {"POST": _body(1), "PATCH": {}}.get(method)

    assert client.request(method, TRANSACTIONS + path, json=body).status_code == 401
