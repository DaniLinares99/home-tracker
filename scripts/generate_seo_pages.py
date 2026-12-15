"""Programmatic SEO static page generator for HomeTracker.

Generates:
1. 19 regional purchase-tax pages: ``landing/gastos-comprar-vivienda/<slug>/index.html``
   with real Decimal tables for 150.000 EUR, 250.000 EUR, and 400.000 EUR.
2. 5 pillar pages:
   - ``landing/amortizar-hipoteca-plazo-o-cuota/index.html``
   - ``landing/comprar-o-alquilar-espana/index.html``
   - ``landing/actualizar-alquiler-irav/index.html``
   - ``landing/subrogar-hipoteca/index.html``
   - ``landing/rentabilidad-alquiler-espana/index.html``
3. Regenerates ``landing/sitemap.xml``.
"""

from __future__ import annotations

import html
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.models import (  # noqa: E402
    BuyVsRentRequest,
    EarlyAmortizationRequest,
    InvestorYieldRequest,
    PrePurchaseRequest,
    RentalUpdateRequest,
    SubrogationRequest,
)
from src.mortgage import (  # noqa: E402
    CCAA_CATALOG,
    RegionalTaxRule,
    calculate_buy_vs_rent,
    calculate_early_amortization,
    calculate_investor_yield,
    calculate_pre_purchase,
    calculate_rental_update,
    calculate_subrogation,
)

BASE_URL = "https://hometracker.es"
LANDING_DIR = PROJECT_ROOT / "landing"
SAMPLE_PRICES: tuple[Decimal, ...] = (
    Decimal("150000"),
    Decimal("250000"),
    Decimal("400000"),
)

PAGE_CSS = """
    :root {
      --bg: #0B1120;
      --surface: #111827;
      --border: rgba(148, 163, 184, .18);
      --text: #F8FAFC;
      --muted: #94A3B8;
      --emerald: #10B981;
      --emerald-bright: #34D399;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(960px circle at 12% 8%, rgba(16, 185, 129, .14), transparent 55%),
                  var(--bg);
      color: var(--text);
      line-height: 1.6;
    }
    .wrap { max-width: 960px; margin: 0 auto; padding: 1.5rem; }
    nav {
      display: flex; justify-content: space-between; align-items: center;
      padding: 1rem 0; border-bottom: 1px solid var(--border); gap: 1rem; flex-wrap: wrap;
    }
    nav a { color: var(--emerald-bright); text-decoration: none; font-weight: 600; }
    h1 { font-size: clamp(1.7rem, 3.6vw, 2.5rem); line-height: 1.2; margin: 1.6rem 0 .8rem; }
    h2 { margin: 1.8rem 0 .7rem; font-size: 1.3rem; }
    p { color: var(--muted); }
    table {
      width: 100%; border-collapse: collapse; margin: 1.2rem 0;
      background: rgba(17, 24, 39, .84); border: 1px solid var(--border);
      border-radius: 12px; overflow: hidden;
    }
    th, td {
      padding: .7rem .85rem; border-bottom: 1px solid var(--border);
      text-align: left; font-size: .9rem;
    }
    th { color: var(--muted); font-size: .78rem; text-transform: uppercase; }
    .cta {
      display: inline-block; margin-top: 1rem; padding: .75rem 1.3rem; border-radius: 10px;
      background: linear-gradient(135deg, var(--emerald), #059669);
      color: #03150E; font-weight: 700; text-decoration: none;
    }
    .card {
      background: rgba(17, 24, 39, .84); border: 1px solid var(--border);
      border-radius: 14px; padding: 1.2rem; margin: 1rem 0;
    }
    footer {
      border-top: 1px solid var(--border); margin-top: 2.5rem;
      padding: 1.2rem 0; color: var(--muted); font-size: .85rem;
    }
    footer a { color: var(--emerald-bright); text-decoration: none; }
"""


def _fmt_eur(val: Decimal) -> str:
    formatted = f"{val:,.2f}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".") + " €"


def _page_shell(title: str, description: str, canonical: str, body_html: str) -> str:
    safe_title = html.escape(title)
    safe_desc = html.escape(description)
    safe_canon = html.escape(canonical)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="es">\n'
        "<head>\n"
        '  <meta charset="UTF-8" />\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n'
        f"  <title>{safe_title}</title>\n"
        f'  <meta name="description" content="{safe_desc}" />\n'
        f'  <link rel="canonical" href="{safe_canon}" />\n'
        '  <link rel="icon" type="image/svg+xml" href="/icon.svg" />\n'
        '  <link rel="apple-touch-icon" href="/icon-192.png" />\n'
        '  <meta name="theme-color" content="#0B1120" />\n'
        f'  <meta property="og:title" content="{safe_title}" />\n'
        f'  <meta property="og:description" content="{safe_desc}" />\n'
        f'  <meta property="og:url" content="{safe_canon}" />\n'
        f"  <style>{PAGE_CSS}  </style>\n"
        "</head>\n"
        "<body>\n"
        '  <div class="wrap">\n'
        "    <nav>\n"
        '      <a href="/" style="display:inline-flex;align-items:center;gap:.55rem;color:#F8FAFC;'
        'font-weight:800;font-size:1.05rem;">'
        '<img src="/icon.svg" alt="HomeTracker" width="28" height="28" '
        'style="border-radius:7px;" />HomeTracker</a>\n'
        '      <div style="display:flex;gap:.75rem;align-items:center;flex-wrap:wrap;">\n'
        '        <a href="https://app.hometracker.es/login">Iniciar Sesión</a>\n'
        '        <a class="cta" style="margin-top:0;padding:.48rem .95rem;font-size:.85rem;" '
        'href="https://app.hometracker.es/register">Crear cuenta →</a>\n'
        "      </div>\n"
        "    </nav>\n"
        f"    {body_html}\n"
        "    <footer>\n"
        '      HomeTracker · Tracker FinTech Suite · <a href="/privacidad.html">'
        'Privacidad RGPD</a> · <a href="https://fiscaltracker.es">FiscalTracker</a>\n'
        "    </footer>\n"
        "  </div>\n"
        "</body>\n"
        "</html>\n"
    )


def _render_regional_page(rule: RegionalTaxRule) -> str:
    rows_2m: list[str] = []
    rows_on: list[str] = []
    for price in SAMPLE_PRICES:
        r_2m = calculate_pre_purchase(
            PrePurchaseRequest(
                price=price,
                ccaa=rule.name,
                property_type="segunda_mano",
                ltv_pct=Decimal("80"),
            ),
        )
        r_on = calculate_pre_purchase(
            PrePurchaseRequest(
                price=price,
                ccaa=rule.name,
                property_type="obra_nueva",
                ltv_pct=Decimal("80"),
            ),
        )
        rows_2m.append(
            f"<tr><td>{_fmt_eur(price)}</td><td>{r_2m.main_tax_rate_pct} %</td>"
            f"<td>{_fmt_eur(r_2m.main_tax_amount)}</td>"
            f"<td>{_fmt_eur(r_2m.total_formal_expenses)}</td>"
            f"<td><strong>{_fmt_eur(r_2m.total_initial_savings_needed)}</strong></td></tr>",
        )
        rows_on.append(
            f"<tr><td>{_fmt_eur(price)}</td>"
            f"<td>{r_on.main_tax_name} {r_on.main_tax_rate_pct} % + AJD {r_on.ajd_rate_pct} %</td>"
            f"<td>{_fmt_eur(r_on.total_taxes)}</td>"
            f"<td>{_fmt_eur(r_on.total_formal_expenses)}</td>"
            f"<td><strong>{_fmt_eur(r_on.total_initial_savings_needed)}</strong></td></tr>",
        )

    safe_name = html.escape(rule.name)
    body = (
        f"<h1>Gastos e Impuestos al Comprar Vivienda en {safe_name}</h1>\n"
        f"<p>Cálculo exacto en Decimal para comprar casa en <strong>{safe_name}</strong>: "
        f"ITP general ({rule.itp_brackets[0][1]} %), tipo reducido jóvenes "
        f"({rule.itp_reduced_young_pct} %), {rule.new_build_tax_name} obra nueva "
        f"({rule.new_build_general_pct} %) y AJD ({rule.ajd_general_pct} %).</p>\n"
        f"<h2>Segunda Mano en {safe_name} (LTV 80 %)</h2>\n"
        "<table><thead><tr><th>Precio</th><th>ITP Efectivo</th><th>Impuesto ITP</th>"
        "<th>Notaría y Gastos</th><th>Ahorro Inicial Total</th></tr></thead>\n"
        f"<tbody>{''.join(rows_2m)}</tbody></table>\n"
        f"<h2>Obra Nueva en {safe_name} (LTV 80 %)</h2>\n"
        "<table><thead><tr><th>Precio</th><th>Impuestos</th><th>Total Impuestos</th>"
        "<th>Notaría y Gastos</th><th>Ahorro Inicial Total</th></tr></thead>\n"
        f"<tbody>{''.join(rows_on)}</tbody></table>\n"
        '<a class="cta" href="https://app.hometracker.es/register">'
        f"Simular mi compra exacta en {safe_name}</a>"
    )
    return _page_shell(
        title=f"Gastos de Comprar Vivienda en {rule.name} (ITP, IVA y AJD) | HomeTracker",
        description=(
            f"Tabla exacta de impuestos y ahorro necesario para comprar piso en {rule.name} "
            "para viviendas de 150.000 €, 250.000 € y 400.000 €."
        ),
        canonical=f"{BASE_URL}/gastos-comprar-vivienda/{rule.slug}/",
        body_html=body,
    )


def _generate_pillar_pages(output_dir: Path) -> list[str]:
    urls: list[str] = []

    # 1. Amortizar hipoteca: plazo o cuota
    amort = calculate_early_amortization(
        EarlyAmortizationRequest(
            remaining_capital=Decimal("200000"),
            remaining_months=300,
            tin_annual_pct=Decimal("2.85"),
            modality="fija",
            years_since_signing=3,
            amortization_amount=Decimal("10000"),
        ),
    )
    p1_dir = output_dir / "amortizar-hipoteca-plazo-o-cuota"
    p1_dir.mkdir(parents=True, exist_ok=True)
    p1_body = (
        "<h1>¿Amortizar Hipoteca Reduciendo Plazo o Cuota?</h1>"
        "<p>Ejemplo real con 200.000 € pendientes al 2,85 % TIN (25 años) amortizando 10.000 €:</p>"
        '<div class="card">'
        f"<p><strong>Reducir Plazo:</strong> ahorras {_fmt_eur(amort.reduce_term.net_savings)} "
        f"netos y recortas {amort.reduce_term.months_saved} meses.</p>"
        "<p><strong>Reducir Cuota:</strong> ahorras "
        f"{_fmt_eur(amort.reduce_payment.net_savings)} netos y tu cuota baja a "
        f"{_fmt_eur(amort.reduce_payment.new_monthly_payment)}/mes.</p>"
        "</div>"
        '<a class="cta" href="https://app.hometracker.es/register">'
        "Abrir Simulador de Amortización</a>"
    )
    (p1_dir / "index.html").write_text(
        _page_shell(
            title="¿Amortizar Hipoteca Reduciendo Plazo o Cuota? | HomeTracker",
            description=(
                "Compara el ahorro real de intereses bajo los topes LCCI y deducción Pre-2013."
            ),
            canonical=f"{BASE_URL}/amortizar-hipoteca-plazo-o-cuota/",
            body_html=p1_body,
        ),
        encoding="utf-8",
    )
    urls.append(f"{BASE_URL}/amortizar-hipoteca-plazo-o-cuota/")

    # 2. Comprar o alquilar en España
    bvr = calculate_buy_vs_rent(
        BuyVsRentRequest(
            property_price=Decimal("280000"),
            ccaa="Madrid",
            monthly_rent=Decimal("1150"),
            horizon_years=20,
        ),
    )
    p2_dir = output_dir / "comprar-o-alquilar-espana"
    p2_dir.mkdir(parents=True, exist_ok=True)
    p2_body = (
        "<h1>¿Comprar o Alquilar e Invertir la Entrada en España?</h1>"
        "<p>Comparativa real a 20 años para vivienda de 280.000 € en Madrid "
        "vs. alquiler de 1.150 €/mes:</p>"
        '<div class="card">'
        f"<p><strong>Patrimonio Comprando:</strong> {_fmt_eur(bvr.buy_final_net_worth)}</p>"
        "<p><strong>Patrimonio Alquilando + Invirtiendo:</strong> "
        f"{_fmt_eur(bvr.rent_invest_final_net_worth)}</p>"
        f"<p><strong>Ganador:</strong> {bvr.winner.upper()} "
        f"(ventaja de {_fmt_eur(bvr.net_worth_advantage)})</p>"
        "</div>"
        '<a class="cta" href="https://app.hometracker.es/">'
        "Simular mi caso Comprar vs. Alquilar</a>"
    )
    (p2_dir / "index.html").write_text(
        _page_shell(
            title="¿Comprar o Alquilar e Invertir la Entrada en España? | HomeTracker",
            description=(
                "Simulación patrimonial a 10, 20 y 30 años descontando impuestos "
                "de compra e IRPF del ahorro."
            ),
            canonical=f"{BASE_URL}/comprar-o-alquilar-espana/",
            body_html=p2_body,
        ),
        encoding="utf-8",
    )
    urls.append(f"{BASE_URL}/comprar-o-alquilar-espana/")

    # 3. Actualizar alquiler IRAV
    irav = calculate_rental_update(
        RentalUpdateRequest(
            current_rent=Decimal("1100"),
            contract_date=date(2024, 3, 1),
            index_type="irav",
            index_rate_pct=Decimal("2.20"),
        ),
    )
    p3_dir = output_dir / "actualizar-alquiler-irav"
    p3_dir.mkdir(parents=True, exist_ok=True)
    p3_body = (
        "<h1>Actualizar Alquiler en España (LAU / IRAV)</h1>"
        f"<p>Ejemplo para renta de 1.100 €/mes con índice {irav.applied_index} "
        f"({irav.applied_rate_pct} %):</p>"
        '<div class="card">'
        f"<p><strong>Nueva renta mensual:</strong> {_fmt_eur(irav.new_monthly_rent)} "
        f"(+{_fmt_eur(irav.monthly_increase)}/mes)</p>"
        f"<p><strong>Preaviso legal:</strong> {irav.legal_notice_months} mes · "
        f"<strong>Fianza legal:</strong> {_fmt_eur(irav.legal_deposit_amount)}</p>"
        "</div>"
        '<a class="cta" href="https://app.hometracker.es/">Calcular actualización IRAV</a>'
    )
    (p3_dir / "index.html").write_text(
        _page_shell(
            title="Calculadora Actualizar Alquiler IRAV / IPC España (LAU) | HomeTracker",
            description=(
                "Calcula la subida legal anual de alquiler con IRAV, preaviso de 1 mes y fianza."
            ),
            canonical=f"{BASE_URL}/actualizar-alquiler-irav/",
            body_html=p3_body,
        ),
        encoding="utf-8",
    )
    urls.append(f"{BASE_URL}/actualizar-alquiler-irav/")

    # 4. Subrogar hipoteca
    sub = calculate_subrogation(
        SubrogationRequest(
            remaining_capital=Decimal("200000"),
            remaining_months=300,
            current_tin_pct=Decimal("3.60"),
            new_tin_pct=Decimal("2.50"),
        ),
    )
    p4_dir = output_dir / "subrogar-hipoteca"
    p4_dir.mkdir(parents=True, exist_ok=True)
    p4_body = (
        "<h1>¿Cuándo Compensa Subrogar tu Hipoteca de Banco?</h1>"
        "<p>Ejemplo cambiando 200.000 € del 3,60 % al 2,50 % TIN:</p>"
        '<div class="card">'
        f"<p><strong>Ahorro mensual:</strong> {_fmt_eur(sub.monthly_saving)}/mes</p>"
        f"<p><strong>Mes de Break-Even:</strong> {sub.break_even_months} meses · "
        f"<strong>Ahorro neto:</strong> {_fmt_eur(sub.total_net_saving)}</p>"
        "</div>"
        '<a class="cta" href="https://app.hometracker.es/register">Calcular mi Subrogación</a>'
    )
    (p4_dir / "index.html").write_text(
        _page_shell(
            title="Subrogar Hipoteca en España: Calculadora de Break-Even | HomeTracker",
            description=(
                "Descubre en cuántos meses recuperas los gastos de cambiar tu hipoteca de banco."
            ),
            canonical=f"{BASE_URL}/subrogar-hipoteca/",
            body_html=p4_body,
        ),
        encoding="utf-8",
    )
    urls.append(f"{BASE_URL}/subrogar-hipoteca/")

    # 5. Rentabilidad alquiler España
    inv = calculate_investor_yield(
        InvestorYieldRequest(
            purchase_price=Decimal("180000"),
            ccaa="Madrid",
            monthly_rent=Decimal("950"),
            irpf_reduction_pct=50,
        ),
    )
    p5_dir = output_dir / "rentabilidad-alquiler-espana"
    p5_dir.mkdir(parents=True, exist_ok=True)
    p5_body = (
        "<h1>Rentabilidad de Alquiler e Impuestos IRPF en España</h1>"
        "<p>Ejemplo de inversión de 180.000 € en Madrid alquilada a 950 €/mes "
        "(reducción 50 % IRPF):</p>"
        '<div class="card">'
        f"<p><strong>Rentabilidad Bruta / Neta:</strong> {inv.gross_yield_pct} % / "
        f"{inv.net_yield_pct} %</p>"
        f"<p><strong>Cash-flow mensual neto:</strong> "
        f"{_fmt_eur(inv.monthly_cashflow_after_tax)} · "
        f"<strong>ROCE:</strong> {inv.roce_cash_on_cash_pct} %</p>"
        "</div>"
        '<a class="cta" href="https://app.hometracker.es/">Abrir Calculadora Inversora</a>'
    )
    (p5_dir / "index.html").write_text(
        _page_shell(
            title="Calculadora de Rentabilidad de Alquiler e IRPF España | HomeTracker",
            description=(
                "Rentabilidad bruta, neta, cash-flow, ROCE y reducciones Art. 23 LIRPF "
                "tras Ley 12/2023."
            ),
            canonical=f"{BASE_URL}/rentabilidad-alquiler-espana/",
            body_html=p5_body,
        ),
        encoding="utf-8",
    )
    urls.append(f"{BASE_URL}/rentabilidad-alquiler-espana/")

    return urls


def generate_all_seo_pages(output_dir: Path | None = None) -> list[str]:
    """Generate all 19 regional pages, 5 pillar pages, and sitemap.xml."""
    target = output_dir or LANDING_DIR
    target.mkdir(parents=True, exist_ok=True)

    urls: list[str] = [
        f"{BASE_URL}/",
        f"{BASE_URL}/en/",
        f"{BASE_URL}/privacidad.html",
        f"{BASE_URL}/en/privacy.html",
    ]

    # 19 Regional CCAA pages
    regional_base = target / "gastos-comprar-vivienda"
    for rule in CCAA_CATALOG:
        page_dir = regional_base / rule.slug
        page_dir.mkdir(parents=True, exist_ok=True)
        (page_dir / "index.html").write_text(_render_regional_page(rule), encoding="utf-8")
        urls.append(f"{BASE_URL}/gastos-comprar-vivienda/{rule.slug}/")

    # 5 Pillar pages
    urls.extend(_generate_pillar_pages(target))

    # Regenerate sitemap.xml
    today_iso = date.today().isoformat()
    url_entries = "\n".join(
        f"  <url><loc>{html.escape(u)}</loc><lastmod>{today_iso}</lastmod></url>" for u in urls
    )
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{url_entries}\n"
        "</urlset>\n"
    )
    (target / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")
    return urls


def main() -> None:
    """CLI entrypoint."""
    urls = generate_all_seo_pages()
    print(f"Generated {len(urls)} SEO URLs and updated landing/sitemap.xml")


if __name__ == "__main__":
    main()
