from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import os
import random
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dataset_utils import assert_disjoint_scenario_groups, load_jsonl


MODEL_ID = "thinkingmachines/Inkling-2-Small"
INKLING_EFFORT = 0.9
TRAINING_USD_PER_MILLION_TOKENS = 1.50
ESTIMATE_SAFETY_MULTIPLIER = 1.50
DEFAULT_PILOT_CAP_USD = 50.00
DEFAULT_MAX_LENGTH = 8192
DEFAULT_BATCH_SIZE = 4
DEFAULT_RANK = 32
MIN_TRAIN_EXAMPLES = 1000
MIN_VALIDATION_EXAMPLES = 100
MIN_TEST_EXAMPLES = 100


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def estimate_training_tokens(records: list[dict[str, Any]], epochs: int) -> int:
    """Conservative planning estimate; not a provider invoice or hard billing cap."""
    char_count = 0
    for record in records:
        for message in record["messages"]:
            char_count += len(message["content"])
        char_count += len(json.dumps(record["expected"], ensure_ascii=False, sort_keys=True))
    raw_estimate = math.ceil(char_count / 3.4)
    return math.ceil(raw_estimate * epochs * ESTIMATE_SAFETY_MULTIPLIER)


def build_conversations(records: list[dict[str, Any]]) -> list[list[dict[str, str]]]:
    conversations: list[list[dict[str, str]]] = []
    for record in records:
        messages = list(record["messages"])
        if any(message["role"] == "assistant" for message in messages):
            raise ValueError(
                f"{record['id']}: source messages must not include an assistant target. "
                "The expected JSON object is appended as the supervised answer."
            )
        messages.append({
            "role": "assistant",
            "content": json.dumps(record["expected"], ensure_ascii=False, sort_keys=True),
        })
        conversations.append(messages)
    return conversations


def build_tinker_training_data(
    records: list[dict[str, Any]], renderer: Any, max_length: int
) -> list[Any]:
    """Use the official Cookbook renderer and Tinker Datum conversion."""
    from tinker_cookbook.renderers import TrainOnWhat
    from tinker_cookbook.supervised.data import conversation_to_datum

    conversations = build_conversations(records)
    return [
        conversation_to_datum(
            conversation,
            renderer,
            max_length=max_length,
            train_on_what=TrainOnWhat.LAST_ASSISTANT_MESSAGE,
        )
        for conversation in conversations
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Dry-run or execute a budget-gated Inkling 2 Small SFT run on Tinker."
    )
    parser.add_argument("--train-file", type=Path, required=True)
    parser.add_argument("--validation-file", type=Path, required=True)
    parser.add_argument("--test-file", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("ml/reports/inkling-sft"))
    parser.add_argument("--experiment-name", default="salsabilopsbench-v0-2-inkling2-small")
    parser.add_argument("--epochs", type=int, default=1, choices=range(1, 4))
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE, choices=range(1, 9))
    parser.add_argument(
        "--max-length",
        type=int,
        default=DEFAULT_MAX_LENGTH,
        choices=[2048, 4096, 8192, 16384, 32768, 65536],
    )
    parser.add_argument("--seed", type=int, default=20261224)
    parser.add_argument("--log-every", type=int, default=10)
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Required to create a paid Tinker training session.",
    )
    parser.add_argument(
        "--max-estimated-cost-usd",
        type=float,
        help="Required with --execute; rejects estimates above this amount.",
    )
    parser.add_argument(
        "--allow-above-pilot-cap",
        action="store_true",
        help="Explicitly allow a run cap above the initial USD 50 pilot limit.",
    )
    args = parser.parse_args()
    if args.log_every < 1:
        parser.error("--log-every must be at least 1")
    if args.max_estimated_cost_usd is not None and args.max_estimated_cost_usd <= 0:
        parser.error("--max-estimated-cost-usd must be positive")
    return args


async def run_training(args: argparse.Namespace) -> None:
    train_records = load_jsonl(args.train_file, require_reviewed=True)
    validation_records = load_jsonl(args.validation_file, require_reviewed=True)
    test_records = load_jsonl(args.test_file, require_reviewed=True)
    assert_disjoint_scenario_groups(train_records, validation_records, test_records)

    if len(train_records) < MIN_TRAIN_EXAMPLES:
        raise ValueError(
            f"Inkling SFT requires at least {MIN_TRAIN_EXAMPLES} reviewed training examples; "
            f"received {len(train_records)}."
        )
    if len(validation_records) < MIN_VALIDATION_EXAMPLES:
        raise ValueError(
            f"Inkling SFT requires at least {MIN_VALIDATION_EXAMPLES} reviewed validation examples; "
            f"received {len(validation_records)}."
        )
    if len(test_records) < MIN_TEST_EXAMPLES:
        raise ValueError(
            f"Inkling SFT requires at least {MIN_TEST_EXAMPLES} frozen reviewed test examples; "
            f"received {len(test_records)}."
        )

    all_records = train_records + validation_records + test_records
    all_ids = [record["id"] for record in all_records]
    if len(all_ids) != len(set(all_ids)):
        raise ValueError("Duplicate record IDs exist across training, validation and test splits.")

    estimated_tokens = estimate_training_tokens(train_records, args.epochs)
    estimated_cost = estimated_tokens / 1_000_000 * TRAINING_USD_PER_MILLION_TOKENS
    print(f"Model: {MODEL_ID}")
    print("Training configuration: 64K Tinker training option")
    print(
        f"Training / validation / frozen test: "
        f"{len(train_records)} / {len(validation_records)} / {len(test_records)}"
    )
    print(f"Scenario families: {len({row['scenario_family_id'] for row in all_records})}")
    print(f"Reasoning effort: {INKLING_EFFORT:.2f} (explicitly conditioned)")
    print(f"LoRA rank: {DEFAULT_RANK}")
    print(
        f"Minimum dataset gate: {MIN_TRAIN_EXAMPLES} train / "
        f"{MIN_VALIDATION_EXAMPLES} validation / {MIN_TEST_EXAMPLES} frozen test"
    )
    print(f"Maximum sequence length: {args.max_length:,} tokens")
    print(f"Estimated training tokens (conservative): {estimated_tokens:,}")
    print(
        f"Estimated training charge at the current published rate: "
        f"USD {estimated_cost:.2f}"
    )
    print("This is a planning estimate, not a provider-side hard spending cap.")

    if not args.execute:
        print(
            "DRY RUN ONLY — no Tinker SDK was imported, no session was created, "
            "and no credits were spent."
        )
        return

    if not os.environ.get("TINKER_API_KEY"):
        raise RuntimeError(
            "TINKER_API_KEY is not set. Configure it as a local environment secret; "
            "never commit it or paste it into chat."
        )
    if args.max_estimated_cost_usd is None:
        raise ValueError("--max-estimated-cost-usd is required with --execute.")
    if estimated_cost > args.max_estimated_cost_usd:
        raise ValueError(
            f"Estimated charge USD {estimated_cost:.2f} exceeds your "
            f"USD {args.max_estimated_cost_usd:.2f} run cap. Reduce the data/epochs or "
            "explicitly increase the estimate cap."
        )
    if args.max_estimated_cost_usd > DEFAULT_PILOT_CAP_USD and not args.allow_above_pilot_cap:
        raise ValueError(
            f"The first Salsabil pilot is capped at USD {DEFAULT_PILOT_CAP_USD:.2f}. "
            "A higher cap requires --allow-above-pilot-cap."
        )

    # Import paid SDK and renderer dependencies only after the explicit budget gate.
    import tinker
    from tinker_cookbook import model_info
    from tinker_cookbook.hyperparam_utils import get_lr
    from tinker_cookbook.renderers import get_renderer
    from tinker_cookbook.tokenizer_utils import get_tokenizer

    renderer_name = model_info.get_recommended_renderer_name(MODEL_ID)
    renderer = get_renderer(renderer_name, get_tokenizer(MODEL_ID))
    training_data = build_tinker_training_data(
        train_records, renderer, args.max_length
    )

    learning_rate = get_lr(MODEL_ID)
    service_client = tinker.ServiceClient(
        display_name=f"Salsabil Inkling 2 Small SFT — {args.experiment_name}"
    )
    close_status = "errored"
    close_detail = "Salsabil Tinker SFT run failed."
    try:
        training_client = await service_client.create_lora_training_client(
            base_model=MODEL_ID,
            rank=DEFAULT_RANK,
        )

        indices = list(range(len(training_data)))
        completed_steps = 0
        for epoch in range(args.epochs):
            random.Random(args.seed + epoch).shuffle(indices)
            epoch_data = [training_data[index] for index in indices]
            batches = [
                epoch_data[start : start + args.batch_size]
                for start in range(0, len(epoch_data), args.batch_size)
            ]
            for batch_number, batch in enumerate(batches, start=1):
                forward = training_client.forward_backward(batch, "cross_entropy")
                optimizer = training_client.optim_step(
                    tinker.AdamParams(learning_rate=learning_rate)
                )
                # Awaiting forward before optimizer avoids hiding a forward failure.
                forward_result = await forward
                await optimizer
                completed_steps += 1
                if completed_steps % args.log_every == 0:
                    print(
                        f"Optimizer step {completed_steps}; epoch "
                        f"{epoch + 1}/{args.epochs}; batch {batch_number}/{len(batches)}"
                    )

        checkpoint_name = re.sub(
            r"[^a-zA-Z0-9_-]+",
            "-",
            f"salsabil-{args.experiment_name}-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}",
        ).strip("-")
        checkpoint_result = await training_client.save_weights_for_sampler(
            checkpoint_name,
            user_metadata={
                "project": "salsabil",
                "dataset": "salsabilopsbench",
                "model_id": MODEL_ID,
                "experiment_name": args.experiment_name,
            },
        )
        checkpoint_path = checkpoint_result.path
        if not checkpoint_path:
            raise RuntimeError("Tinker did not return a persistent sampler checkpoint path.")
        sampling_client = await service_client.create_sampling_client(
            model_path=checkpoint_path
        )
        args.output_dir.mkdir(parents=True, exist_ok=True)
        metadata = {
            "experiment_name": args.experiment_name,
            "created_at": datetime.now(UTC).isoformat(),
            "model_id": MODEL_ID,
            "renderer": renderer_name,
            "reasoning_effort": INKLING_EFFORT,
            "training_method": "Tinker LoRA supervised fine-tuning",
            "loss_scope": "last assistant message only",
            "lora_rank": DEFAULT_RANK,
            "learning_rate": learning_rate,
            "max_length": args.max_length,
            "batch_size": args.batch_size,
            "epochs": args.epochs,
            "optimizer_steps": completed_steps,
            "train_file": str(args.train_file),
            "train_sha256": file_sha256(args.train_file),
            "validation_file": str(args.validation_file),
            "validation_sha256": file_sha256(args.validation_file),
            "test_file": str(args.test_file),
            "test_sha256": file_sha256(args.test_file),
            "train_examples": len(train_records),
            "validation_examples": len(validation_records),
            "test_examples": len(test_records),
            "estimated_training_tokens": estimated_tokens,
            "estimated_training_cost_usd": round(estimated_cost, 4),
            "published_training_rate_usd_per_million_tokens": TRAINING_USD_PER_MILLION_TOKENS,
            "budget_note": "Estimate only. Not a provider-side hard billing limit.",
            "checkpoint_name": checkpoint_name,
            "checkpoint_path": checkpoint_path,
            "sampling_client_created": sampling_client is not None,
            "evaluation_status": "pending; run the separate frozen-test evaluation before promotion",
            "deployment": "Not deployed. Requires held-out benchmark review and approval.",
        }
        metadata_path = args.output_dir / "experiment.json"
        metadata_path.write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        close_status = "success"
        close_detail = "Salsabil Inkling SFT run completed; evaluation remains pending."
        print(f"Training run completed; experiment metadata: {metadata_path}")
    finally:
        try:
            await service_client.close(close_status, detail=close_detail)
        except Exception:
            pass


def main() -> None:
    args = parse_args()
    try:
        asyncio.run(run_training(args))
    except Exception as exc:
        print(f"Training stopped: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
