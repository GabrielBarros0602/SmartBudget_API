"""Accounts, logins and the user behind a token."""

from fastapi import APIRouter, status

from app.api.dependencies import Auth, CurrentUser, hashes_password
from app.core.security import ACCESS_TOKEN_LIFETIME
from app.models import User
from app.schemas.auth import (
    AccessToken,
    AccountDeletion,
    Login,
    PasswordChange,
    Registration,
    UserRead,
)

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


@router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[hashes_password],
    summary="Replace the password",
)
def change_password(body: PasswordChange, user: CurrentUser, auth: Auth) -> None:
    """Tokens already issued keep working until they expire, within 30 minutes."""
    auth.change_password(
        user, body.current_password.get_secret_value(), body.new_password.get_secret_value()
    )


# Not DELETE /me: it needs the password, and HTTP gives the body of a DELETE no
# meaning, so a proxy may drop it.
@router.post(
    "/delete-account",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[hashes_password],
    summary="Delete the account and everything in it, for good",
)
def delete_account(body: AccountDeletion, user: CurrentUser, auth: Auth) -> None:
    auth.delete(user, body.password.get_secret_value())
