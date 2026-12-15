-- =============================================================================
-- HomeTracker — Migration 002: Macro Reference Rates (BCE Euribor 12M & INE IRAV/IPC)
-- =============================================================================

CREATE TABLE IF NOT EXISTS public.ht_macro_rates (
    rate_key TEXT PRIMARY KEY,
    value_pct NUMERIC(7, 3) NOT NULL,
    period_label TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT '',
    history_json TEXT NOT NULL DEFAULT '[]',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

REVOKE ALL ON public.ht_macro_rates FROM PUBLIC, anon, authenticated;
ALTER TABLE public.ht_macro_rates ENABLE ROW LEVEL SECURITY;
