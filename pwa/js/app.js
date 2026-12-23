/* HomeTracker v2 PWA — Vanilla ES Module (Split-Screen Auth, Exclusive Admin, Native Mobile UX) */

const I18N = {
  es: {
    auth_lead: "Control integral de tu compra de vivienda, comparativa privada de ofertas FEIN y monitorización proactiva de tu hipoteca viva con precisión Decimal.",
    auth_google_btn: "Continuar con Google",
    tab_signin: "Iniciar Sesión",
    tab_signup: "Crear Cuenta",
    btn_enter_safe: "Entrar en mi espacio seguro",
    btn_guest: "✨ Entrar sin cuenta",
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
    nav_account_group: "Cuenta y Ayuda",
    nav_guide: "Guía y Ayuda",
    nav_security: "Seguridad",
    btn_account: "Seguridad / RGPD",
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
    auth_lead: "End-to-end Spain home purchase taxes, private RAM-only FEIN comparison and proactive AI monitoring of your active mortgage in pure Decimal.",
    auth_google_btn: "Continue with Google",
    tab_signin: "Sign In",
    tab_signup: "Create Account",
    btn_enter_safe: "Enter my secure space",
    btn_guest: "✨ Continue without account",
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
    nav_account_group: "Account & Help",
    nav_guide: "Guide & Help",
    nav_security: "Security",
    btn_account: "Security / GDPR",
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

const HELP_TOPICS = {
  bde: {
    title: "🚦 Semáforo BdE (30 % / 35 %) y Estrés Euríbor",
    body: "El Banco de España recomienda no superar el 30 % de tus ingresos netos en la cuota hipotecaria (Verde). Entre el 30 % y 35 % es zona de precaución (Ámbar) y más del 35 % es riesgo alto (Rojo). El test de estrés te muestra tu cuota si el Euríbor subiera hasta el 5 %.",
  },
  ccaa: {
    title: "🏛️ Impuestos y Ahorro Inicial por CCAA",
    body: "Además del 20 % de entrada (con LTV 80 %), debes sumar entre un 8 % y un 12 % en impuestos (ITP en segunda mano, o IVA/IGIC/IPSI + AJD en obra nueva) más gastos de notaría, registro, gestoría y tasación.",
  },
  fein: {
    title: "📄 Lector FEIN en RAM y TAE Real",
    body: "Tu PDF FEIN se lee exclusivamente en memoria RAM sin guardarse en disco y redactando cualquier dato personal (Zero-PII). Así calculamos la TAE real descontando el sobrecoste de seguros vinculados frente al mercado libre y generamos el email de negociación.",
  },
  lcci: {
    title: "📉 Amortización Anticipada y Topes LCCI",
    body: "Reducir plazo ahorra siempre más intereses totales; reducir cuota alivia tu liquidez mensual. La Ley 5/2019 (LCCI) topa la comisión máxima al 2 %/1,5 % en fijas y 0,25 %/0,15 % en variables. Si firmaste antes de 2013, puedes deducirte el 15 % hasta 9.040 €/año.",
  },
  subrogacion: {
    title: "🔄 Regla de Subrogación (< 36 meses)",
    body: "Al cambiar tu hipoteca de banco pagas principalmente la nueva tasación (~350 €) y la posible comisión LCCI. Si recuperas ese coste en menos de 36 meses gracias al ahorro mensual, la subrogación suele ser claramente rentable.",
  },
  alquiler: {
    title: "🏠 Alquiler LAU / IRAV e Inversor IRPF",
    body: "Los contratos posteriores a mayo de 2023 se actualizan con el índice IRAV del INE (preaviso de 1 mes). Para propietarios inversores, el Art. 23 LIRPF aplica reducciones del 50 % al 90 % tras deducir gastos y el 3 % de amortización.",
  },
};

const TOUR_STEPS = [
  {
    view: "control",
    title: "🛡️ 1. Centro de Control + Asistente IA",
    body: "Aquí vigilas tu hipoteca viva: capital pendiente, semáforo del Banco de España (30 %/35 %), gráfica oficial del Euríbor (BCE) e IRAV (INE) y alertas proactivas de ahorro.",
  },
  {
    view: "precompra",
    title: "🏠 2. Pre-compra (19 CCAA) y Obra Nueva",
    body: "Calcula al céntimo en Decimal el ITP, IVA/IGIC/IPSI, AJD y ahorro inicial exacto en las 19 comunidades autónomas, además del calendario de pagos en obra nueva sobre plano.",
  },
  {
    view: "comparador",
    title: "⚖️ 3. Lector FEIN en RAM y Negociador IA",
    body: "Sube tu PDF FEIN sin guardarlo en el servidor (Zero-PII), compara la TAE real descontando seguros caros del banco y genera con 1 clic el email exacto para negociar mejores condiciones.",
  },
  {
    view: "amortizacion",
    title: "📉 4. Amortización LCCI y Subrogación",
    body: "Compara reducir plazo vs. reducir cuota con los topes legales de la Ley 5/2019, deducción Pre-2013, «Amortizar vs. Invertir» y el mes exacto de break-even si cambias de banco.",
  },
  {
    view: "alquiler",
    title: "🧭 5. Calculadoras Gratuitas (LAU, Comprar vs. Alquilar e Inversor)",
    body: "En el menú lateral (o botón «Más» en móvil) tienes también actualización de alquiler IRAV, comparativa Comprar vs. Alquilar a 30 años y rentabilidad neta inversora tras IRPF.",
  },
  {
    view: "seguridad",
    title: "📚 6. Guía Rápida y 🛡️ Seguridad RGPD",
    body: "Tienes botones «?» de ayuda en cada sección, una Guía completa y esta pantalla de Seguridad para gestionar tu perfil, contraseña, sesiones y derechos RGPD. ¡Puedes relanzar esta visita guiada cuando quieras!",
  },
];

const state = {
  lang: "es",
  user: null,
  googleOauthEnabled: false,
  emailVerificationRequired: false,
  isRegisterMode: false,
  deleteConfirmArmed: false,
  adminDeleteConfirmId: null,
  activeHelpTopic: "fein",
  tourIndex: 0,
  lastControlSummary: "",
  lastCompareSummary: "",
  lastNegotiationEmail: "",
  detectedBankName: "tu banco",
  macroEuribor: "2.45",
};

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function esc(val) {
  return String(val ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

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
    const err = new Error(data.detail || `Error HTTP ${resp.status}`);
    err.status = resp.status;
    err.twoFactorRequired = resp.headers.get("X-2FA-Required") === "true";
    throw err;
  }
  return data;
}

function applyLang(lang) {
  state.lang = lang;
  $("#btn-lang").textContent = lang.toUpperCase();
  $("#auth-lang-es")?.classList.toggle("active", lang === "es");
  $("#auth-lang-en")?.classList.toggle("active", lang === "en");
  const dict = I18N[lang] || I18N.es;
  $$("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (dict[key]) el.textContent = dict[key];
  });
  updateDashHero();
}

function updateDashHero() {
  const titleEl = $("#dash-hero-title");
  const subEl = $("#dash-hero-sub");
  if (!titleEl || !subEl) return;
  const ccaa = localStorage.getItem("ht_default_ccaa") || $("#pp-ccaa")?.value || "Madrid";
  const rawName = (state.user?.full_name || "").trim();
  const firstName = rawName ? rawName.split(/\s+/)[0] : state.user?.email ? state.user.email.split("@")[0] : "";
  if (state.lang === "en") {
    titleEl.textContent = firstName ? `Hello, ${firstName}` : "Welcome to HomeTracker";
    subEl.textContent = `Spain Mortgage Copilot · ${ccaa}`;
  } else {
    titleEl.textContent = firstName ? `Hola, ${firstName}` : "Bienvenido a HomeTracker";
    subEl.textContent = `Copiloto hipotecario · ${ccaa}`;
  }
}

function showAuthScreen(registerMode = false) {
  state.isRegisterMode = registerMode;
  $("#auth-screen").classList.add("active");
  $("#app-shell").classList.remove("active");
  $("#bottom-nav").style.display = "none";
  updateAuthTabsUI();
}

function showAppShell() {
  $("#auth-screen").classList.remove("active");
  $("#app-shell").classList.add("active");
  $("#bottom-nav").style.display = "";
}

function updateAuthTabsUI() {
  $("#tab-signin").classList.toggle("active", !state.isRegisterMode);
  $("#tab-signup").classList.toggle("active", state.isRegisterMode);
  $("#auth-name-wrap").style.display = state.isRegisterMode ? "block" : "none";
  const showOtp = state.isRegisterMode && state.emailVerificationRequired;
  const otpWrap = $("#auth-otp-wrap");
  if (otpWrap) otpWrap.style.display = showOtp ? "block" : "none";
  const otpInput = $("#auth-otp");
  if (otpInput) otpInput.required = showOtp;
  $("#auth-rgpd-wrap").style.display = state.isRegisterMode ? "flex" : "none";
  $("#btn-auth-screen-submit").textContent = state.isRegisterMode
    ? state.lang === "en" ? "Create my secure account" : "Crear mi cuenta segura"
    : state.lang === "en" ? "Enter my secure space" : "Entrar en mi espacio seguro";
}

function switchView(viewName) {
  if (viewName === "admin" && !state.user?.is_admin) {
    showToast("Acceso restringido a administradores", true);
    return;
  }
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
  if (viewName === "admin") {
    loadAdminOverview().catch((err) => showToast(err.message, true));
  }
  if (viewName === "seguridad" && state.user) {
    loadActiveSessions().catch(() => {});
  }
  if (viewName === "comparador" && state.user) {
    loadSavedScenarios().catch(() => {});
  }
}

function togglePrivacy() {
  document.body.classList.toggle("privacy-mode");
  const on = document.body.classList.contains("privacy-mode");
  $("#btn-privacy").textContent = on ? "🙈" : "👁️";
  showToast(on ? "Modo privacidad activado" : "Modo privacidad desactivado");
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
        <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="7" fill="${color}" stroke="#0B1120" stroke-width="2">
          <title>Euríbor ${s.euribor_pct}% → ${fmtEur(s.monthly_payment)}/mes (${s.effort_ratio_pct}%)</title>
        </circle>
        <text x="${x.toFixed(1)}" y="${h - 10}" fill="#94A3B8" font-size="11" text-anchor="middle">${s.euribor_pct}%</text>
        <text x="${x.toFixed(1)}" y="${(y - 11).toFixed(1)}" fill="#F8FAFC" font-size="10" text-anchor="middle">${s.effort_ratio_pct}%</text>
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
  const maxVal = Math.max(...series.flatMap((p) => [Number(p.buy_net_worth), Number(p.rent_invest_net_worth)]), 1);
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

function renderEuriborHistorySvg(points) {
  const el = $("#chart-euribor-history");
  if (!el || !points || !points.length) return;
  const w = 640;
  const h = 185;
  const padL = 46;
  const padR = 20;
  const padT = 22;
  const padB = 30;
  const vals = points.map((p) => Number(p.value_pct));
  const minV = Math.max(0, Math.min(...vals) - 0.35);
  const maxV = Math.max(...vals) + 0.35;
  const span = Math.max(0.2, maxV - minV);
  const xStep = (w - padL - padR) / Math.max(1, points.length - 1);
  const toY = (v) => h - padB - ((v - minV) / span) * (h - padT - padB);
  const pts = points.map((p, i) => [padL + i * xStep, toY(Number(p.value_pct)), p]);
  const line = pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const dots = pts
    .map(([x, y, p], idx) => {
      const showLabel = idx === 0 || idx === pts.length - 1 || idx % Math.max(1, Math.floor(pts.length / 4)) === 0;
      return `
        <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4.5" fill="#34D399" stroke="#0B1120" stroke-width="1.5">
          <title>${p.period}: ${p.value_pct} %</title>
        </circle>
        ${showLabel ? `<text x="${x.toFixed(1)}" y="${h - 8}" fill="#94A3B8" font-size="10" text-anchor="middle">${p.period}</text>` : ""}
        ${idx === pts.length - 1 ? `<text x="${(x - 4).toFixed(1)}" y="${(y - 10).toFixed(1)}" fill="#34D399" font-size="11" font-weight="700" text-anchor="end">${p.value_pct}%</text>` : ""}
      `;
    })
    .join("");
  el.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Evolución Euríbor 12M BCE">
      <polyline fill="none" stroke="#10B981" stroke-width="3" points="${line}" />
      ${dots}
    </svg>
  `;
}

async function loadMacroRates() {
  try {
    const data = await apiJson("/api/v1/macro-rates");
    state.macroEuribor = data.euribor_12m.value_pct;
    $("#euribor-ref-badge").textContent = `Euríbor 12M: ${data.euribor_12m.value_pct} % (${data.euribor_12m.period_label})`;
    $("#irav-ref-badge").textContent = `IRAV INE: ${data.irav.value_pct} % · IPC: ${data.ipc.value_pct} %`;
    $("#macro-sources-sub").textContent = `Fuente: ${data.euribor_12m.source} & ${data.irav.source}`;
    if ($("#irav-rate")) $("#irav-rate").value = data.irav.value_pct;
    renderEuriborHistorySvg(data.euribor_history);
  } catch {
    // Non-blocking fallback
  }
}

async function runNegotiatorAI() {
  const btn = $("#btn-negotiate-ai");
  const prevText = btn.textContent;
  btn.disabled = true;
  btn.textContent = "⏳ Auditando oferta...";
  try {
    const res = await apiJson("/api/v1/negotiate/email", {
      method: "POST",
      body: JSON.stringify({
        bank_name: state.detectedBankName || "tu banco",
        offer: buildCompareOfferPayload("a"),
        competitor_tin_pct: $("#cmp-b-tin").value || null,
        competitor_name: "Oferta B",
        lang: state.lang,
      }),
    });
    state.lastNegotiationEmail = `Asunto: ${res.email_subject}\n\n${res.email_body}`;
    const modeBadge = res.cached
      ? '<span class="badge-blue">Caché SHA-256 (0 tokens)</span>'
      : res.ai_generated
        ? '<span class="badge-green">✨ Redactado con Gemini Zero-PII</span>'
        : '<span class="badge-amber">Plantilla determinista</span>';
    const findingsHtml = (res.findings || [])
      .map(
        (f) =>
          `<div class="alert-card ${f.severity === "high" ? "warning" : "info"}"><strong>${esc(f.title)}</strong> (${fmtEur(f.impact_eur)})<p style="margin:0.25rem 0 0;color:var(--muted);font-size:0.83rem;">${esc(f.detail)}</p></div>`
      )
      .join("");
    $("#negotiator-result").innerHTML = `
      <div class="panel" style="margin-bottom:0;border-color:var(--border-accent);">
        <div class="panel-header">
          <div>
            <h3 class="panel-title">✉️ Auditoría FEIN y Email de Negociación Bancaria</h3>
            <p class="panel-sub">Margen negociable detectado: <strong>${fmtEur(res.total_negotiable_saving_eur)}</strong></p>
          </div>
          ${modeBadge}
        </div>
        ${findingsHtml}
        <div style="background:rgba(15,23,42,0.9);border:1px solid var(--border);border-radius:10px;padding:0.9rem;margin-top:0.75rem;">
          <div style="font-size:0.82rem;color:var(--emerald-bright);font-weight:700;margin-bottom:0.4rem;">Asunto: ${esc(res.email_subject)}</div>
          <pre style="margin:0;white-space:pre-wrap;font-family:inherit;font-size:0.84rem;color:var(--text);line-height:1.55;">${esc(res.email_body)}</pre>
        </div>
        <div class="actions-bar">
          <button class="btn btn-primary btn-sm" type="button" id="btn-copy-nego-email">📋 Copiar email para el banco</button>
        </div>
      </div>
    `;
    $("#btn-copy-nego-email").addEventListener("click", async () => {
      await navigator.clipboard?.writeText(state.lastNegotiationEmail);
      showToast("Email de negociación copiado al portapapeles");
    });
    showToast("Auditoría FEIN y email listos");
  } catch (err) {
    showToast(err.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = prevText;
  }
}

// ---------------------------------------------------------------------------
// Saved Active Mortgages & Admin Overview
// ---------------------------------------------------------------------------

async function loadSavedMortgages() {
  const panel = $("#saved-mortgages-panel");
  if (!state.user) {
    panel.style.display = "none";
    return;
  }
  try {
    const list = await apiJson("/api/v1/active-mortgages");
    if (!list.length) {
      panel.style.display = "none";
      return;
    }
    panel.style.display = "block";
    $("#saved-mortgages-list").innerHTML = list
      .map(
        (m) => `
      <div class="alert-card info" style="display:flex;justify-content:space-between;align-items:center;gap:0.75rem;flex-wrap:wrap;">
        <div>
          <strong>${esc(m.label)}</strong> · <span class="sensitive">${fmtEur(m.current_balance)}</span> (${esc(m.current_tin_pct)} % · ${esc(m.modality)})
        </div>
        <div style="display:flex;gap:0.4rem;">
          <button class="btn btn-sm btn-danger" type="button" data-del-mtg="${esc(m.mortgage_id)}">Eliminar</button>
        </div>
      </div>`
      )
      .join("");
    $$("[data-del-mtg]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await apiJson(`/api/v1/active-mortgages/${btn.dataset.delMtg}`, { method: "DELETE" });
        showToast("Hipoteca eliminada");
        await loadSavedMortgages();
      });
    });
  } catch {
    panel.style.display = "none";
  }
}

async function loadAdminOverview() {
  if (!state.user?.is_admin) return;
  const data = await apiJson("/api/v1/admin/overview");
  const k = data.kpis;
  const s = data.system;
  $("#admin-sys-meta").textContent = `${s.app_env.toUpperCase()} · ${s.db_backend} · Gemini: ${s.gemini_enabled ? "ON" : "OFF"} · Google OAuth: ${s.google_oauth_enabled ? "ON" : "OFF"}`;
  $("#admin-euribor-input").value = s.default_euribor_pct;

  $("#admin-kpis").innerHTML = `
    <div class="kpi-card"><div class="kpi-label">Usuarios totales</div><div class="kpi-value">${k.total_users}</div><div class="kpi-sub">Google OAuth: ${k.google_users}</div></div>
    <div class="kpi-card"><div class="kpi-label">Sesiones activas</div><div class="kpi-value">${k.active_sessions}</div><div class="kpi-sub">Logins 24h: ${k.login_attempts_24h} (${k.failed_logins_24h} fallos)</div></div>
    <div class="kpi-card"><div class="kpi-label">Hipotecas activas</div><div class="kpi-value">${k.total_active_mortgages}</div><div class="kpi-sub">Alertas IA: ${k.total_alerts}</div></div>
    <div class="kpi-card"><div class="kpi-label">Escenarios guardados</div><div class="kpi-value">${k.total_scenarios}</div><div class="kpi-sub">Euríbor ref: ${s.default_euribor_pct} %</div></div>
  `;

  state.adminDeleteConfirmId = null;
  $("#admin-users-table").innerHTML = `
    <table>
      <thead><tr><th>Email</th><th>Método</th><th>Hipotecas</th><th>Escenarios</th><th>Alta</th><th>Acciones</th></tr></thead>
      <tbody>
        ${data.users
          .map(
            (u) =>
              `<tr><td>${esc(u.email)}${u.is_admin ? ' <span class="badge-green">ADMIN</span>' : ""}</td><td>${esc(u.auth_method)}</td><td>${Number(u.mortgages_count)}</td><td>${Number(u.scenarios_count)}</td><td>${esc(u.created_at.slice(0, 10))}</td><td>${
                u.is_admin
                  ? '<span style="color:var(--muted);font-size:0.78rem;">Protegido</span>'
                  : `<button class="btn btn-sm btn-danger" type="button" data-del-user="${esc(u.id)}" data-del-email="${esc(u.email)}">Eliminar</button>`
              }</td></tr>`
          )
          .join("")}
      </tbody>
    </table>
  `;

  $$("[data-del-user]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const uid = btn.dataset.delUser;
      const email = btn.dataset.delEmail;
      if (state.adminDeleteConfirmId !== uid) {
        state.adminDeleteConfirmId = uid;
        btn.textContent = "¿Confirmar?";
        showToast(`Pulsa de nuevo '¿Confirmar?' para borrar a ${email} permanentemente`, true);
        return;
      }
      try {
        await apiJson(`/api/v1/admin/users/${uid}`, { method: "DELETE" });
        state.adminDeleteConfirmId = null;
        showToast(`Usuario ${email} eliminado`);
        await loadAdminOverview();
      } catch (err) {
        showToast(err.message, true);
      }
    });
  });

  $("#admin-audit-table").innerHTML = `
    <table>
      <thead><tr><th>Fecha</th><th>Acción</th><th>Detalle</th><th>Usuario</th></tr></thead>
      <tbody>
        ${data.audit_logs
          .map(
            (a) =>
              `<tr><td>${esc(a.created_at.replace("T", " ").slice(0, 19))}</td><td><span class="badge-blue">${esc(a.action)}</span></td><td>${esc(a.detail)}</td><td>${esc(a.user_id)}</td></tr>`
          )
          .join("")}
      </tbody>
    </table>
  `;
}

// ---------------------------------------------------------------------------
// Core Calculators & Comparator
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
        return `<div class="alert-card ${esc(a.severity)}"><strong>${esc(title)}</strong><p style="margin:0.35rem 0 0;color:var(--muted);font-size:0.85rem;">${esc(summary)}</p></div>`;
      })
      .join("");
  }

  state.lastControlSummary = `HomeTracker · ${snap.label}: Capital vivo ${fmtEur(snap.current_balance)}, Cuota ${fmtEur(snap.current_monthly_payment)}/mes, Esfuerzo ${snap.effort_ratio_pct}% (${snap.effort_semaforo.toUpperCase()}).`;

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

function buildSelectedVinculaciones() {
  const items = [];
  if ($("#vinc-nomina")?.checked) {
    items.push({ name: "Nómina domiciliada", tin_reduction_bps: "30", annual_cost_bank: "0", annual_cost_market: "0" });
  }
  if ($("#vinc-hogar")?.checked) {
    items.push({
      name: "Seguro de Hogar",
      tin_reduction_bps: "15",
      annual_cost_bank: $("#vinc-hogar-bank")?.value || "380",
      annual_cost_market: $("#vinc-hogar-mkt")?.value || "220",
    });
  }
  if ($("#vinc-vida")?.checked) {
    items.push({
      name: "Seguro de Vida",
      tin_reduction_bps: "15",
      annual_cost_bank: $("#vinc-vida-bank")?.value || "650",
      annual_cost_market: $("#vinc-vida-mkt")?.value || "200",
    });
  }
  return items;
}

async function loadSavedScenarios() {
  const panel = $("#saved-scenarios-panel");
  if (!panel || !state.user) {
    if (panel) panel.style.display = "none";
    return;
  }
  try {
    const list = await apiJson("/api/v1/scenarios");
    if (!list.length) {
      panel.style.display = "none";
      return;
    }
    panel.style.display = "block";
    $("#saved-scenarios-list").innerHTML = list
      .map(
        (s) => `
      <div class="alert-card info" style="display:flex;justify-content:space-between;align-items:center;gap:0.75rem;flex-wrap:wrap;">
        <div>
          <strong>${esc(s.name)}</strong> · <span style="color:var(--muted);font-size:0.8rem;">${esc(s.created_at.slice(0, 10))}</span>
        </div>
        <div style="display:flex;gap:0.4rem;">
          <button class="btn btn-sm" type="button" data-load-scn="${esc(s.id)}">Cargar</button>
          <button class="btn btn-sm btn-danger" type="button" data-del-scn="${esc(s.id)}">Eliminar</button>
        </div>
      </div>`
      )
      .join("");
    $$("[data-load-scn]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const found = list.find((item) => item.id === btn.dataset.loadScn);
        if (!found?.payload) return;
        const p = found.payload;
        if (p.price) $("#cmp-price").value = p.price;
        if (p.ltv) $("#cmp-ltv").value = p.ltv;
        if (p.years) $("#cmp-years").value = p.years;
        if (p.a_mod) $("#cmp-a-mod").value = p.a_mod;
        if (p.a_tin) $("#cmp-a-tin").value = p.a_tin;
        if (p.b_mod) $("#cmp-b-mod").value = p.b_mod;
        if (p.b_tin) $("#cmp-b-tin").value = p.b_tin;
        await runCompare();
        showToast(`Comparativa "${found.name}" cargada`);
      });
    });
    $$("[data-del-scn]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await apiJson(`/api/v1/scenarios/${btn.dataset.delScn}`, { method: "DELETE" });
        showToast("Comparativa eliminada");
        await loadSavedScenarios();
      });
    });
  } catch {
    panel.style.display = "none";
  }
}

async function loadActiveSessions() {
  if (!state.user) return;
  try {
    const res = await apiJson("/api/v1/auth/sessions");
    const sub = $("#sec-sessions-sub");
    if (sub) {
      sub.textContent = `Sesiones activas: ${res.active_count} · Aislamiento PostgreSQL RLS · Cookies HttpOnly · FEIN 100 % en RAM.`;
    }
  } catch {
    // Non-blocking
  }
}

function buildCompareOfferPayload(prefix) {
  return {
    property_price: $("#cmp-price").value,
    ltv_pct: $("#cmp-ltv").value,
    term_years: Number($("#cmp-years").value),
    modality: $(`#cmp-${prefix}-mod`).value,
    tin_base_pct: $(`#cmp-${prefix}-tin`).value,
    euribor_pct: state.macroEuribor || "2.45",
    spread_pct: "0.65",
    mixed_fixed_years: 10,
    vinculaciones: prefix === "a" ? buildSelectedVinculaciones() : [],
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
  const verdictsHtml = (res.result_a.vinculaciones_verdicts || [])
    .map(
      (v) =>
        `<span class="${v.worth_it ? "badge-green" : "badge-red"}" style="margin:0.2rem 0.3rem 0 0;">${esc(v.name)}: ${v.worth_it ? "Compensa" : "No compensa"} (${esc(v.net_annual_benefit)} €/año)</span>`
    )
    .join("");
  $("#compare-result").innerHTML = `
    <div class="alert-card info"><strong>🏆 ${esc(res.summary)}</strong>${verdictsHtml ? `<div style="margin-top:0.5rem;">${verdictsHtml}</div>` : ""}</div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Métrica</th><th>Oferta A (${res.result_a.modality})</th><th>Oferta B (${res.result_b.modality})</th></tr></thead>
        <tbody>
          <tr><td>TIN bonificado</td><td>${res.result_a.tin_bonified_pct} %</td><td>${res.result_b.tin_bonified_pct} %</td></tr>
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
  const isAdmin = Boolean(state.user?.is_admin);
  $("#nav-admin-btn").style.display = isAdmin ? "flex" : "none";
  $("#nav-admin-sep").style.display = isAdmin ? "block" : "none";
  $("#sheet-admin-btn").style.display = isAdmin ? "flex" : "none";

  const secOut = $("#sec-logged-out");
  const secIn = $("#sec-logged-in");

  if (state.user) {
    $("#btn-account-top").textContent = isAdmin ? "👑 Admin" : state.user.email.split("@")[0];
    if (secOut) secOut.style.display = "none";
    if (secIn) secIn.style.display = "block";
    if ($("#sec-user-email")) $("#sec-user-email").textContent = state.user.email;
    if ($("#sec-role-badge")) {
      $("#sec-role-badge").textContent = isAdmin ? "ADMIN · RLS" : "RLS ACTIVO";
    }
    if ($("#sec-fullname")) $("#sec-fullname").value = state.user.full_name || "";
    if ($("#sec-lang")) $("#sec-lang").value = state.user.preferred_lang || state.lang;
    const totpOn = Boolean(state.user.totp_enabled);
    if ($("#sec-2fa-badge")) {
      $("#sec-2fa-badge").textContent = totpOn ? "2FA: Activo" : "2FA: Inactivo";
      $("#sec-2fa-badge").className = totpOn ? "badge-green" : "badge-blue";
    }
    if ($("#btn-2fa-start-setup")) $("#btn-2fa-start-setup").style.display = totpOn ? "none" : "inline-flex";
    if ($("#sec-2fa-disable-wrap")) $("#sec-2fa-disable-wrap").style.display = totpOn ? "inline-flex" : "none";
    if (totpOn && $("#sec-2fa-setup-box")) $("#sec-2fa-setup-box").style.display = "none";
  } else {
    $("#btn-account-top").textContent = state.lang === "en" ? "Sign in" : "Entrar";
    if (secOut) secOut.style.display = "block";
    if (secIn) secIn.style.display = "none";
  }

  $("#btn-auth-google").style.display = state.googleOauthEnabled ? "flex" : "none";
  updateDashHero();
}

function openHelpPopover(topicKey) {
  const topic = HELP_TOPICS[topicKey] || HELP_TOPICS.fein;
  state.activeHelpTopic = topicKey;
  $("#help-pop-title").textContent = topic.title;
  $("#help-pop-body").textContent = topic.body;
  $("#help-popover").classList.add("open");
}

function closeHelpPopover() {
  $("#help-popover").classList.remove("open");
}

function renderTourStep() {
  const step = TOUR_STEPS[state.tourIndex] || TOUR_STEPS[0];
  const total = TOUR_STEPS.length;
  switchView(step.view);
  $("#tour-step-pill").textContent = `Paso ${state.tourIndex + 1} de ${total}`;
  $("#tour-bar").style.width = `${(((state.tourIndex + 1) / total) * 100).toFixed(1)}%`;
  $("#tour-title").textContent = step.title;
  $("#tour-body").textContent = step.body;
  $("#btn-tour-prev").style.visibility = state.tourIndex === 0 ? "hidden" : "visible";
  $("#btn-tour-next").textContent = state.tourIndex === total - 1 ? "¡Empezar!" : "Siguiente →";
}

function startTour() {
  state.tourIndex = 0;
  $("#tour-overlay").classList.add("open");
  renderTourStep();
}

function closeTour(markDone = true) {
  $("#tour-overlay").classList.remove("open");
  if (markDone && state.user?.email) {
    try {
      localStorage.setItem(`ht_tour_done_${state.user.email}`, "1");
    } catch {
      // Ignore storage errors in private mode
    }
  }
  switchView("control");
}

function maybeAutoStartTour() {
  if (!state.user?.email) return;
  try {
    const key = `ht_tour_done_${state.user.email}`;
    if (!localStorage.getItem(key)) {
      startTour();
    }
  } catch {
    // Ignore storage errors
  }
}

async function checkAuthFirst() {
  try {
    const me = await apiJson("/api/v1/auth/me");
    state.user = me.authenticated ? me.user : null;
    state.googleOauthEnabled = Boolean(me.google_oauth_enabled);
    state.emailVerificationRequired = Boolean(me.email_verification_required);
  } catch {
    state.user = null;
  }
  updateAuthUI();
  updateAuthTabsUI();
}

async function boot() {
  await checkAuthFirst();
  await loadMacroRates();

  // Populate 19 CCAA dropdowns (Pre-purchase & Seguridad profile)
  try {
    const ccaaList = await apiJson("/api/v1/ccaa");
    const savedCcaa = localStorage.getItem("ht_default_ccaa") || "Madrid";
    const optsHtml = ccaaList
      .map((c) => `<option value="${c.name}"${c.name === savedCcaa ? " selected" : ""}>${c.name} (ITP ${c.itp_general_pct}%)</option>`)
      .join("");
    $("#pp-ccaa").innerHTML = optsHtml;
    if ($("#sec-ccaa")) $("#sec-ccaa").innerHTML = optsHtml;
  } catch {
    showToast("No se pudo cargar el catálogo de CCAA", true);
  }

  // Navigation listeners
  $$("[data-view]").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  // Mobile Bottom Sheet
  const openSheet = () => $("#mobile-sheet").classList.add("open");
  const closeSheet = () => $("#mobile-sheet").classList.remove("open");
  $("#btn-open-sheet").addEventListener("click", openSheet);
  $("#btn-close-sheet").addEventListener("click", closeSheet);
  $("#mobile-sheet").addEventListener("click", (e) => {
    if (e.target === $("#mobile-sheet")) closeSheet();
  });
  $$("[data-sheet-view]").forEach((btn) => {
    btn.addEventListener("click", () => {
      closeSheet();
      switchView(btn.dataset.sheetView);
    });
  });

  // Auth Screen bindings
  $("#auth-lang-es").addEventListener("click", () => applyLang("es"));
  $("#auth-lang-en").addEventListener("click", () => applyLang("en"));
  $("#tab-signin").addEventListener("click", () => {
    state.isRegisterMode = false;
    updateAuthTabsUI();
  });
  $("#tab-signup").addEventListener("click", () => {
    state.isRegisterMode = true;
    updateAuthTabsUI();
  });
  $("#btn-send-otp")?.addEventListener("click", async () => {
    const email = $("#auth-email").value.trim();
    if (!email || !email.includes("@")) {
      showToast("Introduce primero un correo electrónico válido", true);
      return;
    }
    const btn = $("#btn-send-otp");
    const prev = btn.textContent;
    btn.disabled = true;
    btn.textContent = "Enviando...";
    try {
      await apiJson("/api/v1/auth/send-verification-code", {
        method: "POST",
        body: JSON.stringify({ email, preferred_lang: state.lang, website: $("#auth-website")?.value || "" }),
      });
      showToast("Código de 6 dígitos enviado a tu correo (caduca en 15 min)");
      btn.textContent = "Reenviar";
    } catch (err) {
      showToast(err.message, true);
      btn.textContent = prev;
    } finally {
      btn.disabled = false;
    }
  });
  $("#btn-guest-enter").addEventListener("click", async () => {
    showAppShell();
    await evaluateControlCenter();
  });

  $("#form-auth-screen").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const endpoint = state.isRegisterMode ? "/api/v1/auth/register" : "/api/v1/auth/login";
      const body = {
        email: $("#auth-email").value,
        password: $("#auth-password").value,
        ...(state.isRegisterMode
          ? {
              full_name: $("#auth-fullname").value,
              preferred_lang: state.lang,
              privacy_accepted: $("#auth-rgpd").checked,
              verification_code: $("#auth-otp")?.value?.trim() || "",
              website: $("#auth-website")?.value || "",
            }
          : {
              totp_code: $("#auth-2fa")?.value?.trim() || "",
            }),
      };
      const res = await apiJson(endpoint, { method: "POST", body: JSON.stringify(body) });
      const wasRegister = state.isRegisterMode;
      state.user = res.user;
      if ($("#auth-2fa-wrap")) $("#auth-2fa-wrap").style.display = "none";
      if ($("#auth-2fa")) $("#auth-2fa").value = "";
      updateAuthUI();
      showAppShell();
      await Promise.all([evaluateControlCenter(), loadSavedMortgages(), loadSavedScenarios()]);
      showToast(wasRegister ? "Cuenta creada correctamente" : "Sesión iniciada correctamente");
      if (wasRegister) {
        startTour();
      } else {
        maybeAutoStartTour();
      }
    } catch (err) {
      if (err.twoFactorRequired && $("#auth-2fa-wrap")) {
        $("#auth-2fa-wrap").style.display = "block";
        $("#auth-2fa")?.focus();
      }
      showToast(err.message, true);
    }
  });

  // Forgot Password flow
  $("#btn-open-forgot")?.addEventListener("click", () => {
    $("#form-auth-screen").style.display = "none";
    $("#auth-main-footer").style.display = "none";
    $("#form-forgot-password").style.display = "block";
    if ($("#auth-email").value) $("#forgot-email").value = $("#auth-email").value;
  });
  $("#btn-back-to-login")?.addEventListener("click", () => {
    $("#form-forgot-password").style.display = "none";
    $("#form-auth-screen").style.display = "block";
    $("#auth-main-footer").style.display = "flex";
  });
  $("#btn-send-reset-otp")?.addEventListener("click", async () => {
    const email = $("#forgot-email").value.trim();
    if (!email || !email.includes("@")) {
      showToast("Introduce un correo electrónico válido", true);
      return;
    }
    try {
      await apiJson("/api/v1/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email, preferred_lang: state.lang, website: $("#forgot-website")?.value || "" }),
      });
      showToast("Si el correo está registrado, recibirás un código de 6 dígitos (15 min)");
    } catch (err) {
      showToast(err.message, true);
    }
  });
  $("#form-forgot-password")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiJson("/api/v1/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({
          email: $("#forgot-email").value.trim(),
          reset_code: $("#forgot-code").value.trim(),
          new_password: $("#forgot-new-pass").value,
        }),
      });
      showToast("Contraseña restablecida. Ya puedes iniciar sesión.");
      $("#form-forgot-password").style.display = "none";
      $("#form-auth-screen").style.display = "block";
      $("#auth-main-footer").style.display = "flex";
      $("#auth-email").value = $("#forgot-email").value.trim();
      $("#auth-password").value = "";
    } catch (err) {
      showToast(err.message, true);
    }
  });

  $("#btn-privacy").addEventListener("click", togglePrivacy);
  $("#btn-lang").addEventListener("click", () => applyLang(state.lang === "es" ? "en" : "es"));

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

  // Admin actions
  $("#btn-refresh-admin").addEventListener("click", () => {
    loadAdminOverview().catch((err) => showToast(err.message, true));
  });
  $("#btn-sync-macro").addEventListener("click", async () => {
    try {
      showToast("Consultando BCE (Euríbor 12M) e INE (IPC/IRAV)...");
      const res = await apiJson("/api/v1/admin/sync-rates", { method: "POST" });
      await Promise.all([loadAdminOverview(), loadMacroRates()]);
      const msg = res.report.synced.length
        ? `Sincronizado: ${res.report.synced.join(" · ")}`
        : "Sincronización completada con valores de respaldo";
      showToast(msg);
    } catch (err) {
      showToast(err.message, true);
    }
  });
  $("#btn-negotiate-ai").addEventListener("click", () => {
    runNegotiatorAI();
  });
  $("#btn-save-compare")?.addEventListener("click", async () => {
    if (!state.user) {
      showAuthScreen(false);
      showToast("Inicia sesión para guardar tus comparativas de ofertas");
      return;
    }
    try {
      const name = `${$("#cmp-a-mod").value.toUpperCase()} ${$("#cmp-a-tin").value}% vs ${$("#cmp-b-mod").value.toUpperCase()} ${$("#cmp-b-tin").value}% (${$("#cmp-price").value} €)`;
      await apiJson("/api/v1/scenarios", {
        method: "POST",
        body: JSON.stringify({
          name,
          scenario_type: "compare_fein",
          payload: {
            price: $("#cmp-price").value,
            ltv: $("#cmp-ltv").value,
            years: $("#cmp-years").value,
            a_mod: $("#cmp-a-mod").value,
            a_tin: $("#cmp-a-tin").value,
            b_mod: $("#cmp-b-mod").value,
            b_tin: $("#cmp-b-tin").value,
          },
          result: { summary: state.lastCompareSummary || name },
        }),
      });
      showToast("Comparativa guardada en tu cuenta");
      await loadSavedScenarios();
    } catch (err) {
      showToast(err.message, true);
    }
  });
  $("#form-admin-euribor").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await apiJson("/api/v1/admin/euribor", {
        method: "POST",
        body: JSON.stringify({ euribor_pct: $("#admin-euribor-input").value }),
      });
      showToast(`Euríbor de referencia actualizado a ${res.default_euribor_pct} %`);
      await loadAdminOverview();
    } catch (err) {
      showToast(err.message, true);
    }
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
      if (data.bank_detected && data.bank_detected !== "Desconocido") {
        state.detectedBankName = data.bank_detected;
      }
      $("#fein-result").innerHTML = `<div class="alert-card info"><strong>Banco: ${esc(data.bank_detected)}</strong> · Estado: ${esc(data.status)} · TIN: ${esc(data.tin_pct ?? "revisar")} % · TAE: ${esc(data.tae_pct ?? "revisar")} %</div>`;
      showToast("FEIN procesado en memoria (0 bytes guardados)");
    } catch (err) {
      showToast(err.message, true);
    }
  });

  // Copy, Zero-PII Share & Export buttons
  $("#btn-share-zero-pii")?.addEventListener("click", async () => {
    const ccaa = localStorage.getItem("ht_default_ccaa") || $("#pp-ccaa")?.value || "España";
    const effort = $("#kpi-live-effort")?.textContent || "—";
    const tin = $("#kpi-live-tin")?.textContent || "";
    const text = `🏠 He simulado mi hipoteca en HomeTracker (${ccaa} · ${tin} · Esfuerzo BdE: ${effort}). 100 % gratis, sin guardar PDFs FEIN y en Decimal: https://hometracker.es`;
    if (navigator.share) {
      try {
        await navigator.share({ title: "HomeTracker — Copiloto Hipotecario", text, url: "https://hometracker.es" });
        return;
      } catch {
        // Fallback to clipboard if user cancels or share unsupported
      }
    }
    await navigator.clipboard?.writeText(text);
    showToast("Resumen anónimo (sin PII) copiado con enlace a hometracker.es");
  });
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
  $("#btn-dl-pdf-ctrl").addEventListener("click", () => downloadReport("/api/v1/reports/pdf", "hometracker-informe.pdf"));
  $("#btn-dl-excel-ctrl").addEventListener("click", () => downloadReport("/api/v1/reports/excel", "hometracker-amortizacion.xlsx"));

  // Save active mortgage to account
  $("#btn-save-active").addEventListener("click", async () => {
    if (!state.user) {
      showAuthScreen(false);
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
      await loadSavedMortgages();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  // Contextual Help (?) & Guided Tour bindings
  $$("[data-help]").forEach((btn) => {
    btn.addEventListener("click", () => openHelpPopover(btn.dataset.help));
  });
  $("#btn-close-help")?.addEventListener("click", closeHelpPopover);
  $("#btn-help-ok")?.addEventListener("click", closeHelpPopover);
  $("#help-popover")?.addEventListener("click", (e) => {
    if (e.target === $("#help-popover")) closeHelpPopover();
  });
  $("#btn-help-open-guide")?.addEventListener("click", () => {
    closeHelpPopover();
    switchView("guia");
    const targetDetail = $(`#guide-${state.activeHelpTopic}`);
    if (targetDetail) {
      targetDetail.open = true;
      targetDetail.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  });

  $("#btn-start-tour-guide")?.addEventListener("click", startTour);
  $("#btn-start-tour-sec")?.addEventListener("click", startTour);
  $("#btn-sec-tour-guest")?.addEventListener("click", startTour);
  $("#btn-tour-skip")?.addEventListener("click", () => closeTour(true));
  $("#btn-tour-prev")?.addEventListener("click", () => {
    if (state.tourIndex > 0) {
      state.tourIndex -= 1;
      renderTourStep();
    }
  });
  $("#btn-tour-next")?.addEventListener("click", () => {
    if (state.tourIndex < TOUR_STEPS.length - 1) {
      state.tourIndex += 1;
      renderTourStep();
    } else {
      closeTour(true);
      showToast("¡Visita guiada completada!");
    }
  });

  // Seguridad & Account bindings (Full-page FiscalTracker standard)
  $("#btn-account-top").addEventListener("click", () =>
    state.user ? switchView("seguridad") : showAuthScreen(false)
  );
  $("#btn-auth-sidebar").addEventListener("click", () =>
    state.user ? switchView("seguridad") : showAuthScreen(false)
  );
  $("#btn-sec-go-login")?.addEventListener("click", () => showAuthScreen(false));

  $("#form-sec-profile")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const preferredLang = $("#sec-lang").value;
      const defaultCcaa = $("#sec-ccaa").value;
      const res = await apiJson("/api/v1/auth/profile", {
        method: "PATCH",
        body: JSON.stringify({
          full_name: $("#sec-fullname").value,
          preferred_lang: preferredLang,
        }),
      });
      state.user = res.user;
      if (defaultCcaa) {
        localStorage.setItem("ht_default_ccaa", defaultCcaa);
        if ($("#pp-ccaa")) $("#pp-ccaa").value = defaultCcaa;
      }
      applyLang(preferredLang);
      updateAuthUI();
      showToast("Perfil y preferencias actualizados");
    } catch (err) {
      showToast(err.message, true);
    }
  });

  $("#form-sec-password")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const newPass = $("#sec-new-pass").value;
    const confirmPass = $("#sec-confirm-pass").value;
    if (newPass !== confirmPass) {
      showToast("Las contraseñas nuevas no coinciden", true);
      return;
    }
    try {
      await apiJson("/api/v1/auth/change-password", {
        method: "POST",
        body: JSON.stringify({
          current_password: $("#sec-cur-pass").value,
          new_password: newPass,
        }),
      });
      $("#sec-cur-pass").value = "";
      $("#sec-new-pass").value = "";
      $("#sec-confirm-pass").value = "";
      showToast("Contraseña actualizada (otras sesiones revocadas)");
      await loadActiveSessions();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  // 2FA TOTP Setup / Enable / Disable
  $("#btn-2fa-start-setup")?.addEventListener("click", async () => {
    try {
      const res = await apiJson("/api/v1/auth/2fa/setup", { method: "POST" });
      $("#sec-2fa-secret").textContent = res.secret_base32;
      $("#sec-2fa-setup-box").style.display = "block";
      showToast("Clave 2FA generada. Añádela a tu app autenticadora y confirma el código.");
    } catch (err) {
      showToast(err.message, true);
    }
  });
  $("#btn-copy-2fa-secret")?.addEventListener("click", async () => {
    await navigator.clipboard?.writeText($("#sec-2fa-secret").textContent || "");
    showToast("Clave 2FA copiada al portapapeles");
  });
  $("#btn-2fa-confirm-enable")?.addEventListener("click", async () => {
    const code = $("#sec-2fa-enable-code").value.trim();
    try {
      await apiJson("/api/v1/auth/2fa/enable", {
        method: "POST",
        body: JSON.stringify({ code }),
      });
      if (state.user) state.user.totp_enabled = true;
      $("#sec-2fa-enable-code").value = "";
      updateAuthUI();
      showToast("Autenticación en 2 Pasos (2FA) activada");
    } catch (err) {
      showToast(err.message, true);
    }
  });
  $("#btn-2fa-disable")?.addEventListener("click", async () => {
    const code = $("#sec-2fa-disable-code").value.trim();
    try {
      await apiJson("/api/v1/auth/2fa/disable", {
        method: "POST",
        body: JSON.stringify({ code }),
      });
      if (state.user) state.user.totp_enabled = false;
      $("#sec-2fa-disable-code").value = "";
      updateAuthUI();
      showToast("Autenticación en 2 Pasos (2FA) desactivada");
    } catch (err) {
      showToast(err.message, true);
    }
  });

  $("#btn-logout").addEventListener("click", async () => {
    await apiJson("/api/v1/auth/logout", { method: "POST" });
    state.user = null;
    updateAuthUI();
    showAuthScreen(false);
    showToast("Sesión cerrada");
  });

  $("#btn-logout-all").addEventListener("click", async () => {
    await apiJson("/api/v1/auth/logout-all", { method: "POST" });
    state.user = null;
    updateAuthUI();
    showAuthScreen(false);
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
    state.deleteConfirmArmed = false;
    updateAuthUI();
    showAuthScreen(false);
    showToast("Cuenta y datos eliminados permanentemente");
  });

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }

  // Routing on boot
  const path = window.location.pathname;
  const params = new URLSearchParams(window.location.search);
  if (params.get("oauth_error")) {
    showToast("No se pudo completar el inicio de sesión con Google. Inténtalo de nuevo.", true);
  }

  if (state.user) {
    showAppShell();
    await Promise.all([evaluateControlCenter(), loadSavedMortgages(), loadSavedScenarios()]);
    if (path === "/admin" && state.user.is_admin) {
      switchView("admin");
    } else {
      maybeAutoStartTour();
    }
  } else if (path === "/register") {
    showAuthScreen(true);
  } else {
    showAuthScreen(false);
  }
}

boot();
