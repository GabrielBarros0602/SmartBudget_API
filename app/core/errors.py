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


class WrongPasswordError(DomainError):
    """From somebody whose token is valid, so it is not a reason to log in again."""

    message = "The current password is wrong."


class TooManyAttemptsError(DomainError):
    message = "Too many attempts from this address. Try again later."


class NotAuthenticatedError(DomainError):
    message = "A valid access token is required."


class CategoryNotFoundError(DomainError):
    """Also the answer for somebody else's category: saying so would reveal it exists."""

    message = "There is no such category."


class CategoryNameTakenError(DomainError):
    message = "You already have a category with this name."


class CategoryInUseError(DomainError):
    message = "This category has transactions. Move them to another one before deleting it."


class TransactionNotFoundError(DomainError):
    """Also the answer for somebody else's transaction, like the category's."""

    message = "There is no such transaction."


class FutureTransactionError(DomainError):
    message = "A transaction cannot be dated after today."


class BudgetNotFoundError(DomainError):
    """Also the answer for somebody else's budget, like the category's."""

    message = "There is no such budget."


class BudgetExistsError(DomainError):
    message = "This category already has a budget for this month."
