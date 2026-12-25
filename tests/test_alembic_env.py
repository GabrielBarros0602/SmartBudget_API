"""Running Alembic inside another process, as the integration harness does."""

import logging
from io import StringIO
from pathlib import Path

from alembic import command
from alembic.config import Config

ALEMBIC_INI = Path(__file__).parents[1] / "alembic.ini"


def test_running_a_migration_leaves_the_application_loggers_on() -> None:
    logger = logging.getLogger("app.api.health")

    # sql=True renders the migration without connecting, so no database is needed.
    command.upgrade(Config(ALEMBIC_INI, output_buffer=StringIO()), "head", sql=True)

    assert not logger.disabled
