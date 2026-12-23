# Instructions for coding agents

- Keep Salsabil independent from every other project.
- Never add secrets, personal phone numbers, OAuth tokens or provider credentials.
- Treat connected sources as read-only until an exact write action has an approval flow.
- Do not enable outbound calls without owner allowlisting, per-call confirmation for initial tests, quiet hours, call caps, duration caps, spending caps and a kill switch.
- Never claim an integration is connected without a successful provider handshake.
- Preserve source provenance and timestamps for extracted deadlines and opportunities.
- Keep user data isolated by RLS and validate Supabase JWTs in the API.
- Run lint, typecheck, build and API tests after changes. Do not report completion while CI is failing or still running.
