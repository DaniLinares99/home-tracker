-- =============================================================================
-- HomeTracker — Migration 004: 2FA TOTP (Encrypted Secret at Rest)
-- =============================================================================

ALTER TABLE public.ht_user_profiles
    ADD COLUMN IF NOT EXISTS totp_secret_enc TEXT NULL,
    ADD COLUMN IF NOT EXISTS totp_enabled BOOLEAN NOT NULL DEFAULT FALSE;
