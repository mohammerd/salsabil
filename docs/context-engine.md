# Context Engine v1

The Context Engine is the persistent intelligence layer behind Salsabil. It is not a language model and it does not decide permissions.

## Pipeline

1. A source connector or manual import creates a bounded, normalized source version. Its content hash makes an unchanged replay idempotent while an edited provider record creates a new version.
2. The optional model extractor proposes entities, facts and relationships using a structured JSON schema.
3. The API validates the model output against typed Pydantic models.
4. Every evidence excerpt must appear in the supplied source title or content excerpt. The API checks this before writing; PostgreSQL triggers enforce the same rule at the database boundary.
5. Entities are normalised per user. Facts and relationships are upserted idempotently with source references, timestamps and confidence.
6. Facts begin as `candidate`; only the owner can accept or reject them. Each fact points to the exact immutable source version that supplied its evidence.
7. A deterministic prioritiser computes attention signals from due date, impact and evidence confidence.
8. Retrieval searches source records and facts with the current user's RLS boundary.

## API

- `POST /v1/context/ingest` — ingest a normalized source plus caller-supplied candidate entities/facts/relationships.
- `POST /v1/context/analyze` — ask the configured OpenAI-compatible model endpoint to extract candidates from a normalized source, then run the same validation and ingestion pipeline.
- `GET /v1/context/search?q=...` — full-text search across sources and facts.
- `GET /v1/context/overview` — source, entity, fact and open-attention counts.
- `PATCH /v1/context/facts/{id}/review` — accept or reject a candidate fact.

Every route requires a bearer token validated through Supabase Auth. The API uses that same user token with the Supabase Data API; it does not use a service-role key. RLS and composite tenant foreign keys enforce ownership at the database boundary.

## Model endpoint

Model extraction is disabled by default. Configure these environment variables only after a compatible endpoint is available:

- `EXTRACTION_ENABLED=true`
- `EXTRACTOR_BASE_URL=http://localhost:8001/v1`
- `EXTRACTOR_MODEL=google/gemma-4-31B-it`
- `EXTRACTOR_API_KEY=` (only when the endpoint requires authentication)

The adapter uses OpenAI-compatible `/chat/completions` with JSON-schema response format. vLLM is the first intended local serving target. The model gets only the provider category, bounded title/excerpt and source timestamps; it does not receive provider record IDs, source URLs, Supabase credentials or database access. A model response is never considered verified merely because it is valid JSON.

## Data boundaries

- Each source version stores a bounded excerpt, not a full mailbox export. A changed source body is stored as a new version, preserving the original evidence for historical facts.
- OAuth tokens are never stored in context tables.
- Facts begin as `candidate`; model output cannot set a fact as user-confirmed.
- Re-ingestion is idempotent and must not overwrite user review decisions, entity descriptions or dismissed attention states.
- Priority scores are deterministic signals with an explanation, not model confidence or a promise of urgency.
- Provider integrations are not yet connected. The API accepts normalized records; Gmail, Calendar, GitHub and public opportunity connectors are subsequent milestones.

## Current storage modes

- `memory`: local development and tests only; process memory is lost on restart and is blocked in production.
- `supabase`: authenticated PostgREST requests using the user's JWT and publishable/anon key, with RLS.

No migration in this branch has been applied to a live Supabase project. The local Supabase CLI config and SQL parser check are included; a real database integration test remains a release requirement.
