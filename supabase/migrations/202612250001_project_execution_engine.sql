-- Salsabil Project & Execution Engine v1
-- Owner-scoped project state, dependency graph, run history and approval ledger.
-- No external executor is enabled by this migration.

create table if not exists public.projects (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  slug text not null check (char_length(slug) between 1 and 100),
  name text not null check (char_length(name) between 1 and 200),
  mission text not null check (char_length(mission) between 1 and 3000),
  goals jsonb not null default '[]'::jsonb,
  success_metrics jsonb not null default '[]'::jsonb,
  constraints jsonb not null default '[]'::jsonb,
  working_context jsonb not null default '{}'::jsonb,
  status text not null default 'active'
    check (status in ('active', 'paused', 'completed', 'archived')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, id),
  unique (user_id, slug)
);

create table if not exists public.project_sources (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  project_id uuid not null,
  source_id uuid not null,
  relation text not null default 'context'
    check (relation in ('context', 'requirement', 'decision', 'evidence', 'deliverable')),
  note text,
  created_at timestamptz not null default now(),
  unique (user_id, project_id, source_id),
  foreign key (user_id, project_id)
    references public.projects(user_id, id) on delete cascade,
  foreign key (user_id, source_id)
    references public.context_sources(user_id, id) on delete cascade
);

create table if not exists public.work_items (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  project_id uuid not null,
  parent_id uuid,
  item_type text not null default 'task'
    check (item_type in ('milestone', 'task', 'research', 'deliverable', 'review', 'decision')),
  title text not null check (char_length(title) between 1 and 300),
  description text not null default '' check (char_length(description) <= 6000),
  status text not null default 'proposed'
    check (status in ('proposed', 'planned', 'in_progress', 'blocked', 'done', 'cancelled')),
  priority smallint not null default 3 check (priority between 1 and 5),
  due_at timestamptz,
  owner_type text not null default 'salsabil'
    check (owner_type in ('user', 'salsabil', 'external')),
  acceptance_criteria jsonb not null default '[]'::jsonb,
  completion_evidence jsonb not null default '[]'::jsonb,
  created_by text not null default 'user'
    check (created_by in ('user', 'agent', 'import')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  completed_at timestamptz,
  unique (user_id, id),
  foreign key (user_id, project_id)
    references public.projects(user_id, id) on delete cascade,
  foreign key (user_id, parent_id)
    references public.work_items(user_id, id) on delete set null (parent_id)
);

create table if not exists public.work_item_dependencies (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  work_item_id uuid not null,
  depends_on_item_id uuid not null,
  dependency_type text not null default 'blocks'
    check (dependency_type in ('blocks', 'relates_to')),
  created_at timestamptz not null default now(),
  unique (user_id, work_item_id, depends_on_item_id, dependency_type),
  foreign key (user_id, work_item_id)
    references public.work_items(user_id, id) on delete cascade,
  foreign key (user_id, depends_on_item_id)
    references public.work_items(user_id, id) on delete cascade,
  check (work_item_id <> depends_on_item_id)
);

create table if not exists public.work_item_events (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  work_item_id uuid not null,
  event_type text not null check (char_length(event_type) between 1 and 80),
  from_status text,
  to_status text,
  summary text not null check (char_length(summary) between 1 and 1000),
  actor_type text not null default 'user'
    check (actor_type in ('user', 'agent', 'system')),
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  foreign key (user_id, work_item_id)
    references public.work_items(user_id, id) on delete cascade
);

create table if not exists public.agent_runs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  project_id uuid,
  work_item_id uuid,
  run_type text not null
    check (run_type in ('planning', 'research', 'drafting', 'execution', 'verification', 'conversation')),
  status text not null default 'queued'
    check (status in ('queued', 'running', 'completed', 'failed', 'cancelled')),
  model_id text,
  checkpoint_id text,
  input_hash text not null check (char_length(input_hash) = 64),
  input_summary text not null default '' check (char_length(input_summary) <= 3000),
  output jsonb not null default '{}'::jsonb,
  error_code text,
  started_at timestamptz,
  completed_at timestamptz,
  created_at timestamptz not null default now(),
  unique (user_id, id),
  foreign key (user_id, project_id)
    references public.projects(user_id, id) on delete set null (project_id),
  foreign key (user_id, work_item_id)
    references public.work_items(user_id, id) on delete set null (work_item_id)
);

create table if not exists public.action_proposals (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  project_id uuid,
  work_item_id uuid,
  agent_run_id uuid,
  tool_name text not null check (char_length(tool_name) between 1 and 120),
  action_type text not null check (action_type in (
    'send_email', 'modify_calendar', 'create_file', 'update_repository',
    'publish_content', 'submit_application', 'place_call', 'other'
  )),
  summary text not null check (char_length(summary) between 1 and 1000),
  exact_payload jsonb not null,
  payload_hash text not null check (char_length(payload_hash) = 64),
  expires_at timestamptz not null,
  created_at timestamptz not null default now(),
  unique (user_id, id),
  foreign key (user_id, project_id)
    references public.projects(user_id, id) on delete set null (project_id),
  foreign key (user_id, work_item_id)
    references public.work_items(user_id, id) on delete set null (work_item_id),
  foreign key (user_id, agent_run_id)
    references public.agent_runs(user_id, id) on delete set null (agent_run_id)
);

create table if not exists public.action_decisions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  proposal_id uuid not null,
  decision text not null check (decision in ('approved', 'rejected')),
  payload_hash text not null check (char_length(payload_hash) = 64),
  rationale text not null default '' check (char_length(rationale) <= 1000),
  decided_at timestamptz not null default now(),
  unique (user_id, proposal_id),
  foreign key (user_id, proposal_id)
    references public.action_proposals(user_id, id) on delete cascade
);

create table if not exists public.action_executions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  proposal_id uuid not null,
  idempotency_key text not null check (char_length(idempotency_key) between 1 and 200),
  status text not null check (status in ('started', 'succeeded', 'failed', 'unknown')),
  provider text not null,
  provider_reference text,
  result_summary text not null default '' check (char_length(result_summary) <= 2000),
  result_hash text,
  started_at timestamptz not null default now(),
  completed_at timestamptz,
  unique (user_id, proposal_id),
  unique (user_id, idempotency_key),
  foreign key (user_id, proposal_id)
    references public.action_proposals(user_id, id) on delete cascade
);

create index if not exists projects_user_status_idx
  on public.projects (user_id, status, updated_at desc);
create index if not exists project_sources_user_project_idx
  on public.project_sources (user_id, project_id, created_at desc);
create index if not exists work_items_user_project_status_idx
  on public.work_items (user_id, project_id, status, priority desc, due_at asc);
create index if not exists work_items_user_due_idx
  on public.work_items (user_id, due_at asc) where status not in ('done', 'cancelled');
create index if not exists work_dependencies_user_item_idx
  on public.work_item_dependencies (user_id, work_item_id);
create index if not exists work_events_user_item_created_idx
  on public.work_item_events (user_id, work_item_id, created_at desc);
create index if not exists agent_runs_user_project_created_idx
  on public.agent_runs (user_id, project_id, created_at desc);
create index if not exists action_proposals_user_expiry_idx
  on public.action_proposals (user_id, expires_at);
create index if not exists action_executions_user_proposal_idx
  on public.action_executions (user_id, proposal_id, started_at desc);

alter table public.projects enable row level security;
alter table public.project_sources enable row level security;
alter table public.work_items enable row level security;
alter table public.work_item_dependencies enable row level security;
alter table public.work_item_events enable row level security;
alter table public.agent_runs enable row level security;
alter table public.action_proposals enable row level security;
alter table public.action_decisions enable row level security;
alter table public.action_executions enable row level security;

revoke all on table
  public.projects,
  public.project_sources,
  public.work_items,
  public.work_item_dependencies,
  public.work_item_events,
  public.agent_runs,
  public.action_proposals,
  public.action_decisions,
  public.action_executions
from public, anon, authenticated;

create policy "owners manage projects" on public.projects
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "owners manage project sources" on public.project_sources
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "owners manage work items" on public.work_items
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "owners manage work dependencies" on public.work_item_dependencies
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "owners view work item events" on public.work_item_events
  for select to authenticated
  using (user_id = (select auth.uid()));

create policy "owners append their work item events" on public.work_item_events
  for insert to authenticated
  with check (
    user_id = (select auth.uid())
    and actor_type = 'user'
    and exists (
      select 1 from public.work_items
      where id = work_item_id and user_id = (select auth.uid())
    )
  );

create policy "owners manage agent runs" on public.agent_runs
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "owners view action proposals" on public.action_proposals
  for select to authenticated
  using (user_id = (select auth.uid()));

create policy "owners create action proposals" on public.action_proposals
  for insert to authenticated
  with check (user_id = (select auth.uid()));

create policy "owners view action decisions" on public.action_decisions
  for select to authenticated
  using (user_id = (select auth.uid()));

create policy "owners record their action decisions" on public.action_decisions
  for insert to authenticated
  with check (user_id = (select auth.uid()));

create policy "owners view action executions" on public.action_executions
  for select to authenticated
  using (user_id = (select auth.uid()));

grant select, insert, update, delete on public.projects to authenticated;
grant select, insert, update, delete on public.project_sources to authenticated;
grant select, insert, update, delete on public.work_items to authenticated;
grant select, insert, update, delete on public.work_item_dependencies to authenticated;
grant select, insert on public.work_item_events to authenticated;
grant select, insert, update, delete on public.agent_runs to authenticated;
grant select, insert on public.action_proposals to authenticated;
grant select, insert on public.action_decisions to authenticated;
grant select on public.action_executions to authenticated;

grant all on table
  public.projects,
  public.project_sources,
  public.work_items,
  public.work_item_dependencies,
  public.work_item_events,
  public.agent_runs,
  public.action_proposals,
  public.action_decisions,
  public.action_executions
to service_role;

-- The action payload is immutable after proposal creation. The owner can decide
-- only against the exact SHA-256 hash shown in the approval preview, before expiry.
create or replace function public.validate_action_decision()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $decision$
declare
  proposal public.action_proposals%rowtype;
begin
  select * into proposal
  from public.action_proposals
  where id = new.proposal_id and user_id = new.user_id;

  if proposal.id is null then
    raise exception 'Action proposal not found for this owner.' using errcode = '23503';
  end if;
  if exists (
    select 1 from public.action_decisions
    where user_id = new.user_id and proposal_id = new.proposal_id
  ) then
    raise exception 'An action decision has already been recorded.' using errcode = '23514';
  end if;
  if proposal.expires_at <= now() then
    raise exception 'Action proposal has expired.' using errcode = '23514';
  end if;
  if proposal.payload_hash <> new.payload_hash then
    raise exception 'Approval hash does not match the exact proposed action.' using errcode = '23514';
  end if;
  return new;
end;
$decision$;

revoke all on function public.validate_action_decision() from public, anon, authenticated;

drop trigger if exists action_decisions_validate on public.action_decisions;
create trigger action_decisions_validate
before insert on public.action_decisions
for each row execute function public.validate_action_decision();

create or replace function public.prevent_action_proposal_mutation()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $proposal$
begin
  raise exception 'Action proposals are immutable; create a new proposal instead.'
    using errcode = '23514';
end;
$proposal$;

revoke all on function public.prevent_action_proposal_mutation() from public, anon, authenticated;

drop trigger if exists action_proposals_immutable on public.action_proposals;
create trigger action_proposals_immutable
before update or delete on public.action_proposals
for each row execute function public.prevent_action_proposal_mutation();


-- A work item parent must belong to the same project.
create or replace function public.validate_work_item_parent()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $parent$
declare
  parent_project uuid;
begin
  if new.parent_id is null then
    return new;
  end if;

  select project_id into parent_project
  from public.work_items
  where id = new.parent_id and user_id = new.user_id;

  if parent_project is null or parent_project <> new.project_id then
    raise exception 'Parent work item must belong to the same project.'
      using errcode = '23514';
  end if;
  return new;
end;
$parent$;

revoke all on function public.validate_work_item_parent() from public, anon, authenticated;
drop trigger if exists work_items_validate_parent on public.work_items;
create trigger work_items_validate_parent
before insert or update of user_id, project_id, parent_id
on public.work_items
for each row execute function public.validate_work_item_parent();

-- Prevent dependency cycles at the database boundary.
create or replace function public.prevent_work_item_dependency_cycles()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $cycle$
declare
  would_cycle boolean;
begin
  if new.dependency_type <> 'blocks' then
    return new;
  end if;

  with recursive dependency_chain(item_id) as (
    select new.depends_on_item_id
    union
    select edge.depends_on_item_id
    from public.work_item_dependencies edge
    join dependency_chain chain on edge.work_item_id = chain.item_id
    where edge.user_id = new.user_id and edge.dependency_type = 'blocks'
  )
  select exists (
    select 1 from dependency_chain where item_id = new.work_item_id
  ) into would_cycle;

  if would_cycle then
    raise exception 'This dependency would create a cycle.'
      using errcode = '23514';
  end if;
  return new;
end;
$cycle$;

revoke all on function public.prevent_work_item_dependency_cycles() from public, anon, authenticated;
drop trigger if exists work_item_dependencies_no_cycles on public.work_item_dependencies;
create trigger work_item_dependencies_no_cycles
before insert or update of user_id, work_item_id, depends_on_item_id, dependency_type
on public.work_item_dependencies
for each row execute function public.prevent_work_item_dependency_cycles();

-- An execution record is valid only after an owner has approved the exact proposal.
create or replace function public.require_approved_action_for_execution()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $execution$
declare
  proposal_hash text;
  decision_hash text;
  decision_value text;
begin
  select proposal.payload_hash into proposal_hash
  from public.action_proposals proposal
  where proposal.id = new.proposal_id and proposal.user_id = new.user_id;

  select decision.payload_hash, decision.decision
    into decision_hash, decision_value
  from public.action_decisions decision
  where decision.proposal_id = new.proposal_id
    and decision.user_id = new.user_id;

  if proposal_hash is null or decision_hash is null
     or decision_value <> 'approved'
     or proposal_hash <> decision_hash then
    raise exception 'Execution requires approval of the exact proposed payload.'
      using errcode = '23514';
  end if;

  return new;
end;
$execution$;

revoke all on function public.require_approved_action_for_execution() from public, anon, authenticated;
drop trigger if exists action_executions_require_approval on public.action_executions;
create trigger action_executions_require_approval
before insert on public.action_executions
for each row execute function public.require_approved_action_for_execution();

