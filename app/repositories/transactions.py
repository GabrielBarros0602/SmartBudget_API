"""A user's income and expenses."""

from calendar import monthrange
from datetime import date

from app.core.errors import CategoryNotFoundError
from app.models import Transaction
from app.repositories.owned import OwnedRepository, Page


class TransactionRepository(OwnedRepository[Transaction]):
    model = Transaction
    order = (Transaction.occurred_on.desc(), Transaction.id.desc())
    # The key holds the owner too, so this is also somebody else's category.
    refused_by = {"fk_transactions_category_id_user_id_categories": CategoryNotFoundError}

    def page_of(self, month: date | None, limit: int, offset: int) -> Page[Transaction]:
        """Every transaction, or those of the month that starts on the given day."""
        if month is None:
            return self.page(limit, offset)
        last_day = month.replace(day=monthrange(month.year, month.month)[1])
        return self.page(limit, offset, Transaction.occurred_on.between(month, last_day))
