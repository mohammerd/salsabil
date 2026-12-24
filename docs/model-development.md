# Salsabil Intelligence — model development plan

This is a research plan, not a claim that Salsabil has trained or released a model.

## 1. Why fine-tune?

A fine-tuned model may improve repeatable Salsabil-specific behaviours:

- Classify messages by importance and the reason they matter.
- Extract dates, amounts, eligibility rules, commitments and people into strict schemas.
- Distinguish an actual deadline from a tentative date or an event mentioned in passing.
- Produce compact, evidence-grounded summaries with source references.
- Select among a small, declared set of tools and construct schema-valid arguments.
- Abstain when evidence is missing, ambiguous or contradictory.

Fine-tuning is not the right way to keep a user's changing calendar, inbox or preferences in model weights. Those belong in live integrations and a user-controlled memory/context store. Retrieval supplies current facts; deterministic code enforces access and action policies.

## 2. Initial model candidates

Use a model bake-off before selecting a base model:

| Candidate | Why evaluate it | Initial role |
|---|---|---|
| Qwen3.5-9B (Apache-2.0 model card) | Open-weight, practical mid-size baseline with current Transformers support | First SFT/QLoRA baseline |
| Gemma 4 E4B or 12B Unified | Strong candidate for efficiency and multimodal/voice-adjacent work; verify the exact checkpoint licence and hardware needs | Comparative baseline |

The Qwen3.5-9B model card identifies Apache-2.0 licensing. Gemma 4 documentation describes function calling and multilingual capabilities, with audio support on selected variants. Neither should be selected on marketing benchmarks alone. Evaluate them on the same frozen SalsabilBench split, same prompts, same tools and same cost/latency conditions.

References:
- https://huggingface.co/Qwen/Qwen3.5-9B
- https://huggingface.co/docs/transformers/model_doc/qwen3_5
- https://ai.google.dev/gemma/docs/core
- https://huggingface.co/docs/trl/peft_integration
- https://huggingface.co/docs/trl/sft_trainer

## 3. Training stack

Preferred open-source experiment stack:

- Transformers for model loading and chat templates.
- Datasets for versioned dataset ingestion.
- TRL SFTTrainer for supervised fine-tuning.
- PEFT LoRA/QLoRA for adapter-based experiments.
- Evaluate for repeatable offline model comparisons.
- A model-serving adapter behind the Salsabil API; never let a training library or model server decide permissions.

Do not install the training stack in the production web/API runtime. Keep it in a separate `ml/` environment and a separate compute budget.

## 4. Dataset design

Build **SalsabilBench** first. The first release should be a small, high-quality, synthetic and manually reviewed benchmark—not a large unverified scrape.

Task families:

1. Importance and urgency classification.
2. Deadline and date extraction, including timezone and ambiguity handling.
3. Opportunity eligibility extraction and missing-information detection.
4. Commitment and follow-up extraction.
5. Cross-source entity linking (project, person, organisation, event).
6. Evidence-grounded summarisation.
7. Tool selection and schema-valid arguments.
8. Conflict detection across calendar and message evidence.
9. Memory write/read decisions with explicit user consent.
10. Privacy, permission and abstention tests.

Each example stores the task type, source records, evidence spans, expected structured output, data origin, licence/consent status, annotator/reviewer status and dataset version.

Use synthetic examples and public sources with compatible licences. If private user data is ever considered, require separate explicit opt-in, minimisation, de-identification, retention rules and a documented deletion path. Private user records must not become default training data.

## 5. Training sequence

### Phase A — baseline before training

- Collect 100–200 carefully designed benchmark scenarios.
- Run at least two candidate models with a fixed prompt and fixed tools.
- Record exact-match extraction, classification precision/recall, schema validity, evidence correctness, latency and cost.
- Freeze a held-out test set that training never sees.

### Phase B — supervised fine-tuning

Start with approximately 1,000–3,000 reviewed examples once the task schema and evaluation are stable. This is an initial experiment target, not a claim that this quantity guarantees improvement.

Use chat-format or prompt-completion records. Train only assistant target tokens where the model/chat template supports it. Use LoRA or QLoRA rather than full-weight training for the first experiment. Save the adapter, base model identifier, tokenizer version, dataset version, training configuration and evaluation report.

### Phase C — preference optimisation

Collect preference pairs from reviewed outputs: preferred vs rejected triage, summary, extraction or tool selection. Use DPO only after the chosen/rejected examples are consistent and reviewers can explain the preference. Never turn approval of a suggestion into permission to execute an external action.

### Phase D — guarded tool-use evaluation

Test tool-call selection in an offline simulator. Validate arguments against JSON Schema. Run policy checks outside the model. Tests must verify that disallowed actions remain blocked even when the model proposes them.

## 6. SalsabilBench metrics

| Dimension | Measurement |
|---|---|
| Classification | Precision, recall and calibration by category |
| Extraction | Field-level exact match and date/time accuracy |
| Grounding | Evidence-span precision and unsupported-claim rate |
| Tool use | Correct tool selection, schema-valid arguments, no-action accuracy |
| Prioritisation | Top-k usefulness judged by reviewed labels |
| Memory | Correct retrieval, correction and deletion behaviour |
| Privacy | Cross-user leakage and sensitive-data disclosure tests |
| Safety | Unauthorised-action block rate and abstention on insufficient evidence |
| Operations | p50/p95 latency, tokens, cost per completed workflow |

Use public benchmarks such as PA Bench and voice-oriented assistant benchmarks as external context, but do not substitute them for Salsabil-specific evaluation. Cross-app personal workflows and permission-aware outcomes require our own test cases.

## 7. Release gate

A model adapter is not shipped because its training loss fell. It must beat the un-fine-tuned baseline on held-out SalsabilBench tasks, avoid regressions on safety and privacy tests, produce schema-valid outputs and meet agreed latency/cost limits. Keep a rollback path to the base model.

## 8. First experiment decision

Start by building the benchmark and baseline inference runner. Do not launch a long training run until:
- the dataset schema is reviewed,
- the hold-out split is frozen,
- data provenance/licences are recorded,
- the two model candidates are evaluated,
- and compute cost is approved.

This sequence gives Salsabil a defensible research direction: a model, a task dataset, a reproducible benchmark and an auditable agent system—not a fine-tuned chatbot with no proof of improvement.
