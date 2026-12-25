"""A user's categories."""

from app.core.errors import CategoryInUseError, CategoryNameTakenError
from app.models import Category
from app.repositories.owned import OwnedRepository


class CategoryRepository(OwnedRepository[Category]):
    model = Category
    # The database's own collation compares bytes, which puts "Água" after "Zoo".
    order = (Category.name.collate("pt-BR-x-icu"),)
    refused_by = {
        "uq_categories_user_id_name_lower": CategoryNameTakenError,
        "fk_transactions_category_id_user_id_categories": CategoryInUseError,
    }
