"""What endpoints ask for: a session, a service, the user making the request."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import NotAuthenticatedError
from app.models import User
from app.repositories.categories import CategoryRepository
from app.repositories.users import UserRepository
from app.services.auth import AuthService
from app.services.categories import CategoryService

# scope="function" ends the session before the response is sent. The default ends
# it after, and a commit that failed would already have been answered as a success.
DbSession = Annotated[Session, Depends(get_db, scope="function")]


def get_user_repository(db: DbSession) -> UserRepository:
    return UserRepository(db)


def get_auth_service(
    users: Annotated[UserRepository, Depends(get_user_repository)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthService:
    return AuthService(users, settings.secret_key.get_secret_value())


Auth = Annotated[AuthService, Depends(get_auth_service)]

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
