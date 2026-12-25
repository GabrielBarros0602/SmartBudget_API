"""The signed-in user's categories."""

from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.dependencies import Categories
from app.models import Category
from app.repositories.owned import Page
from app.schemas.categories import CategoryCreate, CategoryRead, CategoryUpdate
from app.schemas.common import PageQuery, PageRead, RowId

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=PageRead[CategoryRead], summary="List categories by name")
def list_categories(page: Annotated[PageQuery, Query()], categories: Categories) -> Page[Category]:
    return categories.page(page.limit, page.offset)


@router.post(
    "",
    response_model=CategoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a category",
)
def create_category(body: CategoryCreate, categories: Categories) -> Category:
    return categories.create(body.name)


@router.get("/{category_id}", response_model=CategoryRead, summary="Read a category")
def read_category(category_id: RowId, categories: Categories) -> Category:
    return categories.get(category_id)


@router.patch("/{category_id}", response_model=CategoryRead, summary="Rename a category")
def update_category(category_id: RowId, body: CategoryUpdate, categories: Categories) -> Category:
    return categories.rename(category_id, body.name)


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a category without transactions",
)
def delete_category(category_id: RowId, categories: Categories) -> None:
    categories.delete(category_id)
