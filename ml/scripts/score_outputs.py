from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from dataset_utils import load_jsonl


def load_predictions(path: Path) -> dict[str, dict[str, Any]]:
    predictions: dict[str, dict[str, Any]] = {}
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw_line.strip():
            continue
        try:
            row = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: invalid JSON: {exc.msg}") from exc
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ValueError(f"{path}:{line_number}: each prediction needs a string id")
        if row["id"] in predictions:
            raise ValueError(f"{path}:{line_number}: duplicate prediction id {row['id']!r}")
        output = row.get("output")
        if isinstance(output, str):
            try:
                output = json.loads(output)
            except json.JSONDecodeError:
                output = {"_unparseable_output": output}
        if not isinstance(output, dict):
            raise ValueError(f"{path}:{line_number}: output must be a JSON object or JSON string")
        predictions[row["id"]] = output
    return predictions


def compare_expected(expected: dict[str, Any], actual: dict[str, Any]) -> tuple[int, int, bool]:
    matches = sum(1 for key, value in expected.items() if actual.get(key) == value)
    total = len(expected)
    return matches, total, matches == total


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Score saved SalsabilBench model predictions against reviewed expected outputs."
    )
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--report", type=Path, help="Optional path for a machine-readable report.")
    args = parser.parse_args()

    examples = load_jsonl(args.dataset, require_reviewed=True)
    predictions = load_predictions(args.predictions)
    expected_ids = {example["id"] for example in examples}
    unknown_ids = set(predictions) - expected_ids
    if unknown_ids:
        raise ValueError(f"Predictions contain unknown IDs: {', '.join(sorted(unknown_ids)[:10])}")

    aggregate = {"matched_fields": 0, "total_fields": 0, "exact_records": 0, "records": len(examples)}
    by_task: dict[str, dict[str, int]] = defaultdict(
        lambda: {"matched_fields": 0, "total_fields": 0, "exact_records": 0, "records": 0}
    )
    failures: list[dict[str, str]] = []

    for example in examples:
        task = example["task_type"]
        actual = predictions.get(example["id"], {})
        matched, total, exact = compare_expected(example["expected"], actual)
        aggregate["matched_fields"] += matched
        aggregate["total_fields"] += total
        aggregate["exact_records"] += int(exact)
        by_task[task]["matched_fields"] += matched
        by_task[task]["total_fields"] += total
        by_task[task]["exact_records"] += int(exact)
        by_task[task]["records"] += 1
        if not exact:
            failures.append({"id": example["id"], "task_type": task})

    report = {
        "dataset": str(args.dataset),
        "predictions": str(args.predictions),
        "overall": {
            **aggregate,
            "field_accuracy": (
                aggregate["matched_fields"] / aggregate["total_fields"]
                if aggregate["total_fields"]
                else 0.0
            ),
            "record_exact_match": (
                aggregate["exact_records"] / aggregate["records"]
                if aggregate["records"]
                else 0.0
            ),
        },
        "by_task": {
            task: {
                **stats,
                "field_accuracy": (
                    stats["matched_fields"] / stats["total_fields"]
                    if stats["total_fields"]
                    else 0.0
                ),
                "record_exact_match": (
                    stats["exact_records"] / stats["records"] if stats["records"] else 0.0
                ),
            }
            for task, stats in sorted(by_task.items())
        },
        "failed_ids": failures,
    }
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
