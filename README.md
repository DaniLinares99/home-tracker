# HomeTracker — Copiloto Hipotecario y Vivienda España (Tracker FinTech Suite)

Plataforma SaaS y PWA FinTech para España centrada en la gestión integral del ciclo de vida de una vivienda e hipoteca — desde el ahorro inicial (19 CCAA) y obra nueva sobre plano, pasando por el lector privado de PDFs FEIN en memoria RAM y comparador de ofertas, hasta el Centro de Control de Hipoteca Viva con Asistente IA de monitorización proactiva — complementada por Calculadoras Satélite SEO (Alquiler LAU/IRAV, Comprar vs. Alquilar y Modo Inversor IRPF).

- **Landing + 24 Páginas SEO:** https://hometracker.es
- **App + PWA:** https://app.hometracker.es
- **Soporte oficial:** soporte@hometracker.es
- **Suite hermana:** [FiscalTracker](https://fiscaltracker.es)

## Arquitectura en Producción (100 % Free Tier, 0,00 €/mes)
- **Landing & SEO (`hometracker.es` / `www.hometracker.es`):** Cloudflare Workers Static Assets (`wrangler.jsonc` → `./landing`) + Cloudflare Web Analytics automático + Google Search Console (`sitemap.xml`).
- **Backend API & PWA (`app.hometracker.es`):** Render Docker Web Service (`plan: free`, Frankfurt, Custom Domain directo CNAME + TLS ECDSA, `healthCheckPath: /health`) + UptimeRobot cada 5 min.
- **Base de Datos:** Supabase PostgreSQL (`eu-central-1`, proyecto independiente `home-tracker`) con prefijo `ht_*`, RLS en todas las tablas y 0 avisos en Security Advisor.
- **IA, Auth & Seguridad:** Gemini (`gemini-2.5-flash-lite`) Zero-PII con caché SHA-256 (Monitor IA + Auditor FEIN & Negociador Bancario) · sincronización diaria BCE/INE (Euríbor 12M, IPC, IRAV) vía GitHub Actions · Google OAuth 2.0 · verificación de correo y recuperación de contraseña por código de 6 dígitos (OTP) vía Resend · **2FA TOTP** (Google Authenticator/Authy, cifrado en reposo con Fernet) · revocación automática de sesiones al cambiar clave · auditoría `pip-audit` en CI · página de Seguridad, Guía contextual `?`, Visita Guiada interactiva y Panel Admin exclusivo.

## Stack Técnico
- **Backend:** Python 3.12 · FastAPI · Pydantic v2 (`pydantic-settings`) · SQLAlchemy 2.0 · `psycopg` v3.
- **Precisión Financiera:** 100 % `decimal.Decimal` (`ROUND_HALF_UP`), cero `float` en cálculos monetarios.
- **Frontend PWA:** Vanilla ES Modules + CSS puro en `pwa/` (cero Node.js), Design System *Tracker Suite*.
- **Informes:** PDF (`fpdf2`) y Excel `.xlsx` (`openpyxl`) con cuadro de amortización completo mes a mes (360 filas).

## Arranque Rápido Local
```bash
python -m venv .venv
.venv/Scripts/activate   # Windows (o source .venv/bin/activate en Linux/macOS)
pip install -r requirements.txt
pip install -e ".[dev]"
python scripts/generate_seo_pages.py
uvicorn src.api.main:app --reload
```

## Verificación de Calidad
```bash
python scripts/generate_seo_pages.py
ruff format --check src tests scripts
ruff check src tests scripts
mypy --no-incremental --python-version 3.12 src tests
pytest -v
```
