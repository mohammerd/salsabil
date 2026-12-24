# Architecture

## Current components

- `apps/web`: Next.js App Router dashboard. The UI displays real setup states and does not imply accounts are connected.
- `services/api`: FastAPI Context Engine API with Supabase bearer-token validation, owner-scoped storage, evidence-linked facts, temporal relationships, full-text retrieval and deterministic attention scoring.
- `supabase/migrations`: draft schema for the application workspace and context graph. The Context Engine migration is not yet applied to a live project.
- `ml/`: SalsabilBench schemas/fixtures, data source registry, model selection and an isolated Gemma 4 31B IT QLoRA experiment.

## Context Engine request flow

1. A source connector or manual import submits a normalized source version with a bounded content excerpt and metadata. A content hash preserves each changed version instead of overwriting earlier evidence.
2. The API validates the Supabase bearer token through Supabase Auth. It does not trust user-supplied owner IDs.
3. The API validates every fact and relationship evidence excerpt against the source title/content before writing.
4. Entities are normalized per user. Facts and relationships are upserted idempotently with source references, timestamps and confidence.
5. Facts begin in the `candidate` state. A person must explicitly accept or reject them.
6. The deterministic prioritiser calculates transparent attention signals from due date, declared impact and evidence confidence.
7. Retrieval searches source records and facts; the underlying RLS policies enforce the current user's boundary.

The Context Engine accepts structured extraction candidates. A live LLM extraction provider is not connected yet. This keeps the model replaceable and prevents generated output from being mistaken for verified data.

## Storage modes

- `memory`: local development and unit tests only. Data disappears when the process restarts and this mode is refused when `SALSABIL_ENV=production`.
- `supabase`: uses the authenticated user's JWT and the project's publishable/anon key with PostgREST. It does not use a service-role key.

The current migration is a draft and has not been applied to a provisioned Salsabil Supabase project. Local memory storage still requires a valid Supabase Auth token for API routes; use a dedicated development Supabase Auth instance or the test dependency overrides.

## API

- `POST /v1/context/ingest` — ingest a normalized source with candidate entities, facts and relationships.
- `GET /v1/context/search?q=...` — Postgres full-text search across source and fact records.
- `GET /v1/context/overview` — context and attention counts.
- `PATCH /v1/context/facts/{id}/review` — accept or reject a candidate fact.

## Boundaries

- Browser clients never receive Supabase service-role keys or OAuth tokens.
- The API validates the user's Supabase token and forwards that same token to PostgREST.
- Every exposed context table has RLS; grants are explicit and separate from RLS.
- Composite tenant foreign keys tie each source, fact, entity, relationship and attention row to the same `user_id`.
- A fact cannot cite text absent from its source excerpt.
- Duplicate ingestion must preserve user review decisions and dismissed/completed attention states.
- The source record stores a bounded excerpt, not a full mailbox export.
- External writes, sending messages and phone calls remain out of scope for this engine.

## Model boundary

The model is an extraction and synthesis component, not the context database or permission authority. The Context Engine validates schema, ownership, evidence and review state. A separate deterministic action gateway will be required before any external action is supported.
