-- Salsabil initial schema. Apply only to a dedicated Salsabil Supabase project.
-- OAuth access/refresh tokens and their secret references must never be exposed through public tables.

create schema if not exists private;

create table if not exists public.user_preferences (
  user_id uuid primary key references auth.users(id) on delete cascade,
  timezone text not null default 'Africa/Lagos',
  morning_briefing_time time not null default '08:00',
  evening_briefing_time time not null default '20:00',
  quiet_hours_start time not null default '22:00',
  quiet_hours_end time not null default '07:00',
  phone_calls_enabled boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.connected_accounts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  provider text not null check (provider in ('google_gmail', 'google_calendar', 'github')),
  provider_account_label text,
  connection_status text not null default 'pending'
    check (connection_status in ('pending', 'connected', 'expired', 'revoked', 'error')),
  granted_scopes text[] not null default '{}',
  connected_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, provider, provider_account_label)
);

-- Backend-only mapping to an encrypted secret manager. Keep private out of exposed schemas.
create table if not exists private.connected_account_secrets (
  connected_account_id uuid primary key references public.connected_accounts(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  secret_reference text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table private.connected_account_secrets enable row level security;
revoke all on schema private from public, anon, authenticated;
revoke all on private.connected_account_secrets from public, anon, authenticated;
grant usage on schema private to service_role;
grant select, insert, update, delete on private.connected_account_secrets to service_role;

create table if not exists public.reminders (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 300),
  details text,
  due_at timestamptz,
  source text not null default 'manual'
    check (source in ('manual', 'gmail', 'google_calendar', 'github', 'research')),
  source_reference text,
  status text not null default 'open'
    check (status in ('open', 'done', 'snoozed', 'dismissed')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.approval_requests (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  action_type text not null check (action_type in ('send_email', 'modify_calendar', 'place_call', 'other')),
  summary text not null check (char_length(summary) between 1 and 500),
  action_payload jsonb not null default '{}'::jsonb,
  status text not null default 'pending'
    check (status in ('pending', 'approved', 'rejected', 'expired', 'executed', 'failed')),
  expires_at timestamptz,
  decided_at timestamptz,
  executed_at timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists public.activity_events (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  event_type text not null,
  summary text not null check (char_length(summary) between 1 and 500),
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.briefing_runs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  briefing_type text not null check (briefing_type in ('morning', 'evening', 'urgent')),
  status text not null default 'queued'
    check (status in ('queued', 'running', 'completed', 'failed')),
  scheduled_for timestamptz,
  summary text,
  started_at timestamptz,
  completed_at timestamptz,
  created_at timestamptz not null default now()
);

create index if not exists reminders_user_due_idx
  on public.reminders (user_id, due_at) where status = 'open';
create index if not exists approvals_user_status_idx
  on public.approval_requests (user_id, status, created_at desc);
create index if not exists activity_user_created_idx
  on public.activity_events (user_id, created_at desc);
create index if not exists briefings_user_scheduled_idx
  on public.briefing_runs (user_id, scheduled_for desc);

alter table public.user_preferences enable row level security;
alter table public.connected_accounts enable row level security;
alter table public.reminders enable row level security;
alter table public.approval_requests enable row level security;
alter table public.activity_events enable row level security;
alter table public.briefing_runs enable row level security;

create policy "users manage their own preferences" on public.user_preferences
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "users view their own connected accounts" on public.connected_accounts
  for select to authenticated
  using (user_id = (select auth.uid()));

create policy "users manage their own reminders" on public.reminders
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "users view their own approval requests" on public.approval_requests
  for select to authenticated
  using (user_id = (select auth.uid()));

create policy "users view their own activity events" on public.activity_events
  for select to authenticated
  using (user_id = (select auth.uid()));

create policy "users view their own briefing runs" on public.briefing_runs
  for select to authenticated
  using (user_id = (select auth.uid()));

-- RLS and grants are separate controls. Remove inherited client access before
-- restoring only the operations required by the browser application.
revoke all on table
  public.user_preferences,
  public.connected_accounts,
  public.reminders,
  public.approval_requests,
  public.activity_events,
  public.briefing_runs
from public, anon, authenticated;

grant select, insert, update, delete on public.user_preferences to authenticated;
grant select on public.connected_accounts to authenticated;
grant select, insert, update, delete on public.reminders to authenticated;
grant select on public.approval_requests to authenticated;
grant select on public.activity_events to authenticated;
grant select on public.briefing_runs to authenticated;

-- Server-side connector jobs use service_role after validating the owning user.
grant all on table
  public.user_preferences,
  public.connected_accounts,
  public.reminders,
  public.approval_requests,
  public.activity_events,
  public.briefing_runs
to service_role;
