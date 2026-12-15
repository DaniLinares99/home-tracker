"""Application configuration loaded via pydantic-settings."""

from __future__ import annotations

from decimal import Decimal
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for HomeTracker."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="development")
    app_name: str = Field(default="HomeTracker")
    secret_key: str = Field(
        default="dev-only-insecure-secret-key-change-in-production-64-chars-min",
    )
    database_url: str = Field(default="sqlite:///./hometracker.db")
    cors_origins_raw: str = Field(
        default="http://localhost:8000,http://127.0.0.1:8000,https://hometracker.es,https://app.hometracker.es",
        alias="CORS_ORIGINS",
    )

    default_euribor: Decimal = Field(default=Decimal("2.45"))

    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-2.5-flash-lite")
    gemini_daily_quota_per_user: int = Field(default=10)
    gemini_negotiator_daily_quota: int = Field(default=5)

    google_client_id: str = Field(default="")
    google_client_secret: str = Field(default="")
    google_redirect_uri: str = Field(
        default="http://localhost:8000/api/v1/auth/google/callback",
    )

    admin_emails_raw: str = Field(
        default="dani.28500@hotmail.com",
        alias="ADMIN_EMAILS",
    )

    resend_api_key: str = Field(default="")
    email_from: str = Field(default="HomeTracker <no-reply@hometracker.es>")
    require_email_verification: bool | None = Field(default=None)
    turnstile_secret_key: str = Field(default="")

    session_ttl_hours: int = Field(default=168)
    session_cookie_name: str = Field(default="ht_session")
    rate_limit_max_attempts: int = Field(default=10)
    rate_limit_window_seconds: int = Field(default=900)

    @property
    def is_production(self) -> bool:
        """Return True when running in production mode."""
        return self.app_env.strip().lower() == "production"

    @property
    def cors_origins(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [o.strip().rstrip("/") for o in self.cors_origins_raw.split(",") if o.strip()]

    @property
    def google_oauth_enabled(self) -> bool:
        """Return True when Google OAuth credentials are configured."""
        return bool(self.google_client_id.strip() and self.google_client_secret.strip())

    @property
    def gemini_enabled(self) -> bool:
        """Return True when Gemini API key is configured."""
        return bool(self.gemini_api_key.strip())

    @property
    def admin_emails(self) -> set[str]:
        """Parse comma-separated admin email allowlist."""
        return {e.strip().lower() for e in self.admin_emails_raw.split(",") if e.strip()}

    @property
    def resend_enabled(self) -> bool:
        """Return True when Resend transactional email API key is configured."""
        return bool(self.resend_api_key.strip())

    @property
    def email_verification_required(self) -> bool:
        """Require 6-digit OTP on email registration when Resend is configured or forced."""
        if self.require_email_verification is not None:
            return self.require_email_verification
        return self.resend_enabled

    @property
    def turnstile_enabled(self) -> bool:
        """Return True when Cloudflare Turnstile server-side verification is configured."""
        return bool(self.turnstile_secret_key.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
