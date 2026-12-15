-- =============================================================================
-- HomeTracker — Migration 003: Email OTP Verification Codes (6-digit SHA-256)
-- =============================================================================

CREATE TABLE IF NOT EXISTS public.ht_email_verifications (
    email TEXT PRIMARY KEY,
    code_hash TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

REVOKE ALL ON public.ht_email_verifications FROM PUBLIC, anon, authenticated;
ALTER TABLE public.ht_email_verifications ENABLE ROW LEVEL SECURITY;
