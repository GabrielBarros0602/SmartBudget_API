"""The only place that decides which HTTP status a domain error becomes."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.errors import (
    DomainError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    NotAuthenticatedError,
)

STATUS_BY_ERROR: dict[type[DomainError], int] = {
    EmailAlreadyRegisteredError: status.HTTP_409_CONFLICT,
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    NotAuthenticatedError: status.HTTP_401_UNAUTHORIZED,
}


def handle_domain_errors(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def respond(_: Request, error: DomainError) -> JSONResponse:
        code = STATUS_BY_ERROR[type(error)]
        # RFC 9110 requires a 401 to say how to authenticate.
        headers = {"WWW-Authenticate": "Bearer"} if code == 401 else None
        return JSONResponse({"detail": error.message}, status_code=code, headers=headers)
