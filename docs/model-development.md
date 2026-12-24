# Salsabil Intelligence — model development plan

This is a research and engineering plan. No Salsabil model has been trained or released.

## 1. What we want the model to learn

The specialist model should improve repeatable personal-intelligence behaviours:

- classify messages by importance and explain why they matter;
- extract dates, amounts, eligibility rules, commitments and people into strict schemas;
- detect ambiguity, stale information and conflicting facts;
- produce evidence-grounded summaries with source references;
- propose valid tool calls using declared schemas;
- abstain when evidence is insufficient.

The model does not store a person's changing calendar, inbox or personal memory in its weights. Those belong in the live Context Engine. Retrieval supplies current facts; deterministic code enforces ownership, consent and action permissions.

## 2. Base-model decision

The first large-model experiment is **Gemma 4 31B IT** (`google/gemma-4-31B-it`) with QLoRA. It is a dense model with an Apache-2.0 model card. Google's official guide describes a QLoRA recipe for Gemma 4 31B and estimates approximately 18–22 GB of VRAM at 2K sequence length. A 24 GB GPU is a plausible starting point, subject to our own dry run.

The comparison model is **Qwen3.8-27B**, also Apache-2.0 according to its Hugging Face model card. It is a dense 27B vision-language model with native 262K context. We will benchmark it under the same SalsabilBench cases before deciding whether to build a separate QLoRA recipe.

We should not choose on parameter count alone. The deciding metrics are held-out extraction accuracy, source grounding, date/time correctness, prioritisation quality, schema validity, abstention, latency and cost.

Read [model selection and hardware notes](model-selection.md).

## 3. Training stack

Keep model training outside the production API:

- Transformers and the model-specific chat template for checkpoint loading and data formatting.
- Datasets for versioned train/evaluation/test splits.
- TRL SFTTrainer for supervised fine-tuning.
- PEFT LoRA/QLoRA for adapter-based experiments.
- Evaluate and the SalsabilBench scorer for reproducible evaluation.
- A model-serving adapter behind the API; model output never decides permissions.

The Gemma 4 31B training script uses prompt-completion records so the loss is on the assistant target, not the source/input prompt. It uses the official Gemma 4 QLoRA layer-targeting pattern. It is not yet a verified hardware run.

## 4. Dataset design

Build **SalsabilBench** first. Use high-quality synthetic tasks, public datasets with clearly compatible licences, and human review. Do not build a corpus by scraping private inboxes.

Core task families:

1. Importance and urgency classification.
2. Deadline extraction, timezone handling and ambiguity.
3. Opportunity eligibility and missing-information detection.
4. Commitment and follow-up extraction.
5. Cross-source entity and project linking.
6. Temporal change detection and contradiction handling.
7. Evidence-grounded synthesis.
8. Tool selection and schema-valid arguments.
9. Memory consent, correction and deletion.
10. Privacy, permission and abstention.

Every example needs source IDs, evidence spans, expected structured output, origin, licence/consent metadata, reviewer state and dataset version.

## 5. Sourcing and data policy

Start with:
- **AssistantEval** for synthetic, multi-turn personal-workflow tasks with recorded tool outcomes and explicit approval rules. Its code is Apache-2.0; its task fixtures are CC BY 4.0.
- **Assistant Bench** for a small voice-assistant regression set. Its dataset card declares MIT and currently lists 62 rows; useful for regression, not sufficient SFT volume.
- **Berkeley Function Calling Leaderboard (BFCL)** for external tool/function-calling evaluation. Its public dataset card declares Apache-2.0; keep its benchmark split for evaluation rather than indiscriminately mixing it into training.
- **Crossref**, **UKRI Gateway to Research**, **EU Funding & Tenders Portal** and **Grants.gov** for public metadata used to create opportunity/research scenarios and later power live public-source connectors.
- Our own synthetic and manually reviewed **SalsabilBench** examples for the domain-specific tasks the external benchmarks do not cover.

The Enron historic email corpus remains excluded from training until the underlying message rights, privacy and source terms are reviewed. A licence on a hosting card does not automatically settle rights to third-party email content.

Private Gmail, calendar and project records remain operational context, not training data. OAuth permission is not research consent. Any later private-data research requires separate opt-in, purpose limitation, de-identification, retention rules and a deletion/withdrawal path.

See [the full dataset registry](../ml/data-sources.md).

## 6. Training sequence

### Phase A — baseline first
- Build 100–200 reviewed benchmark scenarios and freeze the first held-out split.
- Run Gemma 4 31B IT and Qwen3.8-27B with the same prompts, tool schemas and inference settings.
- Record field exact-match, classification precision/recall, calibration, schema validity, evidence correctness, latency and cost.

### Phase B — QLoRA SFT
- Expand to at least 1,000 reviewed training examples and 100 evaluation examples before the first experiment.
- Keep a separate frozen test set that training never sees.
- Use Gemma 4 31B IT with QLoRA, 2K initial sequence length and a model-specific adapter recipe. Start with rank 32 and alpha 64 for multi-step context extraction/tool-use tasks, then compare against rank 16 on the held-out set.
- Save the adapter, base model ID, processor version, dataset hashes, training config and evaluation report.

### Phase C — preference optimisation
Collect reviewed chosen/rejected pairs for triage, summaries, extraction and tool proposals. Use DPO only once reviewer agreement and preference rationales are consistent.

### Phase D — tool-use evaluation
Use offline simulators. Validate every output against JSON Schema. Run authorization checks outside the model, and verify that prohibited actions remain blocked even when the model proposes them.

## 7. Release gate

A model is not promoted because its training loss decreases. It must beat the unmodified base model on frozen SalsabilBench tasks, retain safety/privacy performance, produce schema-valid outputs, and meet cost/latency requirements. Keep a rollback path to the base model.
