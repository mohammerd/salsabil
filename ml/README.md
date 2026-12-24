# Salsabil Intelligence Lab

This directory contains offline model research assets. It is deliberately separate from the production API and dashboard.

## First deliverable

Build **SalsabilBench**, a versioned benchmark for personal-intelligence tasks. Run candidate models against the exact same cases before deciding what to fine-tune.

## Directory contract

- `schemas/`: versioned JSON schemas for training/evaluation examples and model outputs.
- `datasets/`: dataset manifests and instructions. Do not commit private user data.
- `evals/`: synthetic benchmark scenarios, frozen split manifests and score definitions.
- `training/`: isolated experiment configs and scripts (not production dependencies).
- `reports/`: experiment metadata and results, excluding private prompts or user content.

## Data rules

Every record must include a stable ID, task type, data origin, source/licence or consent status, schema version and review status. Keep raw personal messages out of the repository. Never commit credentials or model API keys.

## Training

The first large-model experiment is Gemma 4 31B IT with a guarded TRL SFTTrainer + PEFT QLoRA recipe. Qwen3.8-27B is the comparison candidate. DPO is a later experiment that requires reviewed preference pairs. See [model selection](../docs/model-selection.md), [model development](../docs/model-development.md), and [dataset sourcing](data-sources.md).

No model is trained or released by this scaffold. Fine-tuning begins only after the benchmark and data review gates pass.
