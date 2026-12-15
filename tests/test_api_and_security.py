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

    assert client.get("/").status_code == 200
    assert client.head("/").status_code == 200
    assert client.get("/register").status_code == 200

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
