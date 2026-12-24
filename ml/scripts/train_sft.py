from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import torch
from datasets import Dataset
from peft import LoraConfig
from transformers import BitsAndBytesConfig
from trl import SFTConfig, SFTTrainer

from dataset_utils import load_jsonl


DEFAULT_MODEL = "Qwen/Qwen3.5-9B"


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def to_training_rows(records: list[dict[str, Any]]) -> Dataset:
    rows = []
    for record in records:
        messages = list(record["messages"])
        if any(message["role"] == "assistant" for message in messages):
            raise ValueError(
                f"{record['id']}: input messages must not contain assistant target messages; "
                "the target is stored in the expected field."
            )
        messages.append(
            {
                "role": "assistant",
                "content": json.dumps(record["expected"], ensure_ascii=False, sort_keys=True),
            }
        )
        rows.append({"messages": messages})
    return Dataset.from_list(rows)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run a guarded QLoRA SFT experiment for Salsabil Intelligence."
    )
    parser.add_argument("--train-file", required=True, type=Path)
    parser.add_argument("--eval-file", required=True, type=Path)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/salsabil-sft"))
    parser.add_argument("--min-train-examples", type=int, default=100)
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--max-length", type=int, default=4096)
    args = parser.parse_args()

    if not torch.cuda.is_available():
        raise RuntimeError(
            "QLoRA requires a supported CUDA GPU in this initial recipe. "
            "Use a compatible training environment; do not fall back to CPU silently."
        )
    if args.min_train_examples < 100:
        raise ValueError("--min-train-examples cannot be lower than 100.")

    train_records = load_jsonl(args.train_file, require_reviewed=True)
    eval_records = load_jsonl(args.eval_file, require_reviewed=True)

    if len(train_records) < args.min_train_examples:
        raise ValueError(
            f"Need at least {args.min_train_examples} reviewed training examples; "
            f"received {len(train_records)}."
        )

    train_ids = {record["id"] for record in train_records}
    eval_ids = {record["id"] for record in eval_records}
    overlap = train_ids & eval_ids
    if overlap:
        sample = ", ".join(sorted(overlap)[:5])
        raise ValueError(f"Train/eval data leakage: overlapping example IDs: {sample}")

    compute_dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    quantization_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=compute_dtype,
        bnb_4bit_use_double_quant=True,
    )
    peft_config = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules="all-linear",
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    training_args = SFTConfig(
        output_dir=str(args.output_dir),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=1,
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=16,
        learning_rate=2e-4,
        logging_steps=5,
        save_strategy="epoch",
        eval_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        max_length=args.max_length,
        assistant_only_loss=True,
        gradient_checkpointing=True,
        bf16=compute_dtype == torch.bfloat16,
        fp16=compute_dtype == torch.float16,
        report_to="none",
        save_total_limit=2,
        seed=42,
    )

    trainer = SFTTrainer(
        model=args.model,
        args=training_args,
        train_dataset=to_training_rows(train_records),
        eval_dataset=to_training_rows(eval_records),
        quantization_config=quantization_config,
        peft_config=peft_config,
    )

    trainer.train()
    trainer.save_model(str(args.output_dir / "adapter"))
    trainer.save_state()

    metadata = {
        "model": args.model,
        "method": "QLoRA supervised fine-tuning",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "train_file_sha256": file_sha256(args.train_file),
        "eval_file_sha256": file_sha256(args.eval_file),
        "train_examples": len(train_records),
        "eval_examples": len(eval_records),
        "train_ids": sorted(train_ids),
        "eval_ids": sorted(eval_ids),
        "epochs": args.epochs,
        "max_length": args.max_length,
        "lora": {"r": 16, "alpha": 32, "dropout": 0.05, "target_modules": "all-linear"},
        "privacy": "No personal data is permitted without explicit recorded consent.",
        "deployment": "Not deployed. Requires separate benchmark review and approval.",
    }
    (args.output_dir / "experiment.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Saved local adapter and experiment metadata to {args.output_dir}")


if __name__ == "__main__":
    main()
