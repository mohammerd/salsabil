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
from transformers import AutoProcessor, BitsAndBytesConfig
from trl import SFTConfig, SFTTrainer

from dataset_utils import load_jsonl


# Primary large-model experiment. Qwen3.8-27B remains a separate benchmark candidate.
DEFAULT_MODEL = "google/gemma-4-31B-it"
MIN_REVIEWED_TRAIN_EXAMPLES = 1000
MIN_REVIEWED_EVAL_EXAMPLES = 100


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def to_prompt_completion_rows(records: list[dict[str, Any]]) -> Dataset:
    """Keep source/input turns out of the loss; supervise only the structured target."""
    rows = []
    for record in records:
        prompt = list(record["messages"])
        if any(message["role"] == "assistant" for message in prompt):
            raise ValueError(
                f"{record['id']}: input messages must not contain assistant messages; "
                "the target belongs in the expected field."
            )
        rows.append(
            {
                "prompt": prompt,
                "completion": [
                    {
                        "role": "assistant",
                        "content": json.dumps(
                            record["expected"], ensure_ascii=False, sort_keys=True
                        ),
                    }
                ],
                "chat_template_kwargs": {"enable_thinking": False},
            }
        )
    return Dataset.from_list(rows)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the guarded Gemma 4 31B QLoRA SFT experiment for Salsabil."
    )
    parser.add_argument("--train-file", required=True, type=Path)
    parser.add_argument("--eval-file", required=True, type=Path)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/salsabil-gemma4-31b-sft"))
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--max-length", type=int, default=2048)
    args = parser.parse_args()

    if args.model != DEFAULT_MODEL:
        raise ValueError(
            f"This training recipe is model-specific and currently supports {DEFAULT_MODEL}. "
            "Run other candidate models through the benchmark harness first."
        )
    if not torch.cuda.is_available():
        raise RuntimeError(
            "QLoRA requires a supported CUDA GPU in this training recipe. "
            "Use a compatible training environment; do not fall back to CPU silently."
        )
    if args.max_length > 2048:
        raise ValueError(
            "The initial 31B recipe is validated only for sequence lengths up to 2048. "
            "Increase context length only after a measured memory and stability test."
        )

    train_records = load_jsonl(args.train_file, require_reviewed=True)
    eval_records = load_jsonl(args.eval_file, require_reviewed=True)

    if len(train_records) < MIN_REVIEWED_TRAIN_EXAMPLES:
        raise ValueError(
            f"Need at least {MIN_REVIEWED_TRAIN_EXAMPLES} reviewed training examples; "
            f"received {len(train_records)}."
        )
    if len(eval_records) < MIN_REVIEWED_EVAL_EXAMPLES:
        raise ValueError(
            f"Need at least {MIN_REVIEWED_EVAL_EXAMPLES} reviewed evaluation examples; "
            f"received {len(eval_records)}."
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
        bnb_4bit_quant_storage=compute_dtype,
        bnb_4bit_use_double_quant=True,
    )

    # Gemma 4 decoder projections only. The vision tower is excluded from this text task.
    target_modules = [
        "q_proj",
        "k_proj",
        "v_proj",
        "o_proj",
        "gate_proj",
        "up_proj",
        "down_proj",
    ]
    peft_config = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.0,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=target_modules,
        exclude_modules=r"model\.(vision_tower|audio_tower)\..*",
    )

    processor = AutoProcessor.from_pretrained(args.model)
    if not getattr(processor, "tokenizer", None):
        raise RuntimeError("The selected Gemma processor did not provide a tokenizer.")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    training_args = SFTConfig(
        output_dir=str(args.output_dir),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=1,
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=16,
        learning_rate=1e-4,
        weight_decay=0.01,
        optim="paged_adamw_8bit",
        warmup_ratio=0.03,
        logging_steps=10,
        save_strategy="epoch",
        eval_strategy="epoch",
        eval_on_start=True,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        max_length=args.max_length,
        completion_only_loss=True,
        gradient_checkpointing=True,
        bf16=compute_dtype == torch.bfloat16,
        fp16=compute_dtype == torch.float16,
        model_init_kwargs={"dtype": compute_dtype},
        report_to="none",
        save_total_limit=2,
        seed=42,
    )

    trainer = SFTTrainer(
        model=args.model,
        args=training_args,
        train_dataset=to_prompt_completion_rows(train_records),
        eval_dataset=to_prompt_completion_rows(eval_records),
        processing_class=processor.tokenizer,
        quantization_config=quantization_config,
        peft_config=peft_config,
    )

    trainer.train()
    adapter_dir = args.output_dir / "adapter"
    trainer.save_model(str(adapter_dir))
    trainer.save_state()
    processor.save_pretrained(str(adapter_dir))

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
        "precision": "nf4 4-bit frozen base with bf16/fp16 adapter compute",
        "lora": {
            "r": 16,
            "alpha": 32,
            "dropout": 0.0,
            "target_modules": target_modules,
            "excluded_modules": "vision_tower and audio_tower",
        },
        "privacy": "No personal data is permitted without explicit recorded consent.",
        "deployment": "Not deployed. Requires held-out benchmark review and approval.",
    }
    (args.output_dir / "experiment.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Saved local adapter and experiment metadata to {args.output_dir}")


if __name__ == "__main__":
    main()
