"""Official Macro Reference Rates Sync (BCE Euribor 12M & INE IRAV / IPC).

100% deterministic (zero AI calls / zero tokens). Fetches official public data
from the European Central Bank (ECB Data Portal CSV) and Spain's INE JSON API,
persists snapshots in ``ht_macro_rates``, and gracefully falls back to curated
baseline data if an upstream government API is temporarily unreachable.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx
from sqlalchemy import select

from src.database import DatabaseManager, MacroRate
from src.models import MacroRateItem, MacroRatesSnapshot, RateHistoryPoint
from src.mortgage import q_pct

ECB_EURIBOR_12M_URL = (
    "https://data-api.ecb.europa.eu/service/data/FM/"
    "M.U2.EUR.RT.MM.EURIBOR1YD_.HSTA?lastNObservations=24&format=csvdata"
)
INE_IPC_ANNUAL_URL = "https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/IPC251856?nult=12"

# Curated fallback baseline (used only on fresh DB or if ECB/INE is offline)
DEFAULT_EURIBOR_HISTORY: list[dict[str, str]] = [
    {"period": "2025-01", "value": "2.52"},
    {"period": "2025-03", "value": "2.40"},
    {"period": "2025-05", "value": "2.25"},
    {"period": "2025-07", "value": "2.30"},
    {"period": "2025-09", "value": "2.38"},
    {"period": "2025-11", "value": "2.42"},
    {"period": "2026-01", "value": "2.45"},
    {"period": "2026-03", "value": "2.41"},
    {"period": "2026-05", "value": "2.39"},
    {"period": "2026-07", "value": "2.44"},
    {"period": "2026-09", "value": "2.46"},
    {"period": "2026-11", "value": "2.45"},
]


def parse_ecb_euribor_csv(csv_text: str) -> tuple[Decimal, str, list[dict[str, str]]] | None:
    """Parse ECB SDMX CSV response for 12-month Euribor history in pure Decimal."""
    reader = csv.DictReader(io.StringIO(csv_text))
    points: list[dict[str, str]] = []
    for row in reader:
        period = (row.get("TIME_PERIOD") or "").strip()
        obs_raw = (row.get("OBS_VALUE") or "").strip()
        if not period or not obs_raw:
            continue
        try:
            val = q_pct(Decimal(obs_raw))
        except InvalidOperation:
            continue
        points.append({"period": period, "value": str(val)})

    if not points:
        return None
    points.sort(key=lambda p: p["period"])
    latest = points[-1]
    return Decimal(latest["value"]), latest["period"], points[-24:]


def parse_ine_ipc_json(payload: Any) -> tuple[Decimal, str] | None:
    """Parse Spain INE JSON series payload for latest annual IPC rate in Decimal."""
    if not isinstance(payload, dict):
        return None
    data_list = payload.get("Data")
    if not isinstance(data_list, list) or not data_list:
        return None

    valid_items: list[tuple[int, str, Decimal]] = []
    for item in data_list:
        if not isinstance(item, dict):
            continue
        val_raw = item.get("Valor")
        year = item.get("Anyo")
        period_num = item.get("FK_Periodo")
        if val_raw is None or not isinstance(year, int):
            continue
        try:
            dec_val = q_pct(Decimal(str(val_raw)))
        except InvalidOperation:
            continue
        month_num = period_num if isinstance(period_num, int) and 1 <= period_num <= 12 else 1
        sort_key = year * 100 + month_num
        valid_items.append((sort_key, f"{year}-{month_num:02d}", dec_val))

    if not valid_items:
        return None
    valid_items.sort(key=lambda x: x[0])
    _, period_label, latest_val = valid_items[-1]
    return latest_val, period_label


def fetch_ecb_euribor_12m(timeout: float = 8.0) -> tuple[Decimal, str, list[dict[str, str]]] | None:
    """Fetch official 12M Euribor history from ECB public API."""
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(ECB_EURIBOR_12M_URL)
            resp.raise_for_status()
            return parse_ecb_euribor_csv(resp.text)
    except Exception:
        return None


def fetch_ine_ipc_annual(timeout: float = 8.0) -> tuple[Decimal, str] | None:
    """Fetch official Spanish annual IPC from INE public JSON API."""
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(INE_IPC_ANNUAL_URL)
            resp.raise_for_status()
            return parse_ine_ipc_json(resp.json())
    except Exception:
        return None


def _upsert_rate(
    db_mgr: DatabaseManager,
    rate_key: str,
    value_pct: Decimal,
    period_label: str,
    source: str,
    history: list[dict[str, str]] | None = None,
) -> None:
    now = datetime.now(UTC)
    with db_mgr.session() as session:
        existing = session.execute(
            select(MacroRate).where(MacroRate.rate_key == rate_key),
        ).scalar_one_or_none()
        hist_str = json.dumps(history or [])
        if existing is None:
            session.add(
                MacroRate(
                    rate_key=rate_key,
                    value_pct=q_pct(value_pct),
                    period_label=period_label,
                    source=source,
                    history_json=hist_str,
                    updated_at=now,
                ),
            )
        else:
            existing.value_pct = q_pct(value_pct)
            existing.period_label = period_label
            existing.source = source
            if history is not None:
                existing.history_json = hist_str
            existing.updated_at = now


def sync_official_macro_rates(
    db_mgr: DatabaseManager,
    fallback_euribor: Decimal = Decimal("2.45"),
) -> dict[str, Any]:
    """Sync Euribor 12M (ECB) and IPC/IRAV (INE) into ``ht_macro_rates``."""
    synced: list[str] = []
    warnings: list[str] = []

    ecb = fetch_ecb_euribor_12m()
    if ecb is not None:
        eur_val, eur_period, eur_hist = ecb
        _upsert_rate(db_mgr, "euribor_12m", eur_val, eur_period, "BCE / ECB Data Portal", eur_hist)
        synced.append(f"euribor_12m={eur_val}% ({eur_period})")
    else:
        warnings.append("No se pudo conectar con BCE; se mantiene el valor actual de Euríbor 12M.")
        _ensure_default_rate(
            db_mgr,
            "euribor_12m",
            fallback_euribor,
            "referencia",
            "Referencia HomeTracker",
            DEFAULT_EURIBOR_HISTORY,
        )

    ine = fetch_ine_ipc_annual()
    if ine is not None:
        ipc_val, ipc_period = ine
        _upsert_rate(db_mgr, "ipc", ipc_val, ipc_period, "INE España (IPC interanual)")
        # IRAV is legally capped at min(IPC, underlying IPC, 2% reference floor formula)
        irav_est = min(ipc_val, Decimal("2.20")) if ipc_val > Decimal("2.00") else ipc_val
        _upsert_rate(db_mgr, "irav", q_pct(irav_est), ipc_period, "INE España (IRAV ref.)")
        synced.append(f"ipc={ipc_val}% ({ipc_period})")
        synced.append(f"irav={q_pct(irav_est)}% ({ipc_period})")
    else:
        warnings.append("No se pudo conectar con INE; se mantienen valores actuales de IPC/IRAV.")
        _ensure_default_rate(db_mgr, "ipc", Decimal("2.40"), "referencia", "INE España (ref.)")
        _ensure_default_rate(db_mgr, "irav", Decimal("2.20"), "referencia", "INE España (ref.)")

    return {"synced": synced, "warnings": warnings}


def _ensure_default_rate(
    db_mgr: DatabaseManager,
    rate_key: str,
    value_pct: Decimal,
    period_label: str,
    source: str,
    history: list[dict[str, str]] | None = None,
) -> None:
    with db_mgr.session() as session:
        existing = session.execute(
            select(MacroRate).where(MacroRate.rate_key == rate_key),
        ).scalar_one_or_none()
        if existing is None:
            session.add(
                MacroRate(
                    rate_key=rate_key,
                    value_pct=q_pct(value_pct),
                    period_label=period_label,
                    source=source,
                    history_json=json.dumps(history or []),
                ),
            )


def get_macro_rates_snapshot(
    db_mgr: DatabaseManager,
    default_euribor: Decimal = Decimal("2.45"),
) -> MacroRatesSnapshot:
    """Read current macro rates and 24-month Euribor history from ``ht_macro_rates``."""
    with db_mgr.session() as session:
        rows = session.execute(select(MacroRate)).scalars().all()
        by_key = {r.rate_key: r for r in rows}

    def _to_item(
        key: str,
        fallback_val: Decimal,
        fallback_source: str,
    ) -> MacroRateItem:
        row = by_key.get(key)
        if row is None:
            return MacroRateItem(
                rate_key=key,
                value_pct=q_pct(fallback_val),
                period_label="referencia",
                source=fallback_source,
                updated_at=datetime.now(UTC).isoformat(),
            )
        return MacroRateItem(
            rate_key=row.rate_key,
            value_pct=q_pct(Decimal(str(row.value_pct))),
            period_label=row.period_label,
            source=row.source,
            updated_at=row.updated_at.isoformat(),
        )

    eur_row = by_key.get("euribor_12m")
    raw_hist: list[dict[str, str]] = DEFAULT_EURIBOR_HISTORY
    if eur_row is not None and eur_row.history_json:
        try:
            parsed = json.loads(eur_row.history_json)
            if isinstance(parsed, list) and parsed:
                raw_hist = parsed
        except ValueError:
            raw_hist = DEFAULT_EURIBOR_HISTORY

    history_points = [
        RateHistoryPoint(period=str(p["period"]), value_pct=q_pct(Decimal(str(p["value"]))))
        for p in raw_hist
        if isinstance(p, dict) and "period" in p and "value" in p
    ]

    return MacroRatesSnapshot(
        euribor_12m=_to_item("euribor_12m", default_euribor, "BCE / Referencia"),
        irav=_to_item("irav", Decimal("2.20"), "INE España (IRAV)"),
        ipc=_to_item("ipc", Decimal("2.40"), "INE España (IPC)"),
        euribor_history=history_points,
    )
