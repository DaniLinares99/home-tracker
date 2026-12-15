"""PDF (fpdf2) and Excel (.xlsx via openpyxl) report generators for HomeTracker."""

from __future__ import annotations

import io

from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from src.models import MortgageSimResult, PrePurchaseResult


def _pdf_safe(text: str) -> str:
    """Convert Unicode characters outside Latin-1 (e.g. €, —, ≥) for built-in PDF fonts."""
    replacements = {
        "€": "EUR",
        "\u2014": "-",
        "\u2013": "-",
        "≥": ">=",
        "≤": "<=",
        "·": "-",
        "«": '"',
        "»": '"',
        "\u202f": " ",
        "\u00a0": " ",
    }
    out = text
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return out.encode("latin-1", "replace").decode("latin-1")


def generate_mortgage_pdf(
    sim: MortgageSimResult,
    pre_purchase: PrePurchaseResult | None = None,
    title: str = "Informe Hipotecario HomeTracker",
) -> bytes:
    """Build a complete FinTech-styled PDF summary + annual amortization overview."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header banner
    pdf.set_fill_color(11, 17, 32)
    pdf.set_text_color(248, 250, 252)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 14, _pdf_safe(f"  {title}"), new_x="LMARGIN", new_y="NEXT", fill=True)

    pdf.set_text_color(16, 185, 129)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(
        0,
        7,
        _pdf_safe("Tracker FinTech Suite (Spain) · Calculo exacto en Decimal · Uso informativo"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(3)

    # Core KPIs
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, _pdf_safe("1. Resumen de la Hipoteca"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)

    kpis = [
        ("Precio vivienda", f"{sim.property_price:,.2f} EUR"),
        ("Importe hipoteca (LTV)", f"{sim.loan_amount:,.2f} EUR ({sim.ltv_pct} %)"),
        ("Modalidad y plazo", f"{sim.modality.capitalize()} · {sim.term_months} meses"),
        (
            "TIN bonificado / sin bonificar",
            f"{sim.tin_bonified_pct} % / {sim.tin_unbonified_pct} %",
        ),
        ("TAE efectiva real", f"{sim.tae_real_pct} %"),
        ("Cuota mensual inicial", f"{sim.monthly_payment_initial:,.2f} EUR/mes"),
        ("Cuota tras cambio tramo", f"{sim.monthly_payment_after_switch:,.2f} EUR/mes"),
        ("Total intereses", f"{sim.total_interest:,.2f} EUR"),
        ("Coste vinculaciones", f"{sim.total_vinculaciones_cost:,.2f} EUR"),
        ("Coste total real", f"{sim.total_cost_real:,.2f} EUR"),
        (
            "Ratio de esfuerzo (BdE)",
            f"{sim.effort_ratio_pct} % (Semaforo: {sim.effort_semaforo.upper()})",
        ),
    ]
    for label, val in kpis:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(75, 6.5, _pdf_safe(label), border=0)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 6.5, _pdf_safe(val), new_x="LMARGIN", new_y="NEXT")

    if pre_purchase is not None:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(
            0,
            8,
            _pdf_safe(f"2. Impuestos y Gastos de Compra ({pre_purchase.ccaa})"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.set_font("Helvetica", "", 10)
        tax_rows = [
            (
                f"{pre_purchase.main_tax_name} ({pre_purchase.main_tax_rate_pct} %)",
                f"{pre_purchase.main_tax_amount:,.2f} EUR",
            ),
            (f"AJD ({pre_purchase.ajd_rate_pct} %)", f"{pre_purchase.ajd_amount:,.2f} EUR"),
            (
                "Notaria + Registro",
                f"{pre_purchase.notary_cost + pre_purchase.registry_cost:,.2f} EUR",
            ),
            (
                "Gestoria + Tasacion + Agencia",
                f"{pre_purchase.gestoria_cost + pre_purchase.appraisal_cost + pre_purchase.agency_fee:,.2f} EUR",  # noqa: E501
            ),
            (
                "Ahorro inicial total necesario",
                f"{pre_purchase.total_initial_savings_needed:,.2f} EUR",
            ),
        ]
        for label, val in tax_rows:
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(75, 6.5, _pdf_safe(label), border=0)
            pdf.set_font("Helvetica", "", 10)
            pdf.cell(0, 6.5, _pdf_safe(val), new_x="LMARGIN", new_y="NEXT")

    # Amortization milestones (every 12 months)
    if sim.schedule:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(
            0,
            8,
            _pdf_safe("3. Evolucion Anual del Cuadro de Amortizacion"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.set_fill_color(30, 41, 59)
        pdf.set_text_color(248, 250, 252)
        pdf.set_font("Helvetica", "B", 9)
        headers = [
            ("Mes", 18),
            ("TIN %", 22),
            ("Cuota", 35),
            ("Interes", 35),
            ("Capital", 35),
            ("Saldo", 45),
        ]
        for h_label, w in headers:
            pdf.cell(w, 7, _pdf_safe(h_label), border=1, fill=True, align="C")
        pdf.ln()

        pdf.set_text_color(15, 23, 42)
        pdf.set_font("Helvetica", "", 8.5)
        sampled = [
            row
            for row in sim.schedule
            if row.month == 1 or row.month % 12 == 0 or row.month == len(sim.schedule)
        ]
        for row in sampled[:35]:
            pdf.cell(18, 6, str(row.month), border=1, align="C")
            pdf.cell(22, 6, f"{row.tin_applied_pct} %", border=1, align="R")
            pdf.cell(35, 6, f"{row.payment:,.2f} EUR", border=1, align="R")
            pdf.cell(35, 6, f"{row.interest:,.2f} EUR", border=1, align="R")
            pdf.cell(35, 6, f"{row.principal:,.2f} EUR", border=1, align="R")
            pdf.cell(45, 6, f"{row.remaining_balance:,.2f} EUR", border=1, align="R")
            pdf.ln()

    output = pdf.output()
    return bytes(output)


def generate_mortgage_excel(
    sim: MortgageSimResult,
    pre_purchase: PrePurchaseResult | None = None,
) -> bytes:
    """Build an Excel (.xlsx) workbook with Summary and full month-by-month schedule."""
    wb = Workbook()

    # Sheet 1: Resumen
    ws_summary = wb.active
    if ws_summary is None:
        ws_summary = wb.create_sheet(title="Resumen Hipoteca")
    ws_summary.title = "Resumen Hipoteca"

    header_fill = PatternFill(start_color="0B1120", end_color="0B1120", fill_type="solid")
    header_font = Font(color="F8FAFC", bold=True, size=11)
    bold_font = Font(bold=True)

    ws_summary["A1"] = "HomeTracker — Informe Hipotecario"
    ws_summary["A1"].font = Font(color="F8FAFC", bold=True, size=13)
    ws_summary["A1"].fill = header_fill
    ws_summary["B1"].fill = header_fill

    summary_rows: list[tuple[str, str | float]] = [
        ("Precio vivienda (€)", float(sim.property_price)),
        ("Importe hipoteca (€)", float(sim.loan_amount)),
        ("LTV (%)", float(sim.ltv_pct)),
        ("Modalidad", sim.modality.capitalize()),
        ("Plazo (meses)", sim.term_months),
        ("TIN bonificado (%)", float(sim.tin_bonified_pct)),
        ("TIN sin bonificar (%)", float(sim.tin_unbonified_pct)),
        ("TAE efectiva real (%)", float(sim.tae_real_pct)),
        ("Cuota mensual inicial (€)", float(sim.monthly_payment_initial)),
        ("Cuota tras cambio tramo (€)", float(sim.monthly_payment_after_switch)),
        ("Total intereses (€)", float(sim.total_interest)),
        ("Coste vinculaciones (€)", float(sim.total_vinculaciones_cost)),
        ("Gastos iniciales financiación (€)", float(sim.total_upfront_fees)),
        ("Coste total real (€)", float(sim.total_cost_real)),
        ("Ratio esfuerzo BdE (%)", float(sim.effort_ratio_pct)),
        ("Semáforo BdE", sim.effort_semaforo.upper()),
    ]
    if pre_purchase is not None:
        summary_rows.extend(
            [
                ("CCAA", pre_purchase.ccaa),
                (f"{pre_purchase.main_tax_name} (€)", float(pre_purchase.main_tax_amount)),
                ("AJD (€)", float(pre_purchase.ajd_amount)),
                ("Gastos formales (€)", float(pre_purchase.total_formal_expenses)),
                (
                    "Ahorro inicial total necesario (€)",
                    float(pre_purchase.total_initial_savings_needed),
                ),
            ],
        )

    for idx, (label, val) in enumerate(summary_rows, start=3):
        ws_summary.cell(row=idx, column=1, value=label).font = bold_font
        ws_summary.cell(row=idx, column=2, value=val)

    ws_summary.column_dimensions["A"].width = 36
    ws_summary.column_dimensions["B"].width = 24

    # Sheet 2: Cuadro de Amortización (mes a mes, e.g. 360 filas)
    ws_sched = wb.create_sheet(title="Cuadro Amortizacion")
    cols = [
        "Mes",
        "TIN Aplicado (%)",
        "Cuota (€)",
        "Intereses (€)",
        "Capital Amortizado (€)",
        "Saldo Pendiente (€)",
    ]
    for col_idx, col_name in enumerate(cols, start=1):
        cell = ws_sched.cell(row=1, column=col_idx, value=col_name)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    for r_idx, row in enumerate(sim.schedule, start=2):
        ws_sched.cell(row=r_idx, column=1, value=row.month)
        ws_sched.cell(row=r_idx, column=2, value=float(row.tin_applied_pct))
        ws_sched.cell(row=r_idx, column=3, value=float(row.payment))
        ws_sched.cell(row=r_idx, column=4, value=float(row.interest))
        ws_sched.cell(row=r_idx, column=5, value=float(row.principal))
        ws_sched.cell(row=r_idx, column=6, value=float(row.remaining_balance))

    for col_letter in ("A", "B", "C", "D", "E", "F"):
        ws_sched.column_dimensions[col_letter].width = 22

    buf = io.BytesIO()
    wb.save(buf)
    data = buf.getvalue()
    buf.close()
    return data
