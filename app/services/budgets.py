"""A user's spending limits."""

from datetime import date
from decimal import Decimal

from app.core.errors import BudgetNotFoundError
from app.models import Budget
from app.repositories.budgets import BudgetRepository
from app.repositories.owned import Page


class BudgetService:
    def __init__(self, budgets: BudgetRepository) -> None:
        self._budgets = budgets

    def page(self, month: date | None, limit: int, offset: int) -> Page[Budget]:
        return self._budgets.page_of(month, limit, offset)

    def get(self, budget_id: int) -> Budget:
        budget = self._budgets.get(budget_id)
        if budget is None:
            raise BudgetNotFoundError
        return budget

    def create(self, category_id: int, month: date, limit_amount: Decimal) -> Budget:
        return self._budgets.add(
            Budget(category_id=category_id, month=month, limit_amount=limit_amount)
        )

    def change_limit(self, budget_id: int, limit_amount: Decimal) -> Budget:
        budget = self._budgets.update(budget_id, {"limit_amount": limit_amount})
        if budget is None:
            raise BudgetNotFoundError
        return budget

    def delete(self, budget_id: int) -> None:
        if not self._budgets.delete(budget_id):
            raise BudgetNotFoundError
