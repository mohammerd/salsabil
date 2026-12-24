# Salsabil delivery roadmap

## Milestone 0 — Product foundation

- [x] Establish personal-intelligence product scope and safety boundaries
- [x] Create responsive dashboard foundation with honest connection states
- [x] Add FastAPI API, Supabase Auth validation and CI

## Milestone 1 — Context Engine v1

- [x] Normalized source, entity, fact and relationship models
- [x] Immutable source snapshots keyed by content hash
- [x] Tenant-scoped schema, RLS and composite owner foreign keys
- [x] Source-grounded evidence checks in API and Postgres
- [x] Idempotent ingestion and deterministic attention scoring
- [x] Full-text source/fact retrieval and context overview API
- [x] Explicit owner review for candidate facts
- [ ] Apply migrations in a dedicated development Supabase project
- [ ] Verify with two real test users and Supabase security advisors
- [ ] Postgres/PostgREST integration tests

## Milestone 2 — Project & Execution Engine v1

- [x] Project goals, success metrics, constraints and workspace models
- [x] Project-to-context source linking
- [x] Work items, priorities, acceptance criteria and dependency graph
- [x] Cycle and cross-project dependency checks
- [x] Work-item status event history
- [x] Immutable action proposals and payload-hash approval decisions
- [x] Inkling/Tinker project-planning adapter, disabled by default
- [x] Persisted planning runs and draft-plan output
- [x] Explicit plan acceptance into idempotent proposed work items
- [ ] Provider executors with exact approval, idempotency and result verification
- [ ] Dashboard integration for project workspaces, planning and approval inbox

## Milestone 3 — Identity and real source connectors

- [ ] Dedicated Salsabil Supabase project and secure web authentication
- [ ] Gmail read-only OAuth connection
- [ ] Google Calendar read-only OAuth connection
- [ ] GitHub selected-repository connection
- [ ] Public research and funding data adapters
- [ ] Encrypted provider token storage, scope review and revocation
- [ ] Sync cursors, retries and duplicate prevention

## Milestone 4 — SalsabilBench and datasets

- [x] Versioned benchmark schema and provenance rules
- [x] 15-family SalsabilOpsBench synthetic draft generator
- [x] CSV review export/import with reviewer references and rationale
- [x] Task-stratified, scenario-family-disjoint split builder
- [x] Reject external datasets whose training permissions are not clear
- [x] Manual GitHub Actions workflow to export the 1,500-record draft corpus
- [ ] Run the generator workflow and retrieve the draft artifact
- [ ] Complete human review and corrections
- [ ] Build reviewed train/validation/test splits
- [ ] Baseline evaluation of the unmodified Inkling 2 Small checkpoint

## Milestone 5 — Tinker model adaptation

- [x] Select `thinkingmachines/Inkling-2-Small`
- [x] Add Cookbook-renderer-based Tinker SFT runner with a no-spend dry run
- [x] Add local pilot estimate ceiling and secret-environment requirement
- [ ] Configure Tinker credential in the training environment
- [ ] Dry-run reviewed dataset and inspect token/cost estimate
- [ ] Run a small paid pilot after the data and budget review
- [ ] Compare adapter against base model on frozen test set
- [ ] Add offline workflow simulator and verified-outcome evaluation
- [ ] Explore Tinker DPO/RL only after SFT quality is measured

## Milestone 6 — Briefings and communication

- [ ] Morning/evening briefing generation
- [ ] Africa/Lagos timezone-aware schedules, retries and quiet hours
- [ ] Pipecat voice interface
- [ ] Verify Nigerian outbound calling support and costs
- [ ] Owner-only test calls with destination allowlist, caps and kill switch

## Milestone 7 — Production execution

- [ ] Gmail draft/send executor with exact approval and provider verification
- [ ] Calendar create/update executor with exact approval
- [ ] GitHub issue/PR/file executor with exact approval
- [ ] Document and application drafting and approved submission workflows
- [ ] Generic plugin/tool adapter with scopes and execution policies
- [ ] Action audit trail and emergency kill switch

## Release standard

A milestone is complete only when CI is green on the final commit, integration/security checks pass, limitations are documented and the real provider outcome is verified. A UI placeholder or model-generated response is not evidence that a capability works.
