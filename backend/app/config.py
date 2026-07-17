"""Application configuration loaded from environment / .env."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="AGENTGUARD_",
        extra="ignore",
    )

    app_name: str = "AgentGuard"
    environment: str = "development"
    debug: bool = True

    # Third-party integrations: mock (default) | live
    integrations_mode: str = "mock"

    # Persistence. SQLite by default for zero-config local dev.
    database_url: str = "sqlite+aiosqlite:///./agentguard.db"

    cors_origins: str = "*"

    redis_url: str = "redis://localhost:6379/0"
    use_celery: bool = False

    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 600

    seed_demo: bool = True
    demo_api_key: str = "agk_demo_local_key"
    demo_email: str = "demo@agentguard.dev"

    seed_mock: bool = True
    seed_mock_runs: int = 200

    # Stripe (live mode)
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_pro: str = ""
    frontend_url: str = "http://localhost:3000"

    # Email (live mode) — SMTP or Resend
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_use_tls: bool = True
    resend_api_key: str = ""

    # API key security
    hash_api_keys: bool = True

    @property
    def integrations_mock(self) -> bool:
        return self.integrations_mode.lower() == "mock"

    @property
    def integrations_live(self) -> bool:
        return not self.integrations_mock

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
