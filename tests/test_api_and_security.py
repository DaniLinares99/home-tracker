"""Tests for FastAPI endpoints, AppSec controls (CSRF, IDOR, Rate Limit, Headers) & GDPR."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api.main import create_app
from src.config import Settings
from src.database import DatabaseManager, normalize_database_url
from src.security import hash_password, verify_password

ORIGIN = "http://localhost:8000"


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    db_file = tmp_path / "test_ht.db"
    settings = Settings(
        app_env="development",
        secret_key="test-secret-key-for-hometracker-suite-64-bytes-long-1234567890",
        database_url=f"sqlite:///{db_file.as_posix()}",
        cors_origins_raw=f"{ORIGIN},https://app.hometracker.es",
        rate_limit_max_attempts=3,
        rate_limit_window_seconds=300,
    )
    app = create_app(settings=settings, db_manager=DatabaseManager(settings.database_url))
    return TestClient(app)


def test_health_head_get_headers_and_spa_routes(client: TestClient) -> None:
    for path in ("/health", "/_stcore/health"):
        r_get = client.get(path)
        assert r_get.status_code == 200
        assert r_get.json()["status"] == "ok"
        assert r_get.headers["x-content-type-options"] == "nosniff"
        assert r_get.headers["x-frame-options"] == "DENY"
        assert "max-age=63072000" in r_get.headers["strict-transport-security"]
        assert "default-src 'self'" in r_get.headers["content-security-policy"]
        assert "frame-ancestors 'none'" in r_get.headers["content-security-policy"]

        r_head = client.head(path)
        assert r_head.status_code == 200

    r_db_get = client.get("/health/db")
    assert r_db_get.status_code == 200
    assert r_db_get.json() == {"status": "ok", "service": "hometracker", "db": "ok"}
    assert client.head("/health/db").status_code == 200

    assert client.get("/").status_code == 200
    assert client.head("/").status_code == 200
    assert client.get("/login").status_code == 200
    assert client.get("/register").status_code == 200
    assert client.get("/admin").status_code == 200

    r_blog = client.get("/blog", follow_redirects=False)
    assert r_blog.status_code == 302

    assert client.get("/api/v1/does-not-exist").status_code == 404


def test_production_hides_docs_and_normalizes_postgres_url(tmp_path: Path) -> None:
    assert (
        normalize_database_url("postgres://u:p@h:6543/db") == "postgresql+psycopg://u:p@h:6543/db"
    )
    assert (
        normalize_database_url("postgresql://u:p@h:5432/db") == "postgresql+psycopg://u:p@h:5432/db"
    )

    hashed = hash_password("StrongPass123!")
    assert hashed.startswith("scrypt$16384$8$1$")
    assert verify_password("StrongPass123!", hashed) is True
    assert verify_password("WrongPass", hashed) is False

    prod_db = tmp_path / "prod.db"
    prod_settings = Settings(
        app_env="production",
        secret_key="prod-secret-key-64-chars-minimum-000000000000000000000000000000",
        database_url=f"sqlite:///{prod_db.as_posix()}",
    )
    prod_app = create_app(
        settings=prod_settings, db_manager=DatabaseManager(prod_settings.database_url)
    )
    prod_client = TestClient(prod_app)
    assert prod_app.docs_url is None
    assert prod_app.openapi_url is None
    assert prod_client.get("/openapi.json").status_code == 200  # SPA fallback, not OpenAPI JSON
    assert "openapi" not in prod_client.get("/openapi.json").text

    # Production forces HTTPS on X-Forwarded-Proto: http (except /health)
    r_http = prod_client.get(
        "/login",
        headers={"X-Forwarded-Proto": "http"},
        follow_redirects=False,
    )
    assert r_http.status_code == 308
    assert r_http.headers["location"].startswith("https://")
    assert prod_client.get("/health", headers={"X-Forwarded-Proto": "http"}).status_code == 200


def test_public_endpoints_work_without_auth(client: TestClient) -> None:
    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["authenticated"] is False

    assert len(client.get("/api/v1/ccaa").json()) == 19
    r_pp = client.post(
        "/api/v1/pre-purchase",
        json={"price": "280000", "ccaa": "Madrid", "property_type": "segunda_mano"},
    )
    assert r_pp.status_code == 200
    assert r_pp.json()["ccaa"] == "Madrid"

    r_irav = client.post(
        "/api/v1/calculators/rental-update",
        json={
            "current_rent": "1000",
            "contract_date": "2024-01-01",
            "index_type": "irav",
            "index_rate_pct": "2.20",
        },
    )
    assert r_irav.status_code == 200
    assert r_irav.json()["new_monthly_rent"] == "1022.00"


def test_auth_csrf_idor_rate_limit_and_gdpr_lifecycle(tmp_path: Path) -> None:
    db_file = tmp_path / "sec.db"
    settings = Settings(
        app_env="development",
        secret_key="sec-secret-key-for-hometracker-suite-64-bytes-long-1234567890",
        database_url=f"sqlite:///{db_file.as_posix()}",
        cors_origins_raw=ORIGIN,
        rate_limit_max_attempts=2,
        rate_limit_window_seconds=300,
    )
    app = create_app(settings=settings, db_manager=DatabaseManager(settings.database_url))
    client_a = TestClient(app)
    client_b = TestClient(app)

    # Registration rejects without GDPR consent
    r_no_gdpr = client_a.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.es", "password": "Password123!", "privacy_accepted": False},
    )
    assert r_no_gdpr.status_code == 400

    # Register User A
    r_reg_a = client_a.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.es", "password": "Password123!", "privacy_accepted": True},
    )
    assert r_reg_a.status_code == 201
    assert client_a.get("/api/v1/auth/me").json()["authenticated"] is True

    # CSRF check: mutation with cookie and forged Origin is blocked with 403
    r_csrf_fail = client_a.post(
        "/api/v1/scenarios",
        headers={"Origin": "https://evil.example.com"},
        json={"name": "Hack", "scenario_type": "fija", "payload": {}, "result": {}},
    )
    assert r_csrf_fail.status_code == 403

    # Valid Origin succeeds
    r_scn = client_a.post(
        "/api/v1/scenarios",
        headers={"Origin": ORIGIN},
        json={
            "name": "Madrid 280k",
            "scenario_type": "fija",
            "payload": {"p": 280000},
            "result": {},
        },
    )
    assert r_scn.status_code == 201
    scn_id = r_scn.json()["id"]

    # Create active mortgage for User A and run AI Monitor
    r_mtg = client_a.post(
        "/api/v1/active-mortgages",
        headers={"Origin": ORIGIN},
        json={
            "label": "Casa Alice",
            "signing_date": "2020-01-01",
            "initial_capital": "220000",
            "term_months": 360,
            "modality": "fija",
            "tin_annual": "4.10",
            "net_monthly_income": "3400",
        },
    )
    assert r_mtg.status_code == 201
    mtg_id = r_mtg.json()["mortgage_id"]
    r_mon = client_a.get(f"/api/v1/active-mortgages/{mtg_id}/monitor")
    assert r_mon.status_code == 200
    assert len(r_mon.json()["alerts"]) >= 1

    # Register User B -> IDOR / BOLA check: cannot delete A's scenario or monitor A's mortgage
    r_reg_b = client_b.post(
        "/api/v1/auth/register",
        json={"email": "bob@example.es", "password": "Password123!", "privacy_accepted": True},
    )
    assert r_reg_b.status_code == 201
    assert (
        client_b.delete(f"/api/v1/scenarios/{scn_id}", headers={"Origin": ORIGIN}).status_code
        == 404
    )
    assert client_b.get(f"/api/v1/active-mortgages/{mtg_id}/monitor").status_code == 404

    # GDPR Art. 20 Export
    r_exp = client_a.get("/api/v1/auth/gdpr/export")
    assert r_exp.status_code == 200
    exp_data = r_exp.json()
    assert exp_data["profile"]["email"] == "alice@example.es"
    assert len(exp_data["saved_scenarios"]) == 1
    assert len(exp_data["active_mortgages"]) == 1

    # Logout all revokes session
    assert client_a.post("/api/v1/auth/logout-all", headers={"Origin": ORIGIN}).status_code == 200
    assert client_a.get("/api/v1/auth/me").json()["authenticated"] is False

    # Rate limiting: 2 failed logins -> 3rd returns 429
    for _ in range(2):
        r_bad = client_a.post(
            "/api/v1/auth/login",
            json={"email": "alice@example.es", "password": "WrongPassword!"},
        )
        assert r_bad.status_code == 401
    r_429 = client_a.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.es", "password": "WrongPassword!"},
    )
    assert r_429.status_code == 429

    # GDPR Art. 17 Cascade Delete for User B
    r_del = client_b.delete("/api/v1/auth/gdpr/delete", headers={"Origin": ORIGIN})
    assert r_del.status_code == 200
    assert r_del.json()["deleted"] is True
    assert client_b.get("/api/v1/auth/me").json()["authenticated"] is False


def test_admin_access_control_and_google_oauth_callback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_file = tmp_path / "admin_oauth.db"
    settings = Settings(
        app_env="development",
        secret_key="admin-oauth-secret-key-for-hometracker-suite-64-chars-12345678",
        database_url=f"sqlite:///{db_file.as_posix()}",
        cors_origins_raw=ORIGIN,
        admin_emails_raw="dani.28500@hotmail.com",
        google_client_id="test-google-client-id",
        google_client_secret="test-google-client-secret",
        google_redirect_uri="http://localhost:8000/api/v1/auth/google/callback",
    )
    app = create_app(settings=settings, db_manager=DatabaseManager(settings.database_url))
    anon_client = TestClient(app)
    normal_client = TestClient(app)
    admin_client = TestClient(app)

    # 1. Anonymous user -> 401 on admin endpoint
    assert anon_client.get("/api/v1/admin/overview").status_code == 401

    # 2. Normal user -> 403 Forbidden on admin endpoints
    r_norm = normal_client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.es", "password": "Password123!", "privacy_accepted": True},
    )
    assert r_norm.status_code == 201
    assert r_norm.json()["user"]["is_admin"] is False
    assert normal_client.get("/api/v1/admin/overview").status_code == 403
    assert (
        normal_client.post(
            "/api/v1/admin/euribor",
            headers={"Origin": ORIGIN},
            json={"euribor_pct": "2.60"},
        ).status_code
        == 403
    )

    # 3. Google OAuth 2.0 flow for exclusive admin (dani.28500@hotmail.com)
    r_start = admin_client.get("/api/v1/auth/google/start", follow_redirects=False)
    assert r_start.status_code == 302
    assert "accounts.google.com/o/oauth2/v2/auth" in r_start.headers["location"]
    oauth_state = admin_client.cookies.get("ht_oauth_state")
    assert oauth_state is not None

    # Invalid state is rejected
    r_bad_state = admin_client.get(
        "/api/v1/auth/google/callback?code=abc&state=wrong-state",
        follow_redirects=False,
    )
    assert r_bad_state.status_code == 400

    # Valid state + mocked Google userinfo creates/authenticates admin
    monkeypatch.setattr(
        "src.api.main._exchange_google_code_for_userinfo",
        lambda _code, _cfg: {
            "sub": "google-sub-dani-123",
            "email": "dani.28500@hotmail.com",
            "name": "Daniel",
        },
    )
    r_cb = admin_client.get(
        f"/api/v1/auth/google/callback?code=valid-code&state={oauth_state}",
        follow_redirects=False,
    )
    assert r_cb.status_code == 302
    assert r_cb.headers["location"] == "/"

    me = admin_client.get("/api/v1/auth/me").json()
    assert me["authenticated"] is True
    assert me["user"]["email"] == "dani.28500@hotmail.com"
    assert me["user"]["is_admin"] is True

    # 4. Exclusive Admin Overview & Live Euribor Update succeed for dani.28500@hotmail.com
    r_ov = admin_client.get("/api/v1/admin/overview")
    assert r_ov.status_code == 200
    ov = r_ov.json()
    assert ov["kpis"]["total_users"] == 2
    assert ov["kpis"]["google_users"] == 1
    assert len(ov["users"]) == 2
    assert len(ov["audit_logs"]) >= 1

    r_eur = admin_client.post(
        "/api/v1/admin/euribor",
        headers={"Origin": ORIGIN},
        json={"euribor_pct": "2.35"},
    )
    assert r_eur.status_code == 200
    assert r_eur.json()["default_euribor_pct"] == "2.35"

    # 5. Admin user deletion: non-admin 403, self-delete 400, delete normal user 200
    normal_user_id = r_norm.json()["user"]["id"]
    admin_user_id = me["user"]["id"]
    assert (
        normal_client.delete(
            f"/api/v1/admin/users/{normal_user_id}",
            headers={"Origin": ORIGIN},
        ).status_code
        == 403
    )
    assert (
        admin_client.delete(
            f"/api/v1/admin/users/{admin_user_id}",
            headers={"Origin": ORIGIN},
        ).status_code
        == 400
    )
    r_del_u = admin_client.delete(
        f"/api/v1/admin/users/{normal_user_id}",
        headers={"Origin": ORIGIN},
    )
    assert r_del_u.status_code == 200
    assert r_del_u.json()["deleted"] is True
    assert admin_client.get("/api/v1/admin/overview").json()["kpis"]["total_users"] == 1


def test_email_otp_verification_flow(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_file = tmp_path / "otp.db"
    settings = Settings(
        app_env="development",
        secret_key="otp-secret-key-for-hometracker-suite-64-chars-long-1234567890",
        database_url=f"sqlite:///{db_file.as_posix()}",
        cors_origins_raw=ORIGIN,
        require_email_verification=True,
        resend_api_key="re_test_key",
    )
    app = create_app(settings=settings, db_manager=DatabaseManager(settings.database_url))
    client = TestClient(app)

    assert client.get("/api/v1/auth/me").json()["email_verification_required"] is True

    sent_codes: list[str] = []

    def _fake_send_otp(
        *,
        to_email: str,
        code: str,
        lang: str = "es",
        settings: Settings | None = None,
    ) -> bool:
        assert to_email == "nuevo@example.es"
        assert len(code) == 6 and code.isdigit()
        assert lang == "es"
        assert settings is not None
        sent_codes.append(code)
        return True

    monkeypatch.setattr("src.api.main.send_verification_otp_email", _fake_send_otp)

    # Bot honeypot is rejected with 400 on public auth endpoints
    r_bot = client.post(
        "/api/v1/auth/send-verification-code",
        json={"email": "bot@example.es", "website": "https://spam.invalid"},
    )
    assert r_bot.status_code == 400

    # Register without code fails
    r_missing = client.post(
        "/api/v1/auth/register",
        json={
            "email": "nuevo@example.es",
            "password": "Password123!",
            "privacy_accepted": True,
        },
    )
    assert r_missing.status_code == 400

    # Send 6-digit code
    r_send = client.post(
        "/api/v1/auth/send-verification-code",
        json={"email": "nuevo@example.es", "preferred_lang": "es"},
    )
    assert r_send.status_code == 200
    assert len(sent_codes) == 1

    # Wrong code fails
    r_wrong = client.post(
        "/api/v1/auth/register",
        json={
            "email": "nuevo@example.es",
            "password": "Password123!",
            "privacy_accepted": True,
            "verification_code": "000000" if sent_codes[0] != "000000" else "999999",
        },
    )
    assert r_wrong.status_code == 400

    # Valid code succeeds
    r_ok = client.post(
        "/api/v1/auth/register",
        json={
            "email": "nuevo@example.es",
            "password": "Password123!",
            "privacy_accepted": True,
            "verification_code": sent_codes[0],
        },
    )
    assert r_ok.status_code == 201
    assert r_ok.json()["user"]["email"] == "nuevo@example.es"

    # Update profile & change password from Seguridad page
    r_prof = client.patch(
        "/api/v1/auth/profile",
        headers={"Origin": ORIGIN},
        json={"full_name": "Daniel Pro", "preferred_lang": "en"},
    )
    assert r_prof.status_code == 200
    assert r_prof.json()["user"]["full_name"] == "Daniel Pro"
    assert r_prof.json()["user"]["preferred_lang"] == "en"

    r_bad_pw = client.post(
        "/api/v1/auth/change-password",
        headers={"Origin": ORIGIN},
        json={"current_password": "WrongPassword!", "new_password": "NewStrongPassword123!"},
    )
    assert r_bad_pw.status_code == 400

    r_ok_pw = client.post(
        "/api/v1/auth/change-password",
        headers={"Origin": ORIGIN},
        json={"current_password": "Password123!", "new_password": "NewStrongPassword123!"},
    )
    assert r_ok_pw.status_code == 200
    assert r_ok_pw.json()["updated"] is True
    assert r_ok_pw.json()["other_sessions_revoked"] is True

    # Active sessions listing
    r_sess = client.get("/api/v1/auth/sessions")
    assert r_sess.status_code == 200
    assert r_sess.json()["active_count"] == 1

    # 2FA TOTP Setup -> Enable -> Login requires 2FA -> Disable
    import time

    from src.security import totp_code_at

    r_2fa_setup = client.post("/api/v1/auth/2fa/setup", headers={"Origin": ORIGIN})
    assert r_2fa_setup.status_code == 200
    secret_b32 = r_2fa_setup.json()["secret_base32"]
    assert "otpauth://totp/" in r_2fa_setup.json()["otpauth_uri"]

    valid_totp = totp_code_at(secret_b32, int(time.time() // 30))
    r_2fa_en = client.post(
        "/api/v1/auth/2fa/enable",
        headers={"Origin": ORIGIN},
        json={"code": valid_totp},
    )
    assert r_2fa_en.status_code == 200
    assert r_2fa_en.json()["totp_enabled"] is True

    # Login from another client without TOTP -> 401 + X-2FA-Required header
    client2 = TestClient(app)
    r_no_2fa = client2.post(
        "/api/v1/auth/login",
        json={"email": "nuevo@example.es", "password": "NewStrongPassword123!"},
    )
    assert r_no_2fa.status_code == 401
    assert r_no_2fa.headers.get("x-2fa-required") == "true"

    # Login with valid TOTP succeeds
    r_with_2fa = client2.post(
        "/api/v1/auth/login",
        json={
            "email": "nuevo@example.es",
            "password": "NewStrongPassword123!",
            "totp_code": valid_totp,
        },
    )
    assert r_with_2fa.status_code == 200
    assert r_with_2fa.json()["user"]["totp_enabled"] is True

    # Disable 2FA
    r_2fa_dis = client.post(
        "/api/v1/auth/2fa/disable",
        headers={"Origin": ORIGIN},
        json={"code": valid_totp},
    )
    assert r_2fa_dis.status_code == 200
    assert r_2fa_dis.json()["totp_enabled"] is False

    # Forgot & Reset Password flow via 6-digit email OTP
    reset_codes: list[str] = []

    def _fake_reset_otp(
        *,
        to_email: str,
        code: str,
        lang: str = "es",
        settings: Settings | None = None,
    ) -> bool:
        assert to_email == "nuevo@example.es"
        assert len(code) == 6 and code.isdigit()
        assert lang == "es"
        assert settings is not None
        reset_codes.append(code)
        return True

    monkeypatch.setattr("src.api.main.send_password_reset_otp_email", _fake_reset_otp)
    r_fg = client.post(
        "/api/v1/auth/forgot-password",
        headers={"Origin": ORIGIN},
        json={"email": "nuevo@example.es", "preferred_lang": "es"},
    )
    assert r_fg.status_code == 200
    assert len(reset_codes) == 1

    r_rst = client.post(
        "/api/v1/auth/reset-password",
        headers={"Origin": ORIGIN},
        json={
            "email": "nuevo@example.es",
            "reset_code": reset_codes[0],
            "new_password": "ResetPassword999!",
        },
    )
    assert r_rst.status_code == 200
    assert r_rst.json()["reset"] is True
    # Previous sessions were revoked on password reset
    assert client.get("/api/v1/auth/me").json()["authenticated"] is False
