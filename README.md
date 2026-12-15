# HomeTracker — Copiloto Hipotecario y Vivienda España (Tracker FinTech Suite)

Plataforma SaaS y PWA FinTech para España centrada en la gestión integral del ciclo de vida de una vivienda e hipoteca — desde el ahorro inicial (19 CCAA) y obra nueva sobre plano, pasando por el lector privado de PDFs FEIN en memoria RAM y comparador de ofertas, hasta el Centro de Control de Hipoteca Viva con Asistente IA de monitorización proactiva — complementada por Calculadoras Satélite SEO (Alquiler LAU/IRAV, Comprar vs. Alquilar y Modo Inversor IRPF).

## Stack Técnico
- **Backend:** Python 3.12 · FastAPI · Pydantic v2 (`pydantic-settings`) · SQLAlchemy 2.0 · `psycopg` v3.
- **Precisión Financiera:** 100 % `decimal.Decimal` (`ROUND_HALF_UP`), cero `float` en cálculos monetarios.
- **Frontend PWA:** Vanilla ES Modules + CSS puro en `pwa/` (cero Node.js), Design System *Tracker Suite*.
- **Informes:** PDF (`fpdf2`) y Excel `.xlsx` (`openpyxl`) con cuadro de amortización completo mes a mes.
- **Seguridad & RGPD:** `scrypt`, cookies `HttpOnly`/`Secure`/`SameSite=Lax`, rotación `jti`, rate limiting Zero-PII (SHA-256), CSRF estricto, CSP/HSTS, PostgreSQL RLS (`ht_*`) y derechos RGPD Art. 17 y Art. 20.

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
