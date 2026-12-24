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
    parser = argparse.ArgumentParser(
        description="Create task-stratified, group-disjoint train/validation/test JSONL splits."
    )
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=20261224)
    parser.add_argument("--train-ratio", type=float, default=0.8)
    parser.add_argument("--validation-ratio", type=float, default=0.1)
    args = parser.parse_args()

    test_ratio = 1.0 - args.train_ratio - args.validation_ratio
    if (
        not 0.5 <= args.train_ratio <= 0.9
        or not 0.05 <= args.validation_ratio <= 0.25
        or test_ratio < 0.05
    ):
        raise SystemExit("Use train 50–90%, validation 5–25%, and leave at least 5% for test.")

    all_records = load_jsonl(args.input, require_reviewed=False)
    draft_records = [
        row for row in all_records if row["review"]["status"] == "draft"
    ]
    if draft_records:
        sample_ids = ", ".join(row["id"] for row in draft_records[:5])
        raise SystemExit(
            f"{len(draft_records)} records are still drafts. Resolve every review decision "
            f"before splitting. Example IDs: {sample_ids}"
        )

    rejected_count = sum(row["review"]["status"] == "rejected" for row in all_records)
    records = [row for row in all_records if row["review"]["status"] == "reviewed"]
    if not records:
        raise SystemExit("No reviewed records remain after excluding rejected examples.")

    for row in records:
        review = row["review"]
        if review["reviewer_count"] < 1 or not review.get("reviewer_refs") or not review.get("reviewed_at"):
            raise SystemExit(
                f"Reviewed record {row['id']} is missing reviewer reference or timestamp."
            )
        if row["provenance"]["origin"] == "synthetic" and "Salsabil" not in row["provenance"]["license_or_consent"]:
            raise SystemExit(
                f"Synthetic record {row['id']} is missing the Salsabil dataset licence statement."
            )

    groups_by_task: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for row in records:
        groups_by_task[row["task_type"]][row["scenario_family_id"]].append(row)

    split_rows: dict[str, list[dict]] = {
        "train": [],
        "validation": [],
        "test": [],
    }
    for task_type, groups in sorted(groups_by_task.items()):
        group_ids = list(groups)
        if len(group_ids) < 3:
            raise SystemExit(
                f"Task type {task_type!r} needs at least 3 distinct scenario families "
                f"to appear in all splits; got {len(group_ids)}."
            )
        random.Random(f"{args.seed}:{task_type}").shuffle(group_ids)
        total = len(group_ids)
        train_count = max(1, int(total * args.train_ratio))
        validation_count = max(1, int(total * args.validation_ratio))
        if train_count + validation_count >= total:
            train_count = max(1, total - 2)
            validation_count = 1

        assignments = {
            "train": group_ids[:train_count],
            "validation": group_ids[train_count:train_count + validation_count],
            "test": group_ids[train_count + validation_count:],
        }
        for split_name, selected_groups in assignments.items():
            for group_id in selected_groups:
                split_rows[split_name].extend(groups[group_id])

    assert_disjoint_scenario_groups(
        split_rows["train"],
        split_rows["validation"],
        split_rows["test"],
    )

    all_ids = [row["id"] for rows in split_rows.values() for row in rows]
    if len(all_ids) != len(set(all_ids)):
        raise SystemExit("Duplicate record IDs were found across the generated splits.")
    if len(all_ids) != len(records):
        raise SystemExit("Some reviewed records were dropped during split preparation.")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "dataset": "SalsabilBench / SalsabilOpsBench",
        "source": str(args.input),
        "source_sha256": sha256(args.input),
        "input_records": len(all_records),
        "reviewed_records": len(records),
        "rejected_records_excluded": rejected_count,
        "seed": args.seed,
        "ratios_requested": {
            "train": args.train_ratio,
            "validation": args.validation_ratio,
            "test": test_ratio,
        },
        "strategy": "stratified by task_type; scenario_family_id groups stay within one split",
        "splits": {},
        "task_type_counts": {},
    }

    for name, rows in split_rows.items():
        path = args.output_dir / f"{name}.jsonl"
        rows.sort(key=lambda row: row["id"])
        path.write_text(
            "".join(
                json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
                for row in rows
            ),
            encoding="utf-8",
        )
        manifest["splits"][name] = {
            "path": path.name,
            "records": len(rows),
            "scenario_families": len({row["scenario_family_id"] for row in rows}),
            "sha256": sha256(path),
        }
        counts: dict[str, int] = defaultdict(int)
        for row in rows:
            counts[row["task_type"]] += 1
        manifest["task_type_counts"][name] = dict(sorted(counts.items()))

    manifest_path = args.output_dir / "split-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
