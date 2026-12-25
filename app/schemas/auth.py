"""What the authentication endpoints accept and return."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints

# Something@something, in visible ASCII. Whether the address exists is not
# checked: only a message sent to it could tell.
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, max_length=320, pattern=r"^[!-?A-~]+@[!-?A-~]+$"
    ),
]


class Registration(BaseModel):
    email: Email
    password: SecretStr = Field(min_length=12, max_length=128)


class Login(BaseModel):
    email: Email
    # No minimum: a password chosen under an older rule still has to log in.
    password: SecretStr = Field(max_length=128)


class AccessToken(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="Seconds until the token expires.")


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    created_at: datetime
