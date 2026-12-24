# Gemma 4 31B supervised fine-tuning

The first serious Salsabil model experiment is **QLoRA supervised fine-tuning of `google/gemma-4-31B-it`**. It saves a local adapter only. It does not publish weights or deploy them.

The recipe follows Google's Gemma 4 QLoRA guidance: NF4 4-bit frozen base weights, 16-bit adapter compute, gradient checkpointing and the seven decoder projection modules. It excludes the vision and audio towers for this text-first experiment.

## Hardware

Google's current Gemma 4 guide estimates approximately 18–22 GB VRAM for QLoRA at a 2,048-token sequence length. Treat that as a planning estimate, not a guarantee. Start with a 24 GB GPU, measure peak memory and throughput, and use gradient accumulation with per-device batch size 1. A 48 GB GPU gives more room for experiments. Full fine-tuning is not the current plan.

## Environment

Use a separate Linux/CUDA environment, not the production API environment. Install a PyTorch build compatible with your CUDA driver, then:

```bash
python -m pip install -r ml/requirements.txt
```

The training environment should record the exact PyTorch, CUDA, Transformers, TRL, PEFT and bitsandbytes versions used in each experiment.

## Data gate

The initial script requires at least **1,000 reviewed training examples** and **100 reviewed evaluation examples**, with no overlap by example ID. These are minimum experiment gates, not a guarantee of model quality. Use a separately frozen test split for final model selection.

Do not train from `ml/evals/fixtures/seed_cases.jsonl`; those examples are synthetic draft fixtures used for CI only.

Every training record must:
- validate against `ml/schemas/benchmark-example.schema.json`;
- have `review.status = reviewed`;
- declare synthetic, public-licensed or explicitly consented provenance;
- include a consent-record reference if the origin is private data;
- have a unique ID and no train/evaluation/test split leakage;
- contain no raw personal data unless the separate consent, minimisation and deletion controls have been approved.

## Run

```bash
python ml/scripts/validate_dataset.py --input /path/to/salsabil-train.jsonl
python ml/scripts/train_sft.py \
  --train-file /path/to/salsabil-train.jsonl \
  --eval-file /path/to/salsabil-validation.jsonl \
  --model google/gemma-4-31B-it \
  --output-dir ./outputs/salsabil-gemma4-31b-it
```

The default model is locked to the Gemma 4 31B recipe. Qwen3.8-27B is a separate benchmark candidate; it must not be passed to this model-specific training script without a dedicated adapter recipe and validation.

## Experiment discipline

Save the base-model ID, exact dataset hashes and IDs, tokenizer/processor version, chat template, LoRA configuration, quantisation configuration, training parameters, accelerator model, peak VRAM and held-out metrics. Compare against the same base model under the same prompts. Never promote an adapter based only on training loss.
