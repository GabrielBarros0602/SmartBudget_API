"""Two users, one database: neither reaches what belongs to the other."""

import pytest
from sqlalchemy.orm import Session

from app.core.errors import NotAuthenticatedError
from app.models import Category, User
from app.repositories.categories import CategoryRepository

pytestmark = pytest.mark.integration


@pytest.fixture
def of_ana(db: Session, ana: User) -> CategoryRepository:
    return CategoryRepository(db, ana.id)


@pytest.fixture
def of_bruno(db: Session, bruno: User) -> CategoryRepository:
    return CategoryRepository(db, bruno.id)


def test_a_user_reaches_its_own_row(of_ana: CategoryRepository) -> None:
    food = of_ana.add(Category(name="Food"))

    assert of_ana.get(food.id) is food


def test_a_row_of_somebody_else_reads_as_missing(
    of_ana: CategoryRepository, of_bruno: CategoryRepository
) -> None:
    # Both repositories share the session, so the row is loaded in it already.
    food = of_ana.add(Category(name="Food"))

    assert of_bruno.get(food.id) is None


def test_a_row_of_somebody_else_cannot_be_deleted(
    of_ana: CategoryRepository, of_bruno: CategoryRepository
) -> None:
    food = of_ana.add(Category(name="Food"))

    assert not of_bruno.delete(food.id)
    assert of_ana.get(food.id) is food


def test_a_user_deletes_only_the_row_it_names(of_ana: CategoryRepository) -> None:
    food = of_ana.add(Category(name="Food"))
    rent = of_ana.add(Category(name="Rent"))

    assert of_ana.delete(food.id)
    assert of_ana.get(food.id) is None
    assert of_ana.get(rent.id) is rent
    assert not of_ana.delete(food.id)


def test_a_row_cannot_be_stored_under_somebody_else(
    of_ana: CategoryRepository, of_bruno: CategoryRepository, ana: User
) -> None:
    forged = of_bruno.add(Category(user_id=ana.id, name="Food"))

    assert of_ana.get(forged.id) is None
    assert of_bruno.get(forged.id) is forged


def test_a_row_of_somebody_else_cannot_be_changed(
    of_ana: CategoryRepository, of_bruno: CategoryRepository
) -> None:
    food = of_ana.add(Category(name="Food"))

    assert of_bruno.update(food.id, {"name": "Mine"}) is None
    assert food.name == "Food"


def test_a_change_cannot_give_a_row_away(
    of_ana: CategoryRepository, of_bruno: CategoryRepository, bruno: User
) -> None:
    food = of_ana.add(Category(name="Food"))

    changed = of_ana.update(food.id, {"name": "Meals", "user_id": bruno.id})

    assert changed is food
    assert food.name == "Meals"
    assert of_bruno.get(food.id) is None


def test_a_page_holds_only_its_owner_rows(
    of_ana: CategoryRepository, of_bruno: CategoryRepository
) -> None:
    food = of_ana.add(Category(name="Food"))
    of_bruno.add(Category(name="Rent"))

    assert of_ana.page(limit=10, offset=0) == ([food], 1)


def test_an_owner_who_deleted_the_account_meanwhile_is_nobody(db: Session) -> None:
    with pytest.raises(NotAuthenticatedError):
        CategoryRepository(db, owner_id=0).add(Category(name="Food"))
