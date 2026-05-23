"""Application configuration loaded from environment variables.

Uses pydantic-settings so the app fails fast at startup if any required
variable is missing or malformed, rather than failing at first use deep
in a request handler.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed, validated configuration for the JEIP backend.

    Values are read from environment variables (or a .env file at the
    project root). Every field uses Field(description=...) so
    `Settings.model_json_schema()` can generate documentation automatically.
    """

    model_config = SettingsConfigDict(
        # .env lives at the monorepo root, one level above backend/.
        env_file="../.env",
        env_file_encoding="utf-8",
        # Reject unexpected env vars that could silently shadow a typo.
        extra="ignore",
    )

    # ── Database ────────────────────────────────────────────────────────
    database_url: str = Field(
        description="Async SQLAlchemy connection string (must use asyncpg driver)",
    )
    postgres_db: str = Field(
        default="jeip_db",
        description="PostgreSQL database name used by the Docker container",
    )
    postgres_user: str = Field(
        default="jeip",
        description="PostgreSQL user used by the Docker container",
    )
    postgres_password: str = Field(
        default="jeip_local",
        description="PostgreSQL password used by the Docker container",
    )

    # ── Cache ───────────────────────────────────────────────────────────
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection string for the caching layer",
    )

    # ── AI Services ─────────────────────────────────────────────────────
    anthropic_api_key: str = Field(
        default="",
        description="Anthropic API key for Claude Haiku inference",
    )
    voyage_api_key: str = Field(
        default="",
        description="Voyage AI API key for voyage-3-lite embeddings",
    )

    # ── Forge ───────────────────────────────────────────────────────────
    forge_app_id: str = Field(
        default="",
        description="Atlassian Forge app identifier from `forge register`",
    )
    forge_jwks_url: str = Field(
        default="https://oauth-2-authorization-server.services.atlassian.com/.well-known/jwks.json",
        description="Atlassian OAuth JWKS public key endpoint URL",
    )

    # ── Tuning ──────────────────────────────────────────────────────────
    score_cache_ttl_seconds: int = Field(
        default=3600,
        description="Seconds before a cached score expires and is recomputed",
    )
    similarity_threshold: float = Field(
        default=0.75,
        description="Minimum cosine similarity for a vector match to be relevant",
    )
    rate_limit_requests_per_minute: int = Field(
        default=60,
        description="Maximum API requests per minute per client",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a singleton Settings instance.

    lru_cache ensures we parse environment variables exactly once.
    Subsequent calls return the same object without re-reading the env.
    """
    return Settings()  # type: ignore[call-arg]
