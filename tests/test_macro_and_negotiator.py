"""Tests for BCE/INE Macro Rates sync and FEIN Auditor / Zero-PII AI Bank Negotiator."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api.main import create_app
from src.config import Settings
from src.database import DatabaseManager
from src.macro_rates import (
    get_macro_rates_snapshot,
    parse_ecb_euribor_csv,
    parse_ine_ipc_json,
    sync_official_macro_rates,
)
from src.models import MortgageSimRequest, NegotiationRequest, VinculacionItem
from src.negotiator import _NEGOTIATOR_CACHE, generate_negotiation_package

ORIGIN = "http://localhost:8000"


def test_parse_ecb_euribor_csv_and_ine_ipc_json() -> None:
    sample_csv = (
        "DATAFLOW,FREQ,TIME_PERIOD,OBS_VALUE\n"
        "FM,M,2026-09,2.412\n"
        "FM,M,2026-10,2.385\n"
        "FM,M,2026-11,2.340\n"
    )
    parsed_ecb = parse_ecb_euribor_csv(sample_csv)
    assert parsed_ecb is not None
    val, period, hist = parsed_ecb
    assert val == Decimal("2.34")
    assert period == "2026-11"
    assert len(hist) == 3

    sample_ine = {
        "Data": [
            {"Anyo": 2026, "FK_Periodo": 10, "Valor": 2.35},
            {"Anyo": 2026, "FK_Periodo": 11, "Valor": 2.15},
        ],
    }
    parsed_ine = parse_ine_ipc_json(sample_ine)
    assert parsed_ine is not None
    ipc_val, ipc_period = parsed_ine
    assert ipc_val == Decimal("2.15")
    assert ipc_period == "2026-11"


def test_macro_rates_sync_persistence_and_api(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_file = tmp_path / "macro.db"
    db_mgr = DatabaseManager(f"sqlite:///{db_file.as_posix()}")
    db_mgr.create_tables()

    monkeypatch.setattr(
        "src.macro_rates.fetch_ecb_euribor_12m",
        lambda: (
            Decimal("2.31"),
            "2026-11",
            [{"period": "2026-10", "value": "2.35"}, {"period": "2026-11", "value": "2.31"}],
        ),
    )
    monkeypatch.setattr(
        "src.macro_rates.fetch_ine_ipc_annual",
        lambda: (Decimal("2.10"), "2026-11"),
    )

    report = sync_official_macro_rates(db_mgr)
    assert len(report["synced"]) == 3
    assert report["warnings"] == []

    snap = get_macro_rates_snapshot(db_mgr)
    assert snap.euribor_12m.value_pct == Decimal("2.31")
    assert snap.ipc.value_pct == Decimal("2.10")
    assert snap.irav.value_pct == Decimal("2.10")
    assert len(snap.euribor_history) == 2

    settings = Settings(
        app_env="development",
        secret_key="macro-test-secret-key-64-chars-long-0000000000000000000000000000",
        database_url=f"sqlite:///{db_file.as_posix()}",
        cors_origins_raw=ORIGIN,
        admin_emails_raw="dani.28500@hotmail.com",
    )
    app = create_app(settings=settings, db_manager=db_mgr)
    client = TestClient(app)

    r_pub = client.get("/api/v1/macro-rates")
    assert r_pub.status_code == 200
    assert r_pub.json()["euribor_12m"]["value_pct"] == "2.31"

    # Admin sync endpoint requires admin role
    r_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "dani.28500@hotmail.com",
            "password": "AdminPassword123!",
            "privacy_accepted": True,
        },
    )
    assert r_reg.status_code == 201
    r_sync = client.post("/api/v1/admin/sync-rates", headers={"Origin": ORIGIN})
    assert r_sync.status_code == 200
    assert r_sync.json()["snapshot"]["euribor_12m"]["value_pct"] == "2.31"


def test_fein_auditor_negotiation_email_and_sha256_cache(tmp_path: Path) -> None:
    _NEGOTIATOR_CACHE.clear()
    req = NegotiationRequest(
        bank_name="Santander",
        offer=MortgageSimRequest(
            property_price=Decimal("280000"),
            ltv_pct=Decimal("80"),
            term_years=30,
            modality="fija",
            tin_base_pct=Decimal("3.40"),
            opening_fee_pct=Decimal("0.50"),
            vinculaciones=[
                VinculacionItem(
                    name="Seguro de Vida Caro",
                    tin_reduction_bps=Decimal("10"),
                    annual_cost_bank=Decimal("850"),
                    annual_cost_market=Decimal("200"),
                ),
            ],
        ),
        competitor_tin_pct=Decimal("2.55"),
        competitor_name="Bankinter",
        lang="es",
    )
    offline_cfg = Settings(gemini_api_key="")
    res1 = generate_negotiation_package(req, user_key="usr_1", settings=offline_cfg)
    assert res1.cached is False
    assert res1.ai_generated is False
    assert res1.total_negotiable_saving_eur > Decimal("0")
    categories = {f.category for f in res1.findings}
    assert "vinculacion" in categories
    assert "comision_apertura" in categories
    assert "tipo_interes" in categories
    assert "Santander" in res1.email_body

    # 2nd identical call hits SHA-256 LRU cache (0 AI tokens)
    res2 = generate_negotiation_package(req, user_key="usr_1", settings=offline_cfg)
    assert res2.cached is True
    assert res2.email_subject == res1.email_subject

    # Also test API endpoint directly
    db_file = tmp_path / "nego.db"
    app_cfg = Settings(
        app_env="development",
        secret_key="nego-test-secret-key-64-chars-long-00000000000000000000000000000",
        database_url=f"sqlite:///{db_file.as_posix()}",
        gemini_api_key="",
    )
    client = TestClient(
        create_app(settings=app_cfg, db_manager=DatabaseManager(app_cfg.database_url))
    )
    r_api = client.post(
        "/api/v1/negotiate/email",
        json=req.model_dump(mode="json"),
    )
    assert r_api.status_code == 200
    assert r_api.json()["bank_name"] == "Santander"
