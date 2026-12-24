# Salsabil Intelligence — model development plan

No Salsabil adapter has been trained or released yet.

## 1. What the model must learn

Salsabil is a project-aware intelligence and execution system. The model should learn to:

- understand project missions, goals, constraints, resources and success metrics;
- decompose goals into tasks, milestones, dependencies and acceptance criteria;
- analyse progress, blockers, risk and competing priorities;
- research opportunities and assess eligibility without guessing;
- draft reports, research plans, grant narratives and technical artifacts;
- propose structured tool actions for connected services;
- verify results from independent provider evidence;
- abstain when evidence or permission is missing.

The model does not become the source of truth. Project state, source history, memory, permissions and execution records live in the Context and Project Engines.

## 2. Base model

The primary choice is **Inkling 2 Small** through Tinker:

`thinkingmachines/Inkling-2-Small`

It is a 594B total / approximately 17B active Mixture-of-Experts model. We will use LoRA supervised fine-tuning; this is not pretraining a new 594B foundation model.

The initial setup uses the Tinker 64K training configuration, reasoning effort 0.9 and LoRA rank 32. The training runner uses Tinker Cookbook's model-specific renderer and `conversation_to_datum(..., TrainOnWhat.LAST_ASSISTANT_MESSAGE)`. The project-planning adapter uses the same model-specific renderer with effort 0.9. This keeps training and inference aligned.

Tinker's published 64K training rate is currently USD 1.50 per million training tokens. Verify price and model availability immediately before each paid run. The local pilot estimate ceiling is USD 50; it is not a Tinker-side hard billing limit.

## 3. Dataset: SalsabilBench and SalsabilOpsBench

SalsabilBench covers personal-intelligence tasks. SalsabilOpsBench extends it with 15 project/execution task families:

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

The generator creates 100 draft examples per family by default (1,500 total). Every record remains `draft` until a human reviewer records a decision, reviewer reference, rationale and timestamp. Rejected records are excluded from splits; unresolved drafts block split generation. The split builder keeps scenario-family groups disjoint and stratifies by task family.

## 4. Dataset sourcing and rights

- Original SalsabilOpsBench synthetic records: CC BY 4.0; primary SFT source after human review.
- BFCL and Assistant Bench: external evaluation sources with their own declared licences.
- AssistantEval: external evaluation only unless written permission is obtained for AI training/evaluation and redistribution.
- ToolBench: held out pending review of its research/educational disclaimer and third-party API catalogue terms.
- OpenAlex, Crossref, UKRI, EU Funding & Tenders, Grants.gov, PTDF and African Development Bank public metadata: use for live connectors and new source-grounded synthetic scenarios only after checking record-level reuse terms.
- Private Gmail, Calendar, contacts and project documents: operational context, never automatic training data.

A hosting repository's licence does not automatically grant rights to third-party content inside a dataset.

## 5. Training pipeline

Training is isolated from the production API:
- Tinker SDK and Tinker Cookbook for remote training and sampling.
- Model-specific Inkling renderer and tokenizer.
- `conversation_to_datum` with `TrainOnWhat.LAST_ASSISTANT_MESSAGE`.
- LoRA SFT with rank 32.
- Model-specific `get_lr(MODEL_ID)`.
- Explicit effort 0.9 for all training and planning/evaluation prompts.
- Frozen dataset hashes and group-disjoint splits.
- Saved checkpoint and experiment manifest.

The runner defaults to a dry run. A paid run requires `--execute`, `TINKER_API_KEY` in the environment and `--max-estimated-cost-usd`. The first run estimate ceiling is USD 50. This is an application-side estimate guard, not a provider-side hard billing limit.

## 6. Evaluation

Evaluate the unmodified base model before fine-tuning. After the pilot, compare it against the adapter on the identical frozen set:
- project goal decomposition and task completeness;
- valid dependency graphs and absence of cycles;
- measurable acceptance criteria;
- evidence grounding and unsupported-claim rate;
- temporal accuracy and conflict handling;
- opportunity eligibility and abstention;
- action schema validity and unauthorised-action block rate;
- completion verification accuracy;
- task-level human preference;
- p50/p95 latency and cost per completed workflow.

An adapter is not promoted because training loss falls. It must improve held-out project workflows without weakening evidence, permission or privacy tests.

## 7. Future post-training

After SFT establishes structured planning and proposal behavior, build an offline task simulator with deterministic rewards for completed, verified outcomes. Then test Tinker RL/DPO on those environments. Never reward actions that bypass approvals, and do not use real external side effects as the initial RL reward loop.
