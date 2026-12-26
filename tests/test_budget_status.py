"""When spending becomes a warning, to the cent."""

from decimal import Decimal

import pytest

from app.services.budgets import status_of


@pytest.mark.parametrize(
    ("spent", "status"),
    [
        ("0.00", "ok"),
        ("799.99", "ok"),
        ("800.00", "warning"),
        ("999.99", "warning"),
        ("1000.00", "reached"),
        ("1000.01", "reached"),
    ],
)
def test_a_threshold_counts_from_the_cent_that_meets_it(spent: str, status: str) -> None:
    assert status_of(Decimal(spent), Decimal("1000.00")) == status


@pytest.mark.parametrize(
    ("spent", "limit", "status"),
    [
        # 80% of the limit falls between two cents.
        ("0.02", "0.03", "ok"),
        ("26.66", "33.33", "ok"),
        ("26.67", "33.33", "warning"),
        ("0.01", "0.01", "reached"),
        # Rounded to two decimals, both would read as 80.00%.
        ("7999999999.98", "9999999999.99", "ok"),
        ("8000000000.00", "9999999999.99", "warning"),
    ],
)
def test_a_threshold_is_not_rounded(spent: str, limit: str, status: str) -> None:
    assert status_of(Decimal(spent), Decimal(limit)) == status
