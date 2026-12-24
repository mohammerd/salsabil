# Supervised fine-tuning experiment

The first Salsabil Intelligence experiment uses QLoRA + supervised fine-tuning (SFT) on a reviewed training split. It saves a local adapter only; it does not publish weights or deploy them.

## Environment

Use a separate Linux/CUDA environment, not the production API environment. Install a PyTorch build compatible with the available accelerator, then:

```bash
python -m pip install -r ml/requirements.txt
```

## Data gate

Training requires at least 100 reviewed examples by default. This is a minimum experiment guard, not a claim that 100 examples are sufficient for a high-quality model. Use separate train and validation JSONL files. Do not train from the committed seed fixtures; those are examples for benchmark development.

All examples must:
- validate against `ml/schemas/benchmark-example.schema.json`,
- have `review.status = reviewed`,
- declare synthetic, public-licensed or explicitly consented provenance,
- have unique IDs, with no train/validation overlap,
- contain no raw personal data unless the required consent process has been completed.

## Run

```bash
python ml/scripts/validate_dataset.py --input /path/to/salsabil-train.jsonl
python ml/scripts/train_sft.py \
  --train-file /path/to/salsabil-train.jsonl \
  --eval-file /path/to/salsabil-validation.jsonl \
  --model Qwen/Qwen3.5-9B \
  --output-dir ./outputs/salsabil-qwen35-9b-sft
```

Use `--min-train-examples` only to raise the default threshold. The script has no switch to silently disable provenance or review validation.

## Experiment discipline

Save the base-model ID, dataset hashes, example IDs, tokenizer/template version, LoRA configuration, training configuration and held-out metrics with each run. Compare against the same base model without the adapter. Never promote an adapter based only on training loss.
