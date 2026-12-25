"""Turns a constraint the database refused into the error a client is told about."""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager

import psycopg
from sqlalchemy.exc import IntegrityError

from app.core.errors import DomainError


@contextmanager
def refusals(errors: Mapping[str, type[DomainError]]) -> Iterator[None]:
    """Raise the error given for the constraint's name; any other goes through.

    Nothing is checked before writing: two requests could both pass the check.
    """
    try:
        yield
    except IntegrityError as error:
        name = error.orig.diag.constraint_name if isinstance(error.orig, psycopg.Error) else None
        if name is not None and name in errors:
            raise errors[name] from error
        raise
