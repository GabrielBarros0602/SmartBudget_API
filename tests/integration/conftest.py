"""PostgreSQL fixtures. Only tests marked `integration` ask for them."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import Base
from tests.integration.databases import integration_url, models_url, recreate

ALEMBIC_INI = Path(__file__).parents[2] / "alembic.ini"


@pytest.fixture(scope="session")
def database_url() -> URL:
    """The address of an empty database, recreated for this run."""
    url = integration_url(get_settings().database_url, os.environ.get("TEST_DATABASE_URL"))
    try:
        recreate(url)
    except OperationalError as error:
        # Stop rather than skip: a skipped suite looks like a passing one.
        pytest.exit(
            f"The integration tests need PostgreSQL at {url.host}:{url.port}, and it did not "
            "accept the connection. Start it with `docker compose up -d db`, or leave these "
            f'tests out with `pytest -m "not integration"`.\n\n{error.orig}',
            returncode=1,
        )
    return url


@pytest.fixture(scope="session")
def migrated(database_url: URL) -> Iterator[Engine]:
    """A database built by the migrations, as every real one is."""
    config = Config(ALEMBIC_INI)
    # Alembic reads % as interpolation, and a password may contain one.
    url = database_url.render_as_string(hide_password=False).replace("%", "%%")
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")

    engine = create_engine(database_url)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def declared(database_url: URL) -> Iterator[Engine]:
    """A database built from the models alone, without any migration."""
    url = models_url(database_url)
    recreate(url)

    engine = create_engine(url)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db(migrated: Engine) -> Iterator[Session]:
    """A session whose work is undone after the test, even what the test commits."""
    with migrated.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()
