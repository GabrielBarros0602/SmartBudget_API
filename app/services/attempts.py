"""How often one address may try a password or create an account (ADR-009)."""

import time
from collections.abc import Callable
from ipaddress import IPv6Address, IPv6Network, ip_address
from threading import Lock

from app.core.errors import TooManyAttemptsError

LIMIT = 10
WINDOW_SECONDS = 15 * 60


# shortcut: kept in memory, so each process counts on its own and a restart
# forgets. Move it to a shared store when the API runs in more than one process.
class Attempts:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = Lock()
        # When each source tried. The source that tried last is at the end.
        self._taken: dict[str, list[float]] = {}

    def take(self, source: str) -> None:
        """Count an attempt before it is made, or refuse it.

        Counting it afterwards would let any number of them start together.
        """
        with self._lock:
            start = self._clock() - WINDOW_SECONDS
            self._forget_until(start)
            recent = [at for at in self._taken.pop(source, []) if at > start]
            self._taken[source] = recent
            if len(recent) >= LIMIT:
                raise TooManyAttemptsError
            recent.append(self._clock())

    def give_back(self, source: str) -> None:
        """Stop counting the latest attempt."""
        with self._lock:
            self._taken[source].pop()

    def _forget_until(self, start: float) -> None:
        # From the oldest, stopping at the first still needed: a full sweep on
        # every attempt would get slower the more addresses attack.
        while self._taken:
            source = next(iter(self._taken))
            if any(at > start for at in self._taken[source]):
                break
            del self._taken[source]


def source_of(host: str) -> str:
    """What counts as one client."""
    try:
        address = ip_address(host)
    except ValueError:
        return host
    if not isinstance(address, IPv6Address):
        return host
    if address.ipv4_mapped:
        return str(address.ipv4_mapped)
    # One customer gets at least a /64, and could use a new address each time.
    return str(IPv6Network((address, 64), strict=False))
