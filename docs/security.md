# Security and action policy

## Default state

All integrations are disconnected. Phone calls and external actions are disabled. The API currently exposes only health and capability-status endpoints; it is not an authenticated integration API.

## OAuth

- Start with Gmail read-only access (`gmail.readonly`) and Calendar read-only access (`calendar.readonly`).
- Request minimum scopes and explain them before consent.
- Validate OAuth state, issuer, audience, redirect URI and token expiry.
- Encrypt refresh tokens in a managed secret store. Never put tokens in browser storage, logs, Postgres JSON fields or source control.
- Support disconnect/revocation and delete the associated secret.

## Approval policy

Sending or forwarding email, modifying calendar events, placing an outbound call or contacting a third party require a fresh, explicit user approval. Approval is tied to the exact action payload, expires, and is recorded. A model response alone is not approval.

## Phone safety

Before outbound calling is enabled, enforce a destination allowlist, user confirmation for each initial test call, local quiet hours, per-day call cap, maximum call duration, retry cap, spending cap and emergency disable switch. Initial test calls are only to the account owner's verified number. No cold calls or calls to contacts from the user's address book.

## Authorization and data isolation

- Validate Supabase JWTs on every user-data API route.
- Use `auth.uid()` ownership checks and RLS on every exposed user table.
- Never expose the Supabase service-role/secret key to the browser.
- Do not use user-editable profile metadata for authorization decisions.
- Use least-privilege credentials and separate development and production projects.

## Auditability

Record the requested action, actor, approval ID, provider, timestamp, provider request ID where available and actual result. Do not claim a call, email or calendar change succeeded until the provider confirms it.

## Connection state integrity

Browser clients may read their own connection status, but may not create or mark a provider connection as connected. OAuth callbacks and disconnect operations are backend-only. Secret references live in a non-exposed `private` schema; raw tokens remain in an encrypted secret manager.
