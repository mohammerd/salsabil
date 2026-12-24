# Salsabil

**Salsabil is an open-source, privacy-first personal intelligence platform.** It connects fragmented information across email, calendars, research, opportunities and work tools into an evidence-linked picture of what matters, what is changing and what deserves attention next. Conversation and voice are interfaces; the persistent intelligence system is the product.

The dashboard and Context Engine are under active development. Google accounts, GitHub, public-source feeds, scheduled briefings and phone calls are not connected yet.

## Principles

- Connections are opt-in and permissions are narrow and understandable.
- Start read-only. Sending email, modifying calendars, purchases and outbound calls require explicit approval.
- Preserve source references and distinguish verified facts from generated summaries.
- Candidate facts require user review; model confidence is not proof.
- Keep user data isolated and provider credentials outside the database and browser.
- Personal account data is operational context, not default model-training data.

## Current status

- [x] Responsive Next.js dashboard foundation
- [x] FastAPI Context Engine API
- [x] Auth-token validation through Supabase Auth
- [x] Evidence-linked sources, facts, entities and temporal relationships
- [x] Deterministic attention scoring and full-text retrieval
- [x] RLS draft with composite tenant foreign keys
- [x] SalsabilBench schema, synthetic draft fixtures and dataset validation
- [x] Gemma 4 31B IT QLoRA training scaffold and Qwen3.8-27B comparison plan
- [ ] Provision and verify a dedicated Salsabil Supabase project
- [ ] Deploy the API and authenticated dashboard
- [ ] Connect read-only sources
- [ ] Implement extraction model and live briefings
- [ ] Train/evaluate an adapter

## Architecture

```text
apps/web/                  Next.js dashboard
services/api/              FastAPI Context Engine
supabase/migrations/       Postgres schema, RLS and search
docs/                      Product, architecture, security and model plans
ml/                        SalsabilBench, dataset registry and model research
.github/workflows/         CI
```

## Context Engine API

- `POST /v1/context/ingest`: store a normalized source and candidate facts/relationships.
- `GET /v1/context/search?q=...`: retrieve source records and evidence-linked facts.
- `GET /v1/context/overview`: context and priority overview.
- `PATCH /v1/context/facts/{id}/review`: accept or reject a candidate fact.

The engine currently accepts structured extraction candidates. A live model extractor and external source connectors are not enabled. The Supabase migration is a draft and has not been applied to a live project.

## Model research

The first large-model experiment is QLoRA SFT on `google/gemma-4-31B-it`, with Qwen3.8-27B as a comparison candidate. This is adapter fine-tuning of a released model, not pretraining a new 30B foundation model. Training requires a reviewed, licensed dataset and a frozen held-out benchmark; no training run has started.

Read [model selection](docs/model-selection.md), [model development](docs/model-development.md), [dataset sources](ml/data-sources.md) and [SalsabilBench](ml/evals/README.md).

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
cp .env.example .env
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
uvicorn salsabil_api.main:app --reload --port 8000
```

The API context routes require a real Supabase Auth JWT even when using the in-memory development store. The in-memory store is not persistent and is blocked in production. For database mode, use a dedicated Salsabil Supabase project and apply the reviewed migrations after testing them.

## Security

Never commit OAuth secrets, refresh tokens, Supabase service-role keys, model keys, phone-provider credentials or `.env` files. Never put private inbox/calendar exports in the public repository. Outbound actions remain disabled until exact approvals, owner allowlists, quiet hours, call limits and a kill switch are implemented.

See [AGENTS.md](AGENTS.md), [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [docs/security.md](docs/security.md) and [docs/roadmap.md](docs/roadmap.md).

## License

Application code is MIT. External datasets and benchmark fixtures retain their own licences. Original synthetic SalsabilBench fixtures use CC BY 4.0; see [dataset licence](ml/datasets/LICENSE.md).
