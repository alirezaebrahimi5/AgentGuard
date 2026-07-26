"""Application configuration loaded from environment / .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # backend/.env is loaded whatever the working directory, because the app is started
    # from the repo root (`make api`), from backend/ (pytest), and from / (Docker).
    # A .env in the working directory wins, and real environment variables win overall.
    model_config = SettingsConfigDict(
        env_file=(BACKEND_DIR / ".env", ".env"),
        env_prefix="AGENTGUARD_",
        extra="ignore",
    )

    app_name: str = "AgentGuard"
    environment: str = "development"
    debug: bool = True

    # Third-party integrations: mock (default) | live
    integrations_mode: str = "mock"

    # Where the Python SDK source lives, so /sdk/download can package it. Empty means
    # "work it out from the layout", which covers both a repo checkout and the image.
    sdk_source_dir: str = ""

    # ---------------------------------------------------------------------
    # Persistence. Postgres is the database this runs on; `make db-up` starts
    # one that matches this default. SQLite still works for throwaway local
    # experiments and is what the test suite uses, but it is not the target.
    # ---------------------------------------------------------------------
    # Port 5433, not 5432: `make db-up` publishes there so it cannot collide with
    # another project's Postgres already holding the standard port.
    database_url: str = "postgresql+asyncpg://agentguard:agentguard@localhost:5433/agentguard"

    # Connection pool. Ignored on SQLite, which has no meaningful pool.
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout_s: int = 30
    # Recycle below the typical 1h idle timeout on managed Postgres, so a pooled
    # connection is never handed out after the server has already dropped it.
    db_pool_recycle_s: int = 1800
    db_pool_pre_ping: bool = True
    db_echo: bool = False
    # Postgres may not be accepting connections yet when the API boots next to it.
    db_connect_retries: int = 10
    db_connect_retry_delay_s: float = 1.0

    cors_origins: str = "*"

    redis_url: str = "redis://localhost:6379/0"
    use_celery: bool = False

    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 600

    # ---------------------------------------------------------------------
    # Platform owner bootstrap. This account is created on first boot with
    # is_superuser=True so there is always someone who can reach /platform.
    # The AGENTGUARD_DEMO_* aliases keep older .env files working.
    # ---------------------------------------------------------------------
    bootstrap_owner: bool = Field(
        default=True,
        validation_alias=AliasChoices("AGENTGUARD_BOOTSTRAP_OWNER", "AGENTGUARD_SEED_DEMO"),
    )
    owner_email: str = Field(
        default="owner@agentguard.dev",
        validation_alias=AliasChoices("AGENTGUARD_OWNER_EMAIL", "AGENTGUARD_DEMO_EMAIL"),
    )
    owner_api_key: str = Field(
        default="agk_local_owner_key",
        validation_alias=AliasChoices("AGENTGUARD_OWNER_API_KEY", "AGENTGUARD_DEMO_API_KEY"),
    )

    # ---------------------------------------------------------------------
    # Human auth: email one-time codes + opaque session tokens.
    # ---------------------------------------------------------------------
    otp_length: int = 6
    otp_ttl_minutes: int = 10
    otp_max_attempts: int = 5
    # Minimum gap between code requests for one email, so the endpoint cannot be used
    # to spam an inbox or enumerate accounts by timing.
    otp_request_cooldown_s: int = 30
    session_ttl_hours: int = 24 * 14

    # Dev mode default before the owner sets it in the UI. Once set, the database wins.
    dev_mode: bool = False
    # Dev mode leaks OTP codes in API responses, so it is refused in production unless
    # this is explicitly set too. Two switches, not one, on purpose.
    allow_dev_mode_in_production: bool = False

    # Whether an unrecognised address that verifies a login code gets an account. Default
    # before the owner sets it in the UI; once set, the database wins. Turning this off
    # makes the platform invite-only, with the owner creating every account by hand.
    allow_signup: bool = True

    # ---------------------------------------------------------------------
    # Platform console: a separate dashboard with its own email + password login.
    # ---------------------------------------------------------------------
    # The admin account created on first boot. Defaults to the owner email so a fresh
    # install has exactly one platform identity rather than two competing ones.
    admin_email: str = Field(
        default="", validation_alias=AliasChoices("AGENTGUARD_ADMIN_EMAIL")
    )
    # Shipped default. Deliberately well-known, and therefore forced to change on first
    # login and refused outright in production — see `admin_password_is_default`.
    admin_password: str = "agentguard-admin"
    admin_password_min_length: int = 12
    # Password login is the one guessable credential on the platform, so it gets a
    # lockout. Tokens and API keys do not need one; they cannot be guessed.
    admin_max_failed_logins: int = 5
    admin_lockout_minutes: int = 15
    # Console sessions are shorter-lived than customer ones: more privilege, less
    # convenience.
    admin_session_ttl_hours: int = 12

    # ---------------------------------------------------------------------
    # LLM provider — powers the llm_judge policy and replay re-execution.
    # "gemini" needs a key; "none" disables every LLM feature cleanly.
    # ---------------------------------------------------------------------
    llm_provider: str = "gemini"
    gemini_model: str = "gemini-3.1-flash-lite"

    # Accepts AGENTGUARD_GOOGLE_API_KEY or the provider-conventional GOOGLE_API_KEY.
    google_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("AGENTGUARD_GOOGLE_API_KEY", "GOOGLE_API_KEY"),
    )

    llm_request_timeout_s: int = 60
    llm_max_retries: int = 2
    llm_temperature: float = 0.0
    # Judge inputs are truncated to this many characters before being sent.
    llm_max_input_chars: int = 12_000
    # Verdict cache: identical (model, rule, text) is judged once per window.
    llm_cache_ttl_s: int = 300
    llm_cache_max_entries: int = 1_000
    # Client-side throttle so a burst of runs cannot blow the provider quota.
    llm_rate_limit_per_min: int = 60
    # Replay re-execution caps.
    llm_replay_max_output_tokens: int = 1_024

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

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith(("postgresql", "postgres://"))

    @property
    def database_url_safe(self) -> str:
        """The connection string with the password blanked, for logs and error messages.

        Startup logs which database it connected to, and a DSN carries a password. Anything
        that might reach a log file or a bug report goes through here.
        """
        url = self.database_url
        scheme, separator, rest = url.partition("://")
        if not separator or "@" not in rest:
            return url
        credentials, _, host = rest.rpartition("@")
        user, has_password, _ = credentials.partition(":")
        return f"{scheme}://{user}{':***' if has_password else ''}@{host}"

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in ("production", "prod")

    @property
    def dev_mode_permitted(self) -> bool:
        """Whether dev mode may be turned on at all in this environment."""
        return not self.is_production or self.allow_dev_mode_in_production

    @property
    def platform_admin_email(self) -> str:
        """Who signs in to the console. Falls back to the owner so there is one identity."""
        return (self.admin_email or self.owner_email).strip().lower()

    @property
    def admin_password_is_default(self) -> bool:
        return self.admin_password == Settings.model_fields["admin_password"].default

    @property
    def llm_enabled(self) -> bool:
        """True when a provider is selected and its credentials are present."""
        provider = self.llm_provider.lower()
        if provider in ("", "none", "off", "disabled"):
            return False
        if provider == "gemini":
            return bool(self.google_api_key.strip())
        return True


@lru_cache
def get_settings() -> Settings:
    return Settings()
