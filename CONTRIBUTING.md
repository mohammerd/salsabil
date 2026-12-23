# Contributing to Salsabil

Thank you for helping improve Salsabil. Contributions should preserve its privacy-first approach and accurately describe what is implemented.

## Before opening a pull request

- Open or comment on an issue for substantial changes so the design can be discussed.
- Keep changes focused and include tests where practical.
- Never include personal data, access tokens, OAuth secrets, API keys, phone-provider credentials or real inbox/calendar content.
- Preserve least-privilege permissions and per-user data isolation.
- Do not mark an integration connected unless a real provider handshake succeeds.
- For UI changes, include desktop and mobile screenshots when practical.
- For schema changes, include migration tests and explain how existing installations should upgrade.

## Development

Web app:

```bash
cd apps/web
cp .env.example .env.local
npm install
npm run dev
```

API:

```bash
cd services/api
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
uvicorn salsabil_api.main:app --reload --port 8000
```

## Required checks

From `apps/web`:

```bash
npm run lint
npm run typecheck
npm run build
```

From `services/api`:

```bash
python -m compileall -q salsabil_api tests
pytest -q
```

For database changes in a local Supabase environment, run the migration tests with the Supabase CLI and include the test result in the pull request. Do not run unreviewed migrations against production.

## Pull requests

Explain the problem, the implementation, user-visible changes, risks, tests run and any follow-up work. CI must pass before a change is considered ready to merge.
