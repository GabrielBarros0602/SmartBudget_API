"""What endpoints ask for: a session, a service, the user making the request."""

from collections.abc import AsyncGenerator
from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.clock import day_of
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import NotAuthenticatedError
from app.models import User
from app.repositories.budgets import BudgetRepository
from app.repositories.categories import CategoryRepository
from app.repositories.transactions import TransactionRepository
from app.repositories.users import UserRepository
from app.services.attempts import source_of
from app.services.auth import AuthService
from app.services.budgets import BudgetService
from app.services.categories import CategoryService
from app.services.transactions import TransactionService

# scope="function" ends the session before the response is sent. The default ends
# it after, and a commit that failed would already have been answered as a success.
DbSession = Annotated[Session, Depends(get_db, scope="function")]


def get_user_repository(db: DbSession) -> UserRepository:
    return UserRepository(db)


def get_auth_service(
    request: Request,
    users: Annotated[UserRepository, Depends(get_user_repository)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthService:
    # Without any address, as on a Unix socket, everybody is the same client.
    connected = request.client.host if request.client else ""
    source = source_of(request.headers.get(settings.client_address_header) or connected)
    return AuthService(
        users, settings.secret_key.get_secret_value(), request.app.state.attempts, source
    )


Auth = Annotated[AuthService, Depends(get_auth_service)]


async def _hashing_password() -> AsyncGenerator[None]:
    yield


# At most four at a time in the process: each holds 64 MiB (ADR-005). The others
# wait without a thread. Every endpoint that hashes has to name this same object,
# because another Depends would have a limit of its own.
hashes_password = Depends(_hashing_password, scope="function", max_concurrency=4)

# auto_error off: a missing token is answered like an invalid one, by us.
_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)], auth: Auth
) -> User:
    if credentials is None:
        raise NotAuthenticatedError
    return auth.user_from_token(credentials.credentials)


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_category_repository(db: DbSession, user: CurrentUser) -> CategoryRepository:
    return CategoryRepository(db, user.id)


def get_category_service(
    categories: Annotated[CategoryRepository, Depends(get_category_repository)],
) -> CategoryService:
    return CategoryService(categories)


Categories = Annotated[CategoryService, Depends(get_category_service)]


def get_today() -> date:
    return day_of(datetime.now(UTC))


def get_transaction_repository(db: DbSession, user: CurrentUser) -> TransactionRepository:
    return TransactionRepository(db, user.id)


def get_transaction_service(
    transactions: Annotated[TransactionRepository, Depends(get_transaction_repository)],
    today: Annotated[date, Depends(get_today)],
) -> TransactionService:
    return TransactionService(transactions, today)


Transactions = Annotated[TransactionService, Depends(get_transaction_service)]


def get_budget_repository(db: DbSession, user: CurrentUser) -> BudgetRepository:
    return BudgetRepository(db, user.id)


def get_budget_service(
    budgets: Annotated[BudgetRepository, Depends(get_budget_repository)],
) -> BudgetService:
    return BudgetService(budgets)


Budgets = Annotated[BudgetService, Depends(get_budget_service)]
