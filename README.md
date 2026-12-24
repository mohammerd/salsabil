# Salsabil

**Salsabil is an open-source, privacy-first personal intelligence platform.** It connects fragmented information across email, calendars, research, opportunities and work tools into an evidence-linked picture of what matters, what is changing and what deserves attention next. Conversation and voice are interfaces; the persistent intelligence system is the product.

The dashboard, Context Engine and Project Engine are under active development. Google accounts, GitHub, public-source feeds, scheduled briefings, provider-side execution and phone calls are not connected yet.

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
- [x] Inkling 2 Small on Tinker as the selected model for Salsabil post-training
- [x] SalsabilOpsBench generator, reviewer workflow and leakage-safe split tooling
- [x] Budget-gated Tinker SFT runner (dry-run default)
- [x] Project and work engine with planning history and proposed-task acceptance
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

The Context Engine accepts structured extraction candidates and has an optional model extractor. The Project Engine adds project workspaces, dependency-aware tasks, source links, Tinker-backed draft planning and explicit plan acceptance into proposed work items. The current feature branch does not yet include live external source connectors or provider action executors. The Supabase migrations are drafts and have not been applied to a live project.

## Model research

The selected model is `thinkingmachines/Inkling-2-Small` through Tinker, using LoRA supervised fine-tuning. It is post-training of a released 594B total / 17B active MoE model, not pretraining a new foundation model. Training requires reviewed, licensed SalsabilOpsBench data and a frozen held-out benchmark. The runner defaults to a dry run; no paid training run has started.

Read [model selection](docs/model-selection.md), [model development](docs/model-development.md), [dataset sources](ml/data-sources.md), [SalsabilBench](ml/evals/README.md) and [Tinker training instructions](ml/training/README.md). To generate the synthetic draft corpus, run the [Generate SalsabilOpsBench workflow](https://github.com/mohammerd/salsabil/actions/workflows/generate-salsabilopsbench.yml).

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
