"""A user's categories."""

from app.core.errors import CategoryNotFoundError
from app.models import Category
from app.repositories.categories import CategoryRepository
from app.repositories.owned import Page


class CategoryService:
    def __init__(self, categories: CategoryRepository) -> None:
        self._categories = categories

    def page(self, limit: int, offset: int) -> Page[Category]:
        return self._categories.page(limit, offset)

    def get(self, category_id: int) -> Category:
        category = self._categories.get(category_id)
        if category is None:
            raise CategoryNotFoundError
        return category

    def create(self, name: str) -> Category:
        return self._categories.add(Category(name=name))

    def rename(self, category_id: int, name: str) -> Category:
        category = self._categories.update(category_id, {"name": name})
        if category is None:
            raise CategoryNotFoundError
        return category

    def delete(self, category_id: int) -> None:
        if not self._categories.delete(category_id):
            raise CategoryNotFoundError
