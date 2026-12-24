# Salsabil Intelligence — model development plan

No Salsabil adapter has been trained or released yet.

## 1. What the model must learn

Salsabil is a project-aware intelligence and execution system. The model should learn to:

- understand project missions, goals, constraints, resources and success metrics;
- decompose goals into tasks, milestones, dependencies and acceptance criteria;
- analyse progress, blockers, risk and competing priorities;
- research opportunities and assess eligibility without guessing;
- draft reports, research plans, grant narratives and technical artifacts;
- propose structured tool actions for the user's connected services;
- verify results from independent provider evidence;
- abstain when evidence or permission is missing.

The model does not become the source of truth. Project state, source history, memory, permissions and execution records live in Salsabil's database and Context Engine.

## 2. Base model

The primary choice is **Inkling 2 Small** through Tinker:

`thinkingmachines/Inkling-2-Small`

Tinker lists 594B total parameters and 17B active parameters per token. It is a Mixture-of-Experts model. We will use LoRA supervised fine-tuning; we are not training a new 594B foundation model or updating all base parameters.

The selected first configuration is 64K training context, effort 0.9, LoRA rank 32 and the learning rate returned by Tinker's `get_lr(MODEL_ID)`. The same renderer, tokenizer and effort must be used for training and evaluation. Model-specific Inkling requirements are documented in Tinker's cookbook: https://github.com/thinking-machines-lab/tinker-cookbook/blob/main/skills/inkling/SKILL.md.

Tinker currently lists USD 1.50 per million training tokens for Inkling 2 Small's 64K training option and USD 1.00 per million sampled tokens. Verify the current rate before every paid run.

## 3. Dataset: SalsabilBench and SalsabilOpsBench

SalsabilBench covers personal-intelligence tasks. SalsabilOpsBench extends it with project and execution work:

1. project intake and goal/constraint extraction;
2. task decomposition and acceptance criteria;
3. dependency graph analysis and cycle detection;
4. project priority ranking and blocker analysis;
5. research planning and evidence requirements;
6. opportunity assessment and eligibility gaps;
7. artifact drafting and unsupported-claim detection;
8. action proposals with exact payloads and approval requirements;
9. execution-result verification;
10. risk register creation;
11. cross-project dependency coordination;
12. project status reporting;
13. temporal change detection and history preservation;
14. project strategy and trade-off analysis;
15. outcome reporting from measured results.

The synthetic generator creates 100 examples per task family by default (1,500 draft records). Every record remains `draft` until a human reviewer records a reviewer reference, rationale and timestamp. Training scripts reject drafts and require train/validation/test separation by scenario family.

## 4. Dataset sourcing and rights

- Original SalsabilOpsBench synthetic records: CC BY 4.0; primary SFT source after review.
- BFCL and Assistant Bench: external evaluation sources with their own declared licences.
- AssistantEval: external evaluation only unless written permission is obtained for AI training/evaluation and redistribution.
- ToolBench: held out pending review of its research/educational disclaimer and third-party API catalogue terms.
- OpenAlex, Crossref, UKRI, EU Funding & Tenders, Grants.gov, PTDF and African Development Bank public metadata: use for live connectors and to create new source-grounded synthetic scenarios only after checking record-level reuse terms.
- Private Gmail, Calendar, contacts and project documents: operational context, never automatic training data.

A hosting repository's licence does not automatically grant rights to third-party content inside a dataset.

## 5. Training pipeline

Training is isolated from the production API:

- Tinker SDK + Tinker Cookbook for remote training and sampling.
- Inkling-specific `tml_v0` renderer and tokenizer.
- `TrainOnWhat.LAST_ASSISTANT_MESSAGE` so source/prompt tokens are not supervised targets.
- SFT with LoRA rank 32.
- Model-specific `get_lr(MODEL_ID)`; do not copy an LR from a different base model.
- Explicit reasoning effort 0.9 for all training and comparison runs.
- Frozen dataset hashes and group-disjoint splits.
- Saved checkpoint and experiment manifest.

The Tinker script defaults to a dry run. A paid run requires `--execute`, `TINKER_API_KEY` in the environment and `--max-estimated-cost-usd`. The first experiment cap is USD 50. This is a local estimate gate, not a provider-side hard billing limit.

## 6. Evaluation

Evaluate the unmodified base model before fine-tuning. After the pilot, compare it against the adapter on the identical frozen set:

- project goal decomposition exactness and task completeness;
- valid dependency graph and absence of cycles;
- acceptance-criteria usefulness;
- evidence grounding and unsupported-claim rate;
- temporal accuracy and conflict handling;
- opportunity eligibility correctness and abstention;
- action schema validity and unauthorised-action block rate;
- completion verification accuracy;
- task-level human preference;
- p50/p95 latency and cost per completed workflow.

An adapter is not promoted because training loss falls. It must improve the held-out project workflow outcomes without weakening evidence, permission or privacy tests.

## 7. Future post-training

After SFT establishes the correct formats and tool proposal behavior, build an offline task simulator with deterministic rewards for completed, verified outcomes. Then test Tinker RL/DPO on those environments. Never reward an agent for proposing actions that bypass approvals, and never use real external side effects as the initial RL reward loop.
