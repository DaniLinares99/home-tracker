"""Tests for the Proactive Mortgage AI Monitor deterministic rules and alert triggers."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from src.ai_monitor import evaluate_active_mortgage
from src.config import Settings
from src.models import ActiveMortgageInput


def _offline_settings() -> Settings:
    return Settings(gemini_api_key="", default_euribor=Decimal("2.45"))


def test_monitor_triggers_subrogation_and_amortization_alerts() -> None:
    mortgage = ActiveMortgageInput(
        label="Hipoteca Fija Cara",
        signing_date=date(2020, 6, 1),
        initial_capital=Decimal("220000"),
        term_months=360,
        modality="fija",
        tin_annual=Decimal("4.20"),
        net_monthly_income=Decimal("3500"),
    )
    res = evaluate_active_mortgage(
        mortgage=mortgage,
        reference_euribor_pct=Decimal("2.45"),
        market_fixed_tin_pct=Decimal("2.50"),
        as_of=date(2026, 6, 1),
        settings=_offline_settings(),
    )
    alert_types = {a.alert_type for a in res.alerts}
    assert "amortizacion_oportunidad" in alert_types
    assert "subrogacion_rentable" in alert_types
    for alert in res.alerts:
        assert alert.title_es and alert.title_en
        assert alert.summary_es and alert.summary_en
        assert alert.ai_explained is False


def test_monitor_triggers_pre2013_fiscal_cap_alert() -> None:
    mortgage = ActiveMortgageInput(
        label="Hipoteca Pre-2013",
        signing_date=date(2012, 3, 1),
        initial_capital=Decimal("160000"),
        term_months=300,
        modality="fija",
        tin_annual=Decimal("2.10"),
        net_monthly_income=Decimal("3200"),
        is_pre_2013=True,
        pre_2013_holders=1,
        extra_amortized_ytd=Decimal("0"),
    )
    res = evaluate_active_mortgage(
        mortgage=mortgage,
        as_of=date(2026, 6, 1),
        settings=_offline_settings(),
    )
    pre2013_alerts = [a for a in res.alerts if a.alert_type == "amortizacion_oportunidad"]
    assert len(pre2013_alerts) == 1
    assert "Pre-2013" in pre2013_alerts[0].title_es


def test_monitor_triggers_payment_hike_risk_on_variable_reset() -> None:
    mortgage = ActiveMortgageInput(
        label="Hipoteca Variable",
        signing_date=date(2022, 1, 1),
        initial_capital=Decimal("240000"),
        term_months=360,
        modality="variable",
        tin_annual=Decimal("2.10"),
        spread=Decimal("0.90"),
        net_monthly_income=Decimal("2800"),
    )
    res = evaluate_active_mortgage(
        mortgage=mortgage,
        reference_euribor_pct=Decimal("3.80"),
        market_fixed_tin_pct=Decimal("3.90"),
        as_of=date(2026, 1, 1),
        settings=_offline_settings(),
    )
    hike_alerts = [a for a in res.alerts if a.alert_type == "riesgo_subida_cuota"]
    assert len(hike_alerts) == 1
    assert hike_alerts[0].severity in ("warning", "critical")


def test_monitor_emits_no_alerts_for_healthy_low_rate_fixed_mortgage() -> None:
    mortgage = ActiveMortgageInput(
        label="Hipoteca Sana",
        signing_date=date(2021, 1, 1),
        initial_capital=Decimal("150000"),
        term_months=240,
        modality="fija",
        tin_annual=Decimal("1.50"),
        net_monthly_income=Decimal("4500"),
    )
    res = evaluate_active_mortgage(
        mortgage=mortgage,
        reference_euribor_pct=Decimal("2.45"),
        market_fixed_tin_pct=Decimal("2.50"),
        as_of=date(2026, 1, 1),
        settings=_offline_settings(),
    )
    assert res.alerts == []
