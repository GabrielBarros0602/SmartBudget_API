"""A user's spending limits."""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from sqlalchemy import and_, func, select

from app.core.errors import BudgetExistsError, CategoryNotFoundError
from app.models import Budget, Transaction
from app.repositories.owned import OwnedRepository, Page


class BudgetRepository(OwnedRepository[Budget]):
    model = Budget
    order = (Budget.month.desc(), Budget.id.asc())
    refused_by = {
        "uq_budgets_user_id_category_id_month": BudgetExistsError,
        # The key holds the owner too, so this is also somebody else's category.
        "fk_budgets_category_id_user_id_categories": CategoryNotFoundError,
    }

    def page_of(self, month: date | None, limit: int, offset: int) -> Page[Budget]:
        """Every budget, or those of the month that starts on the given day."""
        if month is None:
            return self.page(limit, offset)
        return self.page(limit, offset, Budget.month == month)

    def spent_on(self, budgets: Sequence[Budget]) -> dict[int, Decimal]:
        """The expenses in the category and month of each budget, by its id."""
        rows = self._read(
            select(Budget.id, func.sum(Transaction.amount))
            .join_from(
                Budget,
                Transaction,
                and_(
                    Transaction.user_id == Budget.user_id,
                    Transaction.category_id == Budget.category_id,
                    Transaction.kind == "expense",
                    Transaction.occurred_on >= Budget.month,
                    Transaction.occurred_on < Budget.month + func.make_interval(0, 1),
                ),
            )
            .where(Budget.id.in_([budget.id for budget in budgets]))
            .group_by(Budget.id)
        )
        # A budget without expenses has no row.
        spent = {budget.id: Decimal("0.00") for budget in budgets}
        return spent | {budget_id: total for budget_id, total in rows}
