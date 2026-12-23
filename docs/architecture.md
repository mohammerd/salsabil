# Architecture

## Current components

- `apps/web`: Next.js App Router dashboard. The UI displays real setup states and does not imply accounts are connected.
- `services/api`: FastAPI service exposing process health and capability status only.
- `supabase`: initial Postgres schema draft for preferences, connected-account metadata, reminders, approvals, activity and briefing runs.

## Planned runtime

1. The web application authenticates the account owner.
2. The API verifies the user's session and checks ownership on every user-data request.
3. Source connectors fetch only explicitly granted data and preserve provider references.
4. An intelligence layer extracts candidate tasks and opportunities, retaining provenance and confidence.
5. Briefing orchestration summarizes verified records and labels uncertainty.
6. An action gateway accepts only approved, unexpired, scoped actions and verifies their outcomes.
7. A voice pipeline can present information and initiate owner-only calls only when explicit policies allow it.

## Open-source components under evaluation

- **Pipecat:** candidate real-time voice pipeline. Keep telephony adapters behind an internal interface so providers can be changed.
- **PydanticAI:** candidate typed agent orchestration and approval-aware tool execution. Agent output must never bypass application authorization.
- **Activepieces:** optional future workflow connector; not required for the first release.

Third-party libraries are dependencies, not trust boundaries. Pin versions, retain lockfiles and review licences before production use.

## Data-flow constraints

- Browser clients never receive service-role keys or raw OAuth tokens.
- Keep provider tokens in an encrypted secret manager. Postgres may store a non-sensitive secret reference and granted-scope metadata only.
- RLS is mandatory for every exposed user-owned table.
- Source-derived records retain provider IDs, timestamps and source URLs where available.
- Do not persist full email bodies or audio longer than required for a user-visible feature.
- All external writes pass through an approval and audit layer outside the model.

## API status semantics

`GET /health` reports process liveness only. `GET /v1/status` reports implemented capabilities and must never imply that a provider is connected merely because its integration is planned.
