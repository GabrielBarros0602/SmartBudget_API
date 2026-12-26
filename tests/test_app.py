"""What the application does before any endpoint of the domain."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import MAX_BODY_BYTES

LOGIN = "/api/v1/auth/login"


def _in_parts(body: bytes) -> Iterator[bytes]:
    """Sent without saying how long it is."""
    yield body[: len(body) // 2]
    yield body[len(body) // 2 :]


@pytest.mark.parametrize("send", [bytes, _in_parts], ids=["whole", "in parts"])
def test_a_body_over_the_limit_is_refused(client: TestClient, send: type[bytes]) -> None:
    largest = b"x" * MAX_BODY_BYTES

    # Not JSON, which is what the largest one accepted is refused for.
    assert client.post(LOGIN, content=send(largest)).status_code == 422
    assert client.post(LOGIN, content=send(largest + b"x")).status_code == 413


def test_whoever_opens_the_address_lands_on_the_documentation(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.url.path == "/docs"


def test_a_slash_too_many_is_not_redirected(client: TestClient) -> None:
    assert client.get("/api/v1/categories/", follow_redirects=False).status_code == 404
