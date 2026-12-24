from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from dataset_utils import load_jsonl


def main() -> None:
    parser = argparse.ArgumentParser(description="Export draft/reviewed SalsabilBench rows to a human review CSV.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--include-reviewed", action="store_true")
    args = parser.parse_args()

    records = load_jsonl(args.input, require_reviewed=False)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "id", "task_type", "scenario_family_id", "dataset_version",
                "prompt", "expected_json", "provenance_json", "current_status",
                "decision", "reviewer_ref", "rationale", "corrected_expected_json",
            ],
        )
        writer.writeheader()
        for row in records:
            if row["review"]["status"] == "reviewed" and not args.include_reviewed:
                continue
            prompt = "\n\n".join(
                f"[{message['role']}] {message['content']}" for message in row["messages"]
            )
            writer.writerow({
                "id": row["id"],
                "task_type": row["task_type"],
                "scenario_family_id": row["scenario_family_id"],
                "dataset_version": row["dataset_version"],
                "prompt": prompt,
                "expected_json": json.dumps(row["expected"], ensure_ascii=False),
                "provenance_json": json.dumps(row["provenance"], ensure_ascii=False),
                "current_status": row["review"]["status"],
                "decision": "",
                "reviewer_ref": "",
                "rationale": "",
                "corrected_expected_json": "",
            })
    print(f"Exported review queue to {args.output}")


if __name__ == "__main__":
    main()
