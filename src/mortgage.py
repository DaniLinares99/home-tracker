"""Pure-Decimal Spanish mortgage, tax (19 CCAA), and real-estate financial engine.

All monetary arithmetic uses ``decimal.Decimal`` with ``ROUND_HALF_UP`` to 2 decimals
for EUR amounts and 6 internal decimals for monthly interest rates. Zero ``float``
usage in financial calculations.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from src.models import (
    ActiveMortgageInput,
    ActiveMortgageSnapshot,
    AmortizationRow,
    AmortizeVsInvestResult,
    BuyVsRentRequest,
    BuyVsRentResult,
    BuyVsRentYearPoint,
    EarlyAmortizationOption,
    EarlyAmortizationRequest,
    EarlyAmortizationResult,
    EuriborStressPoint,
    EuriborStressRequest,
    EuriborStressResult,
    InvestorYieldRequest,
    InvestorYieldResult,
    MortgageCompareRequest,
    MortgageCompareResult,
    MortgageSimRequest,
    MortgageSimResult,
    OffPlanMilestone,
    OffPlanRequest,
    OffPlanResult,
    PrePurchaseRequest,
    PrePurchaseResult,
    RentalUpdateRequest,
    RentalUpdateResult,
    SubrogationRequest,
    SubrogationResult,
    VinculacionVerdict,
)

D = Decimal
ZERO = D("0")
ONE = D("1")
HUNDRED = D("100")
TWELVE = D("12")
CENT = D("0.01")
RATE_PREC = D("0.000001")
PCT_PREC = D("0.01")

# Law 12/2023 effective date for IRAV applicability
LAU_IRAV_CUTOFF_DATE = date(2023, 5, 26)
PRE_2013_BASE_CAP_PER_HOLDER = D("9040.00")
PRE_2013_DEDUCTION_RATE = D("0.15")

# Spanish Savings IRPF brackets (2025/2026 scale: 19%, 21%, 23%, 27%, 30%)
SAVINGS_IRPF_BRACKETS: tuple[tuple[Decimal | None, Decimal], ...] = (
    (D("6000"), D("19")),
    (D("50000"), D("21")),
    (D("200000"), D("23")),
    (D("300000"), D("27")),
    (None, D("30")),
)


def q_eur(value: Decimal) -> Decimal:
    """Round a Decimal monetary amount to 2 decimal places (ROUND_HALF_UP)."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def q_pct(value: Decimal) -> Decimal:
    """Round a Decimal percentage to 2 decimal places (ROUND_HALF_UP)."""
    return value.quantize(PCT_PREC, rounding=ROUND_HALF_UP)


def q_rate(value: Decimal) -> Decimal:
    """Round an internal Decimal rate to 6 decimal places (ROUND_HALF_UP)."""
    return value.quantize(RATE_PREC, rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------------------
# 19 Spanish CCAA & Autonomous Cities Tax Catalog
# ---------------------------------------------------------------------------


DEFAULT_NEW_BUILD_IVA = D("10.00")
DEFAULT_NEW_BUILD_VPO = D("4.00")
DEFAULT_EURIBOR = D("2.45")


@dataclass(frozen=True)
class RegionalTaxRule:
    """Normative tax parameters for one of Spain's 19 CCAA / Autonomous Cities."""

    name: str
    slug: str
    # Progressive ITP brackets: (upper_bound_eur or None, rate_pct)
    itp_brackets: tuple[tuple[Decimal | None, Decimal], ...]
    itp_reduced_young_pct: Decimal
    itp_reduced_young_price_cap: Decimal | None
    itp_reduced_special_pct: Decimal  # Large family / single-parent / disability >=33%
    ajd_general_pct: Decimal
    ajd_reduced_pct: Decimal
    new_build_tax_name: str = "IVA"
    new_build_general_pct: Decimal = DEFAULT_NEW_BUILD_IVA
    new_build_vpo_pct: Decimal = DEFAULT_NEW_BUILD_VPO
    ceuta_melilla_bonus: bool = False


CCAA_CATALOG: tuple[RegionalTaxRule, ...] = (
    RegionalTaxRule(
        name="Andalucía",
        slug="andalucia",
        itp_brackets=((None, D("7.00")),),
        itp_reduced_young_pct=D("3.50"),
        itp_reduced_young_price_cap=D("150000"),
        itp_reduced_special_pct=D("3.50"),
        ajd_general_pct=D("1.20"),
        ajd_reduced_pct=D("0.30"),
    ),
    RegionalTaxRule(
        name="Aragón",
        slug="aragon",
        itp_brackets=((D("400000"), D("8.00")), (D("600000"), D("8.50")), (None, D("9.00"))),
        itp_reduced_young_pct=D("6.00"),
        itp_reduced_young_price_cap=D("200000"),
        itp_reduced_special_pct=D("4.00"),
        ajd_general_pct=D("1.50"),
        ajd_reduced_pct=D("0.50"),
    ),
    RegionalTaxRule(
        name="Asturias",
        slug="asturias",
        itp_brackets=((D("300000"), D("8.00")), (D("500000"), D("9.00")), (None, D("10.00"))),
        itp_reduced_young_pct=D("4.00"),
        itp_reduced_young_price_cap=D("150000"),
        itp_reduced_special_pct=D("3.00"),
        ajd_general_pct=D("1.20"),
        ajd_reduced_pct=D("0.30"),
    ),
    RegionalTaxRule(
        name="Canarias",
        slug="canarias",
        itp_brackets=((None, D("6.50")),),
        itp_reduced_young_pct=D("4.00"),
        itp_reduced_young_price_cap=D("150000"),
        itp_reduced_special_pct=D("1.00"),
        ajd_general_pct=D("0.75"),
        ajd_reduced_pct=D("0.40"),
        new_build_tax_name="IGIC",
        new_build_general_pct=D("7.00"),
        new_build_vpo_pct=D("3.00"),
    ),
    RegionalTaxRule(
        name="Cantabria",
        slug="cantabria",
        itp_brackets=((D("300000"), D("9.00")), (None, D("10.00"))),
        itp_reduced_young_pct=D("4.00"),
        itp_reduced_young_price_cap=D("200000"),
        itp_reduced_special_pct=D("4.00"),
        ajd_general_pct=D("1.50"),
        ajd_reduced_pct=D("0.30"),
    ),
    RegionalTaxRule(
        name="Castilla-La Mancha",
        slug="castilla-la-mancha",
        itp_brackets=((None, D("9.00")),),
        itp_reduced_young_pct=D("5.00"),
        itp_reduced_young_price_cap=D("180000"),
        itp_reduced_special_pct=D("5.00"),
        ajd_general_pct=D("1.50"),
        ajd_reduced_pct=D("0.50"),
    ),
    RegionalTaxRule(
        name="Castilla y León",
        slug="castilla-y-leon",
        itp_brackets=((D("250000"), D("8.00")), (None, D("10.00"))),
        itp_reduced_young_pct=D("4.00"),
        itp_reduced_young_price_cap=D("250000"),
        itp_reduced_special_pct=D("4.00"),
        ajd_general_pct=D("1.50"),
        ajd_reduced_pct=D("0.50"),
    ),
    RegionalTaxRule(
        name="Cataluña",
        slug="cataluna",
        itp_brackets=((D("1000000"), D("10.00")), (None, D("11.00"))),
        itp_reduced_young_pct=D("5.00"),
        itp_reduced_young_price_cap=None,
        itp_reduced_special_pct=D("5.00"),
        ajd_general_pct=D("1.50"),
        ajd_reduced_pct=D("0.50"),
    ),
    RegionalTaxRule(
        name="Ceuta",
        slug="ceuta",
        itp_brackets=((None, D("6.00")),),
        itp_reduced_young_pct=D("6.00"),
        itp_reduced_young_price_cap=None,
        itp_reduced_special_pct=D("6.00"),
        ajd_general_pct=D("0.50"),
        ajd_reduced_pct=D("0.25"),
        new_build_tax_name="IPSI",
        new_build_general_pct=D("4.00"),
        new_build_vpo_pct=D("2.00"),
        ceuta_melilla_bonus=True,
    ),
    RegionalTaxRule(
        name="Comunidad Valenciana",
        slug="comunidad-valenciana",
        itp_brackets=((D("1000000"), D("10.00")), (None, D("11.00"))),
        itp_reduced_young_pct=D("6.00"),
        itp_reduced_young_price_cap=D("180000"),
        itp_reduced_special_pct=D("4.00"),
        ajd_general_pct=D("1.50"),
        ajd_reduced_pct=D("0.10"),
    ),
    RegionalTaxRule(
        name="Extremadura",
        slug="extremadura",
        itp_brackets=((D("360000"), D("8.00")), (D("600000"), D("10.00")), (None, D("11.00"))),
        itp_reduced_young_pct=D("4.00"),
        itp_reduced_young_price_cap=D("180000"),
        itp_reduced_special_pct=D("4.00"),
        ajd_general_pct=D("1.50"),
        ajd_reduced_pct=D("0.50"),
    ),
    RegionalTaxRule(
        name="Galicia",
        slug="galicia",
        itp_brackets=((None, D("8.00")),),
        itp_reduced_young_pct=D("3.00"),
        itp_reduced_young_price_cap=D("200000"),
        itp_reduced_special_pct=D("3.00"),
        ajd_general_pct=D("1.50"),
        ajd_reduced_pct=D("0.50"),
    ),
    RegionalTaxRule(
        name="Islas Baleares",
        slug="islas-baleares",
        itp_brackets=(
            (D("400000"), D("8.00")),
            (D("600000"), D("9.00")),
            (D("1000000"), D("10.00")),
            (D("2000000"), D("12.00")),
            (None, D("13.00")),
        ),
        itp_reduced_young_pct=D("2.00"),
        itp_reduced_young_price_cap=D("270151"),
        itp_reduced_special_pct=D("4.00"),
        ajd_general_pct=D("1.50"),
        ajd_reduced_pct=D("0.50"),
    ),
    RegionalTaxRule(
        name="La Rioja",
        slug="la-rioja",
        itp_brackets=((None, D("7.00")),),
        itp_reduced_young_pct=D("5.00"),
        itp_reduced_young_price_cap=D("180000"),
        itp_reduced_special_pct=D("5.00"),
        ajd_general_pct=D("1.00"),
        ajd_reduced_pct=D("0.50"),
    ),
    RegionalTaxRule(
        name="Madrid",
        slug="madrid",
        itp_brackets=((None, D("6.00")),),
        itp_reduced_young_pct=D("5.40"),
        itp_reduced_young_price_cap=D("250000"),
        itp_reduced_special_pct=D("4.00"),
        ajd_general_pct=D("0.75"),
        ajd_reduced_pct=D("0.40"),
    ),
    RegionalTaxRule(
        name="Melilla",
        slug="melilla",
        itp_brackets=((None, D("6.00")),),
        itp_reduced_young_pct=D("6.00"),
        itp_reduced_young_price_cap=None,
        itp_reduced_special_pct=D("6.00"),
        ajd_general_pct=D("0.50"),
        ajd_reduced_pct=D("0.25"),
        new_build_tax_name="IPSI",
        new_build_general_pct=D("4.00"),
        new_build_vpo_pct=D("2.00"),
        ceuta_melilla_bonus=True,
    ),
    RegionalTaxRule(
        name="Navarra",
        slug="navarra",
        itp_brackets=((None, D("6.00")),),
        itp_reduced_young_pct=D("5.00"),
        itp_reduced_young_price_cap=D("180304"),
        itp_reduced_special_pct=D("5.00"),
        ajd_general_pct=D("0.50"),
        ajd_reduced_pct=D("0.50"),
    ),
    RegionalTaxRule(
        name="País Vasco",
        slug="pais-vasco",
        itp_brackets=((None, D("4.00")),),
        itp_reduced_young_pct=D("2.50"),
        itp_reduced_young_price_cap=D("250000"),
        itp_reduced_special_pct=D("2.50"),
        ajd_general_pct=D("0.50"),
        ajd_reduced_pct=D("0.00"),
    ),
    RegionalTaxRule(
        name="Región de Murcia",
        slug="region-de-murcia",
        itp_brackets=((None, D("8.00")),),
        itp_reduced_young_pct=D("3.00"),
        itp_reduced_young_price_cap=D("300000"),
        itp_reduced_special_pct=D("3.00"),
        ajd_general_pct=D("1.50"),
        ajd_reduced_pct=D("0.10"),
    ),
)


def _normalize_key(raw: str) -> str:
    """Normalize a region name or slug for lookup."""
    replacements = {
        "á": "a",
        "é": "e",
        "í": "i",
        "ó": "o",
        "ú": "u",
        "ñ": "n",
        "ü": "u",
    }
    text = raw.strip().lower()
    for src_ch, dst_ch in replacements.items():
        text = text.replace(src_ch, dst_ch)
    return text.replace(" ", "-")


_CCAA_BY_KEY: dict[str, RegionalTaxRule] = {}
for _rule in CCAA_CATALOG:
    _CCAA_BY_KEY[_rule.slug] = _rule
    _CCAA_BY_KEY[_normalize_key(_rule.name)] = _rule
_CCAA_BY_KEY["murcia"] = _CCAA_BY_KEY["region-de-murcia"]
_CCAA_BY_KEY["baleares"] = _CCAA_BY_KEY["islas-baleares"]
_CCAA_BY_KEY["valencia"] = _CCAA_BY_KEY["comunidad-valenciana"]


def get_ccaa_rule(ccaa: str) -> RegionalTaxRule:
    """Look up a regional tax rule by name or slug."""
    key = _normalize_key(ccaa)
    rule = _CCAA_BY_KEY.get(key)
    if rule is None:
        valid = ", ".join(r.name for r in CCAA_CATALOG)
        msg = f"CCAA no reconocida: '{ccaa}'. Valores válidos: {valid}"
        raise ValueError(msg)
    return rule


def list_ccaa_catalog() -> list[dict[str, str]]:
    """Return summary list of all 19 CCAA for UI dropdowns and SEO."""
    return [
        {
            "name": r.name,
            "slug": r.slug,
            "itp_general_pct": str(r.itp_brackets[0][1]),
            "ajd_general_pct": str(r.ajd_general_pct),
            "new_build_tax": f"{r.new_build_tax_name} {r.new_build_general_pct}%",
        }
        for r in CCAA_CATALOG
    ]


def _calculate_progressive_tax(
    amount: Decimal,
    brackets: tuple[tuple[Decimal | None, Decimal], ...],
) -> Decimal:
    """Compute progressive bracketed tax in pure Decimal."""
    tax = ZERO
    prev_limit = ZERO
    for upper_bound, rate_pct in brackets:
        if upper_bound is None:
            taxable = max(ZERO, amount - prev_limit)
            tax += taxable * rate_pct / HUNDRED
            break
        if amount <= prev_limit:
            break
        slice_amt = min(amount, upper_bound) - prev_limit
        if slice_amt > ZERO:
            tax += slice_amt * rate_pct / HUNDRED
        prev_limit = upper_bound
    return q_eur(tax)


def _estimate_notary_and_registry(price: Decimal) -> tuple[Decimal, Decimal]:
    """Estimate realistic Spanish notary & property registry fees (arancel scale)."""
    if price <= D("100000"):
        notary = D("550.00")
    elif price <= D("250000"):
        notary = D("550.00") + (price - D("100000")) * D("0.0022")
    elif price <= D("500000"):
        notary = D("880.00") + (price - D("250000")) * D("0.0014")
    else:
        notary = D("1230.00") + (price - D("500000")) * D("0.0008")
    notary = min(q_eur(notary), D("2200.00"))
    registry = q_eur(notary * D("0.60"))
    return notary, registry


def _ltv_warning_message(ltv_pct: Decimal) -> str | None:
    """Return Spanish LTV warning when financing exceeds 80%."""
    if ltv_pct > D("95"):
        return (
            "Financiación >95 % (hasta 100 %): requiere Avales ICO Primera Vivienda "
            "o garantía adicional; el banco exigirá mayor solvencia y tasación suficiente."
        )
    if ltv_pct > D("80"):
        return (
            "Financiación >80 % LTV: por encima del estándar bancario. Revisa programas "
            "jóvenes autonómicos, Avales ICO o condiciones de vinculación adicionales."
        )
    return None


def calculate_pre_purchase(req: PrePurchaseRequest) -> PrePurchaseResult:
    """Calculate exact purchase taxes, formal expenses and initial savings across 19 CCAA."""
    rule = get_ccaa_rule(req.ccaa)
    price = q_eur(req.price)
    mortgage_amount = q_eur(price * req.ltv_pct / HUNDRED)
    down_payment = q_eur(price - mortgage_amount)

    reduced_applied = False
    reduced_reason = ""
    ajd_rate_pct = ZERO
    ajd_amount = ZERO

    special_qualifies = req.is_habitual_residence and (
        req.is_large_family or req.is_single_parent or req.has_disability
    )
    young_qualifies = (
        req.is_habitual_residence
        and req.is_young_buyer
        and (rule.itp_reduced_young_price_cap is None or price <= rule.itp_reduced_young_price_cap)
    )

    if req.property_type == "segunda_mano":
        main_tax_name = "ITP"
        if rule.ceuta_melilla_bonus:
            base_itp = _calculate_progressive_tax(price, rule.itp_brackets)
            main_tax_amount = q_eur(base_itp * D("0.50"))
            main_tax_rate_pct = q_pct(main_tax_amount * HUNDRED / price)
            reduced_applied = True
            reduced_reason = "Bonificación del 50 % en Ceuta y Melilla"
        elif special_qualifies:
            main_tax_rate_pct = rule.itp_reduced_special_pct
            main_tax_amount = q_eur(price * main_tax_rate_pct / HUNDRED)
            reduced_applied = True
            reduced_reason = "Tipo reducido ITP (familia numerosa / monoparental / discapacidad)"
        elif young_qualifies:
            main_tax_rate_pct = rule.itp_reduced_young_pct
            main_tax_amount = q_eur(price * main_tax_rate_pct / HUNDRED)
            reduced_applied = True
            reduced_reason = "Tipo reducido ITP jóvenes (vivienda habitual)"
        else:
            main_tax_amount = _calculate_progressive_tax(price, rule.itp_brackets)
            main_tax_rate_pct = q_pct(main_tax_amount * HUNDRED / price)
    else:
        main_tax_name = rule.new_build_tax_name
        if req.is_vpo_special:
            main_tax_rate_pct = rule.new_build_vpo_pct
            reduced_applied = True
            reduced_reason = f"{main_tax_name} superreducido VPO régimen especial"
        else:
            main_tax_rate_pct = rule.new_build_general_pct
        main_tax_amount = q_eur(price * main_tax_rate_pct / HUNDRED)

        if special_qualifies or young_qualifies:
            ajd_rate_pct = rule.ajd_reduced_pct
            if not reduced_applied:
                reduced_applied = True
                reduced_reason = "AJD autonómico reducido por vivienda habitual"
        else:
            ajd_rate_pct = rule.ajd_general_pct
        ajd_amount = q_eur(price * ajd_rate_pct / HUNDRED)
        if rule.ceuta_melilla_bonus:
            ajd_amount = q_eur(ajd_amount * D("0.50"))
            ajd_rate_pct = q_pct(ajd_rate_pct * D("0.50"))

    notary_cost, registry_cost = _estimate_notary_and_registry(price)
    gestoria_cost = q_eur(req.gestoria_cost)
    appraisal_cost = q_eur(req.appraisal_cost)
    agency_fee = q_eur(price * req.agency_fee_pct / HUNDRED)

    total_taxes = q_eur(main_tax_amount + ajd_amount)
    total_formal = q_eur(notary_cost + registry_cost + gestoria_cost + appraisal_cost + agency_fee)
    total_expenses_and_taxes = q_eur(total_taxes + total_formal)
    total_initial_savings = q_eur(down_payment + total_expenses_and_taxes)
    overhead_pct = q_pct(total_expenses_and_taxes * HUNDRED / price)

    return PrePurchaseResult(
        ccaa=rule.name,
        ccaa_slug=rule.slug,
        property_type=req.property_type,
        price=price,
        ltv_pct=req.ltv_pct,
        mortgage_amount=mortgage_amount,
        down_payment=down_payment,
        main_tax_name=main_tax_name,
        main_tax_rate_pct=main_tax_rate_pct,
        main_tax_amount=main_tax_amount,
        ajd_rate_pct=ajd_rate_pct,
        ajd_amount=ajd_amount,
        reduced_tax_applied=reduced_applied,
        reduced_tax_reason=reduced_reason,
        notary_cost=notary_cost,
        registry_cost=registry_cost,
        gestoria_cost=gestoria_cost,
        appraisal_cost=appraisal_cost,
        agency_fee=agency_fee,
        total_taxes=total_taxes,
        total_formal_expenses=total_formal,
        total_expenses_and_taxes=total_expenses_and_taxes,
        total_initial_savings_needed=total_initial_savings,
        effective_overhead_pct=overhead_pct,
        ltv_warning=_ltv_warning_message(req.ltv_pct),
    )


# ---------------------------------------------------------------------------
# Off-Plan New Build & Cooperatives Milestone Scheduler
# ---------------------------------------------------------------------------


def calculate_off_plan(req: OffPlanRequest) -> OffPlanResult:
    """Calculate off-plan milestone cashflows, remaining balance and liquidity risk."""
    rule = get_ccaa_rule(req.ccaa)
    price = q_eur(req.price)
    tax_name = rule.new_build_tax_name
    tax_rate_pct = rule.new_build_vpo_pct if req.is_vpo_special else rule.new_build_general_pct
    tax_factor = tax_rate_pct / HUNDRED

    # 1. Reservation
    reservation_base = min(q_eur(req.reservation_amount), price)
    reservation_tax = q_eur(reservation_base * tax_factor)
    reservation_total = q_eur(reservation_base + reservation_tax)

    # 2. Private contract (% of price minus reservation)
    contract_target_base = q_eur(price * req.contract_pct / HUNDRED)
    contract_base = max(ZERO, q_eur(contract_target_base - reservation_base))
    contract_tax = q_eur(contract_base * tax_factor)
    contract_total = q_eur(contract_base + contract_tax)

    # 3. Construction installments
    construction_base = q_eur(price * req.construction_pct / HUNDRED)
    construction_tax = q_eur(construction_base * tax_factor)
    construction_total = q_eur(construction_base + construction_tax)

    if req.payment_frequency == "trimestral":
        installment_count = max(1, (req.construction_months + 2) // 3)
        monthly_equiv_installment = q_eur(construction_total / D(req.construction_months))
    else:
        installment_count = req.construction_months
        monthly_equiv_installment = q_eur(construction_total / D(installment_count))

    periodic_installment_with_tax = q_eur(construction_total / D(installment_count))

    # 4. Delivery / Deed
    pre_deed_base = q_eur(reservation_base + contract_base + construction_base)
    pending_mortgage_capital = max(ZERO, q_eur(price - pre_deed_base))
    deed_tax = q_eur(pending_mortgage_capital * tax_factor)
    ajd_amount = q_eur(price * rule.ajd_general_pct / HUNDRED)
    if rule.ceuta_melilla_bonus:
        ajd_amount = q_eur(ajd_amount * D("0.50"))
    notary_cost, registry_cost = _estimate_notary_and_registry(price)
    formal_expenses = q_eur(notary_cost + registry_cost + D("750.00"))
    deed_day_cash_needed = q_eur(deed_tax + ajd_amount + formal_expenses)

    # Progress tracking
    capped_months_paid = min(req.months_already_paid, req.construction_months)
    construction_paid = q_eur(
        construction_total * D(capped_months_paid) / D(req.construction_months),
    )
    paid_so_far = q_eur(reservation_total + contract_total + construction_paid)
    total_pre_deed_cash = q_eur(reservation_total + contract_total + construction_total)
    remaining_until_deed = max(ZERO, q_eur(total_pre_deed_cash - paid_so_far))

    # Liquidity check during construction
    monthly_cash_effort = q_eur(monthly_equiv_installment + req.current_rent_monthly)
    effort_ratio = q_pct(monthly_cash_effort * HUNDRED / req.net_monthly_income)
    liquidity_alert: str | None = None
    if effort_ratio > D("45"):
        liquidity_alert = (
            f"Alerta crítica de liquidez: cuota de obra + alquiler ({monthly_cash_effort} €/mes) "
            f"supone el {effort_ratio} % de tus ingresos netos (>45 %)."
        )
    elif effort_ratio > D("35"):
        liquidity_alert = (
            f"Aviso de tensión de liquidez: cuota de obra + alquiler ({monthly_cash_effort} €/mes) "
            f"supera el 35 % de tus ingresos netos ({effort_ratio} %)."
        )

    milestones = [
        OffPlanMilestone(
            phase="reserva",
            label="1. Señal / Reserva",
            base_amount=reservation_base,
            tax_amount=reservation_tax,
            total_amount=reservation_total,
            notes=f"Incluye {tax_name} {tax_rate_pct} %",
        ),
        OffPlanMilestone(
            phase="contrato",
            label="2. Firma de contrato privado",
            base_amount=contract_base,
            tax_amount=contract_tax,
            total_amount=contract_total,
            notes=f"{req.contract_pct} % del precio descontando la señal",
        ),
        OffPlanMilestone(
            phase="construccion",
            label=f"3. Cuotas durante obra ({installment_count} pagos {req.payment_frequency})",
            base_amount=construction_base,
            tax_amount=construction_tax,
            total_amount=construction_total,
            notes=f"{periodic_installment_with_tax} € por cuota ({tax_name} incluido)",
        ),
        OffPlanMilestone(
            phase="escritura",
            label="4. Entrega de llaves y escritura",
            base_amount=pending_mortgage_capital,
            tax_amount=q_eur(deed_tax + ajd_amount),
            total_amount=q_eur(pending_mortgage_capital + deed_day_cash_needed),
            notes=(
                f"Capital a financiar: {pending_mortgage_capital} € · "
                f"Liquidez en firma ({tax_name} restante + AJD + gastos): {deed_day_cash_needed} €"
            ),
        ),
    ]

    return OffPlanResult(
        price=price,
        tax_name=tax_name,
        tax_rate_pct=tax_rate_pct,
        ajd_amount=ajd_amount,
        formal_expenses=formal_expenses,
        milestones=milestones,
        periodic_installment_with_tax=periodic_installment_with_tax,
        periodic_installment_count=installment_count,
        total_pre_deed_cash_needed=total_pre_deed_cash,
        paid_so_far=paid_so_far,
        remaining_until_deed=remaining_until_deed,
        pending_mortgage_capital=pending_mortgage_capital,
        deed_day_cash_needed=deed_day_cash_needed,
        monthly_cash_effort_during_build=monthly_cash_effort,
        effort_ratio_during_build_pct=effort_ratio,
        liquidity_alert=liquidity_alert,
    )


# ---------------------------------------------------------------------------
# French Amortization, Real TAE & Vinculaciones
# ---------------------------------------------------------------------------


def french_monthly_payment(principal: Decimal, annual_tin_pct: Decimal, months: int) -> Decimal:
    """Compute exact monthly payment under the French amortization system in Decimal."""
    if months <= 0 or principal <= ZERO:
        return ZERO
    if annual_tin_pct <= ZERO:
        return q_eur(principal / D(months))
    monthly_rate = (annual_tin_pct / HUNDRED) / TWELVE
    factor = (ONE + monthly_rate) ** months
    payment = principal * (monthly_rate * factor) / (factor - ONE)
    return q_eur(payment)


def bde_effort_semaforo(effort_ratio_pct: Decimal) -> Literal["verde", "ambar", "rojo"]:
    """Banco de España effort ratio traffic light: <=30% green, 30-35% amber, >35% red."""
    if effort_ratio_pct <= D("30"):
        return "verde"
    if effort_ratio_pct <= D("35"):
        return "ambar"
    return "rojo"


def _compute_real_tae_pct(
    net_disbursed: Decimal,
    monthly_cashflows: list[Decimal],
) -> Decimal:
    """Solve annualized monthly IRR (1 + r_m)^12 - 1 via pure Decimal bisection."""
    if net_disbursed <= ZERO or not monthly_cashflows:
        return ZERO
    total_outflow = sum(monthly_cashflows, ZERO)
    if total_outflow <= net_disbursed:
        return ZERO

    def npv(monthly_r: Decimal) -> Decimal:
        acc = ZERO
        base = ONE + monthly_r
        discount = ONE
        for cf in monthly_cashflows:
            discount *= base
            acc += cf / discount
        return acc - net_disbursed

    low = ZERO
    high = D("0.05")  # 5% monthly (~80% annual) upper bracket
    while npv(high) > ZERO and high < D("0.50"):
        high *= D("2")

    for _ in range(48):
        mid = (low + high) / D("2")
        if npv(mid) > ZERO:
            low = mid
        else:
            high = mid

    monthly_irr = (low + high) / D("2")
    tae = ((ONE + monthly_irr) ** 12 - ONE) * HUNDRED
    return q_pct(tae)


def _build_mortgage_schedule(
    loan_amount: Decimal,
    term_months: int,
    modality: Literal["fija", "variable", "mixta"],
    tin_initial_pct: Decimal,
    tin_subsequent_pct: Decimal,
    switch_after_months: int,
) -> tuple[list[AmortizationRow], Decimal, Decimal, Decimal]:
    """Generate full month-by-month French amortization schedule."""
    balance = q_eur(loan_amount)
    schedule: list[AmortizationRow] = []
    total_interest = ZERO

    current_tin = tin_initial_pct
    current_payment = french_monthly_payment(balance, current_tin, term_months)
    payment_initial = current_payment
    payment_after_switch = current_payment

    for month in range(1, term_months + 1):
        if (
            modality in ("variable", "mixta")
            and switch_after_months > 0
            and month == switch_after_months + 1
            and balance > ZERO
        ):
            current_tin = tin_subsequent_pct
            remaining_m = term_months - month + 1
            current_payment = french_monthly_payment(balance, current_tin, remaining_m)
            payment_after_switch = current_payment

        monthly_rate = (current_tin / HUNDRED) / TWELVE
        interest = q_eur(balance * monthly_rate)
        principal_paid = q_eur(current_payment - interest)

        if month == term_months or principal_paid >= balance:
            principal_paid = balance
            payment_actual = q_eur(principal_paid + interest)
            balance = ZERO
        else:
            payment_actual = current_payment
            balance = q_eur(balance - principal_paid)

        total_interest = q_eur(total_interest + interest)
        schedule.append(
            AmortizationRow(
                month=month,
                tin_applied_pct=q_pct(current_tin),
                payment=payment_actual,
                interest=interest,
                principal=principal_paid,
                remaining_balance=balance,
            ),
        )

    return schedule, total_interest, payment_initial, payment_after_switch


def simulate_mortgage(req: MortgageSimRequest) -> MortgageSimResult:
    """Simulate a Spanish mortgage with bonifications, real TAE and vinculación verdicts."""
    property_price = q_eur(req.property_price)
    if req.loan_amount is not None:
        loan_amount = q_eur(req.loan_amount)
        ltv_pct = q_pct(loan_amount * HUNDRED / property_price)
    else:
        ltv_pct = req.ltv_pct
        loan_amount = q_eur(property_price * ltv_pct / HUNDRED)

    term_months = req.term_years * 12

    # Base unbonified TINs
    total_discount_pct = sum(
        (v.tin_reduction_bps / HUNDRED for v in req.vinculaciones),
        ZERO,
    )

    if req.modality == "fija":
        tin_unbonified = req.tin_base_pct
        tin_initial = max(ZERO, tin_unbonified - total_discount_pct)
        tin_subsequent = tin_initial
        switch_months = 0
    elif req.modality == "variable":
        variable_unbonified = max(ZERO, req.euribor_pct + req.spread_pct)
        if req.initial_fixed_months > 0:
            tin_unbonified = req.tin_base_pct
            tin_initial = max(ZERO, req.tin_base_pct - total_discount_pct)
            tin_subsequent = max(ZERO, variable_unbonified - total_discount_pct)
            switch_months = req.initial_fixed_months
        else:
            tin_unbonified = variable_unbonified
            tin_initial = max(ZERO, variable_unbonified - total_discount_pct)
            tin_subsequent = tin_initial
            switch_months = 0
    else:  # mixta
        tin_unbonified = req.tin_base_pct
        tin_initial = max(ZERO, req.tin_base_pct - total_discount_pct)
        tin_subsequent = max(ZERO, req.euribor_pct + req.spread_pct - total_discount_pct)
        switch_months = min(req.mixed_fixed_years * 12, term_months - 1)

    schedule, total_interest, payment_initial, payment_after_switch = _build_mortgage_schedule(
        loan_amount=loan_amount,
        term_months=term_months,
        modality=req.modality,
        tin_initial_pct=tin_initial,
        tin_subsequent_pct=tin_subsequent,
        switch_after_months=switch_months,
    )
    payment_unbonified = french_monthly_payment(loan_amount, tin_unbonified, term_months)

    # Vinculaciones cost & individual net verdict
    annual_extra_vinc_total = ZERO
    verdicts: list[VinculacionVerdict] = []
    # Approximate average balance across mortgage life (~55% of principal for French system)
    avg_balance_approx = loan_amount * D("0.55")
    for item in req.vinculaciones:
        extra_annual = max(ZERO, q_eur(item.annual_cost_bank - item.annual_cost_market))
        annual_extra_vinc_total = q_eur(annual_extra_vinc_total + extra_annual)
        interest_saving = q_eur(avg_balance_approx * (item.tin_reduction_bps / D("10000")))
        net_benefit = q_eur(interest_saving - extra_annual)
        verdicts.append(
            VinculacionVerdict(
                name=item.name,
                tin_reduction_bps=item.tin_reduction_bps,
                annual_extra_cost=extra_annual,
                annual_interest_saving_approx=interest_saving,
                net_annual_benefit=net_benefit,
                worth_it=net_benefit > ZERO,
            ),
        )

    total_vinc_cost = q_eur(annual_extra_vinc_total * D(req.term_years))
    opening_fee = q_eur(loan_amount * req.opening_fee_pct / HUNDRED)
    total_upfront_fees = q_eur(opening_fee + req.appraisal_cost + req.gestoria_cost)
    total_cost_real = q_eur(loan_amount + total_interest + total_vinc_cost + total_upfront_fees)

    # Real TAE calculation (net disbursed = loan - upfront fees; outflows = payment + monthly vinc)
    monthly_vinc = annual_extra_vinc_total / TWELVE
    cashflows = [row.payment + monthly_vinc for row in schedule]
    net_disbursed = max(ONE, loan_amount - total_upfront_fees)
    tae_real_pct = _compute_real_tae_pct(net_disbursed, cashflows)

    effort_ratio = q_pct(payment_initial * HUNDRED / req.net_monthly_income)
    semaforo = bde_effort_semaforo(effort_ratio)

    return MortgageSimResult(
        loan_amount=loan_amount,
        property_price=property_price,
        ltv_pct=ltv_pct,
        ltv_warning=_ltv_warning_message(ltv_pct),
        modality=req.modality,
        term_months=term_months,
        tin_unbonified_pct=q_pct(tin_unbonified),
        tin_bonified_pct=q_pct(tin_initial),
        monthly_payment_initial=payment_initial,
        monthly_payment_after_switch=payment_after_switch,
        monthly_payment_unbonified=payment_unbonified,
        total_interest=total_interest,
        total_vinculaciones_cost=total_vinc_cost,
        total_upfront_fees=total_upfront_fees,
        total_cost_real=total_cost_real,
        tae_real_pct=tae_real_pct,
        effort_ratio_pct=effort_ratio,
        effort_semaforo=semaforo,
        vinculaciones_verdicts=verdicts,
        schedule=schedule if req.include_schedule else [],
    )


def compare_mortgages(req: MortgageCompareRequest) -> MortgageCompareResult:
    """Compare two mortgage offers over their complete lifetime."""
    res_a = simulate_mortgage(req.offer_a)
    res_b = simulate_mortgage(req.offer_b)

    diff_total = q_eur(res_a.total_cost_real - res_b.total_cost_real)
    diff_monthly = q_eur(res_a.monthly_payment_initial - res_b.monthly_payment_initial)

    if diff_total < ZERO:
        winner: Literal["A", "B", "empate"] = "A"
        saving = abs(diff_total)
        summary = (
            f"{req.offer_a_name} ahorra {saving} € en coste total real "
            f"(TAE {res_a.tae_real_pct} % vs. {res_b.tae_real_pct} %)."
        )
    elif diff_total > ZERO:
        winner = "B"
        saving = abs(diff_total)
        summary = (
            f"{req.offer_b_name} ahorra {saving} € en coste total real "
            f"(TAE {res_b.tae_real_pct} % vs. {res_a.tae_real_pct} %)."
        )
    else:
        winner = "empate"
        summary = "Ambas ofertas tienen un coste total real equivalente."

    return MortgageCompareResult(
        offer_a_name=req.offer_a_name,
        offer_b_name=req.offer_b_name,
        result_a=res_a,
        result_b=res_b,
        winner=winner,
        total_cost_difference=abs(diff_total),
        monthly_payment_difference=diff_monthly,
        summary=summary,
    )


# ---------------------------------------------------------------------------
# Active Mortgage Control Center
# ---------------------------------------------------------------------------


def _months_between(start: date, end: date) -> int:
    """Return non-negative whole months elapsed between two dates."""
    if end <= start:
        return 0
    months = (end.year - start.year) * 12 + (end.month - start.month)
    if end.day < start.day:
        months -= 1
    return max(0, months)


def calculate_active_mortgage_snapshot(
    mortgage: ActiveMortgageInput,
    as_of: date | None = None,
    mortgage_id: str | None = None,
    reference_euribor_pct: Decimal = DEFAULT_EURIBOR,
) -> ActiveMortgageSnapshot:
    """Compute automatic month-by-month live status of an active mortgage."""
    today = as_of or date.today()
    elapsed = min(_months_between(mortgage.signing_date, today), mortgage.term_months)

    switch_months = mortgage.fixed_years * 12 if mortgage.modality == "mixta" else 0
    subsequent_tin = (
        max(ZERO, reference_euribor_pct + mortgage.spread)
        if mortgage.modality == "mixta"
        else mortgage.tin_annual
    )
    schedule, _total_int, _p_init, _p_after = _build_mortgage_schedule(
        loan_amount=mortgage.initial_capital,
        term_months=mortgage.term_months,
        modality=mortgage.modality,
        tin_initial_pct=mortgage.tin_annual,
        tin_subsequent_pct=subsequent_tin,
        switch_after_months=switch_months,
    )

    if elapsed == 0:
        current_balance = q_eur(mortgage.initial_capital)
        interest_paid = ZERO
        current_payment = schedule[0].payment if schedule else ZERO
        current_tin = mortgage.tin_annual
    elif elapsed >= len(schedule):
        current_balance = ZERO
        interest_paid = sum((r.interest for r in schedule), ZERO)
        current_payment = ZERO
        current_tin = schedule[-1].tin_applied_pct if schedule else mortgage.tin_annual
    else:
        current_balance = schedule[elapsed - 1].remaining_balance
        interest_paid = sum((r.interest for r in schedule[:elapsed]), ZERO)
        current_payment = schedule[elapsed].payment
        current_tin = schedule[elapsed].tin_applied_pct

    remaining_interest = sum((r.interest for r in schedule[elapsed:]), ZERO)
    principal_paid = q_eur(mortgage.initial_capital - current_balance)
    progress_pct = q_pct(principal_paid * HUNDRED / mortgage.initial_capital)
    months_remaining = max(0, mortgage.term_months - elapsed)
    effort_ratio = q_pct(current_payment * HUNDRED / mortgage.net_monthly_income)

    return ActiveMortgageSnapshot(
        mortgage_id=mortgage_id,
        label=mortgage.label,
        bank_name=mortgage.bank_name,
        modality=mortgage.modality,
        initial_capital=q_eur(mortgage.initial_capital),
        current_balance=q_eur(current_balance),
        principal_paid=principal_paid,
        interest_paid_to_date=q_eur(interest_paid),
        remaining_interest_projected=q_eur(remaining_interest),
        current_monthly_payment=q_eur(current_payment),
        months_elapsed=elapsed,
        months_remaining=months_remaining,
        progress_pct=progress_pct,
        current_tin_pct=q_pct(current_tin),
        effort_ratio_pct=effort_ratio,
        effort_semaforo=bde_effort_semaforo(effort_ratio),
        as_of_date=today,
    )


# ---------------------------------------------------------------------------
# Early Amortization (LCCI Caps, Pre-2013 Deduction, Amortize vs Invest)
# ---------------------------------------------------------------------------


def lcci_max_commission_pct(
    modality: Literal["fija", "variable", "mixta"],
    years_since_signing: int,
    variable_option: Literal["3y_025", "5y_015"] = "3y_025",
) -> Decimal:
    """Return maximum legal early-repayment commission % under Spanish Law 5/2019 (LCCI)."""
    if modality in ("fija", "mixta"):
        return D("2.00") if years_since_signing < 10 else D("1.50")
    if variable_option == "3y_025":
        return D("0.25") if years_since_signing < 3 else ZERO
    return D("0.15") if years_since_signing < 5 else ZERO


def calculate_savings_irpf_tax(gain: Decimal) -> Decimal:
    """Compute exact Spanish Savings IRPF tax on a capital gain / investment return."""
    if gain <= ZERO:
        return ZERO
    return _calculate_progressive_tax(gain, SAVINGS_IRPF_BRACKETS)


def _simulate_remaining_interest(
    balance: Decimal,
    monthly_payment: Decimal,
    annual_tin_pct: Decimal,
    max_months: int,
    recurring_annual_extra: Decimal = ZERO,
) -> tuple[int, Decimal]:
    """Simulate remaining months and interest keeping monthly payment fixed (reduce term)."""
    bal = q_eur(balance)
    monthly_rate = (annual_tin_pct / HUNDRED) / TWELVE
    total_int = ZERO
    months = 0
    while bal > ZERO and months < max_months:
        months += 1
        interest = q_eur(bal * monthly_rate)
        principal = q_eur(monthly_payment - interest)
        if principal <= ZERO:
            principal = q_eur(bal / D(max(1, max_months - months + 1)))
        if principal >= bal:
            total_int = q_eur(total_int + interest)
            bal = ZERO
            break
        bal = q_eur(bal - principal)
        total_int = q_eur(total_int + interest)
        if recurring_annual_extra > ZERO and months % 12 == 0 and bal > ZERO:
            bal = max(ZERO, q_eur(bal - recurring_annual_extra))
    return months, total_int


def _simulate_reduce_payment_interest(
    balance: Decimal,
    remaining_months: int,
    annual_tin_pct: Decimal,
    recurring_annual_extra: Decimal = ZERO,
) -> tuple[Decimal, Decimal]:
    """Simulate remaining interest when reducing monthly payment over the same term."""
    bal = q_eur(balance)
    monthly_rate = (annual_tin_pct / HUNDRED) / TWELVE
    current_payment = french_monthly_payment(bal, annual_tin_pct, remaining_months)
    initial_new_payment = current_payment
    total_int = ZERO
    for month in range(1, remaining_months + 1):
        if bal <= ZERO:
            break
        interest = q_eur(bal * monthly_rate)
        principal = q_eur(current_payment - interest)
        if month == remaining_months or principal >= bal:
            total_int = q_eur(total_int + interest)
            bal = ZERO
            break
        bal = q_eur(bal - principal)
        total_int = q_eur(total_int + interest)
        if recurring_annual_extra > ZERO and month % 12 == 0 and bal > ZERO:
            bal = max(ZERO, q_eur(bal - recurring_annual_extra))
            rem = remaining_months - month
            if rem > 0 and bal > ZERO:
                current_payment = french_monthly_payment(bal, annual_tin_pct, rem)
    return initial_new_payment, total_int


def calculate_early_amortization(req: EarlyAmortizationRequest) -> EarlyAmortizationResult:
    """Compare Reduce Term vs Reduce Payment with LCCI caps, Pre-2013 & Amortize vs Invest."""
    balance = q_eur(req.remaining_capital)
    amort = min(q_eur(req.amortization_amount), balance)
    current_payment = french_monthly_payment(balance, req.tin_annual_pct, req.remaining_months)

    # Baseline remaining interest without early amortization
    _, baseline_interest = _simulate_remaining_interest(
        balance=balance,
        monthly_payment=current_payment,
        annual_tin_pct=req.tin_annual_pct,
        max_months=req.remaining_months,
    )

    cap_pct = lcci_max_commission_pct(
        req.modality,
        req.years_since_signing,
        req.variable_lcci_option,
    )
    commission = q_eur(amort * cap_pct / HUNDRED)
    new_balance = max(ZERO, q_eur(balance - amort))
    recurring_extra = amort if req.is_recurring_annual else ZERO

    # Strategy 1: Reduce Term (keep same monthly payment)
    if new_balance == ZERO:
        new_months_term = 0
        interest_after_term = ZERO
    else:
        new_months_term, interest_after_term = _simulate_remaining_interest(
            balance=new_balance,
            monthly_payment=current_payment,
            annual_tin_pct=req.tin_annual_pct,
            max_months=req.remaining_months,
            recurring_annual_extra=recurring_extra,
        )
    interest_saved_term = max(ZERO, q_eur(baseline_interest - interest_after_term))
    net_saved_term = q_eur(interest_saved_term - commission)
    reduce_term_opt = EarlyAmortizationOption(
        strategy="reducir_plazo",
        new_monthly_payment=ZERO if new_balance == ZERO else current_payment,
        new_remaining_months=new_months_term,
        months_saved=max(0, req.remaining_months - new_months_term),
        interest_saved=interest_saved_term,
        lcci_commission_paid=commission,
        net_savings=net_saved_term,
    )

    # Strategy 2: Reduce Payment (keep same remaining months)
    if new_balance == ZERO:
        new_payment_cuota = ZERO
        interest_after_cuota = ZERO
    else:
        new_payment_cuota, interest_after_cuota = _simulate_reduce_payment_interest(
            balance=new_balance,
            remaining_months=req.remaining_months,
            annual_tin_pct=req.tin_annual_pct,
            recurring_annual_extra=recurring_extra,
        )
    interest_saved_cuota = max(ZERO, q_eur(baseline_interest - interest_after_cuota))
    net_saved_cuota = q_eur(interest_saved_cuota - commission)
    reduce_payment_opt = EarlyAmortizationOption(
        strategy="reducir_cuota",
        new_monthly_payment=new_payment_cuota,
        new_remaining_months=0 if new_balance == ZERO else req.remaining_months,
        months_saved=0 if new_balance > ZERO else req.remaining_months,
        interest_saved=interest_saved_cuota,
        lcci_commission_paid=commission,
        net_savings=net_saved_cuota,
    )

    recommended: Literal["reducir_plazo", "reducir_cuota"] = (
        "reducir_plazo"
        if reduce_term_opt.net_savings >= reduce_payment_opt.net_savings
        else "reducir_cuota"
    )

    # Pre-2013 state deduction (DT 18ª LIRPF: 15% up to 9,040 EUR/year per holder)
    if req.is_pre_2013:
        annual_cap = PRE_2013_BASE_CAP_PER_HOLDER * D(req.pre_2013_holders)
        optimal_extra = max(ZERO, q_eur(annual_cap - req.already_paid_this_year))
        deductible_base = min(annual_cap, req.already_paid_this_year + amort)
        tax_deduction = q_eur(deductible_base * PRE_2013_DEDUCTION_RATE)
    else:
        optimal_extra = ZERO
        tax_deduction = ZERO

    # Amortize vs Invest (Spanish Savings IRPF)
    gross_gain_1y = q_eur(amort * req.expected_investment_return_pct / HUNDRED)
    tax_on_gain = calculate_savings_irpf_tax(gross_gain_1y)
    effective_irpf_pct = (
        q_pct(tax_on_gain * HUNDRED / gross_gain_1y) if gross_gain_1y > ZERO else D("19.00")
    )
    net_inv_return_pct = q_pct(
        req.expected_investment_return_pct * (ONE - effective_irpf_pct / HUNDRED),
    )
    spread_pct = q_pct(net_inv_return_pct - req.tin_annual_pct)
    if spread_pct > D("0.20"):
        inv_rec: Literal["amortizar", "invertir", "indiferente"] = "invertir"
    elif spread_pct < D("-0.20"):
        inv_rec = "amortizar"
    else:
        inv_rec = "indiferente"

    return EarlyAmortizationResult(
        current_monthly_payment=current_payment,
        lcci_max_commission_pct=cap_pct,
        lcci_commission_amount=commission,
        reduce_term=reduce_term_opt,
        reduce_payment=reduce_payment_opt,
        recommended_strategy=recommended,
        pre_2013_optimal_extra_amount=optimal_extra,
        pre_2013_tax_deduction_eur=tax_deduction,
        amortize_vs_invest=AmortizeVsInvestResult(
            mortgage_tin_pct=q_pct(req.tin_annual_pct),
            gross_investment_return_pct=q_pct(req.expected_investment_return_pct),
            savings_irpf_effective_pct=effective_irpf_pct,
            net_investment_return_pct=net_inv_return_pct,
            recommendation=inv_rec,
            spread_pct=spread_pct,
        ),
    )


# ---------------------------------------------------------------------------
# Subrogation / Bank Switch & Euribor Stress Test
# ---------------------------------------------------------------------------


def calculate_subrogation(req: SubrogationRequest) -> SubrogationResult:
    """Evaluate subrogation profitability and exact break-even month."""
    balance = q_eur(req.remaining_capital)
    cur_pay = french_monthly_payment(balance, req.current_tin_pct, req.remaining_months)
    new_pay = french_monthly_payment(balance, req.new_tin_pct, req.remaining_months)
    monthly_saving = q_eur(cur_pay - new_pay)

    lcci_pct = lcci_max_commission_pct(req.current_modality, req.years_since_signing)
    lcci_commission = q_eur(balance * lcci_pct / HUNDRED)
    new_opening = q_eur(balance * req.new_opening_fee_pct / HUNDRED)
    total_switch_cost = q_eur(
        lcci_commission + req.appraisal_cost + req.registry_and_other_costs + new_opening,
    )

    gross_saving = q_eur(monthly_saving * D(req.remaining_months))
    net_saving = q_eur(gross_saving - total_switch_cost)

    if monthly_saving > ZERO:
        raw_months = total_switch_cost / monthly_saving
        be_months = int(raw_months.to_integral_value(rounding=ROUND_HALF_UP))
        if D(be_months) * monthly_saving < total_switch_cost:
            be_months += 1
        break_even: int | None = None if be_months > req.remaining_months else be_months
    else:
        break_even = None

    is_profitable = net_saving > ZERO and break_even is not None
    if is_profitable and break_even is not None:
        verdict = (
            f"Subrogación rentable: recuperas los {total_switch_cost} € de gastos en "
            f"{break_even} meses y ahorras {net_saving} € netos."
        )
    else:
        verdict = (
            "No compensa subrogar con estas condiciones: el ahorro de cuota no cubre "
            "los gastos de cambio en el plazo restante."
        )

    return SubrogationResult(
        current_monthly_payment=cur_pay,
        new_monthly_payment=new_pay,
        monthly_saving=monthly_saving,
        lcci_commission=lcci_commission,
        total_switch_cost=total_switch_cost,
        total_gross_interest_saving=gross_saving,
        total_net_saving=net_saving,
        break_even_months=break_even,
        is_profitable=is_profitable,
        verdict=verdict,
    )


def calculate_euribor_stress(req: EuriborStressRequest) -> EuriborStressResult:
    """Run Euribor stress test (1.5% - 5%) with Banco de España effort traffic light."""
    points: list[EuriborStressPoint] = []
    for euribor in req.euribor_scenarios:
        tin = max(ZERO, q_pct(euribor + req.spread_pct))
        monthly = french_monthly_payment(req.remaining_capital, tin, req.remaining_months)
        annual = q_eur(monthly * TWELVE)
        effort = q_pct(monthly * HUNDRED / req.net_monthly_income)
        points.append(
            EuriborStressPoint(
                euribor_pct=q_pct(euribor),
                tin_pct=tin,
                monthly_payment=monthly,
                annual_cost=annual,
                effort_ratio_pct=effort,
                semaforo=bde_effort_semaforo(effort),
            ),
        )
    return EuriborStressResult(
        remaining_capital=q_eur(req.remaining_capital),
        remaining_months=req.remaining_months,
        spread_pct=q_pct(req.spread_pct),
        net_monthly_income=q_eur(req.net_monthly_income),
        scenarios=points,
    )


# ---------------------------------------------------------------------------
# Satellite Calculators: LAU/IRAV, Buy vs Rent, Investor Yield
# ---------------------------------------------------------------------------


def calculate_rental_update(req: RentalUpdateRequest) -> RentalUpdateResult:
    """Calculate Spanish LAU annual rent update (IRAV / IPC / custom)."""
    current = q_eur(req.current_rent)
    is_post_law = req.contract_date >= LAU_IRAV_CUTOFF_DATE

    if req.index_type == "irav":
        applied_index = "IRAV (INE)"
        note = (
            "Contrato posterior al 26/05/2023 (Ley 12/2023): aplica el índice IRAV publicado "
            "por el INE. Requiere preaviso por escrito con 1 mes de antelación."
            if is_post_law
            else (
                "Atención: contrato anterior al 26/05/2023. Habitualmente rige IPC/IGC pactado "
                "en contrato; se ha aplicado el porcentaje IRAV seleccionado."
            )
        )
    elif req.index_type == "ipc":
        applied_index = "IPC (INE)"
        note = (
            "Contrato anterior al 26/05/2023: actualización según IPC pactado (Art. 18 LAU). "
            "Requiere notificación escrita con al menos 1 mes de antelación."
            if not is_post_law
            else (
                "Atención: para contratos de vivienda habitual firmados tras el 26/05/2023 "
                "el tope legal es el IRAV (Ley 12/2023)."
            )
        )
    else:
        applied_index = "Personalizado"
        note = "Actualización con porcentaje personalizado. Preaviso legal mínimo: 1 mes."

    monthly_inc = q_eur(current * req.index_rate_pct / HUNDRED)
    new_rent = q_eur(current + monthly_inc)
    annual_inc = q_eur(monthly_inc * TWELVE)
    deposit = q_eur(current * D(req.deposit_months))

    return RentalUpdateResult(
        current_rent=current,
        applied_index=applied_index,
        applied_rate_pct=q_pct(req.index_rate_pct),
        monthly_increase=monthly_inc,
        new_monthly_rent=new_rent,
        annual_increase=annual_inc,
        legal_notice_months=1,
        legal_deposit_amount=deposit,
        lau_note=note,
    )


def calculate_buy_vs_rent(req: BuyVsRentRequest) -> BuyVsRentResult:
    """Compare net worth of Buying vs Renting + Investing the down payment over 10/20/30y."""
    pre = calculate_pre_purchase(
        PrePurchaseRequest(
            price=req.property_price,
            ccaa=req.ccaa,
            property_type=req.property_type,
            ltv_pct=req.ltv_pct,
        ),
    )
    initial_cash = pre.total_initial_savings_needed
    loan_amount = pre.mortgage_amount
    term_months = req.mortgage_term_years * 12

    schedule, _, _, _ = _build_mortgage_schedule(
        loan_amount=loan_amount,
        term_months=term_months,
        modality="fija",
        tin_initial_pct=req.mortgage_tin_pct,
        tin_subsequent_pct=req.mortgage_tin_pct,
        switch_after_months=0,
    )

    home_value = q_eur(req.property_price)
    rent_monthly = q_eur(req.monthly_rent)
    portfolio_value = initial_cash
    portfolio_cost_basis = initial_cash

    yearly_series: list[BuyVsRentYearPoint] = []
    break_even_year: int | None = None

    appreciation_factor = ONE + req.property_appreciation_pct / HUNDRED
    rent_growth_factor = ONE + req.rent_annual_growth_pct / HUNDRED
    inv_monthly_rate = (req.investment_return_pct / HUNDRED) / TWELVE

    for year in range(1, req.horizon_years + 1):
        annual_owner_costs = q_eur(home_value * req.annual_owner_costs_pct / HUNDRED)
        monthly_owner_costs = annual_owner_costs / TWELVE

        for m_in_year in range(12):
            global_month = (year - 1) * 12 + m_in_year
            mortgage_pay = schedule[global_month].payment if global_month < len(schedule) else ZERO
            owner_monthly_outflow = mortgage_pay + monthly_owner_costs
            monthly_diff = owner_monthly_outflow - rent_monthly

            portfolio_value = portfolio_value * (ONE + inv_monthly_rate) + monthly_diff
            if monthly_diff > ZERO:
                portfolio_cost_basis += monthly_diff
            else:
                portfolio_cost_basis = max(ZERO, portfolio_cost_basis + monthly_diff)

        home_value = q_eur(home_value * appreciation_factor)
        rent_monthly = q_eur(rent_monthly * rent_growth_factor)

        end_month_idx = year * 12 - 1
        remaining_debt = (
            schedule[end_month_idx].remaining_balance if end_month_idx < len(schedule) else ZERO
        )
        # Estimate 5% selling friction on property liquidation
        buy_net_worth = q_eur(home_value * D("0.95") - remaining_debt)

        # Liquidate investment portfolio paying Spanish Savings IRPF on gains
        unrealized_gain = max(ZERO, q_eur(portfolio_value - portfolio_cost_basis))
        tax_due = calculate_savings_irpf_tax(unrealized_gain)
        rent_net_worth = q_eur(portfolio_value - tax_due)
        diff = q_eur(buy_net_worth - rent_net_worth)

        if break_even_year is None and diff > ZERO:
            break_even_year = year

        yearly_series.append(
            BuyVsRentYearPoint(
                year=year,
                buy_net_worth=buy_net_worth,
                rent_invest_net_worth=rent_net_worth,
                difference_buy_minus_rent=diff,
            ),
        )

    final_point = yearly_series[-1]
    if final_point.difference_buy_minus_rent > ZERO:
        winner: Literal["comprar", "alquilar", "empate"] = "comprar"
    elif final_point.difference_buy_minus_rent < ZERO:
        winner = "alquilar"
    else:
        winner = "empate"

    return BuyVsRentResult(
        horizon_years=req.horizon_years,
        initial_cash_required_to_buy=initial_cash,
        buy_final_net_worth=final_point.buy_net_worth,
        rent_invest_final_net_worth=final_point.rent_invest_net_worth,
        winner=winner,
        net_worth_advantage=abs(final_point.difference_buy_minus_rent),
        break_even_year=break_even_year,
        yearly_series=yearly_series,
    )


def calculate_investor_yield(req: InvestorYieldRequest) -> InvestorYieldResult:
    """Calculate rental investment profitability & IRPF Art. 23 LIRPF (post-Ley 12/2023)."""
    effective_ltv = req.ltv_pct if req.use_mortgage else ZERO
    pre = calculate_pre_purchase(
        PrePurchaseRequest(
            price=req.purchase_price,
            ccaa=req.ccaa,
            property_type=req.property_type,
            ltv_pct=effective_ltv,
        ),
    )

    total_investment = q_eur(
        req.purchase_price + pre.total_expenses_and_taxes + req.renovation_and_furniture,
    )
    loan_amount = pre.mortgage_amount if req.use_mortgage else ZERO
    own_capital = max(ONE, q_eur(total_investment - loan_amount))

    annual_gross_rent = q_eur(req.monthly_rent * TWELVE)
    annual_effective_rent = q_eur(annual_gross_rent * (HUNDRED - req.vacancy_pct) / HUNDRED)
    operating_expenses = q_eur(
        req.annual_ibi + req.annual_community + req.annual_insurance + req.annual_maintenance,
    )

    if req.use_mortgage and loan_amount > ZERO:
        schedule, _, _, _ = _build_mortgage_schedule(
            loan_amount=loan_amount,
            term_months=req.mortgage_term_years * 12,
            modality="fija",
            tin_initial_pct=req.mortgage_tin_pct,
            tin_subsequent_pct=req.mortgage_tin_pct,
            switch_after_months=0,
        )
        yr1_rows = schedule[:12]
        annual_mortgage_payment = q_eur(sum((r.payment for r in yr1_rows), ZERO))
        annual_mortgage_interest = q_eur(sum((r.interest for r in yr1_rows), ZERO))
    else:
        annual_mortgage_payment = ZERO
        annual_mortgage_interest = ZERO

    # Art. 23 LIRPF: 3% annual depreciation on building value (excluding land)
    depreciable_base = q_eur(
        (req.purchase_price + pre.total_expenses_and_taxes) * req.building_value_pct / HUNDRED,
    )
    annual_depreciation = q_eur(depreciable_base * D("0.03"))

    # Deductible expenses for IRPF: operating + mortgage interest + 3% depreciation
    irpf_net_before_red = q_eur(
        annual_effective_rent - operating_expenses - annual_mortgage_interest - annual_depreciation,
    )
    if irpf_net_before_red > ZERO:
        reduction_factor = ONE - (D(req.irpf_reduction_pct) / HUNDRED)
        irpf_taxable_base = q_eur(irpf_net_before_red * reduction_factor)
        irpf_annual_tax = q_eur(irpf_taxable_base * req.marginal_irpf_pct / HUNDRED)
    else:
        irpf_taxable_base = irpf_net_before_red
        irpf_annual_tax = ZERO

    gross_yield = q_pct(annual_gross_rent * HUNDRED / total_investment)
    net_operating_income = q_eur(annual_effective_rent - operating_expenses)
    net_yield = q_pct(net_operating_income * HUNDRED / total_investment)

    annual_cf_before_tax = q_eur(net_operating_income - annual_mortgage_payment)
    annual_cf_after_tax = q_eur(annual_cf_before_tax - irpf_annual_tax)
    monthly_cf_before = q_eur(annual_cf_before_tax / TWELVE)
    monthly_cf_after = q_eur(annual_cf_after_tax / TWELVE)

    roce = q_pct(annual_cf_after_tax * HUNDRED / own_capital)
    per_years = q_pct(total_investment / annual_gross_rent) if annual_gross_rent > ZERO else ZERO

    return InvestorYieldResult(
        total_investment=total_investment,
        own_capital_invested=own_capital,
        annual_gross_rent=annual_gross_rent,
        annual_effective_rent=annual_effective_rent,
        annual_operating_expenses=operating_expenses,
        annual_mortgage_payment=annual_mortgage_payment,
        annual_mortgage_interest_yr1=annual_mortgage_interest,
        annual_depreciation_3pct=annual_depreciation,
        irpf_net_yield_before_reduction=irpf_net_before_red,
        irpf_reduction_pct=req.irpf_reduction_pct,
        irpf_taxable_base=irpf_taxable_base,
        irpf_annual_tax=irpf_annual_tax,
        gross_yield_pct=gross_yield,
        net_yield_pct=net_yield,
        monthly_cashflow_before_tax=monthly_cf_before,
        monthly_cashflow_after_tax=monthly_cf_after,
        roce_cash_on_cash_pct=roce,
        per_years=per_years,
    )
