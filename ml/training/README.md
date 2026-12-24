# Tinker SFT — Inkling 2 Small

The primary Salsabil model experiment is **LoRA supervised fine-tuning of**:

```text
thinkingmachines/Inkling-2-Small
```

This is post-training of Thinking Machines Lab's released, instruction-tuned model. It is not training a new 594B model from scratch and it does not update every base-model parameter.

## Model and context

- 594B total parameters, 17B active parameters per token (Mixture of Experts).
- Use the exact Tinker model ID above.
- Start with the 64K training configuration. Tinker lists up to 1M sampling context for the paid 64K training option.
- Inkling requires the `tml_v0` renderer and its model-specific tokenizer. Never build prompts with raw tokenizer encoding.
- Use reasoning effort `0.9` consistently in training and evaluation. The model-specific renderer injects the effort-conditioning message; do not write that message manually.
- Use `tinker_cookbook.hyperparam_utils.get_lr(MODEL_ID)`; do not copy a learning rate from another model.
- Initial LoRA rank: 32.

## Data readiness gate

The script accepts only reviewed records. The dataset loader requires:
- schema-valid JSONL, unique record IDs and dataset version;
- `review.status = reviewed`;
- at least one reviewer reference and a review timestamp;
- provenance and compatible licence / consent fields;
- disjoint `scenario_family_id` values across train, validation and test;
- no duplicate record IDs across splits.

The synthetic generator creates **drafts**, not approved training examples. It defaults to 1,500 original SalsabilOpsBench scenarios across 15 project/work task families. The generated examples must be reviewed before the training script accepts them.

## Prepare a dataset

Generate a draft annotation batch:

```bash
python ml/scripts/generate_synthetic_corpus.py \
  --examples-per-family 100 \
  --output ml/datasets/salsabilops.v0.2.0.drafts.jsonl
```

Export the review queue:

```bash
python ml/scripts/export_review_queue.py \
  --input ml/datasets/salsabilops.v0.2.0.drafts.jsonl \
  --output ml/datasets/review-queue.csv
```

After human reviewers complete the CSV, import their decisions:

```bash
python ml/scripts/import_review_decisions.py \
  --input-jsonl ml/datasets/salsabilops.v0.2.0.drafts.jsonl \
  --decisions-csv ml/datasets/review-queue.csv \
  --output-jsonl ml/datasets/salsabilops.v0.2.0.reviewed.jsonl
```

Rejected examples remain in the corpus with `review.status=rejected`; they are not admitted into training. Create group-disjoint splits:

```bash
python ml/scripts/prepare_splits.py \
  --input ml/datasets/salsabilops.v0.2.0.reviewed.jsonl \
  --output-dir ml/datasets/splits/v0.2.0
```

Do not edit the frozen test split after evaluating a model.

## Install Tinker

Use a separate training environment, never the production API environment:

```bash
python -m venv .venv-tinker
source .venv-tinker/bin/activate
python -m pip install --upgrade pip
python -m pip install -r ml/requirements-tinker.txt
```

Set `TINKER_API_KEY` in the environment or secret manager. Never commit it, add it to a notebook, or paste it into chat.

## Dry run first

```bash
python ml/scripts/train_tinker_sft.py \
  --train-file ml/datasets/splits/v0.2.0/train.jsonl \
  --validation-file ml/datasets/splits/v0.2.0/validation.jsonl \
  --test-file ml/datasets/splits/v0.2.0/test.jsonl
```

The default is a dry run. It validates splits and estimates token usage and training charges without creating a Tinker session.

## First paid pilot

The initial software guard defaults to a maximum estimated run cap of **USD 50**. This is a local estimate gate, not a provider-side hard spending limit; actual billing follows Tinker's metered usage. Start with one epoch and a reviewed subset, then evaluate the checkpoint before scaling.

```bash
python ml/scripts/train_tinker_sft.py \
  --train-file ml/datasets/splits/v0.2.0/train.jsonl \
  --validation-file ml/datasets/splits/v0.2.0/validation.jsonl \
  --test-file ml/datasets/splits/v0.2.0/test.jsonl \
  --execute \
  --max-estimated-cost-usd 50
```

The script requires both `--execute` and a cost ceiling. It refuses an estimate above the supplied ceiling and rejects a cap above USD 50 unless `--allow-above-pilot-cap` is provided explicitly. It uses Tinker's official SFT loop (`forward_backward` then `optim_step`), the Inkling 2 renderer/tokenizer, rank 32 and `get_lr(MODEL_ID)`.

## Model release gate

A completed Tinker run is not a successful model release. The saved adapter must:
- beat the unmodified Inkling 2 Small baseline on the frozen SalsabilBench test set;
- improve project planning and tool proposal correctness without regressing abstention, evidence grounding or permissions;
- pass multi-step work-completion simulations;
- meet latency and cost targets;
- remain a proposal generator, never a permission authority.

No paid training has started from this repository scaffold.
