"""The signed-in user's spending limits."""

from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.dependencies import Budgets
from app.repositories.owned import Page
from app.schemas.budgets import BudgetCreate, BudgetRead, BudgetUpdate
from app.schemas.common import MonthPageQuery, PageRead, RowId
from app.services.budgets import BudgetReading

router = APIRouter(prefix="/budgets", tags=["budgets"])


@router.get("", response_model=PageRead[BudgetRead], summary="List budgets, the latest month first")
def list_budgets(
    query: Annotated[MonthPageQuery, Query()], budgets: Budgets
) -> Page[BudgetReading]:
    return budgets.page(query.month, query.limit, query.offset)


@router.post(
    "",
    response_model=BudgetRead,
    status_code=status.HTTP_201_CREATED,
    summary="Limit a category's spending in a month",
)
def create_budget(body: BudgetCreate, budgets: Budgets) -> BudgetReading:
    return budgets.create(body.category_id, body.month, body.limit_amount)


@router.get("/{budget_id}", response_model=BudgetRead, summary="Read a budget")
def read_budget(budget_id: RowId, budgets: Budgets) -> BudgetReading:
    return budgets.get(budget_id)


@router.patch("/{budget_id}", response_model=BudgetRead, summary="Change a budget's limit")
def update_budget(budget_id: RowId, body: BudgetUpdate, budgets: Budgets) -> BudgetReading:
    return budgets.change_limit(budget_id, body.limit_amount)


@router.delete(
    "/{budget_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a budget",
)
def delete_budget(budget_id: RowId, budgets: Budgets) -> None:
    budgets.delete(budget_id)
