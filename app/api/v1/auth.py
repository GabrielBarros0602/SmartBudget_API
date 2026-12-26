"""Accounts, logins and the user behind a token."""

from fastapi import APIRouter, status

from app.api.dependencies import Auth, CurrentUser, hashes_password
from app.core.security import ACCESS_TOKEN_LIFETIME
from app.models import User
from app.schemas.auth import AccessToken, Login, Registration, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[hashes_password],
    summary="Create an account",
)
def register(body: Registration, auth: Auth) -> User:
    return auth.register(body.email, body.password.get_secret_value())


@router.post(
    "/login",
    response_model=AccessToken,
    dependencies=[hashes_password],
    summary="Exchange a password for a token",
)
def login(body: Login, auth: Auth) -> AccessToken:
    return AccessToken(
        access_token=auth.login(body.email, body.password.get_secret_value()),
        expires_in=int(ACCESS_TOKEN_LIFETIME.total_seconds()),
    )


@router.get("/me", response_model=UserRead, summary="The signed-in user")
def me(user: CurrentUser) -> User:
    return user
