from __future__ import annotations

import argparse
import csv
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dataset_utils import load_jsonl, load_schema
from jsonschema import Draft202012Validator, FormatChecker


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply human decisions from a SalsabilBench review CSV.")
    parser.add_argument("--input-jsonl", required=True, type=Path)
    parser.add_argument("--decisions-csv", required=True, type=Path)
    parser.add_argument("--output-jsonl", required=True, type=Path)
    args = parser.parse_args()

    records = load_jsonl(args.input_jsonl, require_reviewed=False)
    by_id = {row["id"]: row for row in records}
    validator = Draft202012Validator(load_schema(), format_checker=FormatChecker())
    decisions: dict[str, dict[str, str]] = {}

    with args.decisions_csv.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"id", "decision", "reviewer_ref", "rationale"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise SystemExit(f"CSV must include columns: {', '.join(sorted(required))}")
        for line_number, row in enumerate(reader, 2):
            record_id = (row.get("id") or "").strip()
            decision = (row.get("decision") or "").strip().casefold()
            reviewer_ref = (row.get("reviewer_ref") or "").strip()
            rationale = (row.get("rationale") or "").strip()
            if not record_id or record_id not in by_id:
                raise ValueError(f"CSV line {line_number}: unknown record id {record_id!r}")
            if decision not in {"reviewed", "rejected"}:
                continue
            if not reviewer_ref or not rationale:
                raise ValueError(
                    f"CSV line {line_number}: a decision requires reviewer_ref and rationale"
                )
            if record_id in decisions:
                raise ValueError(f"CSV line {line_number}: duplicate decision for {record_id}")
            decisions[record_id] = row

    now = datetime.now(UTC).isoformat()
    for record_id, row in decisions.items():
        record = by_id[record_id]
        corrected = (row.get("corrected_expected_json") or "").strip()
        if corrected:
            try:
                expected: Any = json.loads(corrected)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{record_id}: corrected_expected_json is invalid JSON") from exc
            if not isinstance(expected, dict):
                raise ValueError(f"{record_id}: corrected_expected_json must be a JSON object")
            record["expected"] = expected

        reviewer_ref = (row.get("reviewer_ref") or "").strip()
        record["review"] = {
            "status": (row.get("decision") or "").strip().casefold(),
            "reviewer_count": 1,
            "reviewer_refs": [reviewer_ref],
            "reviewed_at": now,
            "review_notes": (row.get("rationale") or "").strip()[:2000],
        }
        errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path))
        if errors:
            first = errors[0]
            field = ".".join(str(part) for part in first.path) or "<root>"
            raise ValueError(f"{record_id}: {field}: {first.message}")

    args.output_jsonl.parent.mkdir(parents=True, exist_ok=True)
    args.output_jsonl.write_text(
        "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in records),
        encoding="utf-8",
    )
    reviewed = sum(row["review"]["status"] == "reviewed" for row in records)
    rejected = sum(row["review"]["status"] == "rejected" for row in records)
    draft = sum(row["review"]["status"] == "draft" for row in records)
    print(f"Saved {len(records)} records: {reviewed} reviewed, {rejected} rejected, {draft} draft.")


if __name__ == "__main__":
    main()
