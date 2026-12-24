-- Allow a completed planning run to create proposed work items exactly once.
-- The model plan remains immutable in agent_runs.output; accepted tasks are normal work items.

alter table public.work_items
  add column if not exists source_agent_run_id uuid,
  add column if not exists source_plan_task_key text;

alter table public.work_items
  add constraint work_items_source_agent_run_fk
  foreign key (user_id, source_agent_run_id)
  references public.agent_runs(user_id, id)
  on delete set null (source_agent_run_id);

alter table public.work_items
  add constraint work_items_plan_source_pair_check
  check (
    (source_agent_run_id is null and source_plan_task_key is null)
    or
    (source_agent_run_id is not null and source_plan_task_key is not null)
  );

create unique index if not exists work_items_agent_plan_task_unique
  on public.work_items (user_id, source_agent_run_id, source_plan_task_key)
  where source_agent_run_id is not null;
