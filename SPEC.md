# Prompt Maestro — Construcción Integral de **HomeTracker** (Suite FinTech España)

Actúa como **Principal Software Architect, Staff Full-Stack Engineer y Principal AppSec Engineer**. Vamos a construir desde cero, de extremo a extremo y con calidad de producción real, **HomeTracker**: una plataforma SaaS y PWA FinTech para España centrada en la **gestión integral del ciclo de vida de una vivienda e hipoteca** (desde el ahorro previo y compra sobre plano, pasando por la comparativa privada de ofertas FEIN, hasta el centro de control de tu hipoteca viva con monitorización proactiva por IA), complementada por una capa independiente de **Calculadoras Satélite SEO** (Alquiler LAU/IRAV, Comprar vs. Alquilar y Rentabilidad Inversora).

**HomeTracker** forma parte de la misma **Tracker FinTech Suite** que **FiscalTracker** (`https://fiscaltracker.es` / `https://app.fiscaltracker.es`). Debe heredar **exactamente** su Design System visual, su arquitectura sin Node.js en frontend, sus patrones de seguridad AppSec/RGPD, su compatibilidad 100 % con **Free Tier** (Render Free + Supabase EU Free + Cloudflare Free) y todas las lecciones técnicas ya validadas en producción.

No dejes código a medias, `TODOs` ni mocks vacíos. Construye todos los módulos, migraciones SQL, PWA completa, informes PDF/Excel, generador de páginas SEO estáticas, configuración de despliegue y suite de tests con cobertura $\ge 80\%$, verificando que `ruff`, `mypy --strict` y `pytest` pasan con **0 errores**.

---

## 1. Arquitectura de Producto: Núcleo Hipotecario vs. Calculadoras Satélite

Para evitar una interfaz recargada y maximizar tanto la **retención** como el **tráfico orgánico**, la aplicación se divide estrictamente en dos capas de navegación:

1. **Núcleo Principal (Dashboard «Mi Hipoteca»):** enfocado al 100 % en el viaje completo del comprador y propietario hipotecado:
   - **Fase Pre-compra:** Gastos e impuestos por CCAA, ahorro inicial necesario y calendario de pagos de obra nueva sobre plano.
   - **Fase Contratación:** Simulador de cuota (Fija/Variable/Mixta), TAE real con vinculaciones y Comparador de 2 Hipotecas con Lector Privado de PDFs FEIN.
   - **Fase Hipoteca Viva (Centro de Control):** Seguimiento automático mes a mes de la hipoteca activa, simulador de amortización anticipada, test de estrés de Euríbor, simulador de subrogación y **Asistente IA de Monitorización Proactiva**.
2. **Capa Satélite («Calculadoras Gratuitas»):** accesible desde una sección secundaria discreta en el menú y enlazada directamente desde las páginas SEO programáticas. Aloja las herramientas de captación de tráfico (Alquiler LAU/IRAV, Comprar vs. Alquilar y Modo Inversor) sin ensuciar el dashboard principal de hipoteca.

---

## 2. Motor Hipotecario, Asistente IA y Calculadoras (`src/mortgage.py`, `src/fein_parser.py`, `src/ai_monitor.py`)

Toda la aritmética financiera y fiscal debe implementarse **exclusivamente con `decimal.Decimal`** (`ROUND_HALF_UP` a 2 decimales en importes en euros y 4–6 decimales internos en tipos mensuales; prohibido `float` en cálculos monetarios).

### 2.1. Núcleo — Fase Pre-compra: Gastos Exactos por las 19 CCAA y Obra Nueva sobre Plano
- **Catálogo normativo completo para las 17 CCAA + Ceuta y Melilla** (`Andalucía`, `Aragón`, `Asturias`, `Canarias`, `Cantabria`, `Castilla-La Mancha`, `Castilla y León`, `Cataluña`, `Ceuta`, `Comunidad Valenciana`, `Extremadura`, `Galicia`, `Islas Baleares`, `La Rioja`, `Madrid`, `Melilla`, `Navarra`, `País Vasco`, `Región de Murcia`):
  - **Segunda Mano:** **ITP general** por CCAA (incluyendo tramos progresivos donde aplique) + **tipos reducidos de ITP** (jóvenes $\le 35/36$ años, vivienda habitual con topes de precio/renta, familia numerosa, monoparental o discapacidad $\ge 33\%$, y bonificaciones del 50 % en Ceuta/Melilla).
  - **Obra Nueva:** **IVA 10 %** general (o **IGIC 7 % / tipo reducido en Canarias**, **IPSI en Ceuta/Melilla**) e **IVA superreducido 4 %** para VPO de régimen especial, más **AJD** autonómico (general y reducido).
  - **Gastos formales realistas:** Notaría, Registro de la Propiedad, Gestoría, Tasación homologada y comisión inmobiliaria opcional → cálculo exacto del **Ahorro Inicial Total Necesario** (`Entrada no financiada + Impuestos + Gastos`).
- **Módulo Obra Nueva sobre Plano y Cooperativas (Planificador de Hitos):**
  - Calendario financiero desde la reserva hasta la fecha objetivo de escritura:
    1. **Señal / Reserva** (+ IVA).
    2. **Firma de contrato privado** (% inicial menos reserva + IVA).
    3. **Cuotas mensuales o trimestrales durante construcción** ($M$ meses + IVA en cada pago) con seguimiento de cuánto llevas aportado y cuánto te falta para llegar al objetivo de escritura.
    4. **Entrega de llaves / Escritura:** cálculo exacto del **capital pendiente a financiar con hipoteca** + pago final del IVA restante y AJD/gastos.
  - Alerta de liquidez si la cuota de obra + alquiler actual supera umbrales críticos de ingresos.

### 2.2. Núcleo — Fase Contratación: Cuota, TAE Real y Comparador FEIN
- **Cálculo de cuota (Sistema Francés) y LTV 80 %–100 %:**
  - Modalidades **Fija**, **Variable** (Euríbor + diferencial, con TIN fijo inicial opcional 6/12 meses) y **Mixta** (tramo fijo $X$ años + tramo variable $N - X$ años).
  - Soporte para financiación del 80 %, 90 %, 95 % (programas jóvenes CCAA) y 100 % (**Avales ICO Primera Vivienda**), con aviso cuando el LTV supera el 80 %.
- **Bonificaciones y TAE Efectiva Real (Ley 5/2019 LCCI):**
  - Modelado de vinculaciones (nómina, seguro de hogar, seguro de vida, tarjetas, alarma/plan de pensiones) con reducción en puntos básicos sobre el TIN y coste anual en euros (opcionalmente comparado frente a seguro libre externo).
  - Cálculo de **TIN bonificado vs. sin bonificar**, **TAE efectiva real** (TIR mensual anualizada $(1 + r_m)^{12} - 1$ incluyendo apertura, tasación, gestoría y sobrecoste de vinculaciones) y veredicto automático de **si compensa o no cada vinculación** en euros netos/año.
- **Comparador de 2 Hipotecas + Lector Privado de PDFs FEIN (`src/fein_parser.py`):**
  - Enfrenta dos ofertas a vida completa (15 / 20 / 25 / 30 años) mostrando el **Coste Total Real** (`Capital + Intereses + Seguros/Vinculaciones + Comisiones`).
  - **Lector PDF FEIN/FIPRE estrictamente en memoria RAM (100 % PDF digital, cero imágenes):**
    - Valida *magic bytes* (`%PDF-`), límite 5 MB, sanitización de nombre y detección explícita de PDFs con contraseña (`EncryptedPDFError`).
    - Extracción en memoria con `pdfplumber` y descarte inmediato de bytes (cero almacenamiento en disco/buckets).
    - **Nivel 1 determinista (€0, <50 ms):** heurísticas regex para bancos españoles (CaixaBank, BBVA, Santander, Sabadell, Bankinter, ING, Unicaja, Openbank, EVO, Ibercaja).
    - **Nivel 2 opcional Zero-PII con Gemini (`gemini-2.5-flash-lite`):** solo si está configurada `GEMINI_API_KEY` y el Nivel 1 tiene baja confianza, redactando antes en local cualquier NIF/NIE, nombre, IBAN, email, teléfono y dirección; caché LRU por SHA-256 sin PII y cuota diaria por usuario. Prohibido enviar imágenes/OCR.
    - **Nivel 3 UX no bloqueante (`status: "needs_review"`):** pre-rellena el formulario con etiquetas de revisión manual para confirmar en 1 clic.

### 2.3. Núcleo — Fase Hipoteca Viva: Centro de Control, Amortización, Subrogación y Estrés
- **Centro de Control de Hipoteca Activa:** permite registrar tu hipoteca real (fecha de firma, capital inicial, plazo, tipo de interés y revisiones) para ver automáticamente mes a mes el capital vivo, los intereses pagados, el progreso real sin tener que recalcular nada a mano y proyectar escenarios futuros.
- **Simulador de Amortización Anticipada — «¿Reducir Plazo o Reducir Cuota?»:**
  - Soporta amortización parcial puntual o recurrente anual comparando **Reducir Plazo** vs. **Reducir Cuota**.
  - Aplica los **límites máximos legales de comisión LCCI (Ley 5/2019)** según modalidad (fija: máx. 2 % primeros 10 años / 1,5 % después; variable: máx. 0,25 % primeros 3 años o 0,15 % primeros 5 años / 0 % después).
  - **Toggle Deducción Estatal Vivienda Habitual Pre-2013 (DT 18.ª LIRPF):** optimiza el importe anual para aprovechar al máximo el **15 % hasta 9.040 €/año** (1.356 €/titular).
  - **Comparativa «¿Amortizar o Invertir?»:** enfrenta el TIN neto de la hipoteca contra la rentabilidad neta de inversión descontando la **escala española del IRPF del Ahorro vigente (19 %, 21 %, 23 %, 27 %, 30 %)**.
- **Simulador de Subrogación / Cambio de Banco:** calcula gastos de cambio (comisión LCCI, tasación, cancelación registral/apertura si aplica) frente al ahorro de intereses, devolviendo el **mes exacto de *break-even*** y veredicto claro.
- **Test de Estrés de Euríbor y Semáforo de Esfuerzo (Banco de España):**
  - Proyecta cuota mensual y coste anual con **Euríbor al 1,5 %, 2 %, 3 %, 4 % y 5 %**.
  - Ratio de esfuerzo (`Cuota / Ingresos netos mensuales`) con semáforo BdE: **Verde ($\le 30\%$)**, **Ámbar ($30\% - 35\%$)**, **Rojo ($> 35\%$)**.

### 2.4. Núcleo — Asistente IA y Monitorización Proactiva (`src/ai_monitor.py`)
- **Monitorización automática en segundo plano (cero revisiones manuales):**
  - Vigila periódicamente la evolución del Euríbor de referencia (configurable/actualizable) y el estado actual de la hipoteca viva guardada por el usuario.
  - Evalúa reglas deterministas de oportunidad y riesgo, generando **alertas inteligentes y recomendaciones accionables** en el Centro de Control (y opcionalmente en resumen exportable) **solo** cuando detecta:
    1. **Oportunidad clara de amortización anticipada** (ej. ahorro de intereses significativo o aprovechamiento de tope fiscal pre-2013 antes de fin de año).
    2. **Oportunidad de subrogación rentable** (cuando el diferencial de mercado permite recuperar costes en $< 36$ meses).
    3. **Riesgo de subida de cuota** en la próxima revisión de hipoteca variable/mixta que acerque el ratio de esfuerzo al umbral del 30 %–35 %.
  - **Capa explicativa IA opcional (Zero-PII):** si está configurada `GEMINI_API_KEY`, traduce las métricas deterministas (sin enviar datos personales) en un resumen en lenguaje natural claro y directo para usuarios sin conocimientos financieros; si no hay API key, funciona al 100 % con plantillas deterministas claras en ES/EN.

### 2.5. Capa Satélite (SEO & Captación): Alquiler España (LAU) e Inversión Inmobiliaria
Ubicada en la sección secundaria **«Calculadoras»** para atraer tráfico orgánico sin recargar el dashboard principal:
- **Actualización Anual de Renta (LAU):** calculadora con **IRAV** (contratos posteriores a mayo 2023) / **IPC** (anteriores) o porcentaje personalizado, preaviso legal de 1 mes y fianza legal (1 o 2 meses).
- **Simulador «¿Comprar o Alquilar e Invertir la Entrada?» (10 / 20 / 30 años):** compara patrimonio neto comprando vs. alquilando e invirtiendo la entrada + diferencia mensual (ajustado por impuestos del ahorro).
- **Calculadora de Rentabilidad de Alquiler (Modo Inversor):** Rentabilidad Bruta, Neta, Cash-flow mensual, ROCE / Cash-on-Cash, PER, gastos reales (IBI, comunidad, seguros, vacancia, mantenimiento) e **impacto fiscal en IRPF (Art. 23 LIRPF tras Ley 12/2023)** con amortización del 3 % sobre construcción y selector de reducciones (**50 %, 60 %, 70 %, 90 % y 0 %**).

---

## 3. Arquitectura Técnica, Seguridad AppSec y Patrones Heredados de FiscalTracker

### 3.1. Backend, Base de Datos y Compatibilidad Supabase Free Tier
- **Stack:** Python 3.12 + FastAPI + Pydantic v2 (`pydantic-settings`) + SQLAlchemy 2.0 + `psycopg` v3.
- **Esquema y Aislamiento Multi-Tenant (`migrations/001_hometracker_schema_and_rls.sql`):**
  - Prefijo `ht_` en todas las tablas (`ht_user_profiles`, `ht_user_sessions`, `ht_login_attempts`, `ht_saved_scenarios`, `ht_active_mortgages`, `ht_monitor_alerts`, `ht_audit_logs`).
  - En PostgreSQL/Supabase: `ENABLE ROW LEVEL SECURITY`, `FORCE ROW LEVEL SECURITY`, políticas `USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id)` y `REVOKE ALL ON public.ht_* FROM PUBLIC, anon, authenticated;`.
  - `DatabaseManager.session(tenant_user_id)` ejecuta `SELECT set_config('request.jwt.claim.sub', :uid, true)` dentro de la transacción activa.
  - **Tuning Supabase Session Pooler:** normaliza `postgres://`/`postgresql://` a `postgresql+psycopg://`; `pool_size=4`, `max_overflow=2`, `pool_timeout=15`, `pool_recycle=300` y `connect_args["prepare_threshold"] = None` si `":6543"` está en `DATABASE_URL`. En SQLite activa `PRAGMA foreign_keys=ON` y `check_same_thread=False`.

### 3.2. Autenticación Opcional, Seguridad OWASP y RGPD
- **Uso público instantáneo + Cuenta opcional:** todos los simuladores, calculadoras satélite y el **Modo Demo 1-clic (`?demo=1`)** funcionan sin registro. La cuenta sirve para guardar escenarios, activar el **Centro de Control de Hipoteca Viva** y recibir las **alertas del Asistente IA**.
- **Controles AppSec obligatorios:**
  - Hashing con **`scrypt`** (`n=16384, r=8, p=1`, salt 128 bits, `hmac.compare_digest`).
  - Cookies `HttpOnly`, `Secure` (producción), `SameSite=Lax`, `jti` persistido en `ht_user_sessions`, rotación en login y botón **«Cerrar todas las sesiones»**.
  - **Google OAuth 2.0** opcional si `GOOGLE_CLIENT_ID` está configurado.
  - **Rate Limiting persistente Zero-PII** (solo hashes SHA-256 en `ht_login_attempts`).
  - **Protección CSRF estricta** validando `Origin`/`Referer` contra `cors_origins` en mutaciones `/api/v1/*` con cookie.
  - **Cabeceras de seguridad:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: geolocation=(), microphone=(), camera=()`, `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload` y `Content-Security-Policy` estricta (`default-src 'self'`, `frame-ancestors 'none'`, `object-src 'none'`).
  - **Cero fugas:** manejador global de errores sin *stack traces*; `docs_url=None` y `openapi_url=None` en `APP_ENV=production`.
  - **Derechos RGPD 24/7:** checkbox de privacidad en registro, **Exportar todos mis datos en JSON (Art. 20)** y **Eliminar cuenta en cascada (Art. 17)**.

### 3.3. Estabilidad en Render Free Tier y UptimeRobot
- `/health` (y `/_stcore/health`) como **`async def health()`** con `methods=["GET", "HEAD"]`, sin tocar BD.
- `methods=["GET", "HEAD"]` en `/` y fallback SPA `/{full_path:path}` (`404` solo si empieza por `api/`), soporte `/register` directo y redirección `302` en `/blog`.
- Arranque PWA: verifica primero `/api/v1/auth/me` antes de cargar datos privados (cero ráfagas `401`).
- `docker/Dockerfile` multi-stage no-root (`appuser`), **sin `HEALTHCHECK` interno con `curl`**, y arranque:
  `exec uvicorn src.api.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*' --timeout-keep-alive 30 --limit-concurrency 64`

---

## 4. Design System Exacto («Tracker Suite») y Frontend PWA (`pwa/`, Cero Node)

Frontend en `pwa/` (`index.html`, `css/app.css`, `js/app.js`, `sw.js`, `manifest.webmanifest`, `icon.svg`, `icon-192.png`, `icon-512.png`) con **Vanilla ES Modules + CSS puro**, servido por FastAPI.

### 4.1. Tokens CSS y Estética Dark FinTech Obligatoria (Idéntica a FiscalTracker)
```css
:root {
  color-scheme: dark;
  --bg: #0B1120;
  --surface: #111827;
  --surface-glass: rgba(17, 24, 39, 0.84);
  --border: rgba(148, 163, 184, 0.16);
  --border-accent: rgba(16, 185, 129, 0.36);
  --text: #F8FAFC;
  --muted: #94A3B8;
  --emerald: #10B981;
  --emerald-bright: #34D399;
  --amber: #F59E0B;
  --red: #EF4444;
  --blue: #3B82F6;
}

html, body {
  font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
  background:
    radial-gradient(960px circle at 12% 8%, rgba(16, 185, 129, 0.14), transparent 55%),
    radial-gradient(820px circle at 88% 84%, rgba(59, 130, 246, 0.12), transparent 55%),
    var(--bg);
  color: var(--text);
  min-height: 100dvh;
  overflow-x: clip;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}
```

### 4.2. Reglas Críticas de UI / UX Móvil (iOS Safari & Android) y Componentes de la Suite
1. **Navegación Sticky limpia por capas:**
   - **Escritorio (`> 768px`):** `.sidebar` fija (`272px`) agrupada en **«Mi Hipoteca»** (Centro de Control + Alertas IA, Pre-compra y Obra Nueva, Comparador FEIN, Amortización y Subrogación) y un separador visual hacia **«Calculadoras»** (Alquiler IRAV, Comprar vs. Alquilar, Modo Inversor), más `.topbar` sticky con píldoras `.tab-pill`.
   - **Móvil (`<= 768px`):** `.topbar` sin solapamiento (`flex-wrap: nowrap`, título con `text-overflow: ellipsis`) y barra inferior `.bottom-nav` enfocada en las 4 vistas principales del núcleo hipotecario + acceso a Calculadoras, con `padding-bottom: calc(6.2rem + env(safe-area-inset-bottom))`.
2. **Blindaje anti-desbordamiento iOS Safari:** `.panel { overflow-x: clip; min-width: 0; }`, `.field` y `.field-row > *` con `min-width: 0; max-width: 100%`, inputs nativos normalizados (`-webkit-appearance: none; font-size: 16px` en móvil) y `<select>` con flecha SVG personalizada.
3. **Píldoras de estado en una línea:** `[class^="badge-"]` con `display: inline-flex; white-space: nowrap;` y truncado limpio en `.kpi-card` móvil.
4. **Componentes Obligatorios:**
   - **Cero `alert()`/`confirm()`/`prompt()` nativos:** toasts flotantes oscuros y modales integrados.
   - **Modo Privacidad (`P` o botón `👁️/🙈`):** difumina importes sensibles (`body.privacy-mode .sensitive { filter: blur(8px); }`).
   - **Bilingüe ES / EN** completo e instantáneo.
   - **Selector discreto de Suite («Tracker Suite»):** en sidebar/footer y landing enlazando **HomeTracker** ↔ **FiscalTracker** (`https://fiscaltracker.es`).
   - **Gráficas SVG nativas interactivas:** Capital vs. Intereses y Saldo vivo, Curva de Estrés Euríbor (umbrales 30 %/35 %), Cronograma Obra Nueva sobre Plano y Comprar vs. Alquilar a 30 años.
   - Botones **«📋 Copiar resumen»** y descarga de **Informe Completo en PDF (`fpdf2`) y Excel `.xlsx` (`openpyxl`)** con cuadro de amortización mes a mes (360 filas).
   - **Modo Demo 1-clic (`?demo=1`):** precarga un caso realista en Madrid (vivienda 280.000 €, hipoteca activa con alerta proactiva del Asistente IA, comparativa Fija 2,65 % vs. Mixta 2,10 % y amortización de 10.000 €).

---

## 5. Landing Page Bilingüe y Motor de SEO Programático (`landing/` y `scripts/generate_seo_pages.py`)

- **Landing principal (`landing/index.html` y `landing/en/index.html`):** Hero enfocado en el copiloto hipotecario + CTA Demo 1-clic (`?demo=1`), bloque de **Calculadoras Gratuitas**, tabla comparativa, FAQ con `<details>`, enlace a **FiscalTracker**, Política de Privacidad RGPD (`privacidad.html` / `en/privacy.html`), `robots.txt`, `sitemap.xml`, OpenGraph, `hreflang` y JSON-LD (`SoftwareApplication` + `FAQPage`).
- **Generador `scripts/generate_seo_pages.py`** (importando `src/mortgage.py` para cifras reales en `Decimal` y regenerando `sitemap.xml`):
  1. **19 páginas autonómicas de Gastos e Impuestos de Compra:** `/gastos-comprar-vivienda/<slug-ccaa>/index.html` con tablas reales para 150.000 €, 250.000 € y 400.000 €.
  2. **5 páginas pilar:** `/amortizar-hipoteca-plazo-o-cuota/`, `/comprar-o-alquilar-espana/`, `/actualizar-alquiler-irav/`, `/subrogar-hipoteca/` y `/rentabilidad-alquiler-espana/`.

---

## 6. Estructura del Repositorio, Calidad Estricta y Verificación

Estructura limpia:
- `src/config.py`, `src/models.py`, `src/mortgage.py`, `src/fein_parser.py`, `src/ai_monitor.py`, `src/security.py`, `src/database.py`, `src/report.py`
- `src/api/deps.py`, `src/api/main.py`
- `pwa/` (`index.html`, `css/app.css`, `js/app.js`, `sw.js`, `manifest.webmanifest`, iconos SVG/PNG)
- `landing/` + `scripts/generate_seo_pages.py`
- `migrations/001_hometracker_schema_and_rls.sql`
- `docker/Dockerfile`, `render.yaml` (`plan: free`, `healthCheckPath: /health`), `.env.example`, `pyproject.toml`, `requirements.txt`, `.github/workflows/ci.yml`, `README.md`
- `tests/` (`test_mortgage.py`, `test_fein_parser.py`, `test_ai_monitor.py`, `test_api_and_security.py`, `test_reports_and_seo.py`)

### Criterios de Aceptación y Verificación Obligatoria
1. **`pyproject.toml`:** `ruff` (`py312`, `line-length = 100`, reglas `["E", "W", "F", "I", "B", "UP", "S", "SIM", "RUF"]`), `mypy` (`python_version = "3.12"`, `strict = true`, `plugins = ["pydantic.mypy"]`), `pytest` (`--cov=src`, `fail_under = 80`).
2. **Tests obligatorios:** exactitud en `Decimal` (cuota francesa, TAE con vinculaciones, 19 CCAA, obra nueva, LCCI, pre-2013, subrogación, estrés Euríbor, IRAV, Comprar vs. Alquilar, Ley de Vivienda), parser FEIN Zero-PII, **reglas y alertas del Asistente IA (`test_ai_monitor.py`)**, seguridad AppSec (IDOR/BOLA, CSRF, HSTS/CSP, rate limiting, `GET/HEAD /health`, RGPD Art. 17/20), informes PDF/XLSX y SEO.
3. **Verificación final ejecutada:** `python scripts/generate_seo_pages.py`, `ruff format --check src tests scripts`, `ruff check src tests scripts`, `mypy --no-incremental --python-version 3.12 src tests` y `pytest -v` con **0 errores y 100 % de tests en verde**.