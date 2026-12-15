-- =============================================================================
-- HomeTracker (Tracker FinTech Suite) — Schema & Multi-Tenant RLS Migration
-- Compatible with PostgreSQL 15+ / Supabase EU Free Tier
-- =============================================================================

BEGIN;

-- 1. User Profiles
CREATE TABLE IF NOT EXISTS public.ht_user_profiles (
    id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL DEFAULT '',
    preferred_lang TEXT NOT NULL DEFAULT 'es',
    google_sub TEXT UNIQUE,
    privacy_accepted BOOLEAN NOT NULL DEFAULT FALSE,
    privacy_accepted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. User Sessions (HttpOnly cookie jti tracking + revoke all)
CREATE TABLE IF NOT EXISTS public.ht_user_sessions (
    jti TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES public.ht_user_profiles(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    revoked BOOLEAN NOT NULL DEFAULT FALSE,
    user_agent_hash TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_ht_user_sessions_user_id ON public.ht_user_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_ht_user_sessions_expires_at ON public.ht_user_sessions(expires_at);

-- 3. Persistent Zero-PII Rate Limiting (SHA-256 hashes only)
CREATE TABLE IF NOT EXISTS public.ht_login_attempts (
    id BIGSERIAL PRIMARY KEY,
    subject_hash TEXT NOT NULL,
    attempted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    succeeded BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE INDEX IF NOT EXISTS idx_ht_login_attempts_subject_time
    ON public.ht_login_attempts(subject_hash, attempted_at DESC);

-- 4. Saved Simulation Scenarios
CREATE TABLE IF NOT EXISTS public.ht_saved_scenarios (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES public.ht_user_profiles(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    scenario_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    result_json TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ht_saved_scenarios_user_id ON public.ht_saved_scenarios(user_id);

-- 5. Active Mortgages (Control Center)
CREATE TABLE IF NOT EXISTS public.ht_active_mortgages (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES public.ht_user_profiles(id) ON DELETE CASCADE,
    label TEXT NOT NULL DEFAULT 'Mi Hipoteca',
    signing_date TEXT NOT NULL,
    initial_capital NUMERIC(14, 2) NOT NULL,
    term_months INTEGER NOT NULL,
    modality TEXT NOT NULL DEFAULT 'fija',
    tin_annual NUMERIC(7, 4) NOT NULL,
    spread NUMERIC(7, 4) NOT NULL DEFAULT 0,
    fixed_years INTEGER NOT NULL DEFAULT 0,
    review_frequency_months INTEGER NOT NULL DEFAULT 12,
    next_review_date TEXT,
    net_monthly_income NUMERIC(12, 2) NOT NULL DEFAULT 3000.00,
    is_pre_2013 BOOLEAN NOT NULL DEFAULT FALSE,
    pre_2013_holders INTEGER NOT NULL DEFAULT 1,
    extra_amortized_ytd NUMERIC(14, 2) NOT NULL DEFAULT 0,
    bank_name TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ht_active_mortgages_user_id ON public.ht_active_mortgages(user_id);

-- 6. Proactive AI Monitor Alerts
CREATE TABLE IF NOT EXISTS public.ht_monitor_alerts (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES public.ht_user_profiles(id) ON DELETE CASCADE,
    mortgage_id TEXT NOT NULL REFERENCES public.ht_active_mortgages(id) ON DELETE CASCADE,
    alert_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    title_es TEXT NOT NULL,
    title_en TEXT NOT NULL,
    summary_es TEXT NOT NULL,
    summary_en TEXT NOT NULL,
    metrics_json TEXT NOT NULL DEFAULT '{}',
    dismissed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ht_monitor_alerts_user_id ON public.ht_monitor_alerts(user_id);
CREATE INDEX IF NOT EXISTS idx_ht_monitor_alerts_mortgage_id ON public.ht_monitor_alerts(mortgage_id);

-- 7. Security & RGPD Audit Logs
CREATE TABLE IF NOT EXISTS public.ht_audit_logs (
    id BIGSERIAL PRIMARY KEY,
    user_id TEXT REFERENCES public.ht_user_profiles(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ht_audit_logs_user_id ON public.ht_audit_logs(user_id);

-- =============================================================================
-- Row Level Security (RLS) & Least Privilege Revocations
-- =============================================================================

REVOKE ALL ON public.ht_user_profiles FROM PUBLIC, anon, authenticated;
REVOKE ALL ON public.ht_user_sessions FROM PUBLIC, anon, authenticated;
REVOKE ALL ON public.ht_login_attempts FROM PUBLIC, anon, authenticated;
REVOKE ALL ON public.ht_saved_scenarios FROM PUBLIC, anon, authenticated;
REVOKE ALL ON public.ht_active_mortgages FROM PUBLIC, anon, authenticated;
REVOKE ALL ON public.ht_monitor_alerts FROM PUBLIC, anon, authenticated;
REVOKE ALL ON public.ht_audit_logs FROM PUBLIC, anon, authenticated;

-- Enable & Force RLS on all tenant-scoped tables
ALTER TABLE public.ht_user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ht_user_profiles FORCE ROW LEVEL SECURITY;

ALTER TABLE public.ht_user_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ht_user_sessions FORCE ROW LEVEL SECURITY;

ALTER TABLE public.ht_login_attempts ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.ht_saved_scenarios ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ht_saved_scenarios FORCE ROW LEVEL SECURITY;

ALTER TABLE public.ht_active_mortgages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ht_active_mortgages FORCE ROW LEVEL SECURITY;

ALTER TABLE public.ht_monitor_alerts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ht_monitor_alerts FORCE ROW LEVEL SECURITY;

ALTER TABLE public.ht_audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ht_audit_logs FORCE ROW LEVEL SECURITY;

-- Policies using (SELECT auth.uid()) = user_id (or id for user_profiles)
DROP POLICY IF EXISTS ht_user_profiles_tenant_isolation ON public.ht_user_profiles;
CREATE POLICY ht_user_profiles_tenant_isolation
    ON public.ht_user_profiles
    USING ((SELECT auth.uid())::text = id)
    WITH CHECK ((SELECT auth.uid())::text = id);

DROP POLICY IF EXISTS ht_user_sessions_tenant_isolation ON public.ht_user_sessions;
CREATE POLICY ht_user_sessions_tenant_isolation
    ON public.ht_user_sessions
    USING ((SELECT auth.uid())::text = user_id)
    WITH CHECK ((SELECT auth.uid())::text = user_id);

DROP POLICY IF EXISTS ht_saved_scenarios_tenant_isolation ON public.ht_saved_scenarios;
CREATE POLICY ht_saved_scenarios_tenant_isolation
    ON public.ht_saved_scenarios
    USING ((SELECT auth.uid())::text = user_id)
    WITH CHECK ((SELECT auth.uid())::text = user_id);

DROP POLICY IF EXISTS ht_active_mortgages_tenant_isolation ON public.ht_active_mortgages;
CREATE POLICY ht_active_mortgages_tenant_isolation
    ON public.ht_active_mortgages
    USING ((SELECT auth.uid())::text = user_id)
    WITH CHECK ((SELECT auth.uid())::text = user_id);

DROP POLICY IF EXISTS ht_monitor_alerts_tenant_isolation ON public.ht_monitor_alerts;
CREATE POLICY ht_monitor_alerts_tenant_isolation
    ON public.ht_monitor_alerts
    USING ((SELECT auth.uid())::text = user_id)
    WITH CHECK ((SELECT auth.uid())::text = user_id);

DROP POLICY IF EXISTS ht_audit_logs_tenant_isolation ON public.ht_audit_logs;
CREATE POLICY ht_audit_logs_tenant_isolation
    ON public.ht_audit_logs
    USING ((SELECT auth.uid())::text = user_id)
    WITH CHECK ((SELECT auth.uid())::text = user_id);

COMMIT;
