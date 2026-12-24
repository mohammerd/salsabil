-- Salsabil Context Engine v1
-- Apply only to the dedicated Salsabil Supabase project after reviewing the migration.
-- Source excerpts are bounded; full provider payloads and OAuth tokens are not stored here.

create table if not exists public.context_sources (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  provider text not null check (provider in (
    'manual', 'gmail', 'google_calendar', 'github', 'research', 'web', 'other'
  )),
  external_id text not null check (char_length(external_id) between 1 and 512),
  source_url text,
  title text not null check (char_length(title) between 1 and 500),
  content_excerpt text not null default '' check (char_length(content_excerpt) <= 10000),
  content_hash text not null check (char_length(content_hash) = 64),
  occurred_at timestamptz,
  source_updated_at timestamptz,
  metadata jsonb not null default '{}'::jsonb,
  search_vector tsvector generated always as (
    to_tsvector('simple', coalesce(title, '') || ' ' || coalesce(content_excerpt, ''))
  ) stored,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, id),
  unique (user_id, provider, external_id, content_hash)
);

create table if not exists public.context_entities (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  entity_type text not null check (entity_type in (
    'person', 'organization', 'project', 'opportunity', 'event', 'place', 'other'
  )),
  canonical_name text not null check (char_length(canonical_name) between 1 and 300),
  normalized_name text not null check (char_length(normalized_name) between 1 and 300),
  description text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, id),
  unique (user_id, entity_type, normalized_name)
);

create table if not exists public.context_facts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  source_id uuid not null,
  entity_id uuid,
  fingerprint text not null check (char_length(fingerprint) = 64),
  fact_type text not null check (fact_type in (
    'deadline', 'commitment', 'task', 'preference', 'project_update',
    'opportunity', 'meeting', 'decision', 'relationship', 'other'
  )),
  subject text not null check (char_length(subject) between 1 and 500),
  predicate text not null check (char_length(predicate) between 1 and 200),
  object_text text,
  due_at timestamptz,
  valid_from timestamptz,
  valid_until timestamptz,
  confidence numeric(4,3) not null default 0.5 check (confidence >= 0 and confidence <= 1),
  evidence_excerpt text not null check (char_length(evidence_excerpt) between 1 and 1000),
  review_status text not null default 'candidate'
    check (review_status in ('candidate', 'accepted', 'rejected', 'superseded')),
  reviewed_by_user boolean not null default false,
  search_vector tsvector generated always as (
    to_tsvector('simple',
      coalesce(subject, '') || ' ' || coalesce(predicate, '') || ' ' ||
      coalesce(object_text, '') || ' ' || coalesce(evidence_excerpt, '')
    )
  ) stored,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, id),
  unique (user_id, source_id, fingerprint),
  foreign key (user_id, source_id)
    references public.context_sources(user_id, id) on delete cascade,
  foreign key (user_id, entity_id)
    references public.context_entities(user_id, id) on delete set null (entity_id)
);

create table if not exists public.context_relationships (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  source_id uuid not null,
  from_entity_id uuid not null,
  to_entity_id uuid not null,
  relationship_type text not null check (char_length(relationship_type) between 1 and 120),
  confidence numeric(4,3) not null default 0.5 check (confidence >= 0 and confidence <= 1),
  evidence_excerpt text not null check (char_length(evidence_excerpt) between 1 and 1000),
  valid_from timestamptz,
  valid_until timestamptz,
  created_at timestamptz not null default now(),
  unique (user_id, source_id, from_entity_id, to_entity_id, relationship_type),
  foreign key (user_id, source_id)
    references public.context_sources(user_id, id) on delete cascade,
  foreign key (user_id, from_entity_id)
    references public.context_entities(user_id, id) on delete cascade,
  foreign key (user_id, to_entity_id)
    references public.context_entities(user_id, id) on delete cascade,
  check (from_entity_id <> to_entity_id)
);

create table if not exists public.attention_items (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  fact_id uuid not null,
  title text not null check (char_length(title) between 1 and 500),
  due_at timestamptz,
  impact smallint not null default 3 check (impact between 1 and 5),
  confidence numeric(4,3) not null check (confidence >= 0 and confidence <= 1),
  priority_score numeric(5,2) not null check (priority_score >= 0 and priority_score <= 100),
  priority_reasons jsonb not null default '[]'::jsonb,
  status text not null default 'open'
    check (status in ('open', 'acknowledged', 'completed', 'dismissed')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, fact_id),
  foreign key (user_id, fact_id)
    references public.context_facts(user_id, id) on delete cascade
);

create table if not exists public.context_ingest_runs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  source_id uuid,
  provider text not null,
  status text not null default 'completed'
    check (status in ('queued', 'running', 'completed', 'failed')),
  facts_created integer not null default 0 check (facts_created >= 0),
  relationships_created integer not null default 0 check (relationships_created >= 0),
  error_code text,
  created_at timestamptz not null default now(),
  completed_at timestamptz,
  foreign key (user_id, source_id)
    references public.context_sources(user_id, id) on delete set null (source_id)
);

-- Enforce evidence grounding at the database boundary too. SECURITY INVOKER
-- preserves RLS on context_sources; the function is not an application RPC.
create or replace function public.enforce_context_evidence()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $body$
declare
  source_text text;
  evidence_text text;
begin
  select pg_catalog.regexp_replace(
    pg_catalog.lower(
      pg_catalog.concat_ws(' ', coalesce(source.title, ''), coalesce(source.content_excerpt, ''))
    ),
    '[[:space:]]+', ' ', 'g'
  )
  into source_text
  from public.context_sources as source
  where source.id = new.source_id
    and source.user_id = new.user_id;

  evidence_text := pg_catalog.regexp_replace(
    pg_catalog.lower(coalesce(new.evidence_excerpt, '')),
    '[[:space:]]+', ' ', 'g'
  );

  if source_text is null or evidence_text = ''
     or pg_catalog.strpos(source_text, evidence_text) = 0 then
    raise exception 'Evidence excerpt must appear in the user's source record.'
      using errcode = '23514';
  end if;

  return new;
end;
$body$;

revoke all on function public.enforce_context_evidence() from public, anon, authenticated;

drop trigger if exists context_facts_evidence_guard on public.context_facts;
create trigger context_facts_evidence_guard
before insert or update of user_id, source_id, evidence_excerpt
on public.context_facts
for each row execute function public.enforce_context_evidence();

drop trigger if exists context_relationships_evidence_guard on public.context_relationships;
create trigger context_relationships_evidence_guard
before insert or update of user_id, source_id, evidence_excerpt
on public.context_relationships
for each row execute function public.enforce_context_evidence();

-- Preserve explicit user review decisions even under concurrent re-ingestion.
create or replace function public.preserve_context_fact_review()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $review$
begin
  if old.reviewed_by_user is true then
    new.review_status := old.review_status;
    new.reviewed_by_user := true;
  end if;
  return new;
end;
$review$;

revoke all on function public.preserve_context_fact_review() from public, anon, authenticated;

drop trigger if exists context_facts_preserve_review on public.context_facts;
create trigger context_facts_preserve_review
before update on public.context_facts
for each row execute function public.preserve_context_fact_review();

-- Re-ingestion must not reopen an item the user already acknowledged, completed or dismissed.
create or replace function public.preserve_attention_item_state()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $attention$
begin
  if old.status <> 'open' then
    new.status := old.status;
  end if;
  return new;
end;
$attention$;

revoke all on function public.preserve_attention_item_state() from public, anon, authenticated;

drop trigger if exists attention_items_preserve_state on public.attention_items;
create trigger attention_items_preserve_state
before update on public.attention_items
for each row execute function public.preserve_attention_item_state();

create index if not exists context_sources_user_time_idx
  on public.context_sources (user_id, occurred_at desc nulls last);
create index if not exists context_sources_search_idx
  on public.context_sources using gin (search_vector);
create index if not exists context_entities_user_type_idx
  on public.context_entities (user_id, entity_type, normalized_name);
create index if not exists context_facts_user_due_idx
  on public.context_facts (user_id, due_at) where review_status <> 'rejected';
create index if not exists context_facts_search_idx
  on public.context_facts using gin (search_vector);
create index if not exists context_relationships_user_from_idx
  on public.context_relationships (user_id, from_entity_id);
create index if not exists attention_items_user_priority_idx
  on public.attention_items (user_id, priority_score desc, due_at asc)
  where status in ('open', 'acknowledged');
create index if not exists context_ingest_runs_user_created_idx
  on public.context_ingest_runs (user_id, created_at desc);

alter table public.context_sources enable row level security;
alter table public.context_entities enable row level security;
alter table public.context_facts enable row level security;
alter table public.context_relationships enable row level security;
alter table public.attention_items enable row level security;
alter table public.context_ingest_runs enable row level security;

-- RLS is not a substitute for grants. Remove inherited access before adding the user surface.
revoke all on table
  public.context_sources,
  public.context_entities,
  public.context_facts,
  public.context_relationships,
  public.attention_items,
  public.context_ingest_runs
from public, anon, authenticated;

create policy "owners manage their context sources" on public.context_sources
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "owners manage their context entities" on public.context_entities
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "owners manage their context facts" on public.context_facts
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "owners manage their context relationships" on public.context_relationships
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "owners manage their attention items" on public.attention_items
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "owners view their ingest runs" on public.context_ingest_runs
  for select to authenticated
  using (user_id = (select auth.uid()));

create policy "owners create their ingest runs" on public.context_ingest_runs
  for insert to authenticated
  with check (user_id = (select auth.uid()));

grant select, insert, update, delete on table
  public.context_sources,
  public.context_entities,
  public.context_facts,
  public.context_relationships,
  public.attention_items
to authenticated;
grant select, insert on public.context_ingest_runs to authenticated;

grant all on table
  public.context_sources,
  public.context_entities,
  public.context_facts,
  public.context_relationships,
  public.attention_items,
  public.context_ingest_runs
to service_role;

-- SECURITY INVOKER is intentional: RLS on the underlying tables remains in force.
create or replace function public.search_context(query_text text, result_limit integer default 20)
returns table (
  record_type text,
  record_id uuid,
  title text,
  snippet text,
  source_id uuid,
  occurred_at timestamptz,
  confidence numeric,
  relevance real
)
language sql
stable
security invoker
set search_path = ''
as $$
  with query_terms as (
    select pg_catalog.websearch_to_tsquery('simple', coalesce(query_text, '')) as query
  ),
  source_hits as (
    select
      'source'::text as record_type,
      s.id as record_id,
      s.title,
      pg_catalog.left(s.content_excerpt, 800) as snippet,
      s.id as source_id,
      s.occurred_at,
      1.000::numeric as confidence,
      pg_catalog.ts_rank_cd(s.search_vector, q.query) as relevance
    from public.context_sources s
    cross join query_terms q
    where s.user_id = (select auth.uid())
      and s.search_vector @@ q.query
  ),
  fact_hits as (
    select
      'fact'::text as record_type,
      f.id as record_id,
      f.subject as title,
      pg_catalog.left(f.evidence_excerpt, 800) as snippet,
      f.source_id,
      s.occurred_at,
      f.confidence,
      pg_catalog.ts_rank_cd(f.search_vector, q.query) as relevance
    from public.context_facts f
    join public.context_sources s on s.id = f.source_id and s.user_id = f.user_id
    cross join query_terms q
    where f.user_id = (select auth.uid())
      and f.review_status <> 'rejected'
      and f.search_vector @@ q.query
  )
  select * from (
    select * from source_hits
    union all
    select * from fact_hits
  ) results
  order by results.relevance desc, results.occurred_at desc nulls last
  limit pg_catalog.least(pg_catalog.greatest(coalesce(result_limit, 20), 1), 100);
$$;

revoke all on function public.search_context(text, integer) from public, anon;
grant execute on function public.search_context(text, integer) to authenticated;
