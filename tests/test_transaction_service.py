"""The rule on future dates, without a database or a request."""

from collections.abc import Mapping
from datetime import date
from typing import Any

import pytest

from app.core.errors import FutureTransactionError
from app.models import Transaction
from app.repositories.transactions import TransactionRepository
from app.services.transactions import TransactionService

TODAY, TOMORROW = date(2026, 7, 31), date(2026, 8, 1)


class Written(TransactionRepository):
    """Keeps the dates it was asked to write."""

    def __init__(self) -> None:
        self.dates: list[date | None] = []

    def add(self, row: Transaction) -> Transaction:
        self.dates.append(row.occurred_on)
        return row

    def update(self, row_id: int, changes: Mapping[str, Any]) -> Transaction:
        self.dates.append(changes.get("occurred_on"))
        return Transaction(**changes)


def test_today_is_the_last_day_a_transaction_can_have() -> None:
    written = Written()
    service = TransactionService(written, TODAY)

    service.create({"occurred_on": TODAY})
    service.update(1, {"occurred_on": TODAY})
    service.update(1, {"description": "Feira"})

    assert written.dates == [TODAY, TODAY, None]


def test_a_later_date_is_refused_before_anything_is_written() -> None:
    written = Written()
    service = TransactionService(written, TODAY)

    with pytest.raises(FutureTransactionError):
        service.create({"occurred_on": TOMORROW})
    with pytest.raises(FutureTransactionError):
        service.update(1, {"occurred_on": TOMORROW})

    assert written.dates == []
