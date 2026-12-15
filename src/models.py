"""Pydantic v2 data models for HomeTracker API and domain engines."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

# ---------------------------------------------------------------------------
# 1. Pre-purchase (19 CCAA) & New-Build Off-Plan
# ---------------------------------------------------------------------------


class PrePurchaseRequest(BaseModel):
    """Input for purchase taxes and expenses across all 19 Spanish regions."""

    price: Decimal = Field(gt=Decimal("0"), le=Decimal("50000000"))
    ccaa: str = Field(min_length=2, max_length=60)
    property_type: Literal["segunda_mano", "obra_nueva"] = "segunda_mano"
    ltv_pct: Decimal = Field(default=Decimal("80"), ge=Decimal("0"), le=Decimal("100"))
    is_vpo_special: bool = False
    is_young_buyer: bool = False
    is_habitual_residence: bool = True
    is_large_family: bool = False
    is_single_parent: bool = False
    has_disability: bool = False
    agency_fee_pct: Decimal = Field(default=Decimal("0"), ge=Decimal("0"), le=Decimal("10"))
    appraisal_cost: Decimal = Field(default=Decimal("350"), ge=Decimal("0"), le=Decimal("5000"))
    gestoria_cost: Decimal = Field(default=Decimal("400"), ge=Decimal("0"), le=Decimal("5000"))


class PrePurchaseResult(BaseModel):
    """Breakdown of purchase taxes, formal expenses and initial savings needed."""

    ccaa: str
    ccaa_slug: str
    property_type: Literal["segunda_mano", "obra_nueva"]
    price: Decimal
    ltv_pct: Decimal
    mortgage_amount: Decimal
    down_payment: Decimal
    main_tax_name: str
    main_tax_rate_pct: Decimal
    main_tax_amount: Decimal
    ajd_rate_pct: Decimal
    ajd_amount: Decimal
    reduced_tax_applied: bool
    reduced_tax_reason: str
    notary_cost: Decimal
    registry_cost: Decimal
    gestoria_cost: Decimal
    appraisal_cost: Decimal
    agency_fee: Decimal
    total_taxes: Decimal
    total_formal_expenses: Decimal
    total_expenses_and_taxes: Decimal
    total_initial_savings_needed: Decimal
    effective_overhead_pct: Decimal
    ltv_warning: str | None = None


class OffPlanRequest(BaseModel):
    """Input for new-build off-plan / cooperative milestone schedule."""

    price: Decimal = Field(gt=Decimal("0"), le=Decimal("50000000"))
    ccaa: str = Field(default="Madrid")
    is_vpo_special: bool = False
    reservation_amount: Decimal = Field(default=Decimal("3000"), ge=Decimal("0"))
    contract_pct: Decimal = Field(default=Decimal("10"), ge=Decimal("0"), le=Decimal("40"))
    construction_pct: Decimal = Field(default=Decimal("10"), ge=Decimal("0"), le=Decimal("40"))
    construction_months: int = Field(default=24, ge=1, le=60)
    payment_frequency: Literal["mensual", "trimestral"] = "mensual"
    months_already_paid: int = Field(default=0, ge=0, le=60)
    current_rent_monthly: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    net_monthly_income: Decimal = Field(default=Decimal("3000"), gt=Decimal("0"))


class OffPlanMilestone(BaseModel):
    """Single financial milestone in an off-plan purchase."""

    phase: str
    label: str
    base_amount: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    notes: str = ""


class OffPlanResult(BaseModel):
    """Full off-plan payment schedule, progress and liquidity check."""

    price: Decimal
    tax_name: str
    tax_rate_pct: Decimal
    ajd_amount: Decimal
    formal_expenses: Decimal
    milestones: list[OffPlanMilestone]
    periodic_installment_with_tax: Decimal
    periodic_installment_count: int
    total_pre_deed_cash_needed: Decimal
    paid_so_far: Decimal
    remaining_until_deed: Decimal
    pending_mortgage_capital: Decimal
    deed_day_cash_needed: Decimal
    monthly_cash_effort_during_build: Decimal
    effort_ratio_during_build_pct: Decimal
    liquidity_alert: str | None = None


# ---------------------------------------------------------------------------
# 2. Mortgage Simulation, Bonifications, Real TAE & 2-Offer Comparison
# ---------------------------------------------------------------------------


class VinculacionItem(BaseModel):
    """Bank linked product (bonificación) reducing TIN in exchange for annual cost."""

    name: str = Field(min_length=1, max_length=80)
    tin_reduction_bps: Decimal = Field(ge=Decimal("0"), le=Decimal("200"))
    annual_cost_bank: Decimal = Field(ge=Decimal("0"), le=Decimal("20000"))
    annual_cost_market: Decimal = Field(default=Decimal("0"), ge=Decimal("0"), le=Decimal("20000"))


class VinculacionVerdict(BaseModel):
    """Per-vinculación net savings evaluation."""

    name: str
    tin_reduction_bps: Decimal
    annual_extra_cost: Decimal
    annual_interest_saving_approx: Decimal
    net_annual_benefit: Decimal
    worth_it: bool


class MortgageSimRequest(BaseModel):
    """Input for French-system mortgage simulation (Fixed / Variable / Mixed)."""

    property_price: Decimal = Field(gt=Decimal("0"), le=Decimal("50000000"))
    loan_amount: Decimal | None = Field(default=None, gt=Decimal("0"))
    ltv_pct: Decimal = Field(default=Decimal("80"), ge=Decimal("1"), le=Decimal("100"))
    term_years: int = Field(default=30, ge=1, le=40)
    modality: Literal["fija", "variable", "mixta"] = "fija"
    tin_base_pct: Decimal = Field(default=Decimal("2.85"), ge=Decimal("0"), le=Decimal("20"))
    euribor_pct: Decimal = Field(default=Decimal("2.45"), ge=Decimal("-2"), le=Decimal("15"))
    spread_pct: Decimal = Field(default=Decimal("0.65"), ge=Decimal("0"), le=Decimal("10"))
    initial_fixed_months: int = Field(default=0, ge=0, le=24)
    mixed_fixed_years: int = Field(default=10, ge=0, le=30)
    opening_fee_pct: Decimal = Field(default=Decimal("0"), ge=Decimal("0"), le=Decimal("5"))
    appraisal_cost: Decimal = Field(default=Decimal("350"), ge=Decimal("0"))
    gestoria_cost: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    vinculaciones: list[VinculacionItem] = Field(default_factory=list)
    net_monthly_income: Decimal = Field(default=Decimal("3000"), gt=Decimal("0"))
    include_schedule: bool = False


class AmortizationRow(BaseModel):
    """One month in the French amortization table."""

    month: int
    tin_applied_pct: Decimal
    payment: Decimal
    interest: Decimal
    principal: Decimal
    remaining_balance: Decimal


class MortgageSimResult(BaseModel):
    """Complete mortgage simulation result with real TAE and vinculación verdicts."""

    loan_amount: Decimal
    property_price: Decimal
    ltv_pct: Decimal
    ltv_warning: str | None = None
    modality: Literal["fija", "variable", "mixta"]
    term_months: int
    tin_unbonified_pct: Decimal
    tin_bonified_pct: Decimal
    monthly_payment_initial: Decimal
    monthly_payment_after_switch: Decimal
    monthly_payment_unbonified: Decimal
    total_interest: Decimal
    total_vinculaciones_cost: Decimal
    total_upfront_fees: Decimal
    total_cost_real: Decimal
    tae_real_pct: Decimal
    effort_ratio_pct: Decimal
    effort_semaforo: Literal["verde", "ambar", "rojo"]
    vinculaciones_verdicts: list[VinculacionVerdict]
    schedule: list[AmortizationRow] = Field(default_factory=list)


class MortgageCompareRequest(BaseModel):
    """Compare two mortgage offers over their full lifetime."""

    offer_a_name: str = "Oferta A"
    offer_a: MortgageSimRequest
    offer_b_name: str = "Oferta B"
    offer_b: MortgageSimRequest


class MortgageCompareResult(BaseModel):
    """Head-to-head comparison of two mortgage offers."""

    offer_a_name: str
    offer_b_name: str
    result_a: MortgageSimResult
    result_b: MortgageSimResult
    winner: Literal["A", "B", "empate"]
    total_cost_difference: Decimal
    monthly_payment_difference: Decimal
    summary: str


# ---------------------------------------------------------------------------
# 3. FEIN PDF Parser (Zero-PII in RAM)
# ---------------------------------------------------------------------------


class FeinParsedOffer(BaseModel):
    """Extracted mortgage terms from a digital FEIN/FIPRE PDF."""

    status: Literal["parsed", "needs_review"]
    bank_detected: str = "Desconocido"
    modality: Literal["fija", "variable", "mixta"] = "fija"
    loan_amount: Decimal | None = None
    term_years: int | None = None
    tin_pct: Decimal | None = None
    spread_pct: Decimal | None = None
    tae_pct: Decimal | None = None
    opening_fee_pct: Decimal | None = None
    confidence: Decimal = Field(default=Decimal("0"))
    extraction_level: Literal["level1_deterministic", "level2_gemini_zero_pii", "level3_review"]
    fields_needing_review: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# 4. Active Mortgage, Early Amortization, Subrogation & Euribor Stress
# ---------------------------------------------------------------------------


class ActiveMortgageInput(BaseModel):
    """User's active mortgage configuration for the Control Center."""

    label: str = Field(default="Mi Hipoteca", min_length=1, max_length=100)
    signing_date: date
    initial_capital: Decimal = Field(gt=Decimal("0"), le=Decimal("50000000"))
    term_months: int = Field(ge=12, le=480)
    modality: Literal["fija", "variable", "mixta"] = "fija"
    tin_annual: Decimal = Field(ge=Decimal("0"), le=Decimal("20"))
    spread: Decimal = Field(default=Decimal("0.65"), ge=Decimal("0"), le=Decimal("10"))
    fixed_years: int = Field(default=0, ge=0, le=30)
    review_frequency_months: int = Field(default=12, ge=6, le=12)
    next_review_date: date | None = None
    net_monthly_income: Decimal = Field(default=Decimal("3000"), gt=Decimal("0"))
    is_pre_2013: bool = False
    pre_2013_holders: int = Field(default=1, ge=1, le=2)
    extra_amortized_ytd: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    bank_name: str = Field(default="", max_length=80)


class ActiveMortgageSnapshot(BaseModel):
    """Automatic month-by-month live status of an active mortgage."""

    mortgage_id: str | None = None
    label: str
    bank_name: str
    modality: Literal["fija", "variable", "mixta"]
    initial_capital: Decimal
    current_balance: Decimal
    principal_paid: Decimal
    interest_paid_to_date: Decimal
    remaining_interest_projected: Decimal
    current_monthly_payment: Decimal
    months_elapsed: int
    months_remaining: int
    progress_pct: Decimal
    current_tin_pct: Decimal
    effort_ratio_pct: Decimal
    effort_semaforo: Literal["verde", "ambar", "rojo"]
    as_of_date: date


class EarlyAmortizationRequest(BaseModel):
    """Input for early repayment simulation: Reduce Term vs Reduce Payment."""

    remaining_capital: Decimal = Field(gt=Decimal("0"))
    remaining_months: int = Field(ge=2, le=480)
    tin_annual_pct: Decimal = Field(ge=Decimal("0"), le=Decimal("20"))
    modality: Literal["fija", "variable", "mixta"] = "fija"
    years_since_signing: int = Field(default=2, ge=0, le=40)
    variable_lcci_option: Literal["3y_025", "5y_015"] = "3y_025"
    amortization_amount: Decimal = Field(gt=Decimal("0"))
    is_recurring_annual: bool = False
    is_pre_2013: bool = False
    pre_2013_holders: int = Field(default=1, ge=1, le=2)
    already_paid_this_year: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    expected_investment_return_pct: Decimal = Field(
        default=Decimal("5.0"),
        ge=Decimal("0"),
        le=Decimal("30"),
    )


class EarlyAmortizationOption(BaseModel):
    """Outcome of either reducing term or reducing payment."""

    strategy: Literal["reducir_plazo", "reducir_cuota"]
    new_monthly_payment: Decimal
    new_remaining_months: int
    months_saved: int
    interest_saved: Decimal
    lcci_commission_paid: Decimal
    net_savings: Decimal


class AmortizeVsInvestResult(BaseModel):
    """Comparison of early mortgage repayment vs investing in Spain."""

    mortgage_tin_pct: Decimal
    gross_investment_return_pct: Decimal
    savings_irpf_effective_pct: Decimal
    net_investment_return_pct: Decimal
    recommendation: Literal["amortizar", "invertir", "indiferente"]
    spread_pct: Decimal


class EarlyAmortizationResult(BaseModel):
    """Complete early amortization comparison + pre-2013 fiscal optimization."""

    current_monthly_payment: Decimal
    lcci_max_commission_pct: Decimal
    lcci_commission_amount: Decimal
    reduce_term: EarlyAmortizationOption
    reduce_payment: EarlyAmortizationOption
    recommended_strategy: Literal["reducir_plazo", "reducir_cuota"]
    pre_2013_optimal_extra_amount: Decimal
    pre_2013_tax_deduction_eur: Decimal
    amortize_vs_invest: AmortizeVsInvestResult


class SubrogationRequest(BaseModel):
    """Input for subrogation / bank switch profitability."""

    remaining_capital: Decimal = Field(gt=Decimal("0"))
    remaining_months: int = Field(ge=6, le=480)
    current_tin_pct: Decimal = Field(ge=Decimal("0"), le=Decimal("20"))
    current_modality: Literal["fija", "variable", "mixta"] = "fija"
    years_since_signing: int = Field(default=3, ge=0, le=40)
    new_tin_pct: Decimal = Field(ge=Decimal("0"), le=Decimal("20"))
    appraisal_cost: Decimal = Field(default=Decimal("350"), ge=Decimal("0"))
    registry_and_other_costs: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    new_opening_fee_pct: Decimal = Field(default=Decimal("0"), ge=Decimal("0"), le=Decimal("5"))


class SubrogationResult(BaseModel):
    """Subrogation cost vs savings with exact break-even month."""

    current_monthly_payment: Decimal
    new_monthly_payment: Decimal
    monthly_saving: Decimal
    lcci_commission: Decimal
    total_switch_cost: Decimal
    total_gross_interest_saving: Decimal
    total_net_saving: Decimal
    break_even_months: int | None
    is_profitable: bool
    verdict: str


class EuriborStressRequest(BaseModel):
    """Input for Euribor stress test and BdE effort traffic light."""

    remaining_capital: Decimal = Field(gt=Decimal("0"))
    remaining_months: int = Field(ge=12, le=480)
    spread_pct: Decimal = Field(default=Decimal("0.65"), ge=Decimal("0"), le=Decimal("10"))
    net_monthly_income: Decimal = Field(gt=Decimal("0"))
    euribor_scenarios: list[Decimal] = Field(
        default_factory=lambda: [
            Decimal("1.50"),
            Decimal("2.00"),
            Decimal("3.00"),
            Decimal("4.00"),
            Decimal("5.00"),
        ],
    )


class EuriborStressPoint(BaseModel):
    """Single scenario point in the Euribor stress test."""

    euribor_pct: Decimal
    tin_pct: Decimal
    monthly_payment: Decimal
    annual_cost: Decimal
    effort_ratio_pct: Decimal
    semaforo: Literal["verde", "ambar", "rojo"]


class EuriborStressResult(BaseModel):
    """Full Euribor stress test table."""

    remaining_capital: Decimal
    remaining_months: int
    spread_pct: Decimal
    net_monthly_income: Decimal
    scenarios: list[EuriborStressPoint]


# ---------------------------------------------------------------------------
# 5. Proactive AI Monitor Alerts
# ---------------------------------------------------------------------------


class MonitorAlertOut(BaseModel):
    """Actionable alert emitted by the proactive mortgage monitor."""

    id: str | None = None
    alert_type: Literal["amortizacion_oportunidad", "subrogacion_rentable", "riesgo_subida_cuota"]
    severity: Literal["info", "warning", "critical"]
    title_es: str
    title_en: str
    summary_es: str
    summary_en: str
    metrics: dict[str, str] = Field(default_factory=dict)
    ai_explained: bool = False
    dismissed: bool = False


class MonitorEvaluationResult(BaseModel):
    """Complete proactive monitor output for an active mortgage."""

    reference_euribor_pct: Decimal
    market_fixed_tin_pct: Decimal
    snapshot: ActiveMortgageSnapshot
    alerts: list[MonitorAlertOut]


# ---------------------------------------------------------------------------
# 6. Satellite Calculators (LAU/IRAV, Buy vs Rent, Investor Yield)
# ---------------------------------------------------------------------------


class RentalUpdateRequest(BaseModel):
    """Input for Spanish LAU annual rent update (IRAV / IPC / custom)."""

    current_rent: Decimal = Field(gt=Decimal("0"))
    contract_date: date
    index_type: Literal["irav", "ipc", "personalizado"] = "irav"
    index_rate_pct: Decimal = Field(default=Decimal("2.20"), ge=Decimal("-10"), le=Decimal("25"))
    deposit_months: Literal[1, 2] = 1


class RentalUpdateResult(BaseModel):
    """LAU rent update result with legal notice and deposit details."""

    current_rent: Decimal
    applied_index: str
    applied_rate_pct: Decimal
    monthly_increase: Decimal
    new_monthly_rent: Decimal
    annual_increase: Decimal
    legal_notice_months: int
    legal_deposit_amount: Decimal
    lau_note: str


class BuyVsRentRequest(BaseModel):
    """Input for 10/20/30-year Buy vs Rent & Invest Down Payment comparison."""

    property_price: Decimal = Field(gt=Decimal("0"))
    ccaa: str = "Madrid"
    property_type: Literal["segunda_mano", "obra_nueva"] = "segunda_mano"
    ltv_pct: Decimal = Field(default=Decimal("80"), ge=Decimal("10"), le=Decimal("100"))
    mortgage_tin_pct: Decimal = Field(default=Decimal("2.75"), ge=Decimal("0"), le=Decimal("15"))
    mortgage_term_years: int = Field(default=30, ge=5, le=40)
    monthly_rent: Decimal = Field(gt=Decimal("0"))
    rent_annual_growth_pct: Decimal = Field(
        default=Decimal("2.5"),
        ge=Decimal("0"),
        le=Decimal("10"),
    )
    property_appreciation_pct: Decimal = Field(
        default=Decimal("2.5"),
        ge=Decimal("-5"),
        le=Decimal("12"),
    )
    investment_return_pct: Decimal = Field(
        default=Decimal("6.0"),
        ge=Decimal("0"),
        le=Decimal("20"),
    )
    annual_owner_costs_pct: Decimal = Field(
        default=Decimal("1.0"),
        ge=Decimal("0"),
        le=Decimal("5"),
    )
    horizon_years: Literal[10, 20, 30] = 20


class BuyVsRentYearPoint(BaseModel):
    """Net worth snapshot at year Y for Buy vs Rent."""

    year: int
    buy_net_worth: Decimal
    rent_invest_net_worth: Decimal
    difference_buy_minus_rent: Decimal


class BuyVsRentResult(BaseModel):
    """Full Buy vs Rent comparison over the chosen horizon."""

    horizon_years: int
    initial_cash_required_to_buy: Decimal
    buy_final_net_worth: Decimal
    rent_invest_final_net_worth: Decimal
    winner: Literal["comprar", "alquilar", "empate"]
    net_worth_advantage: Decimal
    break_even_year: int | None
    yearly_series: list[BuyVsRentYearPoint]


class InvestorYieldRequest(BaseModel):
    """Input for Spanish rental property investment calculator (Art. 23 LIRPF)."""

    purchase_price: Decimal = Field(gt=Decimal("0"))
    ccaa: str = "Madrid"
    property_type: Literal["segunda_mano", "obra_nueva"] = "segunda_mano"
    renovation_and_furniture: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    use_mortgage: bool = True
    ltv_pct: Decimal = Field(default=Decimal("70"), ge=Decimal("0"), le=Decimal("100"))
    mortgage_tin_pct: Decimal = Field(default=Decimal("3.0"), ge=Decimal("0"), le=Decimal("15"))
    mortgage_term_years: int = Field(default=25, ge=5, le=40)
    monthly_rent: Decimal = Field(gt=Decimal("0"))
    vacancy_pct: Decimal = Field(default=Decimal("5"), ge=Decimal("0"), le=Decimal("50"))
    annual_ibi: Decimal = Field(default=Decimal("450"), ge=Decimal("0"))
    annual_community: Decimal = Field(default=Decimal("720"), ge=Decimal("0"))
    annual_insurance: Decimal = Field(default=Decimal("300"), ge=Decimal("0"))
    annual_maintenance: Decimal = Field(default=Decimal("500"), ge=Decimal("0"))
    building_value_pct: Decimal = Field(default=Decimal("70"), ge=Decimal("10"), le=Decimal("95"))
    irpf_reduction_pct: Literal[0, 50, 60, 70, 90] = 50
    marginal_irpf_pct: Decimal = Field(default=Decimal("30"), ge=Decimal("19"), le=Decimal("54"))


class InvestorYieldResult(BaseModel):
    """Gross/net yield, cash-flow, ROCE, PER and Spanish IRPF Art. 23 impact."""

    total_investment: Decimal
    own_capital_invested: Decimal
    annual_gross_rent: Decimal
    annual_effective_rent: Decimal
    annual_operating_expenses: Decimal
    annual_mortgage_payment: Decimal
    annual_mortgage_interest_yr1: Decimal
    annual_depreciation_3pct: Decimal
    irpf_net_yield_before_reduction: Decimal
    irpf_reduction_pct: int
    irpf_taxable_base: Decimal
    irpf_annual_tax: Decimal
    gross_yield_pct: Decimal
    net_yield_pct: Decimal
    monthly_cashflow_before_tax: Decimal
    monthly_cashflow_after_tax: Decimal
    roce_cash_on_cash_pct: Decimal
    per_years: Decimal


# ---------------------------------------------------------------------------
# 7. Auth, Scenarios & GDPR
# ---------------------------------------------------------------------------


class SendVerificationCodeRequest(BaseModel):
    """Request a 6-digit email verification code before account creation."""

    email: EmailStr
    preferred_lang: Literal["es", "en"] = "es"
    website: str = Field(default="", max_length=200)
    cf_turnstile_token: str = Field(default="", max_length=2048)


class RegisterRequest(BaseModel):
    """User registration payload with mandatory GDPR privacy consent."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=120)
    preferred_lang: Literal["es", "en"] = "es"
    privacy_accepted: bool
    verification_code: str = Field(default="", max_length=12)
    website: str = Field(default="", max_length=200)
    cf_turnstile_token: str = Field(default="", max_length=2048)


class LoginRequest(BaseModel):
    """Email + password (+ optional 6-digit 2FA TOTP) login payload."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    totp_code: str = Field(default="", max_length=12)


class UserProfileOut(BaseModel):
    """Safe public user profile."""

    id: str
    email: str
    full_name: str
    preferred_lang: str
    privacy_accepted: bool
    google_oauth_enabled: bool = False
    is_admin: bool = False
    totp_enabled: bool = False


class AdminEuriborUpdate(BaseModel):
    """Admin payload to update live reference Euribor 12M."""

    euribor_pct: Decimal = Field(ge=Decimal("-2"), le=Decimal("15"))


# ---------------------------------------------------------------------------
# 8. Official Macro Rates (BCE / INE) & AI Bank Negotiator (Zero-PII)
# ---------------------------------------------------------------------------


class RateHistoryPoint(BaseModel):
    """One monthly historical point for Euribor 12M."""

    period: str
    value_pct: Decimal


class MacroRateItem(BaseModel):
    """Single macro reference rate record."""

    rate_key: str
    value_pct: Decimal
    period_label: str
    source: str
    updated_at: str


class MacroRatesSnapshot(BaseModel):
    """Live official macro rates + 24-month Euribor history."""

    euribor_12m: MacroRateItem
    irav: MacroRateItem
    ipc: MacroRateItem
    euribor_history: list[RateHistoryPoint] = Field(default_factory=list)


class NegotiationRequest(BaseModel):
    """Input for FEIN Offer Audit + Zero-PII Bank Negotiation Email."""

    bank_name: str = Field(default="tu entidad", max_length=80)
    offer: MortgageSimRequest
    competitor_tin_pct: Decimal | None = Field(default=None, ge=Decimal("0"), le=Decimal("20"))
    competitor_name: str = Field(default="otra entidad", max_length=80)
    lang: Literal["es", "en"] = "es"


class NegotiationFinding(BaseModel):
    """Deterministic financial leverage point found in the offer."""

    category: Literal["vinculacion", "comision_apertura", "tipo_interes", "tae_gap"]
    severity: Literal["high", "medium", "info"]
    title: str
    impact_eur: Decimal
    detail: str


class NegotiationResult(BaseModel):
    """FEIN Audit findings + ready-to-send bank negotiation email."""

    bank_name: str
    tin_bonified_pct: Decimal
    tae_real_pct: Decimal
    monthly_payment: Decimal
    total_negotiable_saving_eur: Decimal
    findings: list[NegotiationFinding]
    email_subject: str
    email_body: str
    ai_generated: bool = False
    cached: bool = False


class SavedScenarioCreate(BaseModel):
    """Create a saved simulation scenario."""

    name: str = Field(min_length=1, max_length=120)
    scenario_type: str = Field(min_length=1, max_length=40)
    payload: dict[str, object]
    result: dict[str, object]


class SavedScenarioOut(BaseModel):
    """Returned saved scenario."""

    id: str
    name: str
    scenario_type: str
    payload: dict[str, object]
    result: dict[str, object]
    created_at: str


class UpdateProfileRequest(BaseModel):
    """Update authenticated user profile preferences."""

    full_name: str = Field(default="", max_length=120)
    preferred_lang: Literal["es", "en"] = "es"


class ChangePasswordRequest(BaseModel):
    """Change authenticated user password."""

    current_password: str = Field(default="", max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class ForgotPasswordRequest(BaseModel):
    """Request a 6-digit password reset OTP via email."""

    email: EmailStr
    preferred_lang: Literal["es", "en"] = "es"
    website: str = Field(default="", max_length=200)
    cf_turnstile_token: str = Field(default="", max_length=2048)


class ResetPasswordRequest(BaseModel):
    """Reset password using a 6-digit email OTP."""

    email: EmailStr
    reset_code: str = Field(min_length=6, max_length=12)
    new_password: str = Field(min_length=8, max_length=128)


class TotpCodeRequest(BaseModel):
    """6-digit TOTP verification code for enabling or disabling 2FA."""

    code: str = Field(min_length=6, max_length=12)
