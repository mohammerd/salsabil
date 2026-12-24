# Salsabil

**Salsabil is an open-source, privacy-first personal intelligence platform.** It connects fragmented information across email, calendars, research, opportunities and work tools into an evidence-linked picture of what matters, what is changing and what deserves attention next. Conversation and voice are interfaces; the persistent intelligence system is the product.

The current dashboard is a foundation build. It does not read personal accounts, schedule briefings or place phone calls. Product status must always reflect real implementation state.

## Principles

- Connections are opt-in and permissions are narrow and understandable.
- Start read-only. Sending email, modifying calendars, purchases and outbound calls require explicit approval.
- Preserve source references and distinguish verified facts from generated summaries.
- Record external action approvals and verified outcomes.
- Keep data private by default with per-user isolation and encrypted credential handling.

## Status

- [x] Product scope and safety boundaries
- [x] Responsive dashboard foundation
- [x] FastAPI health and capability-status endpoints
- [x] Initial Supabase schema and row-level security policies
- [x] CI workflow
- [ ] Authentication and account recovery
- [ ] Read-only Gmail, Google Calendar and selected GitHub connections
- [ ] Deadline and opportunity detection
- [ ] Scheduled briefings
- [ ] Voice and phone provider evaluation

## Structure

```text
apps/web/              Next.js dashboard
services/api/          FastAPI backend
supabase/migrations/   Postgres schema and RLS
docs/                   Architecture, safety and roadmap
.github/workflows/     CI
```

## Local development

Requirements: Node.js 20.9+, npm, Python 3.12+.

Dashboard:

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

## Security

Never commit OAuth secrets, access or refresh tokens, Supabase service-role keys, model keys, phone-provider credentials or `.env` files. Keep tokens in an encrypted secret manager. Outbound calls stay disabled until owner-only allowlists, quiet hours, call limits, duration limits and spending caps are configured.

Read [AGENTS.md](AGENTS.md), [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [docs/architecture.md](docs/architecture.md), [docs/security.md](docs/security.md) and [docs/roadmap.md](docs/roadmap.md) before contributing.

## License

MIT. Third-party dependencies retain their own licences. See [LICENSE](LICENSE).
