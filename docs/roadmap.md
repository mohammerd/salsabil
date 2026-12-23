# Salsabil delivery roadmap

## Milestone 0 — Product foundation

- [x] Establish product scope and safety boundaries
- [x] Create a responsive dashboard with clear setup states
- [x] Add API health and capability-status endpoints
- [x] Draft user-owned Supabase tables and RLS policies
- [x] Add frontend/API CI

## Milestone 1 — Identity and secure workspace

- [ ] Supabase Auth with email verification and recovery
- [ ] User profile and timezone preferences
- [ ] Authenticated API sessions and ownership checks
- [ ] Review RLS policies and run Supabase security advisors
- [ ] Deploy a dedicated Salsabil Supabase project and Vercel app

## Milestone 2 — Read-only sources

- [ ] Google OAuth with Gmail read-only scope
- [ ] Google Calendar read-only scope
- [ ] GitHub OAuth with selected repository permissions
- [ ] Encrypted token storage and revocation
- [ ] Connection health and permission review UI

## Milestone 3 — Personal intelligence

- [ ] Normalize messages, events and repository activity
- [ ] Extract candidate deadlines and opportunities with source references
- [ ] Rank items with transparent reasons and user controls
- [ ] Deduplicate and support corrections/dismissals
- [ ] Add activity and provenance trail

## Milestone 4 — Briefings

- [ ] Morning and evening briefing generation
- [ ] Africa/Lagos timezone-aware schedules
- [ ] Quiet hours, retries and idempotency
- [ ] Preview before external notification channels

## Milestone 5 — Voice

- [ ] Evaluate Pipecat and Nigerian outbound telephony providers
- [ ] Validate number support, local requirements and actual per-minute cost
- [ ] Add explicit self-call allowlist and spending limits
- [ ] Test voice quality, interruption handling and recording policy
- [ ] Enable owner-only urgent calls behind explicit opt-in

## Milestone 6 — Approved actions

- [ ] Approval queue with action previews and expiry
- [ ] Email/calendar write scopes only when justified
- [ ] Re-check permissions at execution time
- [ ] Idempotency keys and post-action verification
- [ ] Audit logs for approval, execution and result

## Release standard

A milestone is complete only when automated tests pass, security implications are reviewed, limitations are documented and CI is green. A UI placeholder is not evidence that a backend capability exists.
