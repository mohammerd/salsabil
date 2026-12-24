# Tinker SFT — Inkling 2 Small

The selected Salsabil post-training model is:

```text
thinkingmachines/Inkling-2-Small
```

This is LoRA supervised fine-tuning of Thinking Machines Lab's released model. It is not pretraining a new 594B foundation model and does not update every base-model parameter.

## Model and training configuration

- 594B total parameters, approximately 17B active parameters per token (Mixture of Experts).
- Tinker 64K training configuration for the first experiment.
- Current published planning rate: USD 1.50 per million training tokens; verify before every paid run.
- LoRA rank 32.
- Use the exact model-specific renderer and tokenizer returned by Tinker Cookbook.
- Use the same explicit reasoning effort, 0.9, for training and inference/evaluation.
- Use the model-specific learning-rate helper `get_lr(MODEL_ID)`; never copy a learning rate from another checkpoint.
- Use Cookbook's `conversation_to_datum(..., TrainOnWhat.LAST_ASSISTANT_MESSAGE)` so only the assistant target is supervised.

The trainer and project planner use the supported Tinker Cookbook renderer path. Do not manually append Inkling's thinking-effort conditioning message or construct token IDs with a generic tokenizer.

## Data readiness gate

The training script accepts only reviewed records. It requires:
- schema-valid JSONL, unique record IDs and dataset version;
- `review.status = reviewed`;
- at least one reviewer reference and a review timestamp;
- traceable provenance and compatible licence/consent;
- disjoint `scenario_family_id` values across train, validation and test;
- no duplicate record IDs across splits.

Rejected records are excluded during split preparation. Unresolved drafts block split generation. The resulting training/validation/test files contain only reviewed records.

The synthetic generator creates drafts, not approved training examples. It defaults to 1,500 original SalsabilOpsBench scenarios across 15 project/work task families. All generated records require human review before training.

## Generate the corpus

You can generate the corpus locally:

```bash
python ml/scripts/generate_synthetic_corpus.py \
  --examples-per-family 100 \
  --output ml/datasets/salsabilops.v0.2.0.drafts.jsonl
```

Or run the repository's manual GitHub Actions workflow **Generate SalsabilOpsBench draft corpus**. It uploads the JSONL and reviewer CSV as a downloadable workflow artifact, without committing generated data to the public repository.

Workflow page: https://github.com/mohammerd/salsabil/actions/workflows/generate-salsabilopsbench.yml

## Review and prepare splits

Export the human-review CSV:

```bash
python ml/scripts/export_review_queue.py \
  --input ml/datasets/salsabilops.v0.2.0.drafts.jsonl \
  --output ml/datasets/review-queue.csv
```

Reviewers must verify each expected output against its scenario, enter a reviewer reference and rationale, and choose `reviewed` or `rejected`. Corrected expected outputs can be supplied in the review CSV.

Import decisions:

```bash
python ml/scripts/import_review_decisions.py \
  --input-jsonl ml/datasets/salsabilops.v0.2.0.drafts.jsonl \
  --decisions-csv ml/datasets/review-queue.csv \
  --output-jsonl ml/datasets/salsabilops.v0.2.0.reviewed.jsonl
```

Create task-stratified, scenario-family-disjoint splits:

```bash
python ml/scripts/prepare_splits.py \
  --input ml/datasets/salsabilops.v0.2.0.reviewed.jsonl \
  --output-dir ml/datasets/splits/v0.2.0
```

The split tool refuses unresolved drafts, excludes rejected records, requires at least three reviewed scenario families per task type, and writes a split manifest containing hashes and per-task counts. Never train on rejected or draft rows. Do not edit a frozen test split after evaluating a model.

## Install Tinker

Use a separate environment, never the production API environment:

```bash
python -m venv .venv-tinker
source .venv-tinker/bin/activate
python -m pip install --upgrade pip
python -m pip install -r ml/requirements-tinker.txt
```

Set `TINKER_API_KEY` in the environment or secret manager. Never commit it, add it to a notebook or paste it into chat.

## Dry run first

```bash
python ml/scripts/train_tinker_sft.py \
  --train-file ml/datasets/splits/v0.2.0/train.jsonl \
  --validation-file ml/datasets/splits/v0.2.0/validation.jsonl \
  --test-file ml/datasets/splits/v0.2.0/test.jsonl
```

The default is a no-spend dry run. It validates the reviewed splits and estimates token usage and training charges without importing the Tinker SDK or creating a session.

## First paid pilot

The initial local software guard is an estimated USD 50 cap. This is not a provider-side hard billing limit; Tinker charges metered usage. Start with one epoch on a reviewed subset, inspect the checkpoint and evaluate it before scaling.

```bash
python ml/scripts/train_tinker_sft.py \
  --train-file ml/datasets/splits/v0.2.0/train.jsonl \
  --validation-file ml/datasets/splits/v0.2.0/validation.jsonl \
  --test-file ml/datasets/splits/v0.2.0/test.jsonl \
  --execute \
  --max-estimated-cost-usd 50
```

The script requires both `--execute` and a cost ceiling. It rejects an estimate above the supplied ceiling and rejects a cap above USD 50 unless `--allow-above-pilot-cap` is explicitly supplied. A cost estimate is approximate and must be checked against the current Tinker price catalogue before each run.

## Release gate

A completed training run is not automatically a successful model. The adapter must:
- beat the unmodified Inkling 2 Small baseline on the frozen test set;
- improve project planning and task execution proposal quality;
- retain evidence grounding, correct abstention and permission compliance;
- pass multi-step simulated project workflows;
- meet latency and cost requirements.

The model remains a proposal generator. Application code, not the model, authorises external actions.

No paid training run has been started by this repository scaffold.
