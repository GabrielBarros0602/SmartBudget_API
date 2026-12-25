"""The monthly report through the API, against PostgreSQL."""

from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Category, Transaction, User

pytestmark = pytest.mark.integration

REPORT = "/api/v1/reports/monthly"


def _record(
    db: Session, owner: User, name: str, *movements: tuple[str, str], day: str = "2026-02-10"
) -> int:
    """A category with one transaction for each kind and amount."""
    category = Category(user_id=owner.id, name=name)
    db.add(category)
    db.flush()
    for kind, amount in movements:
        db.add(
            Transaction(
                user_id=owner.id,
                category_id=category.id,
                kind=kind,
                amount=Decimal(amount),
                occurred_on=date.fromisoformat(day),
            )
        )
    db.flush()
    return category.id


def _report(client: TestClient, month: str = "2026-02") -> dict[str, Any]:
    response = client.get(REPORT, params={"month": month})
    assert response.status_code == 200
    report: dict[str, Any] = response.json()
    return report


def test_a_report_has_one_row_per_category(as_ana: TestClient, db: Session, ana: User) -> None:
    salary = _record(db, ana, "Salário", ("income", "5000.00"))
    # A purchase and its refund: one row, both directions.
    food = _record(db, ana, "mercado", ("expense", "800.00"), ("expense", "30.45"), ("income", "9"))
    water = _record(db, ana, "Água", ("expense", "1000.00"))
    _record(db, ana, "Viagem")

    assert _report(as_ana) == {
        "month": "2026-02",
        "income": "5009.00",
        "expense": "1830.45",
        "balance": "3178.55",
        "categories": [
            {"category_id": water, "name": "Água", "income": "0.00", "expense": "1000.00"},
            {"category_id": food, "name": "mercado", "income": "9.00", "expense": "830.45"},
            {"category_id": salary, "name": "Salário", "income": "5000.00", "expense": "0.00"},
        ],
    }


def test_the_sums_are_exact_to_the_cent(as_ana: TestClient, db: Session, ana: User) -> None:
    # As floats, ten times 0.10 is 0.9999999999999999. The other sum is larger
    # than the column that holds each amount.
    _record(db, ana, "Coffee", *[("expense", "0.10")] * 10)
    _record(db, ana, "House", *[("expense", "9999999999.99")] * 100)

    report = _report(as_ana)

    assert [row["expense"] for row in report["categories"]] == ["1.00", "999999999999.00"]
    assert report["expense"] == "1000000000000.00"
    assert report["balance"] == "-1000000000000.00"


def test_a_report_holds_only_its_month(as_ana: TestClient, db: Session, ana: User) -> None:
    for day in ("2026-01-31", "2026-02-01", "2026-02-28", "2026-03-01"):
        _record(db, ana, day, ("expense", "1.00"), day=day)

    report = _report(as_ana)

    assert [row["name"] for row in report["categories"]] == ["2026-02-01", "2026-02-28"]
    assert report["expense"] == "2.00"


def test_a_report_leaves_out_everybody_else(
    as_ana: TestClient, db: Session, ana: User, bruno: User
) -> None:
    _record(db, ana, "Mercado", ("expense", "10.00"))
    _record(db, bruno, "Mercado", ("expense", "99.00"))

    report = _report(as_ana)

    assert [row["expense"] for row in report["categories"]] == ["10.00"]
    assert report["expense"] == "10.00"


def test_a_month_without_transactions_adds_up_to_zero(as_ana: TestClient) -> None:
    assert _report(as_ana) == {
        "month": "2026-02",
        "income": "0.00",
        "expense": "0.00",
        "balance": "0.00",
        "categories": [],
    }


@pytest.mark.parametrize("query", [{}, {"month": "2026-13"}], ids=["missing", "invalid"])
def test_a_report_needs_a_month(as_ana: TestClient, query: dict[str, str]) -> None:
    assert as_ana.get(REPORT, params=query).status_code == 422


def test_a_report_needs_a_token(client: TestClient) -> None:
    assert client.get(REPORT, params={"month": "2026-02"}).status_code == 401
