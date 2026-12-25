"""A user's spending limits."""

from datetime import date

from app.core.errors import BudgetExistsError, CategoryNotFoundError
from app.models import Budget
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
