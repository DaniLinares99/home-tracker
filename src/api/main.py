"""HomeTracker FastAPI application — API v1, AppSec middleware, RGPD & PWA serving."""

from __future__ import annotations

import hmac
import json
import logging
import secrets
from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any, Literal
from urllib.parse import urlencode

import httpx
from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from sqlalchemy import delete, func, select, text, update

from src.ai_monitor import evaluate_active_mortgage
from src.api.deps import (
    AuthContext,
    get_db_manager,
    require_admin,
    require_auth,
    resolve_optional_auth,
)
from src.config import Settings, get_settings
from src.database import (
    ActiveMortgage,
    AuditLog,
    DatabaseManager,
    EmailVerification,
    LoginAttempt,
    MonitorAlert,
    SavedScenario,
    UserProfile,
    UserSession,
)
from src.fein_parser import EncryptedPDFError, FeinParserError, parse_fein_pdf
from src.macro_rates import get_macro_rates_snapshot, sync_official_macro_rates
from src.mailer import send_password_reset_otp_email, send_verification_otp_email
from src.models import (
    ActiveMortgageInput,
    ActiveMortgageSnapshot,
    AdminEuriborUpdate,
    BuyVsRentRequest,
    BuyVsRentResult,
    ChangePasswordRequest,
    EarlyAmortizationRequest,
    EarlyAmortizationResult,
    EuriborStressRequest,
    EuriborStressResult,
    FeinParsedOffer,
    ForgotPasswordRequest,
    InvestorYieldRequest,
    InvestorYieldResult,
    LoginRequest,
    MacroRatesSnapshot,
    MonitorAlertOut,
    MonitorEvaluationResult,
    MortgageCompareRequest,
    MortgageCompareResult,
    MortgageSimRequest,
    MortgageSimResult,
    NegotiationRequest,
    NegotiationResult,
    OffPlanRequest,
    OffPlanResult,
    PrePurchaseRequest,
    PrePurchaseResult,
    RegisterRequest,
    RentalUpdateRequest,
    RentalUpdateResult,
    ResetPasswordRequest,
    SavedScenarioCreate,
    SavedScenarioOut,
    SendVerificationCodeRequest,
    SubrogationRequest,
    SubrogationResult,
    TotpCodeRequest,
    UpdateProfileRequest,
    UserProfileOut,
)
from src.mortgage import (
    calculate_active_mortgage_snapshot,
    calculate_buy_vs_rent,
    calculate_early_amortization,
    calculate_euribor_stress,
    calculate_investor_yield,
    calculate_off_plan,
    calculate_pre_purchase,
    calculate_rental_update,
    calculate_subrogation,
    compare_mortgages,
    list_ccaa_catalog,
    simulate_mortgage,
)
from src.negotiator import generate_negotiation_package
from src.report import generate_mortgage_excel, generate_mortgage_pdf
from src.security import (
    build_totp_uri,
    create_session_token,
    decrypt_secret,
    encrypt_secret,
    generate_id,
    generate_totp_secret,
    hash_password,
    is_valid_csrf_origin,
    sha256_zero_pii,
    verify_password,
    verify_totp_code,
)

logger = logging.getLogger("hometracker")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PWA_DIR = PROJECT_ROOT / "pwa"

CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "frame-ancestors 'none'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


def _set_session_cookie(
    response: Response,
    token: str,
    settings: Settings,
) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=settings.session_ttl_hours * 3600,
        path="/",
    )


def _clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
    )


DbDep = Annotated[DatabaseManager, Depends(get_db_manager)]
AuthDep = Annotated[AuthContext, Depends(require_auth)]
AdminDep = Annotated[AuthContext, Depends(require_admin)]
FileDep = Annotated[UploadFile, File(...)]

OAUTH_STATE_COOKIE = "ht_oauth_state"


def _exchange_google_code_for_userinfo(code: str, cfg: Settings) -> dict[str, Any]:
    """Exchange Google OAuth authorization code for verified OpenID userinfo."""
    with httpx.Client(timeout=10.0) as client:
        token_resp = client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": cfg.google_client_id,
                "client_secret": cfg.google_client_secret,
                "redirect_uri": cfg.google_redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        token_resp.raise_for_status()
        access_token = str(token_resp.json().get("access_token", ""))
        if not access_token:
            msg = "Google OAuth no devolvió access_token."
            raise ValueError(msg)
        info_resp = client.get(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        info_resp.raise_for_status()
        data = info_resp.json()
        if not isinstance(data, dict):
            msg = "Respuesta inválida de Google userinfo."
            raise ValueError(msg)
        return data


def _record_audit(
    db_mgr: DatabaseManager,
    user_id: str | None,
    action: str,
    detail: str = "",
) -> None:
    with db_mgr.session(tenant_user_id=user_id) as db:
        db.add(AuditLog(user_id=user_id, action=action, detail=detail[:300]))


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _verify_bot_protection(
    *,
    honeypot_value: str,
    turnstile_token: str,
    ip_addr: str,
    cfg: Settings,
) -> None:
    """Reject automated bot submissions via honeypot and optional Cloudflare Turnstile."""
    if honeypot_value.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solicitud rechazada por protección anti-bots.",
        )
    if cfg.turnstile_enabled:
        if not turnstile_token.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Verificación anti-bots requerida.",
            )
        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.post(
                    "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                    data={
                        "secret": cfg.turnstile_secret_key,
                        "response": turnstile_token.strip(),
                        "remoteip": ip_addr,
                    },
                )
                resp.raise_for_status()
                if not resp.json().get("success", False):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Verificación anti-bots inválida.",
                    )
        except HTTPException:
            raise
        except Exception as exc:
            logger.warning("Turnstile verification error: %s", type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="No se pudo verificar la protección anti-bots.",
            ) from exc


def create_app(
    settings: Settings | None = None,
    db_manager: DatabaseManager | None = None,
) -> FastAPI:
    """Application factory for HomeTracker."""
    cfg = settings or get_settings()
    db_mgr = db_manager or DatabaseManager(cfg.database_url)
    db_mgr.create_tables()

    app = FastAPI(
        title=cfg.app_name,
        version="1.0.0",
        docs_url=None if cfg.is_production else "/docs",
        openapi_url=None if cfg.is_production else "/openapi.json",
        redoc_url=None if cfg.is_production else "/redoc",
    )
    app.state.settings = cfg
    app.state.db = db_mgr

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-Requested-With"],
    )

    @app.middleware("http")
    async def security_and_csrf_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        # Force HTTPS in production behind reverse proxy (Render/Cloudflare), excluding healthcheck
        if (
            cfg.is_production
            and request.headers.get("x-forwarded-proto", "").lower() == "http"
            and request.url.path not in ("/health", "/_stcore/health")
        ):
            https_url = str(request.url.replace(scheme="https"))
            redir = RedirectResponse(url=https_url, status_code=status.HTTP_308_PERMANENT_REDIRECT)
            _apply_security_headers(redir)
            return redir

        # Strict CSRF check for cookie-authenticated mutations on /api/v1/*
        if (
            request.method in ("POST", "PUT", "PATCH", "DELETE")
            and request.url.path.startswith("/api/v1/")
            and cfg.session_cookie_name in request.cookies
        ):
            origin = request.headers.get("origin")
            referer = request.headers.get("referer")
            if not is_valid_csrf_origin(origin, referer, cfg.cors_origins):
                resp = JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={"detail": "Origen CSRF no permitido."},
                )
                _apply_security_headers(resp)
                return resp

        response = await call_next(request)
        _apply_security_headers(response)
        return response

    @app.exception_handler(Exception)
    async def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error in HomeTracker API: %s", type(exc).__name__)
        resp = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Error interno del servidor."},
        )
        _apply_security_headers(resp)
        return resp

    # -----------------------------------------------------------------------
    # Health checks (Render Free Tier & UptimeRobot — async, GET/HEAD, no DB)
    # -----------------------------------------------------------------------

    @app.api_route("/health", methods=["GET", "HEAD"], include_in_schema=False)
    @app.api_route("/_stcore/health", methods=["GET", "HEAD"], include_in_schema=False)
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "hometracker"}

    @app.api_route("/health/db", methods=["GET", "HEAD"], include_in_schema=False)
    def health_db(db: DbDep) -> dict[str, str]:
        """Lightweight read-only DB keepalive check (SELECT 1)."""
        try:
            with db.session() as session:
                session.execute(text("SELECT 1")).scalar_one()
        except Exception as exc:
            logger.warning("Database health check failed: %s", type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database unavailable.",
            ) from exc
        return {"status": "ok", "service": "hometracker", "db": "ok"}

    # -----------------------------------------------------------------------
    # Authentication & RGPD (Art. 17 & Art. 20)
    # -----------------------------------------------------------------------

    @app.get("/api/v1/auth/me")
    def auth_me(request: Request) -> dict[str, Any]:
        ctx = resolve_optional_auth(request)
        if ctx is None:
            return {
                "authenticated": False,
                "user": None,
                "google_oauth_enabled": cfg.google_oauth_enabled,
                "email_verification_required": cfg.email_verification_required,
            }
        return {
            "authenticated": True,
            "user": UserProfileOut(
                id=ctx.user_id,
                email=ctx.email,
                full_name=ctx.full_name,
                preferred_lang=ctx.preferred_lang,
                privacy_accepted=ctx.privacy_accepted,
                google_oauth_enabled=cfg.google_oauth_enabled,
                is_admin=ctx.is_admin,
                totp_enabled=ctx.totp_enabled,
            ).model_dump(),
            "google_oauth_enabled": cfg.google_oauth_enabled,
            "email_verification_required": cfg.email_verification_required,
        }

    @app.post("/api/v1/auth/send-verification-code")
    def auth_send_verification_code(
        payload: SendVerificationCodeRequest,
        request: Request,
        db: DbDep,
    ) -> dict[str, Any]:
        """Generate a 6-digit OTP, store its SHA-256 hash (15m TTL) and email via Resend."""
        ip_addr = _client_ip(request)
        _verify_bot_protection(
            honeypot_value=payload.website,
            turnstile_token=payload.cf_turnstile_token,
            ip_addr=ip_addr,
            cfg=cfg,
        )
        normalized_email = str(payload.email).strip().lower()
        rate_hash = sha256_zero_pii(f"otp|{normalized_email}|{ip_addr}", cfg.secret_key)
        window_start = datetime.now(UTC) - timedelta(seconds=cfg.rate_limit_window_seconds)

        with db.session() as session:
            existing_user = session.execute(
                select(UserProfile).where(UserProfile.email == normalized_email),
            ).scalar_one_or_none()
            if existing_user is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Ya existe una cuenta registrada con este correo.",
                )
            recent_sends = session.execute(
                select(func.count(LoginAttempt.id)).where(
                    LoginAttempt.subject_hash == rate_hash,
                    LoginAttempt.attempted_at >= window_start,
                ),
            ).scalar_one()
            if recent_sends >= 5:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Demasiados envíos de código. Espera unos minutos.",
                )

            code = f"{secrets.randbelow(1_000_000):06d}"
            code_hash = sha256_zero_pii(f"otp:{normalized_email}:{code}", cfg.secret_key)
            now = datetime.now(UTC)
            expires_at = now + timedelta(minutes=15)

            existing_otp = session.execute(
                select(EmailVerification).where(EmailVerification.email == normalized_email),
            ).scalar_one_or_none()
            if existing_otp is None:
                session.add(
                    EmailVerification(
                        email=normalized_email,
                        code_hash=code_hash,
                        expires_at=expires_at,
                        attempts=0,
                        created_at=now,
                    ),
                )
            else:
                existing_otp.code_hash = code_hash
                existing_otp.expires_at = expires_at
                existing_otp.attempts = 0
                existing_otp.created_at = now
            session.add(LoginAttempt(subject_hash=rate_hash, succeeded=True))

        delivered = send_verification_otp_email(
            to_email=normalized_email,
            code=code,
            lang=payload.preferred_lang,
            settings=cfg,
        )
        if cfg.resend_enabled and not delivered:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=(
                    "No se pudo enviar el correo de verificación. "
                    "Revisa tu dirección e inténtalo de nuevo."
                ),
            )
        return {"sent": True, "expires_in_minutes": 15}

    @app.post("/api/v1/auth/register", status_code=status.HTTP_201_CREATED)
    def auth_register(
        payload: RegisterRequest,
        request: Request,
        response: Response,
        db: DbDep,
    ) -> dict[str, Any]:
        ip_addr = _client_ip(request)
        _verify_bot_protection(
            honeypot_value=payload.website,
            turnstile_token=payload.cf_turnstile_token,
            ip_addr=ip_addr,
            cfg=cfg,
        )
        if not payload.privacy_accepted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Debes aceptar la Política de Privacidad (RGPD) para crear una cuenta.",
            )
        normalized_email = str(payload.email).strip().lower()
        reg_rate_hash = sha256_zero_pii(f"reg|{ip_addr}", cfg.secret_key)
        window_start = datetime.now(UTC) - timedelta(seconds=cfg.rate_limit_window_seconds)
        user_id = generate_id("usr_")
        jti = generate_id("jti_")
        now = datetime.now(UTC)
        token, expires_at = create_session_token(
            jti,
            user_id,
            cfg.secret_key,
            cfg.session_ttl_hours,
        )
        ua_hash = sha256_zero_pii(request.headers.get("user-agent", ""), cfg.secret_key)

        otp_error: str | None = None
        with db.session() as session:
            recent_regs = session.execute(
                select(func.count(LoginAttempt.id)).where(
                    LoginAttempt.subject_hash == reg_rate_hash,
                    LoginAttempt.attempted_at >= window_start,
                ),
            ).scalar_one()
            if recent_regs >= 10:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Demasiados registros recientes desde esta red. Espera unos minutos.",
                )
            session.add(LoginAttempt(subject_hash=reg_rate_hash, succeeded=True))
            existing = session.execute(
                select(UserProfile).where(UserProfile.email == normalized_email),
            ).scalar_one_or_none()
            if existing is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Ya existe una cuenta registrada con este correo.",
                )

            if cfg.email_verification_required:
                provided_code = payload.verification_code.strip()
                otp_row = session.execute(
                    select(EmailVerification).where(
                        EmailVerification.email == normalized_email,
                    ),
                ).scalar_one_or_none()
                if not provided_code or otp_row is None:
                    otp_error = (
                        "Debes solicitar e introducir el código de 6 dígitos enviado a tu correo."
                    )
                else:
                    exp = otp_row.expires_at
                    if exp.tzinfo is None:
                        exp = exp.replace(tzinfo=UTC)
                    expected_hash = sha256_zero_pii(
                        f"otp:{normalized_email}:{provided_code}",
                        cfg.secret_key,
                    )
                    if exp <= now:
                        otp_error = "El código de verificación ha caducado. Solicita uno nuevo."
                    elif otp_row.attempts >= 5:
                        otp_error = "Demasiados intentos con este código. Solicita uno nuevo."
                    elif not hmac.compare_digest(otp_row.code_hash, expected_hash):
                        otp_row.attempts += 1
                        otp_error = "Código de verificación incorrecto."
                    else:
                        session.delete(otp_row)

            if otp_error is None:
                user = UserProfile(
                    id=user_id,
                    email=normalized_email,
                    password_hash=hash_password(payload.password),
                    full_name=payload.full_name.strip(),
                    preferred_lang=payload.preferred_lang,
                    privacy_accepted=True,
                    privacy_accepted_at=now,
                )
                session.add(user)
                session.flush()
                session.add(
                    UserSession(
                        jti=jti,
                        user_id=user_id,
                        expires_at=expires_at,
                        revoked=False,
                        user_agent_hash=ua_hash,
                    ),
                )
                session.add(
                    AuditLog(user_id=user_id, action="register", detail="rgpd_consent=true")
                )

        if otp_error is not None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=otp_error)

        _set_session_cookie(response, token, cfg)
        return {
            "authenticated": True,
            "user": UserProfileOut(
                id=user_id,
                email=normalized_email,
                full_name=payload.full_name.strip(),
                preferred_lang=payload.preferred_lang,
                privacy_accepted=True,
                google_oauth_enabled=cfg.google_oauth_enabled,
                is_admin=normalized_email in cfg.admin_emails,
            ).model_dump(),
        }

    @app.post("/api/v1/auth/login")
    def auth_login(
        payload: LoginRequest,
        request: Request,
        response: Response,
        db: DbDep,
    ) -> dict[str, Any]:
        normalized_email = str(payload.email).strip().lower()
        ip_addr = _client_ip(request)
        subject_hash = sha256_zero_pii(f"{normalized_email}|{ip_addr}", cfg.secret_key)
        window_start = datetime.now(UTC) - timedelta(seconds=cfg.rate_limit_window_seconds)

        auth_failed = False
        totp_required = False
        totp_invalid = False
        with db.session() as session:
            failed_count = session.execute(
                select(func.count(LoginAttempt.id)).where(
                    LoginAttempt.subject_hash == subject_hash,
                    LoginAttempt.succeeded.is_(False),
                    LoginAttempt.attempted_at >= window_start,
                ),
            ).scalar_one()
            if failed_count >= cfg.rate_limit_max_attempts:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Demasiados intentos fallidos. Espera unos minutos.",
                )

            user = session.execute(
                select(UserProfile).where(UserProfile.email == normalized_email),
            ).scalar_one_or_none()

            if user is None or not verify_password(payload.password, user.password_hash):
                session.add(LoginAttempt(subject_hash=subject_hash, succeeded=False))
                auth_failed = True
            elif user.totp_enabled and user.totp_secret_enc:
                if not payload.totp_code.strip():
                    totp_required = True
                else:
                    secret_b32 = decrypt_secret(user.totp_secret_enc, cfg.secret_key)
                    if not secret_b32 or not verify_totp_code(secret_b32, payload.totp_code):
                        session.add(LoginAttempt(subject_hash=subject_hash, succeeded=False))
                        totp_invalid = True

            if not auth_failed and not totp_required and not totp_invalid and user is not None:
                # Session rotation: revoke previous cookie jti if present
                old_cookie = request.cookies.get(cfg.session_cookie_name)
                if old_cookie:
                    from src.security import verify_session_token

                    old_verified = verify_session_token(old_cookie, cfg.secret_key)
                    if old_verified is not None:
                        session.execute(
                            update(UserSession)
                            .where(UserSession.jti == old_verified[0])
                            .values(revoked=True),
                        )

                jti = generate_id("jti_")
                token, expires_at = create_session_token(
                    jti,
                    user.id,
                    cfg.secret_key,
                    cfg.session_ttl_hours,
                )
                ua_hash = sha256_zero_pii(request.headers.get("user-agent", ""), cfg.secret_key)
                session.add(LoginAttempt(subject_hash=subject_hash, succeeded=True))
                session.add(
                    UserSession(
                        jti=jti,
                        user_id=user.id,
                        expires_at=expires_at,
                        revoked=False,
                        user_agent_hash=ua_hash,
                    ),
                )
                session.add(AuditLog(user_id=user.id, action="login", detail="session_rotated"))
                profile_out = UserProfileOut(
                    id=user.id,
                    email=user.email,
                    full_name=user.full_name,
                    preferred_lang=user.preferred_lang,
                    privacy_accepted=user.privacy_accepted,
                    google_oauth_enabled=cfg.google_oauth_enabled,
                    is_admin=user.email.strip().lower() in cfg.admin_emails,
                    totp_enabled=bool(user.totp_enabled),
                )

        if auth_failed:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales inválidas.",
            )
        if totp_required:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Código 2FA requerido. Introduce los 6 dígitos de tu app autenticadora.",
                headers={"X-2FA-Required": "true"},
            )
        if totp_invalid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Código 2FA incorrecto.",
                headers={"X-2FA-Required": "true"},
            )

        _set_session_cookie(response, token, cfg)
        return {"authenticated": True, "user": profile_out.model_dump()}

    @app.post("/api/v1/auth/logout")
    def auth_logout(
        request: Request,
        response: Response,
        db: DbDep,
    ) -> dict[str, bool]:
        ctx = resolve_optional_auth(request)
        if ctx is not None:
            with db.session(tenant_user_id=ctx.user_id) as session:
                session.execute(
                    update(UserSession)
                    .where(UserSession.jti == ctx.jti, UserSession.user_id == ctx.user_id)
                    .values(revoked=True),
                )
        _clear_session_cookie(response, cfg)
        return {"ok": True}

    @app.post("/api/v1/auth/logout-all")
    def auth_logout_all(
        response: Response,
        auth: AuthDep,
        db: DbDep,
    ) -> dict[str, bool]:
        with db.session(tenant_user_id=auth.user_id) as session:
            session.execute(
                update(UserSession).where(UserSession.user_id == auth.user_id).values(revoked=True),
            )
            session.add(AuditLog(user_id=auth.user_id, action="logout_all", detail="all_revoked"))
        _clear_session_cookie(response, cfg)
        return {"ok": True}

    @app.get("/api/v1/auth/google/start")
    def auth_google_start() -> RedirectResponse:
        if not cfg.google_oauth_enabled:
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail="Google OAuth no está configurado en este entorno.",
            )
        oauth_state = secrets.token_urlsafe(24)
        params = urlencode(
            {
                "client_id": cfg.google_client_id,
                "redirect_uri": cfg.google_redirect_uri,
                "response_type": "code",
                "scope": "openid email profile",
                "access_type": "online",
                "prompt": "select_account",
                "state": oauth_state,
            },
        )
        redirect = RedirectResponse(
            url=f"https://accounts.google.com/o/oauth2/v2/auth?{params}",
            status_code=status.HTTP_302_FOUND,
        )
        redirect.set_cookie(
            key=OAUTH_STATE_COOKIE,
            value=oauth_state,
            httponly=True,
            secure=cfg.is_production,
            samesite="lax",
            max_age=600,
            path="/",
        )
        return redirect

    @app.get("/api/v1/auth/google/callback")
    def auth_google_callback(
        request: Request,
        db: DbDep,
        code: str = "",
        state: str = "",
        error: str = "",
    ) -> RedirectResponse:
        if not cfg.google_oauth_enabled:
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail="Google OAuth no está configurado en este entorno.",
            )
        if error or not code:
            return RedirectResponse(url="/login?oauth_error=cancelled", status_code=302)

        cookie_state = request.cookies.get(OAUTH_STATE_COOKIE, "")
        if not cookie_state or not state or not hmac.compare_digest(cookie_state, state):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Estado OAuth inválido o caducado.",
            )

        try:
            userinfo = _exchange_google_code_for_userinfo(code, cfg)
        except Exception as exc:
            logger.warning("Google OAuth exchange failed: %s", type(exc).__name__)
            return RedirectResponse(url="/login?oauth_error=exchange_failed", status_code=302)

        google_sub = str(userinfo.get("sub", "")).strip()
        email = str(userinfo.get("email", "")).strip().lower()
        full_name = str(userinfo.get("name", "")).strip()[:120]
        if not google_sub or not email:
            return RedirectResponse(url="/login?oauth_error=missing_email", status_code=302)

        now = datetime.now(UTC)
        jti = generate_id("jti_")
        ua_hash = sha256_zero_pii(request.headers.get("user-agent", ""), cfg.secret_key)

        with db.session() as session:
            user = session.execute(
                select(UserProfile).where(
                    (UserProfile.google_sub == google_sub) | (UserProfile.email == email),
                ),
            ).scalar_one_or_none()
            if user is None:
                user_id = generate_id("usr_")
                user = UserProfile(
                    id=user_id,
                    email=email,
                    password_hash=hash_password(secrets.token_urlsafe(32)),
                    full_name=full_name,
                    preferred_lang="es",
                    google_sub=google_sub,
                    privacy_accepted=True,
                    privacy_accepted_at=now,
                )
                session.add(user)
                session.flush()
                audit_action = "google_register"
            else:
                user_id = user.id
                if not user.google_sub:
                    user.google_sub = google_sub
                if full_name and not user.full_name:
                    user.full_name = full_name
                audit_action = "google_login"

            token, expires_at = create_session_token(
                jti,
                user_id,
                cfg.secret_key,
                cfg.session_ttl_hours,
            )
            session.add(
                UserSession(
                    jti=jti,
                    user_id=user_id,
                    expires_at=expires_at,
                    revoked=False,
                    user_agent_hash=ua_hash,
                ),
            )
            session.add(AuditLog(user_id=user_id, action=audit_action, detail="oauth2"))

        redirect = RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
        _set_session_cookie(redirect, token, cfg)
        redirect.delete_cookie(
            key=OAUTH_STATE_COOKIE,
            path="/",
            httponly=True,
            secure=cfg.is_production,
            samesite="lax",
        )
        return redirect

    @app.patch("/api/v1/auth/profile")
    def auth_update_profile(
        payload: UpdateProfileRequest,
        auth: AuthDep,
        db: DbDep,
    ) -> dict[str, Any]:
        """Update authenticated user's display name and preferred language."""
        with db.session(tenant_user_id=auth.user_id) as session:
            user = session.execute(
                select(UserProfile).where(UserProfile.id == auth.user_id),
            ).scalar_one()
            user.full_name = payload.full_name.strip()[:120]
            user.preferred_lang = payload.preferred_lang
            session.add(AuditLog(user_id=auth.user_id, action="update_profile", detail="ok"))
            return {
                "user": UserProfileOut(
                    id=user.id,
                    email=user.email,
                    full_name=user.full_name,
                    preferred_lang=user.preferred_lang,
                    privacy_accepted=user.privacy_accepted,
                    google_oauth_enabled=cfg.google_oauth_enabled,
                    is_admin=auth.is_admin,
                    totp_enabled=bool(user.totp_enabled),
                ).model_dump(),
            }

    @app.post("/api/v1/auth/change-password")
    def auth_change_password(
        payload: ChangePasswordRequest,
        auth: AuthDep,
        db: DbDep,
    ) -> dict[str, Any]:
        """Verify current password, update hash, and revoke all other active sessions."""
        with db.session(tenant_user_id=auth.user_id) as session:
            user = session.execute(
                select(UserProfile).where(UserProfile.id == auth.user_id),
            ).scalar_one()
            is_google_only = bool(user.google_sub) and not payload.current_password
            if not is_google_only and not verify_password(
                payload.current_password,
                user.password_hash,
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="La contraseña actual no es correcta.",
                )
            user.password_hash = hash_password(payload.new_password)
            # Revoke all OTHER active sessions for this user
            session.execute(
                update(UserSession)
                .where(
                    UserSession.user_id == auth.user_id,
                    UserSession.jti != auth.jti,
                    UserSession.revoked.is_(False),
                )
                .values(revoked=True),
            )
            session.add(
                AuditLog(
                    user_id=auth.user_id,
                    action="change_password",
                    detail="other_sessions_revoked",
                ),
            )
        return {"updated": True, "other_sessions_revoked": True}

    @app.post("/api/v1/auth/forgot-password")
    def auth_forgot_password(
        payload: ForgotPasswordRequest,
        request: Request,
        db: DbDep,
    ) -> dict[str, Any]:
        """Send a 6-digit password reset OTP (no user enumeration)."""
        ip_addr = _client_ip(request)
        _verify_bot_protection(
            honeypot_value=payload.website,
            turnstile_token=payload.cf_turnstile_token,
            ip_addr=ip_addr,
            cfg=cfg,
        )
        normalized_email = str(payload.email).strip().lower()
        rate_hash = sha256_zero_pii(f"reset|{normalized_email}|{ip_addr}", cfg.secret_key)
        window_start = datetime.now(UTC) - timedelta(seconds=cfg.rate_limit_window_seconds)
        reset_key = f"reset:{normalized_email}"
        code_to_send: str | None = None

        with db.session() as session:
            recent = session.execute(
                select(func.count(LoginAttempt.id)).where(
                    LoginAttempt.subject_hash == rate_hash,
                    LoginAttempt.attempted_at >= window_start,
                ),
            ).scalar_one()
            if recent >= 5:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Demasiadas solicitudes de recuperación. Espera unos minutos.",
                )
            session.add(LoginAttempt(subject_hash=rate_hash, succeeded=True))

            user = session.execute(
                select(UserProfile).where(UserProfile.email == normalized_email),
            ).scalar_one_or_none()
            if user is not None:
                code = f"{secrets.randbelow(1_000_000):06d}"
                code_hash = sha256_zero_pii(f"reset:{normalized_email}:{code}", cfg.secret_key)
                now = datetime.now(UTC)
                expires_at = now + timedelta(minutes=15)
                existing_otp = session.execute(
                    select(EmailVerification).where(EmailVerification.email == reset_key),
                ).scalar_one_or_none()
                if existing_otp is None:
                    session.add(
                        EmailVerification(
                            email=reset_key,
                            code_hash=code_hash,
                            expires_at=expires_at,
                            attempts=0,
                            created_at=now,
                        ),
                    )
                else:
                    existing_otp.code_hash = code_hash
                    existing_otp.expires_at = expires_at
                    existing_otp.attempts = 0
                    existing_otp.created_at = now
                code_to_send = code

        if code_to_send is not None:
            send_password_reset_otp_email(
                to_email=normalized_email,
                code=code_to_send,
                lang=payload.preferred_lang,
                settings=cfg,
            )
        return {"sent": True, "expires_in_minutes": 15}

    @app.post("/api/v1/auth/reset-password")
    def auth_reset_password(
        payload: ResetPasswordRequest,
        db: DbDep,
    ) -> dict[str, bool]:
        """Verify 6-digit reset OTP, update password, and revoke all active sessions."""
        normalized_email = str(payload.email).strip().lower()
        reset_key = f"reset:{normalized_email}"
        code_clean = payload.reset_code.strip()
        otp_error: str | None = None

        with db.session() as session:
            otp_row = session.execute(
                select(EmailVerification).where(EmailVerification.email == reset_key),
            ).scalar_one_or_none()
            if otp_row is None:
                otp_error = "Código de recuperación inválido o expirado."
            else:
                exp = otp_row.expires_at
                if exp.tzinfo is None:
                    exp = exp.replace(tzinfo=UTC)
                if exp <= datetime.now(UTC):
                    otp_error = "El código de recuperación ha caducado. Solicita uno nuevo."
                elif otp_row.attempts >= 5:
                    otp_error = "Demasiados intentos fallidos. Solicita un código nuevo."
                else:
                    expected_hash = sha256_zero_pii(
                        f"reset:{normalized_email}:{code_clean}",
                        cfg.secret_key,
                    )
                    if not hmac.compare_digest(otp_row.code_hash, expected_hash):
                        otp_row.attempts += 1
                        otp_error = "Código de recuperación incorrecto."
                    else:
                        user = session.execute(
                            select(UserProfile).where(UserProfile.email == normalized_email),
                        ).scalar_one_or_none()
                        if user is None:
                            otp_error = "Cuenta no encontrada."
                        else:
                            user.password_hash = hash_password(payload.new_password)
                            session.execute(
                                update(UserSession)
                                .where(UserSession.user_id == user.id)
                                .values(revoked=True),
                            )
                            session.delete(otp_row)
                            session.add(
                                AuditLog(
                                    user_id=user.id,
                                    action="reset_password",
                                    detail="all_sessions_revoked",
                                ),
                            )

        if otp_error is not None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=otp_error)
        return {"reset": True}

    @app.get("/api/v1/auth/sessions")
    def auth_list_sessions(
        auth: AuthDep,
        db: DbDep,
    ) -> dict[str, Any]:
        """List active non-revoked sessions for the authenticated user."""
        now = datetime.now(UTC)
        with db.session(tenant_user_id=auth.user_id) as session:
            rows = (
                session.execute(
                    select(UserSession)
                    .where(
                        UserSession.user_id == auth.user_id,
                        UserSession.revoked.is_(False),
                        UserSession.expires_at > now,
                    )
                    .order_by(UserSession.created_at.desc()),
                )
                .scalars()
                .all()
            )
            items = [
                {
                    "created_at": r.created_at.isoformat(),
                    "expires_at": r.expires_at.isoformat(),
                    "is_current": r.jti == auth.jti,
                }
                for r in rows
            ]
        return {"active_count": len(items), "sessions": items}

    @app.post("/api/v1/auth/2fa/setup")
    def auth_2fa_setup(
        auth: AuthDep,
        db: DbDep,
    ) -> dict[str, str]:
        """Generate a new TOTP secret, store it encrypted, and return setup URI."""
        secret_b32 = generate_totp_secret()
        encrypted = encrypt_secret(secret_b32, cfg.secret_key)
        with db.session(tenant_user_id=auth.user_id) as session:
            user = session.execute(
                select(UserProfile).where(UserProfile.id == auth.user_id),
            ).scalar_one()
            user.totp_secret_enc = encrypted
            user.totp_enabled = False
            session.add(AuditLog(user_id=auth.user_id, action="2fa_setup_started", detail="totp"))
        return {
            "secret_base32": secret_b32,
            "otpauth_uri": build_totp_uri(secret_b32, auth.email),
        }

    @app.post("/api/v1/auth/2fa/enable")
    def auth_2fa_enable(
        payload: TotpCodeRequest,
        auth: AuthDep,
        db: DbDep,
    ) -> dict[str, bool]:
        """Verify a 6-digit TOTP code and activate 2FA on the account."""
        totp_rate_hash = sha256_zero_pii(f"2fa|{auth.user_id}", cfg.secret_key)
        window_start = datetime.now(UTC) - timedelta(seconds=cfg.rate_limit_window_seconds)
        failed = False
        with db.session(tenant_user_id=auth.user_id) as session:
            recent_fails = session.execute(
                select(func.count(LoginAttempt.id)).where(
                    LoginAttempt.subject_hash == totp_rate_hash,
                    LoginAttempt.succeeded.is_(False),
                    LoginAttempt.attempted_at >= window_start,
                ),
            ).scalar_one()
            if recent_fails >= 5:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Demasiados códigos 2FA incorrectos. Espera unos minutos.",
                )
            user = session.execute(
                select(UserProfile).where(UserProfile.id == auth.user_id),
            ).scalar_one()
            if not user.totp_secret_enc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Primero genera una clave secreta 2FA.",
                )
            secret_b32 = decrypt_secret(user.totp_secret_enc, cfg.secret_key)
            if not secret_b32 or not verify_totp_code(secret_b32, payload.code):
                session.add(LoginAttempt(subject_hash=totp_rate_hash, succeeded=False))
                failed = True
            else:
                user.totp_enabled = True
                session.add(AuditLog(user_id=auth.user_id, action="2fa_enabled", detail="totp"))
        if failed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Código 2FA inválido. Verifica la hora de tu móvil.",
            )
        return {"totp_enabled": True}

    @app.post("/api/v1/auth/2fa/disable")
    def auth_2fa_disable(
        payload: TotpCodeRequest,
        auth: AuthDep,
        db: DbDep,
    ) -> dict[str, bool]:
        """Verify a 6-digit TOTP code and disable 2FA on the account."""
        totp_rate_hash = sha256_zero_pii(f"2fa|{auth.user_id}", cfg.secret_key)
        window_start = datetime.now(UTC) - timedelta(seconds=cfg.rate_limit_window_seconds)
        failed = False
        with db.session(tenant_user_id=auth.user_id) as session:
            recent_fails = session.execute(
                select(func.count(LoginAttempt.id)).where(
                    LoginAttempt.subject_hash == totp_rate_hash,
                    LoginAttempt.succeeded.is_(False),
                    LoginAttempt.attempted_at >= window_start,
                ),
            ).scalar_one()
            if recent_fails >= 5:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Demasiados códigos 2FA incorrectos. Espera unos minutos.",
                )
            user = session.execute(
                select(UserProfile).where(UserProfile.id == auth.user_id),
            ).scalar_one()
            if not user.totp_enabled or not user.totp_secret_enc:
                return {"totp_enabled": False}
            secret_b32 = decrypt_secret(user.totp_secret_enc, cfg.secret_key)
            if not secret_b32 or not verify_totp_code(secret_b32, payload.code):
                session.add(LoginAttempt(subject_hash=totp_rate_hash, succeeded=False))
                failed = True
            else:
                user.totp_enabled = False
                user.totp_secret_enc = None
                session.add(AuditLog(user_id=auth.user_id, action="2fa_disabled", detail="totp"))
        if failed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Código 2FA incorrecto para desactivar.",
            )
        return {"totp_enabled": False}

    @app.get("/api/v1/auth/gdpr/export")
    def gdpr_export(
        auth: AuthDep,
        db: DbDep,
    ) -> dict[str, Any]:
        """GDPR Art. 20 — Export all personal data in portable JSON."""
        with db.session(tenant_user_id=auth.user_id) as session:
            user = session.execute(
                select(UserProfile).where(UserProfile.id == auth.user_id),
            ).scalar_one()
            scenarios = (
                session.execute(
                    select(SavedScenario).where(SavedScenario.user_id == auth.user_id),
                )
                .scalars()
                .all()
            )
            mortgages = (
                session.execute(
                    select(ActiveMortgage).where(ActiveMortgage.user_id == auth.user_id),
                )
                .scalars()
                .all()
            )
            alerts = (
                session.execute(
                    select(MonitorAlert).where(MonitorAlert.user_id == auth.user_id),
                )
                .scalars()
                .all()
            )
            session.add(AuditLog(user_id=auth.user_id, action="gdpr_export", detail="art_20"))
            return {
                "exported_at": datetime.now(UTC).isoformat(),
                "gdpr_article": "Art. 20 RGPD — Portabilidad de datos",
                "profile": {
                    "id": user.id,
                    "email": user.email,
                    "full_name": user.full_name,
                    "preferred_lang": user.preferred_lang,
                    "privacy_accepted": user.privacy_accepted,
                    "created_at": user.created_at.isoformat(),
                },
                "saved_scenarios": [
                    {
                        "id": s.id,
                        "name": s.name,
                        "scenario_type": s.scenario_type,
                        "payload": json.loads(s.payload_json),
                        "result": json.loads(s.result_json),
                        "created_at": s.created_at.isoformat(),
                    }
                    for s in scenarios
                ],
                "active_mortgages": [
                    {
                        "id": m.id,
                        "label": m.label,
                        "bank_name": m.bank_name,
                        "signing_date": m.signing_date,
                        "initial_capital": str(m.initial_capital),
                        "term_months": m.term_months,
                        "modality": m.modality,
                        "tin_annual": str(m.tin_annual),
                        "spread": str(m.spread),
                    }
                    for m in mortgages
                ],
                "monitor_alerts": [
                    {
                        "id": a.id,
                        "alert_type": a.alert_type,
                        "severity": a.severity,
                        "title_es": a.title_es,
                        "dismissed": a.dismissed,
                    }
                    for a in alerts
                ],
            }

    @app.delete("/api/v1/auth/gdpr/delete")
    def gdpr_delete(
        response: Response,
        auth: AuthDep,
        db: DbDep,
    ) -> dict[str, Any]:
        """GDPR Art. 17 — Right to erasure (cascade delete of all user records)."""
        with db.session(tenant_user_id=auth.user_id) as session:
            session.execute(delete(MonitorAlert).where(MonitorAlert.user_id == auth.user_id))
            session.execute(delete(ActiveMortgage).where(ActiveMortgage.user_id == auth.user_id))
            session.execute(delete(SavedScenario).where(SavedScenario.user_id == auth.user_id))
            session.execute(delete(UserSession).where(UserSession.user_id == auth.user_id))
            session.execute(delete(AuditLog).where(AuditLog.user_id == auth.user_id))
            session.execute(delete(UserProfile).where(UserProfile.id == auth.user_id))
        _clear_session_cookie(response, cfg)
        return {"deleted": True, "gdpr_article": "Art. 17 RGPD"}

    # -----------------------------------------------------------------------
    # Public Core Mortgage & Satellite Calculator Endpoints (Zero-Auth)
    # -----------------------------------------------------------------------

    @app.get("/api/v1/ccaa")
    def api_ccaa() -> list[dict[str, str]]:
        return list_ccaa_catalog()

    @app.get("/api/v1/macro-rates", response_model=MacroRatesSnapshot)
    def api_macro_rates(db: DbDep) -> MacroRatesSnapshot:
        return get_macro_rates_snapshot(db, default_euribor=cfg.default_euribor)

    @app.post("/api/v1/negotiate/email", response_model=NegotiationResult)
    def api_negotiate_email(
        payload: NegotiationRequest,
        request: Request,
    ) -> NegotiationResult:
        ctx = resolve_optional_auth(request)
        user_key = ctx.user_id if ctx else sha256_zero_pii(_client_ip(request), cfg.secret_key)
        return generate_negotiation_package(payload, user_key=user_key, settings=cfg)

    @app.post("/api/v1/pre-purchase", response_model=PrePurchaseResult)
    def api_pre_purchase(payload: PrePurchaseRequest) -> PrePurchaseResult:
        try:
            return calculate_pre_purchase(payload)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    @app.post("/api/v1/off-plan", response_model=OffPlanResult)
    def api_off_plan(payload: OffPlanRequest) -> OffPlanResult:
        try:
            return calculate_off_plan(payload)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    @app.post("/api/v1/mortgage/simulate", response_model=MortgageSimResult)
    def api_mortgage_simulate(payload: MortgageSimRequest) -> MortgageSimResult:
        return simulate_mortgage(payload)

    @app.post("/api/v1/mortgage/compare", response_model=MortgageCompareResult)
    def api_mortgage_compare(payload: MortgageCompareRequest) -> MortgageCompareResult:
        return compare_mortgages(payload)

    @app.post("/api/v1/fein/parse", response_model=FeinParsedOffer)
    async def api_fein_parse(
        request: Request,
        file: FileDep,
    ) -> FeinParsedOffer:
        ctx = resolve_optional_auth(request)
        user_key = ctx.user_id if ctx else sha256_zero_pii(_client_ip(request), cfg.secret_key)
        pdf_bytes = await file.read()
        try:
            return parse_fein_pdf(
                pdf_bytes=pdf_bytes,
                filename=file.filename or "fein.pdf",
                user_key=user_key,
                settings=cfg,
            )
        except EncryptedPDFError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc
        except FeinParserError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

    @app.post("/api/v1/amortization", response_model=EarlyAmortizationResult)
    def api_amortization(payload: EarlyAmortizationRequest) -> EarlyAmortizationResult:
        return calculate_early_amortization(payload)

    @app.post("/api/v1/subrogation", response_model=SubrogationResult)
    def api_subrogation(payload: SubrogationRequest) -> SubrogationResult:
        return calculate_subrogation(payload)

    @app.post("/api/v1/stress-test", response_model=EuriborStressResult)
    def api_stress_test(payload: EuriborStressRequest) -> EuriborStressResult:
        return calculate_euribor_stress(payload)

    @app.post("/api/v1/monitor/preview", response_model=MonitorEvaluationResult)
    def api_monitor_preview(
        payload: ActiveMortgageInput,
        euribor: Decimal | None = None,
        market_fixed_tin: Decimal = Decimal("2.50"),
    ) -> MonitorEvaluationResult:
        return evaluate_active_mortgage(
            mortgage=payload,
            reference_euribor_pct=euribor if euribor is not None else cfg.default_euribor,
            market_fixed_tin_pct=market_fixed_tin,
            settings=cfg,
        )

    @app.post("/api/v1/calculators/rental-update", response_model=RentalUpdateResult)
    def api_rental_update(payload: RentalUpdateRequest) -> RentalUpdateResult:
        return calculate_rental_update(payload)

    @app.post("/api/v1/calculators/buy-vs-rent", response_model=BuyVsRentResult)
    def api_buy_vs_rent(payload: BuyVsRentRequest) -> BuyVsRentResult:
        try:
            return calculate_buy_vs_rent(payload)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    @app.post("/api/v1/calculators/investor-yield", response_model=InvestorYieldResult)
    def api_investor_yield(payload: InvestorYieldRequest) -> InvestorYieldResult:
        try:
            return calculate_investor_yield(payload)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    # -----------------------------------------------------------------------
    # Reports (PDF & Excel .xlsx with full 360-row schedule)
    # -----------------------------------------------------------------------

    @app.post("/api/v1/reports/pdf")
    def api_report_pdf(payload: MortgageSimRequest) -> Response:
        sim = simulate_mortgage(payload.model_copy(update={"include_schedule": True}))
        pdf_bytes = generate_mortgage_pdf(sim)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="hometracker-informe.pdf"'},
        )

    @app.post("/api/v1/reports/excel")
    def api_report_excel(payload: MortgageSimRequest) -> Response:
        sim = simulate_mortgage(payload.model_copy(update={"include_schedule": True}))
        xlsx_bytes = generate_mortgage_excel(sim)
        return Response(
            content=xlsx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="hometracker-amortizacion.xlsx"'},
        )

    # -----------------------------------------------------------------------
    # Private Multi-Tenant Endpoints (Scenarios, Active Mortgages, AI Monitor)
    # -----------------------------------------------------------------------

    @app.get("/api/v1/scenarios", response_model=list[SavedScenarioOut])
    def list_scenarios(
        auth: AuthDep,
        db: DbDep,
    ) -> list[SavedScenarioOut]:
        with db.session(tenant_user_id=auth.user_id) as session:
            rows = (
                session.execute(
                    select(SavedScenario)
                    .where(SavedScenario.user_id == auth.user_id)
                    .order_by(SavedScenario.created_at.desc()),
                )
                .scalars()
                .all()
            )
            return [
                SavedScenarioOut(
                    id=r.id,
                    name=r.name,
                    scenario_type=r.scenario_type,
                    payload=json.loads(r.payload_json),
                    result=json.loads(r.result_json),
                    created_at=r.created_at.isoformat(),
                )
                for r in rows
            ]

    @app.post(
        "/api/v1/scenarios",
        response_model=SavedScenarioOut,
        status_code=status.HTTP_201_CREATED,
    )
    def create_scenario(
        payload: SavedScenarioCreate,
        auth: AuthDep,
        db: DbDep,
    ) -> SavedScenarioOut:
        sc_id = generate_id("scn_")
        with db.session(tenant_user_id=auth.user_id) as session:
            row = SavedScenario(
                id=sc_id,
                user_id=auth.user_id,
                name=payload.name,
                scenario_type=payload.scenario_type,
                payload_json=json.dumps(payload.payload, default=str),
                result_json=json.dumps(payload.result, default=str),
            )
            session.add(row)
            session.flush()
            created_iso = row.created_at.isoformat()
        return SavedScenarioOut(
            id=sc_id,
            name=payload.name,
            scenario_type=payload.scenario_type,
            payload=payload.payload,
            result=payload.result,
            created_at=created_iso,
        )

    @app.delete("/api/v1/scenarios/{scenario_id}")
    def delete_scenario(
        scenario_id: str,
        auth: AuthDep,
        db: DbDep,
    ) -> dict[str, bool]:
        with db.session(tenant_user_id=auth.user_id) as session:
            row = session.execute(
                select(SavedScenario).where(
                    SavedScenario.id == scenario_id,
                    SavedScenario.user_id == auth.user_id,
                ),
            ).scalar_one_or_none()
            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Escenario no encontrado.",
                )
            session.delete(row)
        return {"deleted": True}

    @app.get("/api/v1/active-mortgages", response_model=list[ActiveMortgageSnapshot])
    def list_active_mortgages(
        auth: AuthDep,
        db: DbDep,
    ) -> list[ActiveMortgageSnapshot]:
        with db.session(tenant_user_id=auth.user_id) as session:
            rows = (
                session.execute(
                    select(ActiveMortgage)
                    .where(ActiveMortgage.user_id == auth.user_id)
                    .order_by(ActiveMortgage.created_at.desc()),
                )
                .scalars()
                .all()
            )
            return [
                calculate_active_mortgage_snapshot(
                    mortgage=_orm_to_active_input(r),
                    mortgage_id=r.id,
                    reference_euribor_pct=cfg.default_euribor,
                )
                for r in rows
            ]

    @app.post(
        "/api/v1/active-mortgages",
        response_model=ActiveMortgageSnapshot,
        status_code=status.HTTP_201_CREATED,
    )
    def create_active_mortgage(
        payload: ActiveMortgageInput,
        auth: AuthDep,
        db: DbDep,
    ) -> ActiveMortgageSnapshot:
        m_id = generate_id("mtg_")
        with db.session(tenant_user_id=auth.user_id) as session:
            row = ActiveMortgage(
                id=m_id,
                user_id=auth.user_id,
                label=payload.label,
                signing_date=payload.signing_date.isoformat(),
                initial_capital=payload.initial_capital,
                term_months=payload.term_months,
                modality=payload.modality,
                tin_annual=payload.tin_annual,
                spread=payload.spread,
                fixed_years=payload.fixed_years,
                review_frequency_months=payload.review_frequency_months,
                next_review_date=(
                    payload.next_review_date.isoformat() if payload.next_review_date else None
                ),
                net_monthly_income=payload.net_monthly_income,
                is_pre_2013=payload.is_pre_2013,
                pre_2013_holders=payload.pre_2013_holders,
                extra_amortized_ytd=payload.extra_amortized_ytd,
                bank_name=payload.bank_name,
            )
            session.add(row)
        return calculate_active_mortgage_snapshot(
            mortgage=payload,
            mortgage_id=m_id,
            reference_euribor_pct=cfg.default_euribor,
        )

    @app.delete("/api/v1/active-mortgages/{mortgage_id}")
    def delete_active_mortgage(
        mortgage_id: str,
        auth: AuthDep,
        db: DbDep,
    ) -> dict[str, bool]:
        with db.session(tenant_user_id=auth.user_id) as session:
            row = session.execute(
                select(ActiveMortgage).where(
                    ActiveMortgage.id == mortgage_id,
                    ActiveMortgage.user_id == auth.user_id,
                ),
            ).scalar_one_or_none()
            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Hipoteca activa no encontrada.",
                )
            session.delete(row)
        return {"deleted": True}

    @app.get(
        "/api/v1/active-mortgages/{mortgage_id}/monitor",
        response_model=MonitorEvaluationResult,
    )
    def run_active_mortgage_monitor(
        mortgage_id: str,
        auth: AuthDep,
        db: DbDep,
        euribor: Decimal | None = None,
        market_fixed_tin: Decimal = Decimal("2.50"),
    ) -> MonitorEvaluationResult:
        with db.session(tenant_user_id=auth.user_id) as session:
            row = session.execute(
                select(ActiveMortgage).where(
                    ActiveMortgage.id == mortgage_id,
                    ActiveMortgage.user_id == auth.user_id,
                ),
            ).scalar_one_or_none()
            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Hipoteca activa no encontrada.",
                )
            m_input = _orm_to_active_input(row)

        evaluation = evaluate_active_mortgage(
            mortgage=m_input,
            reference_euribor_pct=euribor if euribor is not None else cfg.default_euribor,
            market_fixed_tin_pct=market_fixed_tin,
            mortgage_id=mortgage_id,
            settings=cfg,
        )

        # Persist fresh alerts for this mortgage
        persisted_alerts: list[MonitorAlertOut] = []
        with db.session(tenant_user_id=auth.user_id) as session:
            session.execute(
                delete(MonitorAlert).where(
                    MonitorAlert.user_id == auth.user_id,
                    MonitorAlert.mortgage_id == mortgage_id,
                    MonitorAlert.dismissed.is_(False),
                ),
            )
            for alert in evaluation.alerts:
                a_id = generate_id("alt_")
                session.add(
                    MonitorAlert(
                        id=a_id,
                        user_id=auth.user_id,
                        mortgage_id=mortgage_id,
                        alert_type=alert.alert_type,
                        severity=alert.severity,
                        title_es=alert.title_es,
                        title_en=alert.title_en,
                        summary_es=alert.summary_es,
                        summary_en=alert.summary_en,
                        metrics_json=json.dumps(alert.metrics),
                        dismissed=False,
                    ),
                )
                persisted_alerts.append(alert.model_copy(update={"id": a_id}))

        return evaluation.model_copy(update={"alerts": persisted_alerts})

    @app.post("/api/v1/monitor/alerts/{alert_id}/dismiss")
    def dismiss_alert(
        alert_id: str,
        auth: AuthDep,
        db: DbDep,
    ) -> dict[str, bool]:
        with db.session(tenant_user_id=auth.user_id) as session:
            row = session.execute(
                select(MonitorAlert).where(
                    MonitorAlert.id == alert_id,
                    MonitorAlert.user_id == auth.user_id,
                ),
            ).scalar_one_or_none()
            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Alerta no encontrada.",
                )
            row.dismissed = True
        return {"dismissed": True}

    # -----------------------------------------------------------------------
    # Private Admin Endpoints (Restricted strictly to ADMIN_EMAILS)
    # -----------------------------------------------------------------------

    @app.get("/api/v1/admin/overview")
    def admin_overview(
        admin: AdminDep,
        db: DbDep,
    ) -> dict[str, Any]:
        """Return live platform KPIs, user roster and recent audit events (Admin only)."""
        since_24h = datetime.now(UTC) - timedelta(hours=24)
        with db.session() as session:
            total_users = session.execute(select(func.count(UserProfile.id))).scalar_one()
            google_users = session.execute(
                select(func.count(UserProfile.id)).where(UserProfile.google_sub.is_not(None)),
            ).scalar_one()
            active_sessions = session.execute(
                select(func.count(UserSession.jti)).where(
                    UserSession.revoked.is_(False),
                    UserSession.expires_at > datetime.now(UTC),
                ),
            ).scalar_one()
            total_scenarios = session.execute(select(func.count(SavedScenario.id))).scalar_one()
            total_mortgages = session.execute(select(func.count(ActiveMortgage.id))).scalar_one()
            total_alerts = session.execute(select(func.count(MonitorAlert.id))).scalar_one()
            logins_24h = session.execute(
                select(func.count(LoginAttempt.id)).where(LoginAttempt.attempted_at >= since_24h),
            ).scalar_one()
            failed_logins_24h = session.execute(
                select(func.count(LoginAttempt.id)).where(
                    LoginAttempt.attempted_at >= since_24h,
                    LoginAttempt.succeeded.is_(False),
                ),
            ).scalar_one()

            users_rows = (
                session.execute(
                    select(UserProfile).order_by(UserProfile.created_at.desc()).limit(50),
                )
                .scalars()
                .all()
            )
            audit_rows = (
                session.execute(
                    select(AuditLog).order_by(AuditLog.created_at.desc()).limit(30),
                )
                .scalars()
                .all()
            )

            users_list: list[dict[str, Any]] = []
            for u in users_rows:
                m_cnt = session.execute(
                    select(func.count(ActiveMortgage.id)).where(ActiveMortgage.user_id == u.id),
                ).scalar_one()
                s_cnt = session.execute(
                    select(func.count(SavedScenario.id)).where(SavedScenario.user_id == u.id),
                ).scalar_one()
                users_list.append(
                    {
                        "id": u.id,
                        "email": u.email,
                        "full_name": u.full_name,
                        "auth_method": "Google OAuth" if u.google_sub else "Email / Password",
                        "is_admin": u.email.strip().lower() in cfg.admin_emails,
                        "mortgages_count": m_cnt,
                        "scenarios_count": s_cnt,
                        "created_at": u.created_at.isoformat(),
                    },
                )

            audits_list = [
                {
                    "id": a.id,
                    "user_id": a.user_id or "system",
                    "action": a.action,
                    "detail": a.detail,
                    "created_at": a.created_at.isoformat(),
                }
                for a in audit_rows
            ]

        return {
            "admin_email": admin.email,
            "kpis": {
                "total_users": total_users,
                "google_users": google_users,
                "active_sessions": active_sessions,
                "total_scenarios": total_scenarios,
                "total_active_mortgages": total_mortgages,
                "total_alerts": total_alerts,
                "login_attempts_24h": logins_24h,
                "failed_logins_24h": failed_logins_24h,
            },
            "system": {
                "app_env": cfg.app_env,
                "db_backend": "PostgreSQL / Supabase" if db.is_postgres else "SQLite",
                "default_euribor_pct": str(cfg.default_euribor),
                "gemini_enabled": cfg.gemini_enabled,
                "google_oauth_enabled": cfg.google_oauth_enabled,
            },
            "users": users_list,
            "audit_logs": audits_list,
        }

    @app.post("/api/v1/admin/euribor")
    def admin_update_euribor(
        payload: AdminEuriborUpdate,
        admin: AdminDep,
        db: DbDep,
    ) -> dict[str, str]:
        """Update live reference Euribor 12M for all proactive monitor evaluations."""
        cfg.default_euribor = payload.euribor_pct
        with db.session(tenant_user_id=admin.user_id) as session:
            session.add(
                AuditLog(
                    user_id=admin.user_id,
                    action="admin_update_euribor",
                    detail=f"euribor={payload.euribor_pct}",
                ),
            )
        return {"default_euribor_pct": str(cfg.default_euribor)}

    @app.post("/api/v1/admin/sync-rates")
    def admin_sync_macro_rates(
        admin: AdminDep,
        db: DbDep,
    ) -> dict[str, Any]:
        """Fetch latest official BCE Euribor 12M & INE IPC/IRAV rates (Admin only)."""
        report = sync_official_macro_rates(db, fallback_euribor=cfg.default_euribor)
        snapshot = get_macro_rates_snapshot(db, default_euribor=cfg.default_euribor)
        cfg.default_euribor = snapshot.euribor_12m.value_pct
        with db.session(tenant_user_id=admin.user_id) as session:
            session.add(
                AuditLog(
                    user_id=admin.user_id,
                    action="admin_sync_macro_rates",
                    detail=", ".join(report["synced"])[:280] or "fallback",
                ),
            )
        return {
            "report": report,
            "snapshot": snapshot.model_dump(mode="json"),
        }

    @app.delete("/api/v1/admin/users/{target_user_id}")
    def admin_delete_user(
        target_user_id: str,
        admin: AdminDep,
        db: DbDep,
    ) -> dict[str, Any]:
        """Cascade-delete a user account from the Admin Dashboard (cannot self-delete)."""
        if target_user_id == admin.user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes eliminar tu propia cuenta desde el panel de administración.",
            )
        with db.session() as session:
            target = session.execute(
                select(UserProfile).where(UserProfile.id == target_user_id),
            ).scalar_one_or_none()
            if target is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Usuario no encontrado.",
                )
            target_email = target.email
            session.execute(delete(MonitorAlert).where(MonitorAlert.user_id == target_user_id))
            session.execute(delete(ActiveMortgage).where(ActiveMortgage.user_id == target_user_id))
            session.execute(delete(SavedScenario).where(SavedScenario.user_id == target_user_id))
            session.execute(delete(UserSession).where(UserSession.user_id == target_user_id))
            session.execute(
                delete(EmailVerification).where(EmailVerification.email == target_email),
            )
            session.execute(delete(AuditLog).where(AuditLog.user_id == target_user_id))
            session.execute(delete(UserProfile).where(UserProfile.id == target_user_id))
            session.add(
                AuditLog(
                    user_id=admin.user_id,
                    action="admin_delete_user",
                    detail=f"deleted={target_user_id}",
                ),
            )
        return {"deleted": True, "user_id": target_user_id}

    # -----------------------------------------------------------------------
    # PWA Static Serving, /login, /register, /admin, /blog 302 & SPA Fallback
    # -----------------------------------------------------------------------

    @app.api_route("/blog", methods=["GET", "HEAD"], include_in_schema=False)
    async def redirect_blog() -> RedirectResponse:
        return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)

    @app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
    @app.api_route("/login", methods=["GET", "HEAD"], include_in_schema=False)
    @app.api_route("/register", methods=["GET", "HEAD"], include_in_schema=False)
    @app.api_route("/admin", methods=["GET", "HEAD"], include_in_schema=False)
    async def serve_pwa_index() -> Response:
        index_file = PWA_DIR / "index.html"
        if index_file.is_file():
            return FileResponse(index_file)
        return JSONResponse({"service": "HomeTracker", "status": "ok"})

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    async def serve_pwa_fallback(full_path: str) -> Response:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
        candidate = (PWA_DIR / full_path).resolve()
        if candidate.is_file() and PWA_DIR.resolve() in candidate.parents:
            return FileResponse(candidate)
        index_file = PWA_DIR / "index.html"
        if index_file.is_file():
            return FileResponse(index_file)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    return app


def _apply_security_headers(response: Response) -> None:
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"
    response.headers["Content-Security-Policy"] = CSP_POLICY


def _orm_to_active_input(row: ActiveMortgage) -> ActiveMortgageInput:
    modality: Literal["fija", "variable", "mixta"]
    if row.modality == "variable":
        modality = "variable"
    elif row.modality == "mixta":
        modality = "mixta"
    else:
        modality = "fija"
    return ActiveMortgageInput(
        label=row.label,
        signing_date=date.fromisoformat(row.signing_date),
        initial_capital=Decimal(str(row.initial_capital)),
        term_months=row.term_months,
        modality=modality,
        tin_annual=Decimal(str(row.tin_annual)),
        spread=Decimal(str(row.spread)),
        fixed_years=row.fixed_years,
        review_frequency_months=row.review_frequency_months,
        next_review_date=(
            date.fromisoformat(row.next_review_date) if row.next_review_date else None
        ),
        net_monthly_income=Decimal(str(row.net_monthly_income)),
        is_pre_2013=row.is_pre_2013,
        pre_2013_holders=row.pre_2013_holders,
        extra_amortized_ytd=Decimal(str(row.extra_amortized_ytd)),
        bank_name=row.bank_name,
    )


app = create_app()
