"""PostgreSQL enforces every rule ADR-003 records, whatever code writes the row.

A refusal is matched by constraint name from the driver's diagnostics, the way
the API will translate it, so a row refused for another reason fails the test.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from decimal import Decimal

import psycopg
import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models import Budget, Category, Transaction, User

pytestmark = pytest.mark.integration


@pytest.fixture
def ana(db: Session) -> User:
    return _saved(db, User(email="ana@example.com", password_hash="hash"))


@pytest.fixture
def bruno(db: Session) -> User:
    return _saved(db, User(email="bruno@example.com", password_hash="hash"))


@pytest.fixture
def food(db: Session, ana: User) -> Category:
    """A category that belongs to Ana."""
    return _saved(db, Category(user_id=ana.id, name="Food"))


def _saved[Row: Base](db: Session, row: Row) -> Row:
    db.add(row)
    db.flush()
    return row


def _expense(category: Category, amount: str = "10.00") -> Transaction:
    return Transaction(
        user_id=category.user_id,
        category_id=category.id,
        kind="expense",
        amount=Decimal(amount),
        occurred_on=date(2026, 12, 24),
    )


def _budget(category: Category, limit: str = "500.00") -> Budget:
    return Budget(
        user_id=category.user_id,
        category_id=category.id,
        month=date(2026, 12, 1),
        limit_amount=Decimal(limit),
    )


def _count(db: Session, model: type[Base]) -> int | None:
    return db.scalar(select(func.count()).select_from(model))


@contextmanager
def _refused_by(constraint: str) -> Iterator[None]:
    with pytest.raises(IntegrityError) as caught:
        yield
    error = caught.value.orig
    assert isinstance(error, psycopg.Error)
    assert error.diag.constraint_name == constraint


# Decision 1: the amount is always positive.


def test_the_smallest_amount_is_stored_to_the_cent(db: Session, food: Category) -> None:
    expense = _saved(db, _expense(food, "0.01"))
    db.expire(expense)

    assert expense.amount == Decimal("0.01")


@pytest.mark.parametrize("amount", ["0.00", "-0.01"])
def test_an_amount_that_is_not_positive_is_refused(
    db: Session, food: Category, amount: str
) -> None:
    with _refused_by("ck_transactions_amount_positive"):
        _saved(db, _expense(food, amount))


# Decision 2: kind is one of two values.


def test_an_income_is_accepted(db: Session, food: Category) -> None:
    income = _expense(food)
    income.kind = "income"

    assert _saved(db, income).id


def test_an_unknown_kind_is_refused(db: Session, food: Category) -> None:
    refund = _expense(food)
    refund.kind = "refund"

    with _refused_by("ck_transactions_kind_valid"):
        _saved(db, refund)


# Decision 3: a category with transactions cannot be deleted.


def test_a_category_with_transactions_cannot_be_deleted(db: Session, food: Category) -> None:
    _saved(db, _expense(food))

    with _refused_by("fk_transactions_category_id_user_id_categories"):
        db.execute(delete(Category).where(Category.id == food.id))


def test_a_transaction_needs_a_category(db: Session, food: Category) -> None:
    uncategorised = _expense(food)
    uncategorised.category_id = None  # type: ignore[assignment]

    with pytest.raises(IntegrityError) as caught:
        _saved(db, uncategorised)

    assert isinstance(caught.value.orig, psycopg.errors.NotNullViolation)
    assert caught.value.orig.diag.column_name == "category_id"


def test_deleting_a_user_deletes_everything_it_owns_and_nothing_else(
    db: Session, ana: User, bruno: User, food: Category
) -> None:
    # The key that protects a used category must not block this: the category
    # and its transactions go in the same statement.
    _saved(db, _expense(food))
    _saved(db, _budget(food))
    _saved(db, Category(user_id=bruno.id, name="Rent"))

    db.execute(delete(User).where(User.id == ana.id))

    assert _count(db, Transaction) == 0
    assert _count(db, Budget) == 0
    assert db.scalars(select(Category.name)).all() == ["Rent"]


# Decision 4: a row and its category have the same owner.


def test_a_transaction_cannot_use_another_users_category(
    db: Session, bruno: User, food: Category
) -> None:
    expense = _expense(food)
    expense.user_id = bruno.id

    with _refused_by("fk_transactions_category_id_user_id_categories"):
        _saved(db, expense)


def test_a_budget_cannot_use_another_users_category(
    db: Session, bruno: User, food: Category
) -> None:
    budget = _budget(food)
    budget.user_id = bruno.id

    with _refused_by("fk_budgets_category_id_user_id_categories"):
        _saved(db, budget)


def test_a_budget_goes_with_its_category(db: Session, food: Category) -> None:
    _saved(db, _budget(food))

    db.execute(delete(Category).where(Category.id == food.id))

    assert _count(db, Budget) == 0


# Decision 5: one budget per category per month.


@pytest.mark.parametrize("limit", ["0.00", "-0.01"])
def test_a_limit_that_is_not_positive_is_refused(db: Session, food: Category, limit: str) -> None:
    with _refused_by("ck_budgets_limit_amount_positive"):
        _saved(db, _budget(food, limit))


def test_a_budget_month_is_its_first_day(db: Session, food: Category) -> None:
    budget = _budget(food)
    budget.month = date(2026, 12, 2)

    with _refused_by("ck_budgets_month_first_day"):
        _saved(db, budget)


def test_a_category_has_one_budget_per_month(db: Session, food: Category) -> None:
    _saved(db, _budget(food))
    january = _budget(food)
    january.month = date(2027, 1, 1)
    _saved(db, january)

    with _refused_by("uq_budgets_user_id_category_id_month"):
        _saved(db, _budget(food))


# Uniqueness falls on the normalised value.


def test_an_email_is_one_account_whatever_its_case(db: Session, ana: User) -> None:
    with _refused_by("uq_users_email_lower"):
        _saved(db, User(email="ANA@example.com", password_hash="hash"))


def test_a_category_name_is_unique_per_user_whatever_its_case(
    db: Session, bruno: User, food: Category
) -> None:
    _saved(db, Category(user_id=bruno.id, name="Food"))

    with _refused_by("uq_categories_user_id_name_lower"):
        _saved(db, Category(user_id=food.user_id, name="FOOD"))


def test_a_blank_category_name_is_refused(db: Session, ana: User) -> None:
    with _refused_by("ck_categories_name_not_blank"):
        _saved(db, Category(user_id=ana.id, name="   "))
