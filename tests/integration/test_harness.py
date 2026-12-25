"""The harness itself: it never touches a real database, and tests never leak."""

import pytest
from sqlalchemy import Engine, func, make_url, select
from sqlalchemy.orm import Session

from app.models import User
from tests.integration.databases import integration_url, models_url, recreate

APPLICATION_URL = "postgresql+psycopg://someone:secret@db.example:5433/smartbudget"


def test_the_suite_uses_its_own_database_on_the_same_server() -> None:
    url = integration_url(APPLICATION_URL, None)

    assert url == make_url(APPLICATION_URL).set(database="smartbudget_test")
    assert models_url(url).database == "smartbudget_models_test"


def test_an_override_replaces_the_whole_address() -> None:
    override = "postgresql+psycopg://ci:ci@localhost:6000/other_test"

    assert integration_url(APPLICATION_URL, override) == make_url(override)


@pytest.mark.parametrize("name", ["smartbudget", "smartbudget_test_backup", ""])
def test_a_database_not_named_for_tests_is_never_recreated(name: str) -> None:
    url = make_url(APPLICATION_URL).set(database=name)

    with pytest.raises(ValueError, match="has to end in '_test'"):
        recreate(url)


@pytest.mark.integration
def test_what_a_test_commits_is_not_there_for_the_next(db: Session, migrated: Engine) -> None:
    db.add(User(email="ana@example.com", password_hash="hash"))
    db.commit()

    count = select(func.count()).select_from(User)
    assert db.scalar(count) == 1
    with migrated.connect() as another_connection:
        assert another_connection.scalar(count) == 0
