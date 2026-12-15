"""CLI script to sync official BCE Euribor 12M & INE IPC/IRAV rates and refresh SEO."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.generate_seo_pages import generate_all_seo_pages  # noqa: E402
from src.config import get_settings  # noqa: E402
from src.database import DatabaseManager  # noqa: E402
from src.macro_rates import sync_official_macro_rates  # noqa: E402


def main() -> None:
    """Fetch official rates from BCE/INE, persist to DB, and regenerate SEO pages."""
    cfg = get_settings()
    db_mgr = DatabaseManager(cfg.database_url)
    db_mgr.create_tables()
    report = sync_official_macro_rates(db_mgr, fallback_euribor=cfg.default_euribor)
    urls = generate_all_seo_pages()
    print(f"Macro sync complete: synced={report['synced']} warnings={report['warnings']}")
    print(f"SEO pages refreshed: {len(urls)} URLs")


if __name__ == "__main__":
    main()
