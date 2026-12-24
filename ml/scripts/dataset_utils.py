from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "benchmark-example.schema.json"


def load_schema() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def load_jsonl(path: str | Path, *, require_reviewed: bool = True) -> list[dict[str, Any]]:
    """Load JSONL and enforce schema, provenance and human-review requirements."""
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Dataset file does not exist: {source}")

    validator = Draft202012Validator(load_schema(), format_checker=FormatChecker())
    records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_groups: set[str] = set()

    for line_number, raw_line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
        if not raw_line.strip():
            continue
        try:
            record = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{source}:{line_number}: invalid JSON: {exc.msg}") from exc

        errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path))
        if errors:
            first = errors[0]
            field = ".".join(str(part) for part in first.path) or "<root>"
            raise ValueError(f"{source}:{line_number}: {field}: {first.message}")

        record_id = record["id"]
        if record_id in seen_ids:
            raise ValueError(f"{source}:{line_number}: duplicate id {record_id!r}")
        seen_ids.add(record_id)

        family_id = record["scenario_family_id"]
        if not family_id.strip():
            raise ValueError(f"{source}:{line_number}: scenario_family_id cannot be blank")
        seen_groups.add(family_id)

        provenance = record["provenance"]
        if provenance["origin"] == "explicitly_consented" and not provenance.get("consent_record_ref"):
            raise ValueError(
                f"{source}:{line_number}: explicitly consented data requires consent_record_ref"
            )

        review = record["review"]
        if require_reviewed:
            if review["status"] != "reviewed":
                raise ValueError(f"{source}:{line_number}: record {record_id!r} is not reviewed")
            if review["reviewer_count"] < 1 or not review.get("reviewer_refs"):
                raise ValueError(
                    f"{source}:{line_number}: reviewed records need at least one reviewer reference"
                )
            if not review.get("reviewed_at"):
                raise ValueError(f"{source}:{line_number}: reviewed records need reviewed_at")
            if provenance["origin"] == "synthetic" and "Salsabil" not in provenance["license_or_consent"]:
                raise ValueError(
                    f"{source}:{line_number}: synthetic Salsabil records must carry the project licence statement"
                )

        records.append(record)

    if not records:
        raise ValueError(f"Dataset contains no records: {source}")
    return records


def assert_disjoint_scenario_groups(
    train_records: list[dict[str, Any]],
    validation_records: list[dict[str, Any]],
    test_records: list[dict[str, Any]] | None = None,
) -> None:
    """Prevent near-duplicate scenario templates leaking across splits."""
    splits = {
        "train": {row["scenario_family_id"] for row in train_records},
        "validation": {row["scenario_family_id"] for row in validation_records},
    }
    if test_records is not None:
        splits["test"] = {row["scenario_family_id"] for row in test_records}

    names = list(splits)
    for index, left in enumerate(names):
        for right in names[index + 1:]:
            overlap = splits[left] & splits[right]
            if overlap:
                examples = ", ".join(sorted(overlap)[:5])
                raise ValueError(
                    f"Scenario-family leakage between {left} and {right}: {examples}"
                )
