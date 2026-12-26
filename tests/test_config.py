"""The application refuses to start on an unsafe configuration."""

import pytest
from pydantic import ValidationError
from sqlalchemy import make_url

from app.core.config import Settings

DATABASE_URL = "postgresql+psycopg://someone:password@localhost/smartbudget"


@pytest.fixture(autouse=True)
def only_the_values_a_test_sets(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.setenv("DATABASE_URL", DATABASE_URL)
    monkeypatch.delenv("SECRET_KEY", raising=False)


def test_a_secret_key_is_required() -> None:
    with pytest.raises(ValidationError, match="secret_key"):
        Settings()


def test_a_short_secret_key_is_refused_without_being_printed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The error is raised while starting, so it ends up in the deploy's log.
    short = "thirty-one-characters-are-short"
    monkeypatch.setenv("SECRET_KEY", short)

    with pytest.raises(ValidationError, match="secret_key") as caught:
        Settings()

    assert len(short) == 31
    assert short not in str(caught.value)


@pytest.mark.parametrize("scheme", ["postgresql", "postgresql+psycopg"])
def test_an_address_as_the_host_gives_it_uses_the_installed_driver(
    monkeypatch: pytest.MonkeyPatch, scheme: str
) -> None:
    monkeypatch.setenv("SECRET_KEY", "x" * 32)
    monkeypatch.setenv("DATABASE_URL", f"{scheme}://ana:secret@db.example/main?sslmode=require")

    url = make_url(Settings().database_url)

    assert url.drivername == "postgresql+psycopg"
    assert url.query == {"sslmode": "require"}
