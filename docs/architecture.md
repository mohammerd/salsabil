# Salsabil architecture

Salsabil is a project-aware personal intelligence and execution platform. The language model is one replaceable reasoning component; the source of truth is the Context and Project Engines.

## Current components

- `apps/web`: Next.js dashboard foundation. It must show real connection and capability states, not pretend data.
- `services/api`: FastAPI API with Supabase bearer-token validation, owner-scoped context, project/workspace management, dependency graphs, planning runs, action proposals and review.
- `supabase/migrations`: draft Postgres schema for source history, facts, projects, work items, planning runs and approval records. These migrations have not been applied to a live Salsabil project.
- `ml/`: SalsabilBench and SalsabilOpsBench schemas, synthetic draft generator, review workflow, group-disjoint splitting and Tinker training scaffold.
- **Inkling 2 Small via Tinker**: selected model for post-training and optional project planning. It is disabled in the API by default.

## Core engines

### 1. Context Engine

- Ingests a normalized source snapshot with a content hash.
- Keeps a changed source as a new version, preserving old evidence.
- Represents people, organisations, projects, opportunities and events as entities.
- Stores facts and relationships with source references, time fields, confidence and evidence excerpts.
- Rejects facts whose evidence excerpt is absent from the referenced source.
- Keeps facts in `candidate` state until the owner reviews them.
- Provides full-text retrieval and deterministic attention scoring.

### 2. Project Engine

- Stores each project's mission, goals, success measures, constraints and state.
- Links context sources to projects with a user-selected relationship such as requirement, decision or evidence.
- Manages milestones, work items, owners, priorities, due dates and acceptance criteria.
- Stores dependency edges, rejects cycles and maintains work-item status history.
- Stores planning runs with their model ID, input hash, structured draft output and outcome.
- Supports accepting selected tasks from a completed plan as `proposed` work items. Acceptance is idempotent and preserves dependencies. It does not execute work or contact an external service.

### 3. Action boundary

- The model can propose a tool and exact structured payload.
- The action proposal is immutable and has a SHA-256 hash and expiry.
- Owner approval must match the exact proposal hash.
- The database checks the approval and hash before an execution record can be created.
- A provider executor must independently check approval, ownership and idempotency, then record the provider's actual response.
- No external action executor is enabled in the current branch.

## Tinker project planning

The optional project planner uses `thinkingmachines/Inkling-2-Small` through Tinker. It uses the Tinker Cookbook's Inkling-specific renderer and an explicit reasoning effort of 0.9.

The planner is disabled by default. It requires `TINKER_PLANNING_ENABLED=true` and a server-side `TINKER_API_KEY`. Project goals and constraints are sent to Tinker when planning is enabled. Linked source excerpts are excluded by default; the owner must set `include_linked_sources=true` for a planning request. When included, at most 20 excerpts are sent, each capped at 2,000 characters.

The model produces a structured plan. The API validates task references and dependency acyclicity before recording it. The plan must be reviewed before any tasks are accepted. No model output is permission to execute an external action.

## Context Engine API

- `POST /v1/context/ingest` — store a normalized source snapshot and candidate facts/relationships.
- `POST /v1/context/analyze` — optional structured extraction through a configured OpenAI-compatible endpoint.
- `GET /v1/context/search?q=...` — retrieve sources and facts.
- `GET /v1/context/overview` — context and attention counts.
- `PATCH /v1/context/facts/{id}/review` — accept or reject a fact.

## Project Engine API

- `POST /v1/projects`, `GET /v1/projects`, `GET /v1/projects/{id}`, `PATCH /v1/projects/{id}`.
- `POST /v1/projects/{id}/sources` and `GET /v1/projects/{id}/sources`.
- `POST /v1/projects/{id}/plan` — produce and store a draft plan.
- `GET /v1/projects/{id}/agent-runs` — inspect planning history.
- `POST /v1/projects/{id}/agent-runs/{run_id}/accept` — accept selected plan tasks as proposed work.
- Work-item creation, updates and dependency endpoints.
- Action-proposal creation and owner decisions; no provider execution route is enabled.

## Storage and authentication

- Every user-data API route validates a Supabase access token through Supabase Auth.
- In Supabase mode the API uses the same user's JWT and the publishable/anon key with PostgREST; it does not use a service-role key.
- Exposed user tables use explicit grants and RLS. Composite tenant foreign keys tie related rows to the same user.
- `memory` storage is for local development/tests only, loses data on process restart and is refused in production.
- Migrations must be applied and verified in a dedicated Salsabil development Supabase project before deployment. No migration in the feature branch has been applied to a live project.

## Model and dataset boundary

The selected training target is `thinkingmachines/Inkling-2-Small` via Tinker LoRA SFT. SalsabilOpsBench is the primary original synthetic corpus. All generated examples start as drafts. Only reviewed examples with source/licence provenance can enter training; rejected examples are excluded and unresolved drafts block split creation. The training script has a no-spend dry-run mode and a local pilot estimate ceiling; that ceiling is not a provider-side hard billing cap.

Private Gmail, calendar, contacts and project records are operational context, not default model-training data. AssistantEval is evaluation-only without written training permission.

## Current limitations

- Gmail, Calendar and GitHub OAuth connectors are not enabled.
- Public grants/research feeds are not connected.
- Project planning requires explicit Tinker configuration and has not been exercised against a live Tinker checkpoint.
- The dashboard has not yet been wired to the new Project Engine endpoints.
- Supabase migrations require a real development-project test, including RLS tests with two users.
- There is no external action executor, scheduled briefing worker or telephony integration yet.
