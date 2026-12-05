"""Application configuration loaded from environment variables."""

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///./posts.db"
    upstream_api_base_url: str = "https://jsonplaceholder.typicode.com"
    upstream_timeout_seconds: float = 10.0
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> "Settings":
        """Create settings from environment variables, with safe defaults."""
        try:
            timeout = float(os.getenv("UPSTREAM_TIMEOUT_SECONDS", "10"))
            if timeout <= 0:
                raise ValueError("UPSTREAM_TIMEOUT_SECONDS must be greater than zero")
        except ValueError as exc:
            raise ValueError(
                "UPSTREAM_TIMEOUT_SECONDS must be a positive number"
            ) from exc

        return cls(
            database_url=os.getenv("DATABASE_URL", cls.database_url),
            upstream_api_base_url=os.getenv(
                "UPSTREAM_API_BASE_URL", cls.upstream_api_base_url
            ).rstrip("/"),
            upstream_timeout_seconds=timeout,
            log_level=os.getenv("LOG_LEVEL", cls.log_level).upper(),
        )
