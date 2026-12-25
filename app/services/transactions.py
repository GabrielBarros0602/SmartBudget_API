"""A user's income and expenses."""

from collections.abc import Mapping
from datetime import date
from typing import Any

from app.core.errors import FutureTransactionError, TransactionNotFoundError
from app.models import Transaction
from app.repositories.owned import Page
from app.repositories.transactions import TransactionRepository


class TransactionService:
    def __init__(self, transactions: TransactionRepository, today: date) -> None:
        self._transactions = transactions
        self._today = today

    def page(self, month: date | None, limit: int, offset: int) -> Page[Transaction]:
        return self._transactions.page_of(month, limit, offset)

    def get(self, transaction_id: int) -> Transaction:
        transaction = self._transactions.get(transaction_id)
        if transaction is None:
            raise TransactionNotFoundError
        return transaction

    def create(self, values: Mapping[str, Any]) -> Transaction:
        self._refuse_the_future(values)
        return self._transactions.add(Transaction(**values))

    def update(self, transaction_id: int, changes: Mapping[str, Any]) -> Transaction:
        """Change only what `changes` holds."""
        self._refuse_the_future(changes)
        transaction = self._transactions.update(transaction_id, changes)
        if transaction is None:
            raise TransactionNotFoundError
        return transaction

    def delete(self, transaction_id: int) -> None:
        if not self._transactions.delete(transaction_id):
            raise TransactionNotFoundError

    def _refuse_the_future(self, values: Mapping[str, Any]) -> None:
        if "occurred_on" in values and values["occurred_on"] > self._today:
            raise FutureTransactionError
