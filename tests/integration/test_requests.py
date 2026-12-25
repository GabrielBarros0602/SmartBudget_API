"""One request is one transaction, through the real `get_db`."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, create_engine, event, func, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import DbSession
from app.core import database
from app.core.errors import InvalidCredentialsError
from app.main import create_app
from app.models import User

pytestmark = pytest.mark.integration


def test_a_request_that_fails_leaves_nothing_behind(api: FastAPI, db: Session) -> None:
    @api.post("/fails-halfway")
    def fails_halfway(session: DbSession) -> None:
        session.add(User(email="ana@example.com", password_hash="hash"))
        session.flush()
        raise InvalidCredentialsError

    assert TestClient(api).post("/fails-halfway").status_code == 401
    assert db.scalar(select(func.count()).select_from(User)) == 0


def test_a_commit_that_fails_is_not_answered_as_a_success(api: FastAPI) -> None:
    @api.post("/fails-on-commit")
    def fails_on_commit(session: DbSession) -> None:
        # Two accounts with one email: refused when the commit sends them.
        for _ in range(2):
            session.add(User(email="ana@example.com", password_hash="hash"))

    client = TestClient(api, raise_server_exceptions=False)

    assert client.post("/fails-on-commit").status_code == 500


def test_readiness_answers_for_the_real_database(client: TestClient) -> None:
    assert client.get("/health/ready").status_code == 200


def test_readiness_is_503_when_nothing_answers(monkeypatch: pytest.MonkeyPatch) -> None:
    nowhere = create_engine("postgresql+psycopg://x:x@127.0.0.1:1/x")
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(nowhere))

    assert TestClient(create_app()).get("/health/ready").status_code == 503


def test_readiness_is_503_when_the_connection_is_lost_on_the_way(
    migrated: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = create_engine(migrated.url)

    @event.listens_for(engine, "begin")
    def lose_the_connection(connection: Connection) -> None:
        pid = connection.connection.driver_connection.info.backend_pid  # type: ignore[union-attr]
        with migrated.connect() as other:
            other.execute(text("SELECT pg_terminate_backend(:pid)"), {"pid": pid})

    monkeypatch.setattr(database, "SessionLocal", sessionmaker(engine))

    assert TestClient(create_app()).get("/health/ready").status_code == 503
