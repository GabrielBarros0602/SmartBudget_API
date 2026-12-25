"""Which day it is for the user."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

# shortcut: one time zone for everybody, until an account can choose its own.
USER_TIME_ZONE = ZoneInfo("America/Sao_Paulo")


def day_of(instant: datetime) -> date:
    """After 21:00 in São Paulo, UTC is already on the next day."""
    return instant.astimezone(USER_TIME_ZONE).date()
