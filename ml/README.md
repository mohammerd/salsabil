# Salsabil Intelligence Lab

The ML workspace builds **SalsabilBench**, including **SalsabilOpsBench** for project planning and execution. It is separate from the production API and dashboard.

## What is here

- `schemas/`: versioned JSON schema for task and review records.
- `datasets/`: licence-aware manifest, synthetic corpus generation and review/split workflow.
- `evals/`: draft smoke fixtures, scoring definitions and external benchmark notes.
- `scripts/`: corpus generator, review queue tools, leakage-safe split builder, validator, scorer and Tinker runner.
- `training/`: Inkling 2 Small training and release procedure.
- `reports/`: experiment metadata and evaluation results (no private user content).

## Primary model

`thinkingmachines/Inkling-2-Small` via Tinker, using LoRA SFT on the 64K training configuration. It is a 594B total / 17B active MoE model. Use the Inkling-specific `tml_v0` renderer and tokenizer, effort 0.9, and Tinker's model-specific `get_lr()` guidance.

## Data policy

The generated SalsabilOpsBench examples are original synthetic drafts. They are not training-ready until a human reviewer records a decision, reviewer reference and timestamp. The data pipeline enforces this. AssistantEval remains external-evaluation-only unless its maintainers grant written permission for training. Private account data is not automatically training data.

## Training

Install `ml/requirements-tinker.txt` in an isolated environment, generate/review/split the dataset, then run `ml/scripts/train_tinker_sft.py`. The script defaults to a no-spend dry run. Paid runs require `--execute`, `TINKER_API_KEY` and an estimated-cost cap. The first pilot cap is USD 50. No training run is started by CI.

See [model selection](../docs/model-selection.md), [model development](../docs/model-development.md), [dataset sourcing](data-sources.md) and [training instructions](training/README.md).
