/* HomeTracker PWA — Vanilla ES Module (Zero Node, Zero native alert/confirm/prompt) */

const I18N = {
  es: {
    brand_sub: "Copiloto Hipotecario ES",
    nav_core: "Mi Hipoteca",
    nav_control: "Centro de Control + IA",
    nav_precompra: "Pre-compra y Obra Nueva",
    nav_comparador: "Simulador y Comparador FEIN",
    nav_amortizacion: "Amortización y Subrogación",
    nav_satellite: "Calculadoras Gratuitas",
    nav_irav: "Alquiler LAU / IRAV",
    nav_buy_rent: "Comprar vs. Alquilar",
    nav_investor: "Modo Inversor (IRPF)",
    btn_account: "Cuenta / Guardar",
    btn_login: "Entrar",
    pill_control: "Mi Hipoteca",
    pill_precompra: "Gastos 19 CCAA",
    pill_comparador: "Comparador FEIN",
    pill_amort: "Amortizar / Subrogar",
    pill_buy_rent: "Comprar vs. Alquilar",
    kpi_balance: "Capital vivo actual",
    kpi_payment: "Cuota mensual",
    kpi_interest: "Intereses pagados",
    kpi_effort: "Semáforo BdE",
    ai_monitor_title: "🤖 Asistente IA de Monitorización Proactiva",
    ai_monitor_sub: "Alertas automáticas de amortización, subrogación (<36m) y riesgo de subida de Euríbor.",
    active_mortgage_title: "Tu Hipoteca Activa",
    active_mortgage_sub: "Configura tu hipoteca real para seguirla mes a mes y ejecutar el test de estrés.",
    btn_evaluate: "Analizar y Monitorizar",
  },
  en: {
    brand_sub: "Spain Mortgage Copilot",
    nav_core: "My Mortgage",
    nav_control: "Control Center + AI",
    nav_precompra: "Pre-Purchase & Off-Plan",
    nav_comparador: "FEIN Simulator & Compare",
    nav_amortizacion: "Prepayment & Refinance",
    nav_satellite: "Free Calculators",
    nav_irav: "Spain Rent LAU / IRAV",
    nav_buy_rent: "Buy vs. Rent",
    nav_investor: "Investor Yield (IRPF)",
    btn_account: "Account / Save",
    btn_login: "Sign in",
    pill_control: "My Mortgage",
    pill_precompra: "19 Regions Tax",
    pill_comparador: "FEIN Compare",
    pill_amort: "Prepay / Switch",
    pill_buy_rent: "Buy vs. Rent",
    kpi_balance: "Current Live Balance",
    kpi_payment: "Monthly Payment",
    kpi_interest: "Interest Paid",
    kpi_effort: "BdE Effort Ratio",
    ai_monitor_title: "🤖 Proactive AI Mortgage Monitor",
    ai_monitor_sub: "Automatic alerts for prepayment, refinancing (<36m) and Euribor reset risk.",
    active_mortgage_title: "Your Active Mortgage",
    active_mortgage_sub: "Configure your live mortgage for monthly tracking and Euribor stress testing.",
    btn_evaluate: "Analyze & Monitor",
  },
};

const state = {
  lang: "es",
  user: null,
  isRegisterMode: false,
  deleteConfirmArmed: false,
  lastControlSummary: "",
  lastCompareSummary: "",
};

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function fmtEur(val) {
  const num = Number(val || 0);
  return new Intl.NumberFormat(state.lang === "es" ? "es-ES" : "en-US", {
    style: "currency",
    currency: "EUR",
    maximumFractionDigits: 2,
  }).format(num);
}

function showToast(msg, isError = false) {
  const container = $("#toast-container");
  const el = document.createElement("div");
  el.className = `toast${isError ? " error" : ""}`;
  el.textContent = msg;
  container.appendChild(el);
  setTimeout(() => el.remove(), 3800);
}

async function apiJson(url, options = {}) {
  const resp = await fetch(url, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(data.detail || `Error HTTP ${resp.status}`);
  }
  return data;
}

function applyLang(lang) {
  state.lang = lang;
  $("#btn-lang").textContent = lang.toUpperCase();
  const dict = I18N[lang] || I18N.es;
  $$("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (dict[key]) el.textContent = dict[key];
  });
}

function switchView(viewName) {
  $$(".view-section").forEach((s) => s.classList.remove("active"));
  const target = $(`#view-${viewName}`);
  if (target) target.classList.add("active");

  $$(".nav-btn, .tab-pill, .bottom-nav button").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === viewName);
  });

  const activeNav = $(`.sidebar .nav-btn[data-view="${viewName}"]`);
  if (activeNav) {
    $("#topbar-title").textContent = activeNav.textContent.trim();
  }
}

function togglePrivacy() {
  document.body.classList.toggle("privacy-mode");
  const on = document.body.classList.contains("privacy-mode");
  $("#btn-privacy").textContent = on ? "🙈" : "👁️";
  showToast(on ? "Modo privacidad activado (importes difuminados)" : "Modo privacidad desactivado");
}

// ---------------------------------------------------------------------------
// Native Interactive SVG Charts
// ---------------------------------------------------------------------------

function renderStressSvg(scenarios) {
  const el = $("#chart-stress");
  if (!scenarios || !scenarios.length) return;
  const w = 640;
  const h = 210;
  const padL = 56;
  const padR = 24;
  const padT = 20;
  const padB = 34;
  const maxEffort = Math.max(45, ...scenarios.map((s) => Number(s.effort_ratio_pct)));
  const xStep = (w - padL - padR) / Math.max(1, scenarios.length - 1);
  const yScale = (val) => h - padB - (val / maxEffort) * (h - padT - padB);

  const y30 = yScale(30);
  const y35 = yScale(35);
  const pts = scenarios.map((s, i) => [padL + i * xStep, yScale(Number(s.effort_ratio_pct)), s]);
  const polyline = pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");

  const dots = pts
    .map(([x, y, s]) => {
      const color = s.semaforo === "verde" ? "#10B981" : s.semaforo === "ambar" ? "#F59E0B" : "#EF4444";
      return `
        <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="6" fill="${color}" stroke="#0B1120" stroke-width="2">
          <title>Euríbor ${s.euribor_pct}% → ${fmtEur(s.monthly_payment)}/mes (${s.effort_ratio_pct}%)</title>
        </circle>
        <text x="${x.toFixed(1)}" y="${h - 10}" fill="#94A3B8" font-size="11" text-anchor="middle">${s.euribor_pct}%</text>
        <text x="${x.toFixed(1)}" y="${(y - 10).toFixed(1)}" fill="#F8FAFC" font-size="10" text-anchor="middle">${s.effort_ratio_pct}%</text>
      `;
    })
    .join("");

  el.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Curva de estrés de Euríbor">
      <line x1="${padL}" y1="${y30.toFixed(1)}" x2="${w - padR}" y2="${y30.toFixed(1)}" stroke="#F59E0B" stroke-dasharray="5 4" stroke-opacity="0.7" />
      <text x="${w - padR}" y="${(y30 - 4).toFixed(1)}" fill="#F59E0B" font-size="10" text-anchor="end">BdE 30%</text>
      <line x1="${padL}" y1="${y35.toFixed(1)}" x2="${w - padR}" y2="${y35.toFixed(1)}" stroke="#EF4444" stroke-dasharray="5 4" stroke-opacity="0.7" />
      <text x="${w - padR}" y="${(y35 - 4).toFixed(1)}" fill="#EF4444" font-size="10" text-anchor="end">BdE 35%</text>
      <polyline fill="none" stroke="#34D399" stroke-width="3" points="${polyline}" />
      ${dots}
    </svg>
  `;
}

function renderOffPlanSvg(milestones) {
  const el = $("#chart-offplan");
  if (!milestones || !milestones.length) return;
  const maxVal = Math.max(...milestones.map((m) => Number(m.total_amount)), 1);
  const w = 640;
  const h = 190;
  const barW = 110;
  const gap = 36;
  const startX = 40;
  const bars = milestones
    .map((m, i) => {
      const val = Number(m.total_amount);
      const bh = Math.max(8, (val / maxVal) * 115);
      const x = startX + i * (barW + gap);
      const y = 140 - bh;
      const color = i === 3 ? "#3B82F6" : "#10B981";
      return `
        <rect x="${x}" y="${y.toFixed(1)}" width="${barW}" height="${bh.toFixed(1)}" rx="8" fill="${color}" fill-opacity="0.85">
          <title>${m.label}: ${fmtEur(val)}</title>
        </rect>
        <text x="${x + barW / 2}" y="${(y - 6).toFixed(1)}" fill="#F8FAFC" font-size="10" text-anchor="middle">${fmtEur(val)}</text>
        <text x="${x + barW / 2}" y="164" fill="#94A3B8" font-size="10" text-anchor="middle">${m.phase.toUpperCase()}</text>
      `;
    })
    .join("");
  el.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Cronograma Obra Nueva">${bars}</svg>`;
}

function renderAmortCurveSvg(schedule) {
  const el = $("#chart-amort-curve");
  if (!schedule || !schedule.length) return;
  const sampled = schedule.filter((r, idx) => idx === 0 || r.month % 12 === 0 || idx === schedule.length - 1);
  const w = 640;
  const h = 200;
  const padL = 56;
  const padR = 20;
  const padT = 18;
  const padB = 30;
  const maxBal = Math.max(...sampled.map((r) => Number(r.remaining_balance)), 1);
  const xStep = (w - padL - padR) / Math.max(1, sampled.length - 1);
  const pts = sampled
    .map((r, i) => {
      const x = padL + i * xStep;
      const y = h - padB - (Number(r.remaining_balance) / maxBal) * (h - padT - padB);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  el.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Evolución saldo vivo">
      <polyline fill="none" stroke="#10B981" stroke-width="3" points="${pts}" />
      <text x="${padL}" y="14" fill="#94A3B8" font-size="11">Saldo vivo: ${fmtEur(maxBal)} → 0 €</text>
      <text x="${w - padR}" y="${h - 8}" fill="#94A3B8" font-size="10" text-anchor="end">Mes ${schedule.length}</text>
    </svg>
  `;
}

function renderBuyVsRentSvg(series) {
  const el = $("#chart-buy-rent");
  if (!series || !series.length) return;
  const w = 640;
  const h = 210;
  const padL = 56;
  const padR = 20;
  const padT = 22;
  const padB = 30;
  const maxVal = Math.max(
    ...series.flatMap((p) => [Number(p.buy_net_worth), Number(p.rent_invest_net_worth)]),
    1
  );
  const xStep = (w - padL - padR) / Math.max(1, series.length - 1);
  const toY = (v) => h - padB - (Math.max(0, v) / maxVal) * (h - padT - padB);
  const buyPts = series.map((p, i) => `${(padL + i * xStep).toFixed(1)},${toY(Number(p.buy_net_worth)).toFixed(1)}`).join(" ");
  const rentPts = series.map((p, i) => `${(padL + i * xStep).toFixed(1)},${toY(Number(p.rent_invest_net_worth)).toFixed(1)}`).join(" ");

  el.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Comprar vs Alquilar patrimonio neto">
      <polyline fill="none" stroke="#10B981" stroke-width="3" points="${buyPts}" />
      <polyline fill="none" stroke="#3B82F6" stroke-width="3" points="${rentPts}" />
      <text x="${padL}" y="14" fill="#34D399" font-size="11">■ Comprar</text>
      <text x="${padL + 90}" y="14" fill="#60A5FA" font-size="11">■ Alquilar + Invertir</text>
    </svg>
  `;
}

// ---------------------------------------------------------------------------
// Feature Handlers
// ---------------------------------------------------------------------------

async function evaluateControlCenter() {
  const payload = {
    label: $("#am-label").value,
    signing_date: $("#am-date").value,
    initial_capital: $("#am-capital").value,
    term_months: Number($("#am-months").value),
    modality: $("#am-modality").value,
    tin_annual: $("#am-tin").value,
    spread: $("#am-spread").value,
    fixed_years: $("#am-modality").value === "mixta" ? 5 : 0,
    net_monthly_income: $("#am-income").value,
    is_pre_2013: $("#am-pre2013").checked,
  };
  const res = await apiJson("/api/v1/monitor/preview", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  const snap = res.snapshot;
  $("#euribor-ref-badge").textContent = `Euríbor ref: ${res.reference_euribor_pct} %`;
  $("#kpi-live-balance").textContent = fmtEur(snap.current_balance);
  $("#kpi-progress").textContent = `${snap.progress_pct} % amortizado (${snap.months_elapsed}m)`;
  $("#kpi-live-payment").textContent = fmtEur(snap.current_monthly_payment);
  $("#kpi-live-tin").textContent = `TIN actual ${snap.current_tin_pct} %`;
  $("#kpi-live-interest").textContent = fmtEur(snap.interest_paid_to_date);
  $("#kpi-live-remaining").textContent = `Restantes: ${snap.months_remaining} meses`;
  $("#kpi-live-effort").textContent = `${snap.effort_ratio_pct} %`;

  const badgeCls = snap.effort_semaforo === "verde" ? "badge-green" : snap.effort_semaforo === "ambar" ? "badge-amber" : "badge-red";
  $("#kpi-live-badge").innerHTML = `<span class="${badgeCls}">BdE: ${snap.effort_semaforo.toUpperCase()}</span>`;

  const alertsEl = $("#ai-alerts-list");
  if (!res.alerts.length) {
    alertsEl.innerHTML = `<div class="alert-card info"><strong>✅ Hipoteca bajo control</strong><p style="margin:0.3rem 0 0;color:var(--muted);font-size:0.85rem;">No se detectan riesgos ni oportunidades urgentes con los tipos actuales.</p></div>`;
  } else {
    alertsEl.innerHTML = res.alerts
      .map((a) => {
        const title = state.lang === "en" ? a.title_en : a.title_es;
        const summary = state.lang === "en" ? a.summary_en : a.summary_es;
        return `<div class="alert-card ${a.severity}"><strong>${title}</strong><p style="margin:0.35rem 0 0;color:var(--muted);font-size:0.85rem;">${summary}</p></div>`;
      })
      .join("");
  }

  state.lastControlSummary = `HomeTracker · ${snap.label}: Capital vivo ${fmtEur(snap.current_balance)}, Cuota ${fmtEur(snap.current_monthly_payment)}/mes, Esfuerzo ${snap.effort_ratio_pct}% (${snap.effort_semaforo.toUpperCase()}).`;

  // Run Euribor Stress Test automatically
  const stress = await apiJson("/api/v1/stress-test", {
    method: "POST",
    body: JSON.stringify({
      remaining_capital: snap.current_balance > 0 ? snap.current_balance : payload.initial_capital,
      remaining_months: snap.months_remaining > 12 ? snap.months_remaining : payload.term_months,
      spread_pct: payload.spread,
      net_monthly_income: payload.net_monthly_income,
    }),
  });
  renderStressSvg(stress.scenarios);
  $("#stress-table-wrap").innerHTML = `
    <table>
      <thead><tr><th>Euríbor</th><th>TIN</th><th>Cuota/mes</th><th>Coste anual</th><th>Esfuerzo BdE</th></tr></thead>
      <tbody>
        ${stress.scenarios
          .map((s) => {
            const cls = s.semaforo === "verde" ? "badge-green" : s.semaforo === "ambar" ? "badge-amber" : "badge-red";
            return `<tr><td>${s.euribor_pct} %</td><td>${s.tin_pct} %</td><td class="sensitive">${fmtEur(s.monthly_payment)}</td><td class="sensitive">${fmtEur(s.annual_cost)}</td><td><span class="${cls}">${s.effort_ratio_pct} %</span></td></tr>`;
          })
          .join("")}
      </tbody>
    </table>
  `;
}

async function runPrePurchase() {
  const res = await apiJson("/api/v1/pre-purchase", {
    method: "POST",
    body: JSON.stringify({
      price: $("#pp-price").value,
      ccaa: $("#pp-ccaa").value,
      property_type: $("#pp-type").value,
      ltv_pct: $("#pp-ltv").value,
      is_young_buyer: $("#pp-young").checked,
      is_large_family: $("#pp-large").checked,
      has_disability: $("#pp-disab").checked,
      is_vpo_special: $("#pp-vpo").checked,
    }),
  });
  $("#precompra-result").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Ahorro inicial total</div><div class="kpi-value sensitive">${fmtEur(res.total_initial_savings_needed)}</div><div class="kpi-sub">Entrada + impuestos + gastos</div></div>
      <div class="kpi-card"><div class="kpi-label">${res.main_tax_name} (${res.main_tax_rate_pct} %)</div><div class="kpi-value sensitive">${fmtEur(res.main_tax_amount)}</div><div class="kpi-sub">AJD: ${fmtEur(res.ajd_amount)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Gastos formales</div><div class="kpi-value sensitive">${fmtEur(res.total_formal_expenses)}</div><div class="kpi-sub">Notaría, Registro, Gestoría, Tasación</div></div>
      <div class="kpi-card"><div class="kpi-label">Hipoteca (${res.ltv_pct} %)</div><div class="kpi-value sensitive">${fmtEur(res.mortgage_amount)}</div><div class="kpi-sub">Sobrecoste: ${res.effective_overhead_pct} %</div></div>
    </div>
    ${res.ltv_warning ? `<div class="alert-card warning">${res.ltv_warning}</div>` : ""}
  `;
}

async function runOffPlan() {
  const res = await apiJson("/api/v1/off-plan", {
    method: "POST",
    body: JSON.stringify({
      price: $("#op-price").value,
      ccaa: $("#pp-ccaa").value || "Madrid",
      reservation_amount: $("#op-res").value,
      contract_pct: $("#op-contract").value,
      construction_pct: $("#op-const").value,
      construction_months: Number($("#op-months").value),
      months_already_paid: Number($("#op-paid").value),
      current_rent_monthly: $("#op-rent").value,
      net_monthly_income: $("#op-income").value,
    }),
  });
  renderOffPlanSvg(res.milestones);
  $("#offplan-result").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Aportado hasta hoy</div><div class="kpi-value sensitive">${fmtEur(res.paid_so_far)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Pendiente antes de escritura</div><div class="kpi-value sensitive">${fmtEur(res.remaining_until_deed)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Hipoteca a financiar</div><div class="kpi-value sensitive">${fmtEur(res.pending_mortgage_capital)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Liquidez día escritura</div><div class="kpi-value sensitive">${fmtEur(res.deed_day_cash_needed)}</div></div>
    </div>
    ${res.liquidity_alert ? `<div class="alert-card warning">${res.liquidity_alert}</div>` : ""}
  `;
}

function buildCompareOfferPayload(prefix) {
  return {
    property_price: $("#cmp-price").value,
    ltv_pct: $("#cmp-ltv").value,
    term_years: Number($("#cmp-years").value),
    modality: $(`#cmp-${prefix}-mod`).value,
    tin_base_pct: $(`#cmp-${prefix}-tin`).value,
    euribor_pct: "2.45",
    spread_pct: "0.65",
    mixed_fixed_years: 10,
    net_monthly_income: $("#cmp-income").value,
    include_schedule: prefix === "a",
  };
}

async function runCompare() {
  const res = await apiJson("/api/v1/mortgage/compare", {
    method: "POST",
    body: JSON.stringify({
      offer_a_name: "Oferta A",
      offer_a: buildCompareOfferPayload("a"),
      offer_b_name: "Oferta B",
      offer_b: buildCompareOfferPayload("b"),
    }),
  });
  state.lastCompareSummary = `Comparador HomeTracker: ${res.summary}`;
  $("#compare-result").innerHTML = `
    <div class="alert-card info"><strong>🏆 ${res.summary}</strong></div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Métrica</th><th>Oferta A (${res.result_a.modality})</th><th>Oferta B (${res.result_b.modality})</th></tr></thead>
        <tbody>
          <tr><td>Cuota mensual inicial</td><td class="sensitive">${fmtEur(res.result_a.monthly_payment_initial)}</td><td class="sensitive">${fmtEur(res.result_b.monthly_payment_initial)}</td></tr>
          <tr><td>TAE efectiva real</td><td>${res.result_a.tae_real_pct} %</td><td>${res.result_b.tae_real_pct} %</td></tr>
          <tr><td>Total intereses</td><td class="sensitive">${fmtEur(res.result_a.total_interest)}</td><td class="sensitive">${fmtEur(res.result_b.total_interest)}</td></tr>
          <tr><td>Coste Total Real</td><td class="sensitive"><strong>${fmtEur(res.result_a.total_cost_real)}</strong></td><td class="sensitive"><strong>${fmtEur(res.result_b.total_cost_real)}</strong></td></tr>
        </tbody>
      </table>
    </div>
  `;
  renderAmortCurveSvg(res.result_a.schedule);
}

async function runAmortization() {
  const res = await apiJson("/api/v1/amortization", {
    method: "POST",
    body: JSON.stringify({
      remaining_capital: $("#ea-cap").value,
      remaining_months: Number($("#ea-months").value),
      tin_annual_pct: $("#ea-tin").value,
      modality: $("#ea-mod").value,
      years_since_signing: Number($("#ea-yrs").value),
      amortization_amount: $("#ea-amount").value,
      is_recurring_annual: $("#ea-rec").checked,
      is_pre_2013: $("#ea-pre2013").checked,
      already_paid_this_year: $("#ea-paid-yr").value,
      expected_investment_return_pct: $("#ea-inv").value,
    }),
  });
  $("#amort-result").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Reducir Plazo (ahorro neto)</div><div class="kpi-value sensitive">${fmtEur(res.reduce_term.net_savings)}</div><div class="kpi-sub">-${res.reduce_term.months_saved} meses</div></div>
      <div class="kpi-card"><div class="kpi-label">Reducir Cuota (ahorro neto)</div><div class="kpi-value sensitive">${fmtEur(res.reduce_payment.net_savings)}</div><div class="kpi-sub">Nueva cuota: ${fmtEur(res.reduce_payment.new_monthly_payment)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Comisión máx. LCCI</div><div class="kpi-value sensitive">${fmtEur(res.lcci_commission_amount)}</div><div class="kpi-sub">Tope legal: ${res.lcci_max_commission_pct} %</div></div>
      <div class="kpi-card"><div class="kpi-label">¿Amortizar o Invertir?</div><div class="kpi-value">${res.amortize_vs_invest.recommendation.toUpperCase()}</div><div class="kpi-sub">Neto inv.: ${res.amortize_vs_invest.net_investment_return_pct} % vs TIN ${res.amortize_vs_invest.mortgage_tin_pct} %</div></div>
    </div>
  `;
}

async function runSubrogation() {
  const res = await apiJson("/api/v1/subrogation", {
    method: "POST",
    body: JSON.stringify({
      remaining_capital: $("#sub-cap").value,
      remaining_months: Number($("#sub-months").value),
      current_tin_pct: $("#sub-cur-tin").value,
      new_tin_pct: $("#sub-new-tin").value,
    }),
  });
  $("#subrog-result").innerHTML = `<div class="alert-card ${res.is_profitable ? "info" : "warning"}"><strong>${res.verdict}</strong></div>`;
}

async function runIrav() {
  const res = await apiJson("/api/v1/calculators/rental-update", {
    method: "POST",
    body: JSON.stringify({
      current_rent: $("#irav-rent").value,
      contract_date: $("#irav-date").value,
      index_type: $("#irav-idx").value,
      index_rate_pct: $("#irav-rate").value,
    }),
  });
  $("#irav-result").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Nueva renta mensual</div><div class="kpi-value sensitive">${fmtEur(res.new_monthly_rent)}</div><div class="kpi-sub">+${fmtEur(res.monthly_increase)}/mes</div></div>
      <div class="kpi-card"><div class="kpi-label">Fianza legal</div><div class="kpi-value sensitive">${fmtEur(res.legal_deposit_amount)}</div><div class="kpi-sub">Preaviso: ${res.legal_notice_months} mes</div></div>
    </div>
    <div class="alert-card info">${res.lau_note}</div>
  `;
}

async function runBuyVsRent() {
  const res = await apiJson("/api/v1/calculators/buy-vs-rent", {
    method: "POST",
    body: JSON.stringify({
      property_price: $("#br-price").value,
      ccaa: $("#pp-ccaa").value || "Madrid",
      monthly_rent: $("#br-rent").value,
      investment_return_pct: $("#br-inv").value,
      horizon_years: Number($("#br-horizon").value),
    }),
  });
  $("#buy-rent-result").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Patrimonio Comprando</div><div class="kpi-value sensitive">${fmtEur(res.buy_final_net_worth)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Patrimonio Alquilando + Inv.</div><div class="kpi-value sensitive">${fmtEur(res.rent_invest_final_net_worth)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Ganador (${res.horizon_years} años)</div><div class="kpi-value">${res.winner.toUpperCase()}</div><div class="kpi-sub">Ventaja: ${fmtEur(res.net_worth_advantage)}</div></div>
    </div>
  `;
  renderBuyVsRentSvg(res.yearly_series);
}

async function runInvestor() {
  const res = await apiJson("/api/v1/calculators/investor-yield", {
    method: "POST",
    body: JSON.stringify({
      purchase_price: $("#inv-price").value,
      ccaa: $("#pp-ccaa").value || "Madrid",
      monthly_rent: $("#inv-rent").value,
      irpf_reduction_pct: Number($("#inv-red").value),
      marginal_irpf_pct: $("#inv-marg").value,
    }),
  });
  $("#investor-result").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Rentabilidad Bruta / Neta</div><div class="kpi-value">${res.gross_yield_pct} % / ${res.net_yield_pct} %</div><div class="kpi-sub">PER: ${res.per_years} años</div></div>
      <div class="kpi-card"><div class="kpi-label">Cash-flow mensual neto</div><div class="kpi-value sensitive">${fmtEur(res.monthly_cashflow_after_tax)}</div><div class="kpi-sub">ROCE: ${res.roce_cash_on_cash_pct} %</div></div>
      <div class="kpi-card"><div class="kpi-label">IRPF anual estimado</div><div class="kpi-value sensitive">${fmtEur(res.irpf_annual_tax)}</div><div class="kpi-sub">Amort. 3 %: ${fmtEur(res.annual_depreciation_3pct)}</div></div>
    </div>
  `;
}

async function downloadReport(endpoint, filename) {
  const resp = await fetch(endpoint, {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(buildCompareOfferPayload("a")),
  });
  if (!resp.ok) {
    showToast("No se pudo generar el informe", true);
    return;
  }
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
  showToast(`Descargado ${filename}`);
}

// ---------------------------------------------------------------------------
// Auth & Boot (Checks /api/v1/auth/me FIRST — Zero 401 bursts)
// ---------------------------------------------------------------------------

function updateAuthUI() {
  if (state.user) {
    $("#btn-account-top").textContent = state.user.email.split("@")[0];
    $("#auth-logged-out").style.display = "none";
    $("#auth-logged-in").style.display = "block";
    $("#auth-user-email").textContent = state.user.email;
  } else {
    $("#btn-account-top").textContent = state.lang === "en" ? "Sign in" : "Entrar";
    $("#auth-logged-out").style.display = "block";
    $("#auth-logged-in").style.display = "none";
  }
}

async function checkAuthFirst() {
  try {
    const me = await apiJson("/api/v1/auth/me");
    state.user = me.authenticated ? me.user : null;
  } catch {
    state.user = null;
  }
  updateAuthUI();
}

async function loadDemoMadrid() {
  $("#demo-badge").style.display = "inline-flex";
  $("#pp-price").value = "280000";
  $("#pp-ccaa").value = "Madrid";
  $("#am-label").value = "Demo Madrid (280.000 €)";
  $("#am-capital").value = "224000";
  $("#am-tin").value = "3.45";
  $("#am-spread").value = "0.75";
  $("#am-modality").value = "mixta";
  $("#cmp-price").value = "280000";
  $("#cmp-a-mod").value = "fija";
  $("#cmp-a-tin").value = "2.65";
  $("#cmp-b-mod").value = "mixta";
  $("#cmp-b-tin").value = "2.10";
  $("#ea-amount").value = "10000";
  await Promise.all([evaluateControlCenter(), runPrePurchase(), runCompare(), runAmortization()]);
  showToast("Modo Demo 1-clic cargado: Vivienda 280.000 € en Madrid");
}

async function boot() {
  await checkAuthFirst();

  // Populate 19 CCAA dropdown
  try {
    const ccaaList = await apiJson("/api/v1/ccaa");
    const select = $("#pp-ccaa");
    select.innerHTML = ccaaList
      .map((c) => `<option value="${c.name}"${c.name === "Madrid" ? " selected" : ""}>${c.name} (ITP ${c.itp_general_pct}%)</option>`)
      .join("");
  } catch {
    showToast("No se pudo cargar el catálogo de CCAA", true);
  }

  // Navigation listeners
  $$("[data-view]").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  $("#btn-privacy").addEventListener("click", togglePrivacy);
  $("#btn-lang").addEventListener("click", () => applyLang(state.lang === "es" ? "en" : "es"));
  $("#btn-demo").addEventListener("click", loadDemoMadrid);

  document.addEventListener("keydown", (e) => {
    if (e.key.toLowerCase() === "p" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) {
      togglePrivacy();
    }
  });

  // Form bindings
  $("#form-active-mortgage").addEventListener("submit", (e) => {
    e.preventDefault();
    evaluateControlCenter().catch((err) => showToast(err.message, true));
  });
  $("#form-precompra").addEventListener("submit", (e) => {
    e.preventDefault();
    runPrePurchase().catch((err) => showToast(err.message, true));
  });
  $("#form-offplan").addEventListener("submit", (e) => {
    e.preventDefault();
    runOffPlan().catch((err) => showToast(err.message, true));
  });
  $("#form-compare").addEventListener("submit", (e) => {
    e.preventDefault();
    runCompare().catch((err) => showToast(err.message, true));
  });
  $("#form-amort").addEventListener("submit", (e) => {
    e.preventDefault();
    runAmortization().catch((err) => showToast(err.message, true));
  });
  $("#form-subrog").addEventListener("submit", (e) => {
    e.preventDefault();
    runSubrogation().catch((err) => showToast(err.message, true));
  });
  $("#form-irav").addEventListener("submit", (e) => {
    e.preventDefault();
    runIrav().catch((err) => showToast(err.message, true));
  });
  $("#form-buy-rent").addEventListener("submit", (e) => {
    e.preventDefault();
    runBuyVsRent().catch((err) => showToast(err.message, true));
  });
  $("#form-investor").addEventListener("submit", (e) => {
    e.preventDefault();
    runInvestor().catch((err) => showToast(err.message, true));
  });

  // FEIN PDF upload (strictly in RAM)
  $("#btn-parse-fein").addEventListener("click", async () => {
    const fileInput = $("#fein-file");
    if (!fileInput.files.length) {
      showToast("Selecciona un archivo PDF FEIN primero", true);
      return;
    }
    const fd = new FormData();
    fd.append("file", fileInput.files[0]);
    try {
      const resp = await fetch("/api/v1/fein/parse", { method: "POST", body: fd, credentials: "same-origin" });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "Error al leer FEIN");
      if (data.tin_pct) $("#cmp-a-tin").value = data.tin_pct;
      if (data.term_years) $("#cmp-years").value = data.term_years;
      $("#fein-result").innerHTML = `<div class="alert-card info"><strong>Banco: ${data.bank_detected}</strong> · Estado: ${data.status} · TIN: ${data.tin_pct ?? "revisar"} % · TAE: ${data.tae_pct ?? "revisar"} %</div>`;
      showToast("FEIN procesado en memoria (0 bytes guardados)");
    } catch (err) {
      showToast(err.message, true);
    }
  });

  // Copy & Export buttons
  $("#btn-copy-control").addEventListener("click", async () => {
    await navigator.clipboard?.writeText(state.lastControlSummary || "HomeTracker");
    showToast("Resumen copiado al portapapeles");
  });
  $("#btn-copy-compare").addEventListener("click", async () => {
    await navigator.clipboard?.writeText(state.lastCompareSummary || "HomeTracker");
    showToast("Comparativa copiada al portapapeles");
  });
  $("#btn-dl-pdf").addEventListener("click", () => downloadReport("/api/v1/reports/pdf", "hometracker-informe.pdf"));
  $("#btn-dl-excel").addEventListener("click", () => downloadReport("/api/v1/reports/excel", "hometracker-amortizacion.xlsx"));

  // Save active mortgage to account
  $("#btn-save-active").addEventListener("click", async () => {
    if (!state.user) {
      $("#auth-modal").classList.add("open");
      showToast("Inicia sesión para guardar tu hipoteca activa");
      return;
    }
    try {
      await apiJson("/api/v1/active-mortgages", {
        method: "POST",
        body: JSON.stringify({
          label: $("#am-label").value,
          signing_date: $("#am-date").value,
          initial_capital: $("#am-capital").value,
          term_months: Number($("#am-months").value),
          modality: $("#am-modality").value,
          tin_annual: $("#am-tin").value,
          spread: $("#am-spread").value,
          net_monthly_income: $("#am-income").value,
          is_pre_2013: $("#am-pre2013").checked,
        }),
      });
      showToast("Hipoteca guardada en tu Centro de Control");
    } catch (err) {
      showToast(err.message, true);
    }
  });

  // Auth modal bindings
  const openModal = () => $("#auth-modal").classList.add("open");
  const closeModal = () => {
    $("#auth-modal").classList.remove("open");
    state.deleteConfirmArmed = false;
  };
  $("#btn-account-top").addEventListener("click", openModal);
  $("#btn-auth-sidebar").addEventListener("click", openModal);
  $("#btn-close-modal").addEventListener("click", closeModal);
  $("#btn-toggle-reg").addEventListener("click", () => {
    state.isRegisterMode = !state.isRegisterMode;
    $("#register-extra").style.display = state.isRegisterMode ? "flex" : "none";
    $("#btn-auth-submit").textContent = state.isRegisterMode ? "Crear cuenta" : "Iniciar sesión";
    $("#btn-toggle-reg").textContent = state.isRegisterMode ? "Ya tengo cuenta" : "Crear cuenta nueva";
  });

  $("#form-login").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const endpoint = state.isRegisterMode ? "/api/v1/auth/register" : "/api/v1/auth/login";
      const body = {
        email: $("#login-email").value,
        password: $("#login-pass").value,
        ...(state.isRegisterMode ? { privacy_accepted: $("#reg-privacy").checked } : {}),
      };
      const res = await apiJson(endpoint, { method: "POST", body: JSON.stringify(body) });
      state.user = res.user;
      updateAuthUI();
      closeModal();
      showToast("Sesión iniciada correctamente");
    } catch (err) {
      showToast(err.message, true);
    }
  });

  $("#btn-logout").addEventListener("click", async () => {
    await apiJson("/api/v1/auth/logout", { method: "POST" });
    state.user = null;
    updateAuthUI();
    closeModal();
    showToast("Sesión cerrada");
  });

  $("#btn-logout-all").addEventListener("click", async () => {
    await apiJson("/api/v1/auth/logout-all", { method: "POST" });
    state.user = null;
    updateAuthUI();
    closeModal();
    showToast("Todas las sesiones revocadas");
  });

  $("#btn-gdpr-export").addEventListener("click", async () => {
    const data = await apiJson("/api/v1/auth/gdpr/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "hometracker-rgpd-export.json";
    a.click();
    URL.revokeObjectURL(url);
    showToast("Datos exportados (Art. 20 RGPD)");
  });

  $("#btn-gdpr-delete").addEventListener("click", async () => {
    if (!state.deleteConfirmArmed) {
      state.deleteConfirmArmed = true;
      showToast("Pulsa de nuevo 'Eliminar cuenta' para confirmar borrado permanente (Art. 17 RGPD)", true);
      return;
    }
    await apiJson("/api/v1/auth/gdpr/delete", { method: "DELETE" });
    state.user = null;
    updateAuthUI();
    closeModal();
    showToast("Cuenta y datos eliminados permanentemente");
  });

  // Register Service Worker
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }

  // Handle /register direct route or ?demo=1
  if (window.location.pathname === "/register") {
    state.isRegisterMode = true;
    $("#register-extra").style.display = "flex";
    $("#btn-auth-submit").textContent = "Crear cuenta";
    openModal();
  }

  const params = new URLSearchParams(window.location.search);
  if (params.get("demo") === "1") {
    await loadDemoMadrid();
  } else {
    await evaluateControlCenter();
  }
}

boot();
