"""Categories through the API, against PostgreSQL."""

from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Transaction, User

pytestmark = pytest.mark.integration

CATEGORIES = "/api/v1/categories"
MISSING = {"detail": "There is no such category."}
TAKEN = {"detail": "You already have a category with this name."}


def _create(client: TestClient, name: str) -> int:
    response = client.post(CATEGORIES, json={"name": name})
    assert response.status_code == 201
    category_id: int = response.json()["id"]
    return category_id


def _names(client: TestClient, **query: int) -> list[str]:
    return [item["name"] for item in client.get(CATEGORIES, params=query).json()["items"]]


def test_a_category_can_be_created_renamed_and_deleted(as_ana: TestClient) -> None:
    created = as_ana.post(CATEGORIES, json={"name": "  Mercado "})
    url = f"{CATEGORIES}/{created.json()['id']}"

    assert created.status_code == 201
    assert created.json() == {"id": created.json()["id"], "name": "Mercado"}
    assert as_ana.get(url).json() == created.json()

    renamed = as_ana.patch(url, json={"name": "Feira"})
    assert renamed.status_code == 200
    assert renamed.json() == created.json() | {"name": "Feira"}
    assert as_ana.get(url).json() == renamed.json()

    assert as_ana.delete(url).status_code == 204
    assert as_ana.get(url).status_code == 404


def test_the_pages_together_hold_every_category_once(as_ana: TestClient) -> None:
    for name in ["Zoo", "água", "Bar", "Academia"]:
        _create(as_ana, name)

    # Alphabetical for a reader of Portuguese, not by the bytes of each letter.
    assert _names(as_ana) == ["Academia", "água", "Bar", "Zoo"]
    assert _names(as_ana, limit=3) == ["Academia", "água", "Bar"]
    assert _names(as_ana, limit=3, offset=3) == ["Zoo"]
    past_the_end = as_ana.get(CATEGORIES, params={"offset": 9})
    assert past_the_end.json() == {"items": [], "total": 4}


def test_a_page_has_50_items_unless_asked_otherwise(as_ana: TestClient) -> None:
    for number in range(51):
        _create(as_ana, f"Category {number}")

    assert len(_names(as_ana)) == 50
    assert len(_names(as_ana, limit=100)) == 51


@pytest.mark.parametrize(
    "query", [{"limit": 0}, {"limit": 101}, {"offset": -1}, {"offset": 2**63}], ids=str
)
def test_a_page_that_cannot_exist_is_refused(as_ana: TestClient, query: dict[str, int]) -> None:
    assert as_ana.get(CATEGORIES, params=query).status_code == 422


def test_a_name_is_used_once_per_user_whatever_its_case(
    as_ana: TestClient, as_bruno: TestClient
) -> None:
    _create(as_ana, "Mercado")
    rent = _create(as_ana, "Aluguel")

    again = as_ana.post(CATEGORIES, json={"name": "MERCADO"})
    renamed = as_ana.patch(f"{CATEGORIES}/{rent}", json={"name": "mercado"})

    assert again.status_code == renamed.status_code == 409
    assert again.json() == renamed.json() == TAKEN
    assert _names(as_ana) == ["Aluguel", "Mercado"]
    _create(as_bruno, "Mercado")


def test_a_category_can_change_the_case_of_its_own_name(as_ana: TestClient) -> None:
    category = _create(as_ana, "mercado")

    renamed = as_ana.patch(f"{CATEGORIES}/{category}", json={"name": "Mercado"})

    assert renamed.json()["name"] == "Mercado"


def test_a_category_with_transactions_is_not_deleted(
    as_ana: TestClient, db: Session, ana: User
) -> None:
    category = _create(as_ana, "Mercado")
    db.add(
        Transaction(
            user_id=ana.id,
            category_id=category,
            kind="expense",
            amount=Decimal("10.00"),
            occurred_on=date(2026, 12, 1),
        )
    )
    db.flush()

    refused = as_ana.delete(f"{CATEGORIES}/{category}")

    assert refused.status_code == 409
    assert refused.json()["detail"].startswith("This category has transactions.")
    assert _names(as_ana) == ["Mercado"]


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_somebody_elses_category_is_answered_like_a_missing_one(
    as_ana: TestClient, as_bruno: TestClient, method: str
) -> None:
    hers = _create(as_ana, "Mercado")
    body = {"name": "Mine"} if method == "PATCH" else None

    somebody_elses = as_bruno.request(method, f"{CATEGORIES}/{hers}", json=body)
    missing = as_bruno.request(method, f"{CATEGORIES}/{2**63 - 1}", json=body)

    assert somebody_elses.status_code == missing.status_code == 404
    assert somebody_elses.json() == missing.json() == MISSING
    assert _names(as_ana) == ["Mercado"]
    assert _names(as_bruno) == []


@pytest.mark.parametrize("category_id", [0, 2**63], ids=["zero", "too large"])
def test_an_id_no_row_can_have_is_refused(as_ana: TestClient, category_id: int) -> None:
    assert as_ana.get(f"{CATEGORIES}/{category_id}").status_code == 422


@pytest.mark.parametrize(
    "body",
    [{}, {"name": None}, {"name": "  "}, {"name": "x" * 101}, {"name": "a\u0000b"}],
    ids=["missing", "null", "blank", "long", "null byte"],
)
def test_an_invalid_name_is_refused(as_ana: TestClient, body: dict[str, str | None]) -> None:
    category = _create(as_ana, "Mercado")

    assert as_ana.post(CATEGORIES, json=body).status_code == 422
    assert as_ana.patch(f"{CATEGORIES}/{category}", json=body).status_code == 422


@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", ""), ("POST", ""), ("GET", "/1"), ("PATCH", "/1"), ("DELETE", "/1")],
)
def test_every_endpoint_needs_a_token(client: TestClient, method: str, path: str) -> None:
    body = {"name": "Mercado"} if method in {"POST", "PATCH"} else None

    assert client.request(method, CATEGORIES + path, json=body).status_code == 401
