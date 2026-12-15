"""SQLAlchemy 2.0 multi-tenant database manager (PostgreSQL/Supabase & SQLite)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    create_engine,
    event,
    text,
)
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


class Base(DeclarativeBase):
    """Declarative base for all HomeTracker ``ht_`` tables."""


class UserProfile(Base):
    """User account profile (``ht_user_profiles``)."""

    __tablename__ = "ht_user_profiles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    preferred_lang: Mapped[str] = mapped_column(String(8), default="es", nullable=False)
    google_sub: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    totp_secret_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    privacy_accepted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    privacy_accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class UserSession(Base):
    """Persisted HttpOnly cookie sessions for rotation & revoke-all (``ht_user_sessions``)."""

    __tablename__ = "ht_user_sessions"

    jti: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("ht_user_profiles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    user_agent_hash: Mapped[str] = mapped_column(String(64), default="", nullable=False)


class LoginAttempt(Base):
    """Persistent Zero-PII rate-limiting log storing SHA-256 hashes only."""

    __tablename__ = "ht_login_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subject_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    attempted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    succeeded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class SavedScenario(Base):
    """Saved mortgage or calculator simulation scenario (``ht_saved_scenarios``)."""

    __tablename__ = "ht_saved_scenarios"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("ht_user_profiles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    scenario_type: Mapped[str] = mapped_column(String(40), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    result_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class ActiveMortgage(Base):
    """User's active mortgage tracked in the Control Center (``ht_active_mortgages``)."""

    __tablename__ = "ht_active_mortgages"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("ht_user_profiles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    label: Mapped[str] = mapped_column(String(100), default="Mi Hipoteca", nullable=False)
    signing_date: Mapped[str] = mapped_column(String(16), nullable=False)
    initial_capital: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    term_months: Mapped[int] = mapped_column(Integer, nullable=False)
    modality: Mapped[str] = mapped_column(String(16), default="fija", nullable=False)
    tin_annual: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)
    spread: Mapped[Decimal] = mapped_column(Numeric(7, 4), default=Decimal("0"), nullable=False)
    fixed_years: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    review_frequency_months: Mapped[int] = mapped_column(Integer, default=12, nullable=False)
    next_review_date: Mapped[str | None] = mapped_column(String(16), nullable=True)
    net_monthly_income: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("3000.00"),
        nullable=False,
    )
    is_pre_2013: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    pre_2013_holders: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    extra_amortized_ytd: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    bank_name: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class MonitorAlert(Base):
    """Proactive AI Monitor alerts stored per user & mortgage (``ht_monitor_alerts``)."""

    __tablename__ = "ht_monitor_alerts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("ht_user_profiles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    mortgage_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("ht_active_mortgages.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    alert_type: Mapped[str] = mapped_column(String(48), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    title_es: Mapped[str] = mapped_column(Text, nullable=False)
    title_en: Mapped[str] = mapped_column(Text, nullable=False)
    summary_es: Mapped[str] = mapped_column(Text, nullable=False)
    summary_en: Mapped[str] = mapped_column(Text, nullable=False)
    metrics_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    dismissed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )


class AuditLog(Base):
    """Security & RGPD audit log (``ht_audit_logs``)."""

    __tablename__ = "ht_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("ht_user_profiles.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    detail: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )


class MacroRate(Base):
    """Official reference macro rates (BCE Euribor 12M, INE IRAV & IPC)."""

    __tablename__ = "ht_macro_rates"

    rate_key: Mapped[str] = mapped_column(String(32), primary_key=True)
    value_pct: Mapped[Decimal] = mapped_column(Numeric(7, 3), nullable=False)
    period_label: Mapped[str] = mapped_column(String(32), default="", nullable=False)
    source: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    history_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class EmailVerification(Base):
    """Short-lived 6-digit OTP email verification hashes (``ht_email_verifications``)."""

    __tablename__ = "ht_email_verifications"

    email: Mapped[str] = mapped_column(String(255), primary_key=True)
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )


def normalize_database_url(raw_url: str) -> str:
    """Normalize ``postgres://`` or ``postgresql://`` URLs to ``postgresql+psycopg://``."""
    url = raw_url.strip()
    if url.startswith("postgres://"):
        return f"postgresql+psycopg://{url[len('postgres://') :]}"
    if url.startswith("postgresql://"):
        return f"postgresql+psycopg://{url[len('postgresql://') :]}"
    return url


class DatabaseManager:
    """Manages SQLAlchemy engine, Supabase Session Pooler tuning and RLS tenant context."""

    def __init__(self, database_url: str) -> None:
        self.database_url = normalize_database_url(database_url)
        self.is_sqlite = self.database_url.startswith("sqlite")
        self.is_postgres = self.database_url.startswith("postgresql")

        engine_kwargs: dict[str, Any] = {"pool_pre_ping": True}
        connect_args: dict[str, Any] = {}

        if self.is_sqlite:
            connect_args["check_same_thread"] = False
            engine_kwargs["connect_args"] = connect_args
        else:
            # Supabase Session Pooler / Free Tier tuning
            engine_kwargs.update(
                {
                    "pool_size": 4,
                    "max_overflow": 2,
                    "pool_timeout": 15,
                    "pool_recycle": 300,
                },
            )
            if ":6543" in self.database_url:
                connect_args["prepare_threshold"] = None
            if connect_args:
                engine_kwargs["connect_args"] = connect_args

        self.engine: Engine = create_engine(self.database_url, **engine_kwargs)

        if self.is_sqlite:

            @event.listens_for(self.engine, "connect")
            def _set_sqlite_pragma(dbapi_conn: Any, _connection_record: Any) -> None:
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        self._session_factory = sessionmaker(
            bind=self.engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )

    def create_tables(self) -> None:
        """Create all ``ht_`` tables if they do not exist."""
        Base.metadata.create_all(bind=self.engine)

    @contextmanager
    def session(self, tenant_user_id: str | None = None) -> Iterator[Session]:
        """Yield a transactional session, setting Supabase RLS ``request.jwt.claim.sub``."""
        db = self._session_factory()
        try:
            if self.is_postgres and tenant_user_id:
                db.execute(
                    text("SELECT set_config('request.jwt.claim.sub', :uid, true)"),
                    {"uid": tenant_user_id},
                )
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def dispose(self) -> None:
        """Close pooled connections cleanly."""
        self.engine.dispose()
