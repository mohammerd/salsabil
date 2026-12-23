# ADR 0001: Initial framework choices

- Status: Accepted for the first implementation
- Date: 2026-12-23

## Decision

Use Next.js for the dashboard and FastAPI for the backend. Evaluate PydanticAI for typed tool orchestration and approval boundaries. Evaluate Pipecat for the eventual voice pipeline. Use Supabase Auth/Postgres as the application data layer.

## Alternatives considered

- LiveKit Agents: credible alternative to Pipecat; do not add two voice stacks to the first release.
- Activepieces: useful later for broad workflow integration, but not needed until a specific automation requirement exists.
- An all-in-one personal-assistant clone: rejected because it would add assumptions, permissions and services we do not need yet.

## Consequences

The first implementation does not contain live agent execution, OAuth, telephony or scheduled briefings. These features require provider selection, authentication and tests. This is intentional: the repository must not imply integrations work before they do.
