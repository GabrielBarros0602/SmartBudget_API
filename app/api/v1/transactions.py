"""The signed-in user's income and expenses."""

from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.dependencies import Transactions
from app.models import Transaction
from app.repositories.owned import Page
from app.schemas.common import PageRead, RowId
from app.schemas.transactions import (
    TransactionCreate,
    TransactionQuery,
    TransactionRead,
    TransactionUpdate,
)

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get(
    "",
    response_model=PageRead[TransactionRead],
    summary="List transactions, the latest first",
)
def list_transactions(
    query: Annotated[TransactionQuery, Query()], transactions: Transactions
) -> Page[Transaction]:
    return transactions.page(query.month, query.limit, query.offset)


@router.post(
    "",
    response_model=TransactionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record a transaction",
)
def create_transaction(body: TransactionCreate, transactions: Transactions) -> Transaction:
    return transactions.create(body.model_dump())


@router.get("/{transaction_id}", response_model=TransactionRead, summary="Read a transaction")
def read_transaction(transaction_id: RowId, transactions: Transactions) -> Transaction:
    return transactions.get(transaction_id)


@router.patch("/{transaction_id}", response_model=TransactionRead, summary="Change a transaction")
def update_transaction(
    transaction_id: RowId, body: TransactionUpdate, transactions: Transactions
) -> Transaction:
    return transactions.update(transaction_id, body.model_dump())


@router.delete(
    "/{transaction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a transaction for good",
)
def delete_transaction(transaction_id: RowId, transactions: Transactions) -> None:
    transactions.delete(transaction_id)
