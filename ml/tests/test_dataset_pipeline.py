from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "ml" / "scripts"


def run_script(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
        env={**os.environ, "PYTHONHASHSEED": "0"},
    )


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def test_generate_review_and_split_pipeline(tmp_path: Path) -> None:
    draft_path = tmp_path / "salsabilops.drafts.jsonl"
    run_script(
        "generate_synthetic_corpus.py",
        "--examples-per-family", "5",
        "--output", str(draft_path),
    )

    drafts = read_jsonl(draft_path)
    assert len(drafts) == 75
    assert len({row["task_type"] for row in drafts}) == 15
    assert all(row["review"]["status"] == "draft" for row in drafts)
    assert all(row["provenance"]["origin"] == "synthetic" for row in drafts)

    review_csv = tmp_path / "review-queue.csv"
    run_script(
        "export_review_queue.py",
        "--input", str(draft_path),
        "--output", str(review_csv),
    )

    with review_csv.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fields = reader.fieldnames or []

    assert len(rows) == 75
    assert "reviewer_ref" in fields
    for index, row in enumerate(rows):
        row["decision"] = "rejected" if index % 5 == 0 else "reviewed"
        row["reviewer_ref"] = f"test-reviewer-{index:03d}"
        row["rationale"] = (
            "Rejected: expected output needs correction."
            if row["decision"] == "rejected"
            else "Synthetic fixture and expected answer checked against the task definition."
        )

    with review_csv.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    reviewed_path = tmp_path / "salsabilops.reviewed.jsonl"
    run_script(
        "import_review_decisions.py",
        "--input-jsonl", str(draft_path),
        "--decisions-csv", str(review_csv),
        "--output-jsonl", str(reviewed_path),
    )

    reviewed = read_jsonl(reviewed_path)
    assert len(reviewed) == 75
    assert all(row["review"]["status"] in {"reviewed", "rejected"} for row in reviewed)
    assert sum(row["review"]["status"] == "rejected" for row in reviewed) == 15
    assert all(row["review"]["reviewer_count"] == 1 for row in reviewed)
    assert all(row["review"]["reviewer_refs"] for row in reviewed)
    assert all(row["review"]["reviewed_at"] for row in reviewed)

    split_dir = tmp_path / "splits"
    run_script(
        "prepare_splits.py",
        "--input", str(reviewed_path),
        "--output-dir", str(split_dir),
    )
    split_manifest = json.loads((split_dir / "split-manifest.json").read_text())
    assert set(split_manifest["splits"]) == {"train", "validation", "test"}

    family_sets = {}
    for split in ("train", "validation", "test"):
        split_rows = read_jsonl(split_dir / f"{split}.jsonl")
        assert split_rows
        family_sets[split] = {row["scenario_family_id"] for row in split_rows}

    assert family_sets["train"].isdisjoint(family_sets["validation"])
    assert family_sets["train"].isdisjoint(family_sets["test"])
    assert family_sets["validation"].isdisjoint(family_sets["test"])


def test_tinker_runner_help_does_not_need_credentials_or_sdk() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "train_tinker_sft.py"), "--help"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
        env={key: value for key, value in os.environ.items() if key != "TINKER_API_KEY"},
    )
    assert "--execute" in result.stdout
    assert "--max-estimated-cost-usd" in result.stdout


def test_manifest_keeps_restricted_benchmarks_out_of_training() -> None:
    manifest = yaml.safe_load((ROOT / "ml" / "datasets" / "manifest.yaml").read_text())
    sources = {source["id"]: source for source in manifest["sources"]}
    assert sources["assistanteval"]["training_allowed"] is False
    assert sources["toolbench"]["training_allowed"] is False
    assert sources["salsabilopsbench"]["training_allowed"] == "reviewed-records-only"
    assert manifest["training_ready"] is False



def test_split_builder_refuses_unresolved_drafts(tmp_path: Path) -> None:
    draft_path = tmp_path / "drafts.jsonl"
    run_script(
        "generate_synthetic_corpus.py",
        "--examples-per-family", "3",
        "--output", str(draft_path),
    )
    split_dir = tmp_path / "splits"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "prepare_splits.py"),
            "--input", str(draft_path),
            "--output-dir", str(split_dir),
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    assert result.returncode != 0
    assert "still drafts" in result.stderr
    assert not split_dir.exists()
