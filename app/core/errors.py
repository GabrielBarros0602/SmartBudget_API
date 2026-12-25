"""Rules a request can break, in the domain's terms. None of them knows HTTP."""


class DomainError(Exception):
    """Base of every error a client is told about. `message` is what it reads."""

    message: str

    def __init__(self) -> None:
        super().__init__(self.message)


class EmailAlreadyRegisteredError(DomainError):
    message = "An account with this email already exists."


class InvalidCredentialsError(DomainError):
    """Never says which of the two was wrong, or whether the account exists."""

    message = "Incorrect email or password."


class NotAuthenticatedError(DomainError):
    message = "A valid access token is required."
