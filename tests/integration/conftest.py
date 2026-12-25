"""PostgreSQL fixtures. Only tests marked `integration` ask for them."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import URL, Connection, Engine, create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.core import database
from app.core.config import get_settings
from app.core.database import Base
from app.core.security import create_access_token
from app.main import create_app
from app.models import User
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
def connection(migrated: Engine) -> Iterator[Connection]:
    """A connection whose work is undone after the test, even what was committed."""
    with migrated.connect() as connection:
        transaction = connection.begin()
        yield connection
        transaction.rollback()


@pytest.fixture
def db(connection: Connection) -> Iterator[Session]:
    with Session(connection, join_transaction_mode="create_savepoint") as session:
        yield session


@pytest.fixture
def api(connection: Connection, monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    """The application with its real `get_db`, working inside the test's transaction."""
    sessions = sessionmaker(**database.SessionLocal.kw)
    sessions.configure(bind=connection, join_transaction_mode="create_savepoint")
    monkeypatch.setattr(database, "SessionLocal", sessions)
    return create_app()


@pytest.fixture
def client(api: FastAPI) -> TestClient:
    return TestClient(api)


@pytest.fixture
def ana(db: Session) -> User:
    return _account(db, "ana@example.com")


@pytest.fixture
def bruno(db: Session) -> User:
    return _account(db, "bruno@example.com")


@pytest.fixture
def as_ana(api: FastAPI, ana: User) -> TestClient:
    return _signed_in(api, ana)


@pytest.fixture
def as_bruno(api: FastAPI, bruno: User) -> TestClient:
    return _signed_in(api, bruno)


def _signed_in(api: FastAPI, user: User) -> TestClient:
    token = create_access_token(user.id, get_settings().secret_key.get_secret_value())
    return TestClient(api, headers={"Authorization": f"Bearer {token}"})


def _account(db: Session, email: str) -> User:
    user = User(email=email, password_hash="hash")
    db.add(user)
    db.flush()
    return user
