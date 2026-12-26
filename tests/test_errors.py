"""Domain errors become HTTP responses in one place."""

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.api.errors import STATUS_BY_ERROR
from app.core.errors import DomainError, NotAuthenticatedError, TooManyAttemptsError
from app.main import create_app


def test_every_domain_error_has_a_status() -> None:
    # One without it would reach the client as a 500.
    assert set(DomainError.__subclasses__()) == set(STATUS_BY_ERROR)


@pytest.mark.parametrize("error", STATUS_BY_ERROR, ids=lambda error: error.__name__)
def test_a_domain_error_answers_with_its_status_and_message(error: type[DomainError]) -> None:
    app = create_app()

    @app.get("/broken")
    def broken() -> None:
        raise error

    response = TestClient(app).get("/broken")

    assert response.status_code == STATUS_BY_ERROR[error]
    assert response.json() == {"detail": error.message}


@pytest.mark.parametrize(
    ("error", "header", "value"),
    [
        (NotAuthenticatedError, "WWW-Authenticate", "Bearer"),
        (TooManyAttemptsError, "Retry-After", "900"),
    ],
)
def test_a_refusal_says_what_to_do_next(error: type[DomainError], header: str, value: str) -> None:
    app = create_app()

    @app.get("/broken")
    def broken() -> None:
        raise error

    assert TestClient(app).get("/broken").headers[header] == value


@pytest.mark.parametrize("value", [b"hunter2", rb"\ud800"], ids=["a secret", "invalid unicode"])
def test_an_invalid_request_is_explained_without_repeating_it(value: bytes) -> None:
    class Body(BaseModel):
        password: str = Field(min_length=12)

    app = create_app()

    @app.post("/strict")
    def strict(body: Body) -> None: ...

    response = TestClient(app).post(
        "/strict",
        content=b'{"password": "' + value + b'"}',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    [error] = response.json()["detail"]
    assert error["loc"] == ["body", "password"]
    assert error.keys() == {"type", "loc", "msg"}
    assert "hunter2" not in response.text
