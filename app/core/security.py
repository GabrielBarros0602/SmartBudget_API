"""Password hashing and access tokens (ADR-005)."""

from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

ACCESS_TOKEN_LIFETIME = timedelta(minutes=30)
_ALGORITHM = "HS256"

# Written out rather than left to the library's defaults, which may change.
_hasher = PasswordHasher(memory_cost=64 * 1024, time_cost=3, parallelism=4)


def _encoded(password: str) -> bytes:
    # JSON can carry half of a surrogate pair, which plain UTF-8 refuses to encode.
    return password.encode("utf-8", "surrogatepass")


def hash_password(password: str) -> str:
    return _hasher.hash(_encoded(password))


# What a login checks against when the account does not exist, so that it takes
# as long as one that does.
_NO_ACCOUNT_HASH = hash_password("")


def password_matches(password: str, password_hash: str | None) -> bool:
    """Check a password. Without a hash the answer is no, after the same work."""
    try:
        _hasher.verify(password_hash or _NO_ACCOUNT_HASH, _encoded(password))
    except VerifyMismatchError:
        return False
    return password_hash is not None


def create_access_token(user_id: int, secret: str) -> str:
    claims = {"sub": str(user_id), "exp": datetime.now(UTC) + ACCESS_TOKEN_LIFETIME}
    return jwt.encode(claims, secret, algorithm=_ALGORITHM)


def user_id_from(token: str, secret: str) -> int | None:
    """The user a token names, or None if it is expired, altered or malformed."""
    try:
        claims = jwt.decode(
            token, secret, algorithms=[_ALGORITHM], options={"require": ["sub", "exp"]}
        )
    except jwt.InvalidTokenError:
        return None
    return int(claims["sub"])
