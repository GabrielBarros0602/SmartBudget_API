"""The migrated schema is the one the models declare, as PostgreSQL prints both.

`alembic check` does not compare the expression of a CHECK, so a constraint
edited in a model without a migration would pass it.
"""

import pytest
from sqlalchemy import Engine, text

pytestmark = pytest.mark.integration

CONSTRAINTS = """
    SELECT conrelid::regclass || '.' || conname, pg_get_constraintdef(oid)
    FROM pg_constraint
    WHERE connamespace = 'public'::regnamespace
      AND conrelid::regclass::text <> 'alembic_version'
"""

INDEXES = """
    SELECT tablename || '.' || indexname, indexdef
    FROM pg_indexes
    WHERE schemaname = 'public' AND tablename <> 'alembic_version'
"""


def _definitions(engine: Engine, query: str) -> dict[str, str]:
    with engine.connect() as connection:
        return {name: definition for name, definition in connection.execute(text(query))}


@pytest.mark.parametrize("query", [CONSTRAINTS, INDEXES], ids=["constraints", "indexes"])
def test_the_migrations_build_what_the_models_declare(
    migrated: Engine, declared: Engine, query: str
) -> None:
    expected = _definitions(declared, query)

    assert expected
    assert _definitions(migrated, query) == expected
