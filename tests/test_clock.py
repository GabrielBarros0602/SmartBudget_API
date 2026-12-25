"""Which day a moment belongs to."""

from datetime import UTC, date, datetime

from app.core.clock import day_of


def test_a_day_ends_at_midnight_in_sao_paulo_not_in_utc() -> None:
    assert day_of(datetime(2026, 8, 1, 2, 59, tzinfo=UTC)) == date(2026, 7, 31)
    assert day_of(datetime(2026, 8, 1, 3, 0, tzinfo=UTC)) == date(2026, 8, 1)
