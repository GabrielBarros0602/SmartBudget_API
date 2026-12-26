"""Application settings, loaded from environment variables / .env."""

from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application configuration.

    Values are read from the process environment first, then from `.env`.
    Unknown keys are ignored so a shared `.env` can hold extra tooling vars.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        # A validation error quotes its input: a refused secret would be logged whole.
        hide_input_in_errors=True,
    )

    app_name: str = "SmartBudget API"
    environment: str = "development"
    version: str = "0.1.0"
    # Which commit is running. Render sets it, and the deploy waits to see it.
    commit: str = Field(default="", validation_alias="RENDER_GIT_COMMIT")
    database_url: str
    # Signs the access tokens. 32 bytes is the least RFC 7518 allows for HS256.
    secret_key: SecretStr = Field(min_length=32)
    # The header in which the proxy in front of the API puts the client's address.
    # Only one that the proxy always overwrites: a client that can write it itself
    # gets past the limit on login attempts (ADR-009). Empty when there is no proxy.
    client_address_header: str = ""

    @field_validator("database_url")
    @classmethod
    def _name_the_driver(cls, value: str) -> str:
        # Hosts give the address without one, and SQLAlchemy then looks for psycopg2.
        return value.replace("postgresql://", "postgresql+psycopg://", 1)


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance.

    Exposed as a FastAPI dependency so tests can override it via
    `app.dependency_overrides[get_settings]`.
    """
    return Settings()
