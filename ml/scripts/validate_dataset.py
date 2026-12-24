from __future__ import annotations

import argparse
from collections import Counter

from dataset_utils import load_jsonl


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a SalsabilBench JSONL dataset.")
    parser.add_argument("--input", required=True, help="Path to the JSONL file.")
    parser.add_argument(
        "--allow-drafts",
        action="store_true",
        help="Validate schema and provenance without requiring reviewed labels.",
    )
    args = parser.parse_args()

    records = load_jsonl(args.input, require_reviewed=not args.allow_drafts)
    counts = Counter(record["task_type"] for record in records)
    print(f"Validated {len(records)} records from {args.input}")
    for task_type, count in sorted(counts.items()):
        print(f"  {task_type}: {count}")


if __name__ == "__main__":
    main()
