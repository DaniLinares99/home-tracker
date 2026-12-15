"""Tests for PDF/Excel reports and Programmatic SEO page generator."""

from __future__ import annotations

import io
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

from scripts.generate_seo_pages import generate_all_seo_pages
from src.models import MortgageSimRequest, PrePurchaseRequest
from src.mortgage import CCAA_CATALOG, calculate_pre_purchase, simulate_mortgage
from src.report import generate_mortgage_excel, generate_mortgage_pdf


def test_pdf_and_excel_reports_with_360_row_schedule() -> None:
    sim = simulate_mortgage(
        MortgageSimRequest(
            property_price=Decimal("280000"),
            ltv_pct=Decimal("80"),
            term_years=30,
            modality="fija",
            tin_base_pct=Decimal("2.65"),
            include_schedule=True,
        ),
    )
    pre = calculate_pre_purchase(
        PrePurchaseRequest(price=Decimal("280000"), ccaa="Madrid", property_type="segunda_mano"),
    )

    pdf_bytes = generate_mortgage_pdf(sim, pre_purchase=pre)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1000

    xlsx_bytes = generate_mortgage_excel(sim, pre_purchase=pre)
    wb = load_workbook(io.BytesIO(xlsx_bytes))
    assert "Resumen Hipoteca" in wb.sheetnames
    assert "Cuadro Amortizacion" in wb.sheetnames
    ws_sched = wb["Cuadro Amortizacion"]
    # 1 header row + 360 monthly rows
    assert ws_sched.max_row == 361
    assert ws_sched.cell(row=361, column=1).value == 360
    assert ws_sched.cell(row=361, column=6).value == 0.0


def test_generate_seo_pages_creates_19_regions_5_pillars_and_sitemap(tmp_path: Path) -> None:
    urls = generate_all_seo_pages(output_dir=tmp_path)
    # 4 base + 19 regional + 5 pillar = 28 URLs
    assert len(urls) == 28

    for rule in CCAA_CATALOG:
        regional_file = tmp_path / "gastos-comprar-vivienda" / rule.slug / "index.html"
        assert regional_file.is_file()
        content = regional_file.read_text(encoding="utf-8")
        assert "150.000,00 €" in content
        assert "250.000,00 €" in content
        assert "400.000,00 €" in content

    pillar_slugs = (
        "amortizar-hipoteca-plazo-o-cuota",
        "comprar-o-alquilar-espana",
        "actualizar-alquiler-irav",
        "subrogar-hipoteca",
        "rentabilidad-alquiler-espana",
    )
    for slug in pillar_slugs:
        assert (tmp_path / slug / "index.html").is_file()

    sitemap = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert "<urlset" in sitemap
    assert "/gastos-comprar-vivienda/madrid/" in sitemap
    assert "/rentabilidad-alquiler-espana/" in sitemap
