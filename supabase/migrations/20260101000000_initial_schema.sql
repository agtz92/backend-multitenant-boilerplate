-- =============================================================================
-- Initial schema (production / Supabase).
--
-- This file mirrors the Django migrations so that Postgres in Supabase has
-- the same tables Django expects. Run it once before pointing the app at
-- Supabase, or rely on Django's `manage.py migrate` (DJ creates the same
-- tables itself) and use the RLS migration alone for hardening.
--
-- The recommended flow is:
--   1) `manage.py migrate` against Supabase Postgres (creates tables).
--   2) `supabase db push` (or apply manually) the RLS file in this folder.
-- =============================================================================

-- Extensions
create extension if not exists "uuid-ossp";

-- ---- users -----------------------------------------------------------------
create table if not exists public.users (
    id uuid primary key,
    email citext unique not null,
    full_name varchar(255) not null default '',
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- ---- tenants ---------------------------------------------------------------
create table if not exists public.tenants (
    id uuid primary key default uuid_generate_v4(),
    slug varchar(40) unique not null,
    name varchar(120) not null,
    settings jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- ---- memberships -----------------------------------------------------------
create table if not exists public.memberships (
    id uuid primary key default uuid_generate_v4(),
    user_id uuid not null references public.users(id) on delete cascade,
    tenant_id uuid not null references public.tenants(id) on delete cascade,
    role varchar(16) not null default 'member'
        check (role in ('owner', 'admin', 'member')),
    invited_by_id uuid references public.users(id) on delete set null,
    joined_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint memberships_user_tenant_unique unique (user_id, tenant_id)
);

create index if not exists memberships_tenant_user_idx
    on public.memberships (tenant_id, user_id);
