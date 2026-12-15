"""Tests for pure-Decimal Spanish mortgage, 19 CCAA tax & satellite calculator engine."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from src.models import (
    ActiveMortgageInput,
    BuyVsRentRequest,
    EarlyAmortizationRequest,
    EuriborStressRequest,
    InvestorYieldRequest,
    MortgageCompareRequest,
    MortgageSimRequest,
    OffPlanRequest,
    PrePurchaseRequest,
    RentalUpdateRequest,
    SubrogationRequest,
    VinculacionItem,
)
from src.mortgage import (
    CCAA_CATALOG,
    calculate_active_mortgage_snapshot,
    calculate_buy_vs_rent,
    calculate_early_amortization,
    calculate_euribor_stress,
    calculate_investor_yield,
    calculate_off_plan,
    calculate_pre_purchase,
    calculate_rental_update,
    calculate_savings_irpf_tax,
    calculate_subrogation,
    compare_mortgages,
    french_monthly_payment,
    lcci_max_commission_pct,
    list_ccaa_catalog,
    simulate_mortgage,
)


def test_all_19_ccaa_pre_purchase_second_hand_and_new_build() -> None:
    assert len(CCAA_CATALOG) == 19
    assert len(list_ccaa_catalog()) == 19

    for rule in CCAA_CATALOG:
        res_2m = calculate_pre_purchase(
            PrePurchaseRequest(
                price=Decimal("250000"),
                ccaa=rule.name,
                property_type="segunda_mano",
                ltv_pct=Decimal("80"),
            ),
        )
        assert isinstance(res_2m.total_initial_savings_needed, Decimal)
        assert res_2m.main_tax_name == "ITP"
        assert res_2m.down_payment == Decimal("50000.00")
        assert res_2m.total_initial_savings_needed > Decimal("50000.00")

        res_on = calculate_pre_purchase(
            PrePurchaseRequest(
                price=Decimal("250000"),
                ccaa=rule.slug,
                property_type="obra_nueva",
                ltv_pct=Decimal("80"),
            ),
        )
        assert res_on.main_tax_name in ("IVA", "IGIC", "IPSI")
        assert res_on.ajd_amount >= Decimal("0.00")


def test_pre_purchase_reduced_itp_vpo_ceuta_and_ltv_warning() -> None:
    madrid_young = calculate_pre_purchase(
        PrePurchaseRequest(
            price=Decimal("220000"),
            ccaa="Madrid",
            property_type="segunda_mano",
            ltv_pct=Decimal("95"),
            is_young_buyer=True,
        ),
    )
    assert madrid_young.reduced_tax_applied is True
    assert madrid_young.main_tax_rate_pct == Decimal("5.40")
    assert madrid_young.ltv_warning is not None

    ceuta = calculate_pre_purchase(
        PrePurchaseRequest(
            price=Decimal("200000"),
            ccaa="Ceuta",
            property_type="segunda_mano",
            ltv_pct=Decimal("100"),
        ),
    )
    assert ceuta.main_tax_rate_pct == Decimal("3.00")  # 50% bonus over 6%
    assert ceuta.ltv_warning is not None and "ICO" in ceuta.ltv_warning

    canarias_vpo = calculate_pre_purchase(
        PrePurchaseRequest(
            price=Decimal("180000"),
            ccaa="Canarias",
            property_type="obra_nueva",
            is_vpo_special=True,
            is_large_family=True,
        ),
    )
    assert canarias_vpo.main_tax_name == "IGIC"
    assert canarias_vpo.main_tax_rate_pct == Decimal("3.00")
    assert canarias_vpo.ajd_rate_pct == Decimal("0.40")

    with pytest.raises(ValueError, match="CCAA no reconocida"):
        calculate_pre_purchase(PrePurchaseRequest(price=Decimal("200000"), ccaa="Narnia"))


def test_off_plan_milestones_and_liquidity_alert() -> None:
    res = calculate_off_plan(
        OffPlanRequest(
            price=Decimal("280000"),
            ccaa="Madrid",
            reservation_amount=Decimal("3000"),
            contract_pct=Decimal("10"),
            construction_pct=Decimal("10"),
            construction_months=24,
            payment_frequency="mensual",
            months_already_paid=6,
            current_rent_monthly=Decimal("950"),
            net_monthly_income=Decimal("3000"),
        ),
    )
    assert len(res.milestones) == 4
    assert res.pending_mortgage_capital == Decimal("224000.00")
    assert res.paid_so_far > Decimal("0")
    assert res.remaining_until_deed > Decimal("0")
    assert res.liquidity_alert is not None

    quarterly = calculate_off_plan(
        OffPlanRequest(
            price=Decimal("200000"),
            ccaa="Canarias",
            construction_months=18,
            payment_frequency="trimestral",
            current_rent_monthly=Decimal("0"),
            net_monthly_income=Decimal("5000"),
        ),
    )
    assert quarterly.tax_name == "IGIC"
    assert quarterly.periodic_installment_count == 6
    assert quarterly.liquidity_alert is None


def test_french_payment_real_tae_and_vinculaciones() -> None:
    payment = french_monthly_payment(Decimal("200000"), Decimal("3.00"), 360)
    assert payment == Decimal("843.21")

    sim = simulate_mortgage(
        MortgageSimRequest(
            property_price=Decimal("250000"),
            ltv_pct=Decimal("80"),
            term_years=30,
            modality="fija",
            tin_base_pct=Decimal("3.20"),
            opening_fee_pct=Decimal("0.50"),
            appraisal_cost=Decimal("350"),
            vinculaciones=[
                VinculacionItem(
                    name="Nómina",
                    tin_reduction_bps=Decimal("30"),
                    annual_cost_bank=Decimal("0"),
                    annual_cost_market=Decimal("0"),
                ),
                VinculacionItem(
                    name="Seguro de vida caro",
                    tin_reduction_bps=Decimal("10"),
                    annual_cost_bank=Decimal("900"),
                    annual_cost_market=Decimal("250"),
                ),
            ],
            net_monthly_income=Decimal("3200"),
            include_schedule=True,
        ),
    )
    assert sim.tin_bonified_pct == Decimal("2.80")
    assert sim.tae_real_pct > sim.tin_bonified_pct
    assert len(sim.schedule) == 360
    assert sim.schedule[-1].remaining_balance == Decimal("0.00")
    assert sim.vinculaciones_verdicts[0].worth_it is True
    assert sim.vinculaciones_verdicts[1].worth_it is False


def test_mortgage_comparison_variable_and_mixed() -> None:
    cmp_res = compare_mortgages(
        MortgageCompareRequest(
            offer_a_name="Fija 2,65%",
            offer_a=MortgageSimRequest(
                property_price=Decimal("280000"),
                ltv_pct=Decimal("80"),
                term_years=30,
                modality="fija",
                tin_base_pct=Decimal("2.65"),
            ),
            offer_b_name="Mixta 2,10% + E+0,65%",
            offer_b=MortgageSimRequest(
                property_price=Decimal("280000"),
                ltv_pct=Decimal("80"),
                term_years=30,
                modality="mixta",
                tin_base_pct=Decimal("2.10"),
                euribor_pct=Decimal("2.45"),
                spread_pct=Decimal("0.65"),
                mixed_fixed_years=10,
            ),
        ),
    )
    assert cmp_res.winner in ("A", "B")
    assert cmp_res.total_cost_difference > Decimal("0")

    var_sim = simulate_mortgage(
        MortgageSimRequest(
            property_price=Decimal("200000"),
            ltv_pct=Decimal("80"),
            term_years=25,
            modality="variable",
            tin_base_pct=Decimal("2.00"),
            euribor_pct=Decimal("2.50"),
            spread_pct=Decimal("0.60"),
            initial_fixed_months=12,
        ),
    )
    assert var_sim.monthly_payment_after_switch > var_sim.monthly_payment_initial


def test_lcci_caps_early_amortization_pre2013_and_savings_irpf() -> None:
    assert lcci_max_commission_pct("fija", 5) == Decimal("2.00")
    assert lcci_max_commission_pct("fija", 12) == Decimal("1.50")
    assert lcci_max_commission_pct("variable", 2, "3y_025") == Decimal("0.25")
    assert lcci_max_commission_pct("variable", 4, "3y_025") == Decimal("0")
    assert lcci_max_commission_pct("variable", 4, "5y_015") == Decimal("0.15")
    assert lcci_max_commission_pct("variable", 6, "5y_015") == Decimal("0")

    # Progressive savings IRPF: 6,000 * 19% = 1,140
    assert calculate_savings_irpf_tax(Decimal("6000")) == Decimal("1140.00")
    # 50,000 = 1,140 + 44,000 * 21% (9,240) = 10,380
    assert calculate_savings_irpf_tax(Decimal("50000")) == Decimal("10380.00")

    res = calculate_early_amortization(
        EarlyAmortizationRequest(
            remaining_capital=Decimal("180000"),
            remaining_months=240,
            tin_annual_pct=Decimal("3.00"),
            modality="fija",
            years_since_signing=4,
            amortization_amount=Decimal("10000"),
            is_pre_2013=True,
            pre_2013_holders=1,
            already_paid_this_year=Decimal("5000"),
            expected_investment_return_pct=Decimal("5.50"),
        ),
    )
    assert res.reduce_term.net_savings > res.reduce_payment.net_savings
    assert res.reduce_term.months_saved > 0
    assert res.pre_2013_optimal_extra_amount == Decimal("4040.00")
    assert res.pre_2013_tax_deduction_eur == Decimal("1356.00")
    assert res.amortize_vs_invest.recommendation == "invertir"


def test_subrogation_euribor_stress_and_active_snapshot() -> None:
    sub = calculate_subrogation(
        SubrogationRequest(
            remaining_capital=Decimal("200000"),
            remaining_months=300,
            current_tin_pct=Decimal("3.80"),
            current_modality="variable",
            years_since_signing=5,
            new_tin_pct=Decimal("2.40"),
            appraisal_cost=Decimal("350"),
        ),
    )
    assert sub.is_profitable is True
    assert sub.break_even_months is not None and sub.break_even_months < 12

    stress = calculate_euribor_stress(
        EuriborStressRequest(
            remaining_capital=Decimal("200000"),
            remaining_months=300,
            spread_pct=Decimal("0.70"),
            net_monthly_income=Decimal("2800"),
        ),
    )
    assert len(stress.scenarios) == 5
    assert stress.scenarios[0].semaforo in ("verde", "ambar")
    assert stress.scenarios[-1].semaforo == "rojo"

    snap = calculate_active_mortgage_snapshot(
        ActiveMortgageInput(
            label="Casa",
            signing_date=date(2022, 1, 15),
            initial_capital=Decimal("200000"),
            term_months=360,
            modality="fija",
            tin_annual=Decimal("2.50"),
            net_monthly_income=Decimal("3500"),
        ),
        as_of=date(2025, 1, 15),
    )
    assert snap.months_elapsed == 36
    assert snap.current_balance < Decimal("200000")
    assert snap.progress_pct > Decimal("0")


def test_satellite_calculators_irav_buy_vs_rent_and_investor_yield() -> None:
    irav = calculate_rental_update(
        RentalUpdateRequest(
            current_rent=Decimal("1000"),
            contract_date=date(2024, 1, 10),
            index_type="irav",
            index_rate_pct=Decimal("2.20"),
            deposit_months=1,
        ),
    )
    assert irav.new_monthly_rent == Decimal("1022.00")
    assert irav.legal_notice_months == 1
    assert irav.legal_deposit_amount == Decimal("1000.00")

    bvr = calculate_buy_vs_rent(
        BuyVsRentRequest(
            property_price=Decimal("260000"),
            ccaa="Madrid",
            monthly_rent=Decimal("1100"),
            horizon_years=20,
        ),
    )
    assert len(bvr.yearly_series) == 20
    assert bvr.winner in ("comprar", "alquilar", "empate")

    inv_50 = calculate_investor_yield(
        InvestorYieldRequest(
            purchase_price=Decimal("180000"),
            ccaa="Madrid",
            monthly_rent=Decimal("950"),
            irpf_reduction_pct=50,
            marginal_irpf_pct=Decimal("30"),
        ),
    )
    inv_90 = calculate_investor_yield(
        InvestorYieldRequest(
            purchase_price=Decimal("180000"),
            ccaa="Madrid",
            monthly_rent=Decimal("950"),
            irpf_reduction_pct=90,
            marginal_irpf_pct=Decimal("30"),
        ),
    )
    assert inv_50.gross_yield_pct > Decimal("0")
    assert inv_50.annual_depreciation_3pct > Decimal("0")
    assert inv_90.irpf_annual_tax <= inv_50.irpf_annual_tax
