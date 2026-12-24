# Salsabil delivery roadmap

## Milestone 0 — Product foundation

- [x] Establish product scope and safety boundaries
- [x] Create a responsive dashboard with clear setup states
- [x] Add API health and capability-status endpoints
- [x] Draft user-owned Supabase schema and RLS policies
- [x] Add frontend/API/ML-data/SQL syntax CI

## Milestone 1 — Context Engine v1

- [x] Normalized source, entity, fact and relationship models
- [x] Tenant-scoped schema with RLS and composite owner foreign keys
- [x] Idempotent ingestion and deterministic attention scoring
- [x] API and database evidence-grounding checks
- [x] Full-text retrieval and context overview API
- [x] Explicit accept/reject review for candidate facts
- [x] Model-agnostic extraction interface and OpenAI-compatible adapter
- [ ] Run SQL migration against a dedicated development Supabase project
- [ ] Verify RLS with two real test users and run Supabase security advisors
- [ ] Add integration tests against Postgres/PostgREST

## Milestone 2 — Identity and secure workspace

- [ ] Dedicated Salsabil Supabase project
- [ ] Supabase Auth in the web dashboard, email verification and recovery
- [ ] Authenticated browser-to-API session flow
- [ ] User profile and timezone preferences
- [ ] Deploy a protected Vercel preview and API service

## Milestone 3 — Source connectors

- [ ] Gmail read-only OAuth connector
- [ ] Google Calendar read-only OAuth connector
- [ ] GitHub selected-repository connector
- [ ] Public research and opportunity feed adapters (Crossref, UKRI GTR, EU Funding & Tenders, Grants.gov, selected Nigerian public call pages)
- [ ] Encrypted token storage and revocation
- [ ] Connection health and scope-review UI

## Milestone 4 — Extraction and personal intelligence

- [x] Structured extraction contract and local OpenAI-compatible API adapter
- [ ] Hardware-specific vLLM dry run with Gemma 4 31B IT
- [ ] Temporal conflict resolution and source updates
- [ ] Entity merging and project relationship views
- [ ] Priority ranking with explanations and user controls
- [ ] Provenance and correction trail

## Milestone 5 — SalsabilBench and model research

- [x] Benchmark schema and source registry
- [x] Synthetic draft scenarios for pipeline validation
- [x] Dataset validator and prediction scorer
- [x] Gemma 4 31B IT QLoRA experiment scaffold
- [ ] 100–200 reviewed evaluation scenarios
- [ ] Baseline comparison: Gemma 4 31B IT vs Qwen3.8-27B
- [ ] 1,000+ reviewed training examples and 100+ evaluation examples
- [ ] Run QLoRA only after data and GPU-memory gates pass
- [ ] Held-out adapter evaluation and regression report
- [ ] Release adapter only after measurable improvement and safety review

## Milestone 6 — Briefings and voice

- [ ] Morning/evening briefing generation
- [ ] Africa/Lagos timezone-aware schedules, retries and quiet hours
- [ ] Pipecat voice integration
- [ ] Verify Nigerian outbound phone-provider support and costs
- [ ] Owner-only test calls with allowlist, caps and kill switch

## Milestone 7 — Approved actions

- [ ] Approval queue with exact action previews and expiry
- [ ] Email/calendar write scopes only when justified
- [ ] Re-check permissions at execution time
- [ ] Idempotency keys and post-action verification
- [ ] Audit logs for approval, execution and actual result

## Release standard

A milestone is complete only when automated checks pass, database/security implications are reviewed, limitations are documented and CI is green. A UI placeholder or a model-generated response is not evidence that a production capability exists.
