"""A user's spending limits, and how close spending is to each (ADR-007)."""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Literal, NamedTuple

from app.core.errors import BudgetNotFoundError
from app.models import Budget
from app.repositories.budgets import BudgetRepository
from app.repositories.owned import Page

type Status = Literal["ok", "warning", "reached"]


class BudgetReading(NamedTuple):
    id: int
    category_id: int
    month: date
    limit_amount: Decimal
    spent: Decimal
    status: Status


def status_of(spent: Decimal, limit: Decimal) -> Status:
    """A threshold counts as crossed when spending is exactly on it."""
    if spent >= limit:
        return "reached"
    # Multiplied, never divided: a rounded percentage could cross the line alone.
    if spent * 100 >= limit * 80:
        return "warning"
    return "ok"


class BudgetService:
    def __init__(self, budgets: BudgetRepository) -> None:
        self._budgets = budgets

    def page(self, month: date | None, limit: int, offset: int) -> Page[BudgetReading]:
        budgets, total = self._budgets.page_of(month, limit, offset)
        return Page(self._read(budgets), total)

    def get(self, budget_id: int) -> BudgetReading:
        return self._read_one(self._budgets.get(budget_id))

    def create(self, category_id: int, month: date, limit_amount: Decimal) -> BudgetReading:
        budget = Budget(category_id=category_id, month=month, limit_amount=limit_amount)
        return self._read_one(self._budgets.add(budget))

    def change_limit(self, budget_id: int, limit_amount: Decimal) -> BudgetReading:
        return self._read_one(self._budgets.update(budget_id, {"limit_amount": limit_amount}))

    def delete(self, budget_id: int) -> None:
        if not self._budgets.delete(budget_id):
            raise BudgetNotFoundError

    def _read_one(self, budget: Budget | None) -> BudgetReading:
        if budget is None:
            raise BudgetNotFoundError
        return self._read([budget])[0]

    def _read(self, budgets: Sequence[Budget]) -> list[BudgetReading]:
        spent = self._budgets.spent_on(budgets)
        return [
            BudgetReading(
                budget.id,
                budget.category_id,
                budget.month,
                budget.limit_amount,
                spent[budget.id],
                status_of(spent[budget.id], budget.limit_amount),
            )
            for budget in budgets
        ]
