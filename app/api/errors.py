"""The only place that decides how an error is answered."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.errors import (
    BudgetExistsError,
    BudgetNotFoundError,
    CategoryInUseError,
    CategoryNameTakenError,
    CategoryNotFoundError,
    DomainError,
    EmailAlreadyRegisteredError,
    FutureTransactionError,
    InvalidCredentialsError,
    NotAuthenticatedError,
    TooManyAttemptsError,
    TransactionNotFoundError,
    WrongPasswordError,
)
from app.services.attempts import WINDOW_SECONDS

STATUS_BY_ERROR: dict[type[DomainError], int] = {
    EmailAlreadyRegisteredError: status.HTTP_409_CONFLICT,
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    WrongPasswordError: status.HTTP_403_FORBIDDEN,
    TooManyAttemptsError: status.HTTP_429_TOO_MANY_REQUESTS,
    NotAuthenticatedError: status.HTTP_401_UNAUTHORIZED,
    CategoryNotFoundError: status.HTTP_404_NOT_FOUND,
    CategoryNameTakenError: status.HTTP_409_CONFLICT,
    CategoryInUseError: status.HTTP_409_CONFLICT,
    TransactionNotFoundError: status.HTTP_404_NOT_FOUND,
    FutureTransactionError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    BudgetNotFoundError: status.HTTP_404_NOT_FOUND,
    BudgetExistsError: status.HTTP_409_CONFLICT,
}

HEADERS_BY_STATUS = {
    # RFC 9110 requires a 401 to say how to authenticate.
    status.HTTP_401_UNAUTHORIZED: {"WWW-Authenticate": "Bearer"},
    # The longest it can take: by then every attempt has been forgotten.
    status.HTTP_429_TOO_MANY_REQUESTS: {"Retry-After": str(WINDOW_SECONDS)},
}


def handle_errors(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def respond(_: Request, error: DomainError) -> JSONResponse:
        code = STATUS_BY_ERROR[type(error)]
        return JSONResponse(
            {"detail": error.message}, status_code=code, headers=HEADERS_BY_STATUS.get(code)
        )

    @app.exception_handler(RequestValidationError)
    async def respond_invalid(_: Request, error: RequestValidationError) -> JSONResponse:
        # Without the input FastAPI adds: it would send a refused password back,
        # and fail to encode a text that is not valid Unicode.
        detail = [{key: item[key] for key in ("type", "loc", "msg")} for item in error.errors()]
        return JSONResponse({"detail": detail}, status_code=status.HTTP_422_UNPROCESSABLE_CONTENT)
