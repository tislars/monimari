import os


class MissingEnvironmentVariable(RuntimeError):
    """Raised when a required environment variable is missing or empty."""


def require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise MissingEnvironmentVariable(
            f"Required environment variable '{name}' is not set. "
            "Copy .env.example to .env and fill it in."
        )
    return value


class Settings:
    def __init__(self) -> None:
        self.aisstream_api_key = require_env("AISSTREAM_API_KEY")
        self.alphavantage_api_key = require_env("ALPHAVANTAGE_API_KEY")
        self.database_url = require_env("DATABASE_URL")
