"""Database engine, session factory and the declarative Base."""

from collections.abc import Generator

from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

# Predictable names are what the API matches a violation by, through the
# driver's diagnostics — never by the text of the error message.
NAMING_CONVENTION = {
    "pk": "pk_%(table_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
}


class Base(DeclarativeBase):
    """Base class every ORM model inherits from.

    Collects table definitions in Base.metadata, which is what Alembic
    reads to generate migrations.
    """

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


engine = create_engine(
    get_settings().database_url,
    pool_pre_ping=True,
    # libpq waits forever by default, so an unreachable database would hang the
    # request instead of failing it — the readiness probe included.
    connect_args={"connect_timeout": 3},
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session]:
    """Yield a session for one request: committed at the end, or undone.

    One request is one transaction. If the endpoint raises, the commit is
    skipped and closing undoes the work. The finally block runs either way,
    so the connection always returns to the pool.
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    finally:
        db.close()
