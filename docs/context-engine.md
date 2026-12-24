# Context Engine v1

The Context Engine is the persistent intelligence layer behind Salsabil. It is not a language model and it does not decide permissions.

## Pipeline

1. A source connector or manual import creates a bounded, normalized source record.
2. An extraction adapter proposes entities, facts and relationships with confidence and evidence excerpts.
3. The engine upserts those records idempotently, preserving the source reference and observation time.
4. Temporal fields preserve when a fact was observed and when it is believed to be valid.
5. A deterministic prioritiser computes attention signals from due date, impact and evidence confidence.
6. The user can search source records and facts, accept/reject a candidate fact, and inspect the evidence.
7. Later, a model can help with extraction and synthesis, but the engine validates structured output and keeps provenance.

## API in this branch

- `POST /v1/context/ingest` — ingest a normalized source plus candidate entities/facts/relationships.
- `GET /v1/context/search?q=...` — hybrid-ready Postgres full-text search across sources and facts.
- `GET /v1/context/overview` — source, entity, fact and open-attention counts.
- `PATCH /v1/context/facts/{id}/review` — accept, reject or supersede a candidate fact.

Every route requires a bearer token validated through Supabase Auth. The API then uses that same user token with the Supabase Data API; it does not use a service-role key. RLS and composite tenant foreign keys enforce ownership at the database boundary.

## Data boundaries

- The source record stores a bounded excerpt, not a full mailbox export.
- OAuth tokens are never stored in context tables.
- Facts begin as `candidate`; ingestion cannot mark them as user-confirmed.
- Re-ingestion is idempotent and must not overwrite user review decisions.
- Priority scores are deterministic signals with an explanation, not model confidence or a promise of urgency.
- Provider integrations are not yet connected. This API accepts normalized data; Gmail, Calendar and GitHub connectors are subsequent milestones.

## Current storage modes

- `memory`: local development and tests only; process memory is lost on restart and is blocked in production.
- `supabase`: authenticated PostgREST requests using the user's JWT and publishable/anon key, with RLS enforcement.

No migration in this branch has been applied to a live Supabase project.
