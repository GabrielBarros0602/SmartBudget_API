"""How many attempts an address gets, and what counts as one address."""

import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.core.errors import TooManyAttemptsError
from app.services.attempts import LIMIT, WINDOW_SECONDS, Attempts, source_of


class Clock:
    now = 1000.0

    def __call__(self) -> float:
        return self.now


def _allowed(attempts: Attempts, source: str) -> bool:
    try:
        attempts.take(source)
    except TooManyAttemptsError:
        return False
    return True


def test_an_address_gets_ten_attempts_and_the_others_keep_theirs() -> None:
    attempts = Attempts()

    assert [_allowed(attempts, "a") for _ in range(11)] == [True] * 10 + [False]
    assert _allowed(attempts, "b")


def test_an_attempt_is_forgotten_fifteen_minutes_after_it_was_made() -> None:
    clock = Clock()
    attempts = Attempts(clock)
    attempts.take("a")
    clock.now += 60
    for _ in range(LIMIT - 1):
        attempts.take("a")

    clock.now = 1000.0 + WINDOW_SECONDS - 1
    assert not _allowed(attempts, "a")
    # The first one leaves; the other nine are a minute younger. Being refused
    # did not count, or waiting would never end for whoever keeps trying.
    clock.now += 1
    assert [_allowed(attempts, "a") for _ in range(2)] == [True, False]


def test_giving_an_attempt_back_forgives_only_that_one() -> None:
    attempts = Attempts()
    for _ in range(LIMIT):
        attempts.take("a")

    attempts.give_back("a")

    assert [_allowed(attempts, "a") for _ in range(2)] == [True, False]


def test_attempts_made_together_are_not_let_through() -> None:
    def slow_clock() -> float:
        # Hands over to the other threads in the middle of taking an attempt.
        time.sleep(0.001)
        return 1000.0

    attempts = Attempts(slow_clock)

    with ThreadPoolExecutor(32) as pool:
        allowed = list(pool.map(lambda _: _allowed(attempts, "a"), range(100)))

    assert allowed.count(True) == LIMIT


def test_addresses_that_stopped_trying_take_no_memory() -> None:
    clock = Clock()
    attempts = Attempts(clock)
    for number in range(1000):
        attempts.take(str(number))
    attempts.give_back("0")

    clock.now += WINDOW_SECONDS
    attempts.take("a")

    assert list(attempts._taken) == ["a"]


@pytest.mark.parametrize(
    ("host", "source"),
    [
        ("203.0.113.7", "203.0.113.7"),
        ("2001:db8:1:2:3:4:5:6", "2001:db8:1:2::/64"),
        ("2001:db8:1:2::9", "2001:db8:1:2::/64"),
        # IPv4 written as IPv6, whose first 64 bits are the same for everybody.
        ("::ffff:203.0.113.7", "203.0.113.7"),
        ("testclient", "testclient"),
    ],
)
def test_one_client_is_an_ipv4_address_or_an_ipv6_network(host: str, source: str) -> None:
    assert source_of(host) == source
