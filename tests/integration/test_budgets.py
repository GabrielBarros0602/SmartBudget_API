"""Budgets through the API, against PostgreSQL."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Category, User

pytestmark = pytest.mark.integration

BUDGETS = "/api/v1/budgets"
MISSING = {"detail": "There is no such budget."}
NO_CATEGORY = {"detail": "There is no such category."}
EXISTS = {"detail": "This category already has a budget for this month."}


def _category(db: Session, owner: User, name: str = "Mercado") -> int:
    category = Category(user_id=owner.id, name=name)
    db.add(category)
    db.flush()
    return category.id


@pytest.fixture
def food(db: Session, ana: User) -> int:
    return _category(db, ana)


def _body(category_id: int, month: str = "2026-12") -> dict[str, Any]:
    return {"category_id": category_id, "month": month, "limit_amount": "1000.00"}


def _create(client: TestClient, category_id: int, month: str = "2026-12") -> dict[str, Any]:
    response = client.post(BUDGETS, json=_body(category_id, month))
    assert response.status_code == 201, response.text
    created: dict[str, Any] = response.json()
    return created


def _ids(client: TestClient, **query: str | int) -> list[int]:
    return [item["id"] for item in client.get(BUDGETS, params=query).json()["items"]]


def test_a_budget_can_be_created_changed_and_deleted(as_ana: TestClient, food: int) -> None:
    created = _create(as_ana, food)
    url = f"{BUDGETS}/{created['id']}"

    assert created == _body(food) | {"id": created["id"]}
    assert as_ana.get(url).json() == created

    changed = as_ana.patch(url, json={"limit_amount": "850.5"})
    assert changed.status_code == 200
    assert changed.json() == created | {"limit_amount": "850.50"}
    assert as_ana.get(url).json() == changed.json()

    assert as_ana.delete(url).status_code == 204
    assert as_ana.get(url).status_code == 404


def test_a_category_has_one_budget_per_month(as_ana: TestClient, food: int) -> None:
    december = _create(as_ana, food)

    again = as_ana.post(BUDGETS, json=_body(food))
    january = _create(as_ana, food, "2027-01")

    assert again.status_code == 409
    assert again.json() == EXISTS
    assert _ids(as_ana) == [january["id"], december["id"]]


def test_somebody_elses_category_is_answered_like_a_missing_one(
    as_ana: TestClient, db: Session, bruno: User
) -> None:
    his = _category(db, bruno)

    for category_id in (his, 2**63 - 1):
        refused = as_ana.post(BUDGETS, json=_body(category_id))

        assert refused.status_code == 404
        assert refused.json() == NO_CATEGORY


def test_the_list_can_hold_one_month(as_ana: TestClient, db: Session, ana: User, food: int) -> None:
    rent = _category(db, ana, "Aluguel")
    _create(as_ana, food, "2026-11")
    first, second = _create(as_ana, food)["id"], _create(as_ana, rent)["id"]

    page = as_ana.get(BUDGETS, params={"month": "2026-12", "limit": 1}).json()

    assert _ids(as_ana, month="2026-12") == [first, second]
    assert _ids(as_ana, month="2026-12", offset=1) == [second]
    assert page["total"] == 2


@pytest.mark.parametrize(
    "change",
    [
        {"category_id": 2**63},
        {"category_id": None},
        {"month": "2026-13"},
        {"month": "2026-12-01"},
        {"month": None},
        {"limit_amount": "0"},
        {"limit_amount": 1000},
        {"limit_amount": None},
    ],
    ids=str,
)
def test_an_invalid_budget_is_refused(
    as_ana: TestClient, food: int, change: dict[str, object]
) -> None:
    assert as_ana.post(BUDGETS, json=_body(food) | change).status_code == 422


@pytest.mark.parametrize(
    "body", [{}, {"month": "2027-01"}, {"limit_amount": "0"}, {"limit_amount": None}], ids=str
)
def test_a_change_needs_a_valid_limit(
    as_ana: TestClient, food: int, body: dict[str, object]
) -> None:
    created = _create(as_ana, food)

    assert as_ana.patch(f"{BUDGETS}/{created['id']}", json=body).status_code == 422


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_somebody_elses_budget_is_answered_like_a_missing_one(
    as_ana: TestClient, as_bruno: TestClient, food: int, method: str
) -> None:
    hers = _create(as_ana, food)
    body = {"limit_amount": "1.00"} if method == "PATCH" else None

    somebody_elses = as_bruno.request(method, f"{BUDGETS}/{hers['id']}", json=body)
    missing = as_bruno.request(method, f"{BUDGETS}/{2**63 - 1}", json=body)

    assert somebody_elses.status_code == missing.status_code == 404
    assert somebody_elses.json() == missing.json() == MISSING
    assert as_ana.get(f"{BUDGETS}/{hers['id']}").json() == hers
    assert as_bruno.get(BUDGETS).json() == {"items": [], "total": 0}


@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", ""), ("POST", ""), ("GET", "/1"), ("PATCH", "/1"), ("DELETE", "/1")],
)
def test_every_endpoint_needs_a_token(client: TestClient, method: str, path: str) -> None:
    body = {"POST": _body(1), "PATCH": {"limit_amount": "1.00"}}.get(method)

    assert client.request(method, BUDGETS + path, json=body).status_code == 401
