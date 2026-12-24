from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path

from dataset_utils import assert_disjoint_scenario_groups, load_jsonl


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Create group-disjoint train/validation/test JSONL splits.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=20261224)
    parser.add_argument("--train-ratio", type=float, default=0.8)
    parser.add_argument("--validation-ratio", type=float, default=0.1)
    args = parser.parse_args()

    test_ratio = 1.0 - args.train_ratio - args.validation_ratio
    if not 0.5 <= args.train_ratio <= 0.9 or not 0.05 <= args.validation_ratio <= 0.25 or test_ratio < 0.05:
        raise SystemExit("Use train 50–90%, validation 5–25%, and leave at least 5% for test.")

    records = load_jsonl(args.input, require_reviewed=True)
    grouped = defaultdict(list)
    for row in records:
        grouped[row["scenario_family_id"]].append(row)

    group_ids = list(grouped)
    if len(group_ids) < 30:
        raise SystemExit(
            f"Need at least 30 distinct scenario families to create leakage-resistant splits; got {len(group_ids)}."
        )

    random.Random(args.seed).shuffle(group_ids)
    train_group_count = max(1, round(len(group_ids) * args.train_ratio))
    validation_group_count = max(1, round(len(group_ids) * args.validation_ratio))
    if train_group_count + validation_group_count >= len(group_ids):
        validation_group_count = max(1, len(group_ids) - train_group_count - 1)

    train_groups = set(group_ids[:train_group_count])
    validation_groups = set(group_ids[train_group_count:train_group_count + validation_group_count])
    test_groups = set(group_ids[train_group_count + validation_group_count:])

    splits = {
        "train": [row for row in records if row["scenario_family_id"] in train_groups],
        "validation": [row for row in records if row["scenario_family_id"] in validation_groups],
        "test": [row for row in records if row["scenario_family_id"] in test_groups],
    }
    assert_disjoint_scenario_groups(splits["train"], splits["validation"], splits["test"])

    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "dataset": "SalsabilBench / SalsabilOpsBench",
        "source": str(args.input),
        "source_sha256": sha256(args.input),
        "seed": args.seed,
        "ratios": {
            "train": args.train_ratio,
            "validation": args.validation_ratio,
            "test": test_ratio,
        },
        "splits": {},
    }
    for name, rows in splits.items():
        path = args.output_dir / f"{name}.jsonl"
        path.write_text(
            "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows),
            encoding="utf-8",
        )
        manifest["splits"][name] = {
            "path": path.name,
            "records": len(rows),
            "scenario_families": len({row["scenario_family_id"] for row in rows}),
            "sha256": sha256(path),
        }

    manifest_path = args.output_dir / "split-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
