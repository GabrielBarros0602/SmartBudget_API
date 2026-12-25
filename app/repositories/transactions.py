"""A user's income and expenses."""

from calendar import monthrange
from datetime import date
from decimal import Decimal
from typing import NamedTuple

from sqlalchemy import ColumnElement, func, select

from app.core.errors import CategoryNotFoundError
from app.models import Category, Transaction
from app.repositories.categories import CategoryRepository
from app.repositories.owned import OwnedRepository, Page

ZERO = Decimal("0.00")


class CategoryTotals(NamedTuple):
    category_id: int
    name: str
    income: Decimal
    expense: Decimal


class TransactionRepository(OwnedRepository[Transaction]):
    model = Transaction
    order = (Transaction.occurred_on.desc(), Transaction.id.desc())
    # The key holds the owner too, so this is also somebody else's category.
    refused_by = {"fk_transactions_category_id_user_id_categories": CategoryNotFoundError}

    def page_of(self, month: date | None, limit: int, offset: int) -> Page[Transaction]:
        """Every transaction, or those of the month that starts on the given day."""
        if month is None:
            return self.page(limit, offset)
        return self.page(limit, offset, _within(month))

    def totals_of(self, month: date) -> list[CategoryTotals]:
        """What each category moved in the month, in alphabetical order."""
        rows = self._read(
            select(Category.id, Category.name, _sum_of("income"), _sum_of("expense"))
            .join_from(Transaction, Category, Transaction.category_id == Category.id)
            .where(_within(month))
            .group_by(Category.id)
            .order_by(*CategoryRepository.order)
        )
        return [CategoryTotals(*row) for row in rows]


def _within(month: date) -> ColumnElement[bool]:
    last_day = month.replace(day=monthrange(month.year, month.month)[1])
    return Transaction.occurred_on.between(month, last_day)


def _sum_of(kind: str) -> ColumnElement[Decimal]:
    # The sum of no rows is null, not zero.
    return func.coalesce(func.sum(Transaction.amount).filter(Transaction.kind == kind), ZERO)
