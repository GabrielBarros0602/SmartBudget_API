"""Which databases the integration suite uses, and the guard on recreating them."""

from sqlalchemy import URL, create_engine, make_url, text

SUFFIX = "_test"


def integration_url(application_url: str, override: str | None) -> URL:
    """The suite's own database: `override`, or one beside the application's."""
    if override:
        return make_url(override)
    return make_url(application_url).set(database=f"smartbudget{SUFFIX}")


def models_url(url: URL) -> URL:
    """The second database, built from the models to compare the migrated one with."""
    return url.set(database=f"{_guarded_name(url).removesuffix(SUFFIX)}_models{SUFFIX}")


def recreate(url: URL) -> None:
    """Drop the database, if it exists, and create it empty."""
    name = _guarded_name(url)
    admin = create_engine(
        url.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
        connect_args={"connect_timeout": 3},
    )
    quoted = admin.dialect.identifier_preparer.quote(name)
    try:
        with admin.connect() as connection:
            # FORCE closes connections a previous, interrupted run left open.
            connection.execute(text(f"DROP DATABASE IF EXISTS {quoted} WITH (FORCE)"))
            connection.execute(text(f"CREATE DATABASE {quoted}"))
    finally:
        admin.dispose()


def _guarded_name(url: URL) -> str:
    name = url.database or ""
    if not name.endswith(SUFFIX):
        raise ValueError(
            f"Refusing to use database {name!r}: the integration suite drops the database "
            f"it is given, so the name has to end in {SUFFIX!r}."
        )
    return name
