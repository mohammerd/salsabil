from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "benchmark-example.schema.json"


def load_schema() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def load_jsonl(path: str | Path, *, require_reviewed: bool = True) -> list[dict[str, Any]]:
    """Load and validate JSONL while enforcing provenance and review requirements."""
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Dataset file does not exist: {source}")

    validator = Draft202012Validator(load_schema())
    records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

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

        if require_reviewed and record["review"]["status"] != "reviewed":
            raise ValueError(f"{source}:{line_number}: record {record_id!r} is not reviewed")

        provenance = record["provenance"]
        if provenance["origin"] == "explicitly_consented" and not provenance.get("consent_record_ref"):
            raise ValueError(
                f"{source}:{line_number}: explicitly consented data requires consent_record_ref"
            )

        records.append(record)

    if not records:
        raise ValueError(f"Dataset contains no records: {source}")
    return records
