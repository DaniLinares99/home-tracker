"""FastAPI dependency providers for settings, database and authenticated sessions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import HTTPException, Request, status
from sqlalchemy import select

from src.config import Settings, get_settings
from src.database import DatabaseManager, UserProfile, UserSession
from src.security import verify_session_token


@dataclass(frozen=True)
class AuthContext:
    """Authenticated user context bound to a validated session ``jti``."""

    user_id: str
    email: str
    full_name: str
    preferred_lang: str
    privacy_accepted: bool
    jti: str
    is_admin: bool = False
    totp_enabled: bool = False


def get_app_settings(request: Request) -> Settings:
    """Return Settings attached to app.state or fallback to cached settings."""
    cfg: Settings | None = getattr(request.app.state, "settings", None)
    return cfg if cfg is not None else get_settings()


def get_db_manager(request: Request) -> DatabaseManager:
    """Return DatabaseManager attached to app.state."""
    db: DatabaseManager | None = getattr(request.app.state, "db", None)
    if db is None:
        msg = "DatabaseManager is not initialized on app.state"
        raise RuntimeError(msg)
    return db


def resolve_optional_auth(request: Request) -> AuthContext | None:
    """Resolve authenticated user from HttpOnly cookie if present and valid."""
    settings = get_app_settings(request)
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        return None
    verified = verify_session_token(token, settings.secret_key)
    if verified is None:
        return None
    jti, user_id = verified
    db_mgr = get_db_manager(request)
    now = datetime.now(UTC)
    with db_mgr.session(tenant_user_id=user_id) as db:
        sess = db.execute(
            select(UserSession).where(
                UserSession.jti == jti,
                UserSession.user_id == user_id,
                UserSession.revoked.is_(False),
            ),
        ).scalar_one_or_none()
        if sess is None:
            return None
        exp = sess.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=UTC)
        if exp <= now:
            return None
        user = db.execute(
            select(UserProfile).where(UserProfile.id == user_id),
        ).scalar_one_or_none()
        if user is None:
            return None
        return AuthContext(
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            preferred_lang=user.preferred_lang,
            privacy_accepted=user.privacy_accepted,
            jti=jti,
            is_admin=user.email.strip().lower() in settings.admin_emails,
            totp_enabled=bool(user.totp_enabled),
        )


def require_auth(request: Request) -> AuthContext:
    """Require a valid authenticated session or raise HTTP 401."""
    ctx = resolve_optional_auth(request)
    if ctx is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticación requerida.",
        )
    return ctx


def require_admin(request: Request) -> AuthContext:
    """Require an authenticated admin user (allowlisted via ADMIN_EMAILS)."""
    ctx = require_auth(request)
    if not ctx.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso restringido a administradores.",
        )
    return ctx
