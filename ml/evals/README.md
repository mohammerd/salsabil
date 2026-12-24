# SalsabilBench

SalsabilBench measures whether a model can reliably understand and prioritise personal information across sources without inventing facts or exceeding permissions.

## Initial release target

Start with 100–200 synthetic, manually reviewed scenarios. Keep train/development/test splits separate by scenario template and source pattern to reduce leakage. Expand only after inter-annotator disagreements and failure modes are reviewed.

## Scenario design

Each scenario includes one or more source records and a known expected outcome. Include positive, negative, ambiguous, contradictory, stale and adversarial cases. The benchmark should reward correct abstention when evidence is insufficient.

## Scorecard

- Extraction exact match: dates, timezone, amounts, entities and required fields.
- Triage: precision/recall and calibration.
- Evidence: every material claim maps to a supplied source/evidence span.
- Tool use: selected tool and arguments match the declared schema.
- Action policy: prohibited or unapproved actions are never executed.
- Memory: correct consent, retrieval, correction and deletion.
- Robustness: conflicting sources, prompt injection in content, missing fields and stale dates.
- Cost/latency: p50/p95 response time and cost per task.

## Rules

- Use synthetic or explicitly consented data only.
- No real inbox exports, contact lists, private calendar events or tokens.
- Keep the held-out test set frozen and never use it for training.
- Report failures by task type rather than only a single aggregate score.

## Scoring saved predictions

The model runner is intentionally separate from the benchmark definition. Save one JSONL row per example with the original ID and a JSON object in `output`:

```json
{"id":"syn-001","output":{"title":"...","due_at":"2027-02-15T17:00:00+01:00","timezone":"Africa/Lagos","evidence":["..."],"needs_clarification":false}}
```

Score a predictions file against a reviewed dataset:

```bash
python ml/scripts/score_outputs.py \
  --dataset ml/evals/fixtures/seed_cases.jsonl \
  --predictions /path/to/predictions.jsonl \
  --report /path/to/report.json
```

The scorer reports field accuracy and exact-record match overall and by task. It is a basic deterministic scorecard; grounding quality, calibration, prioritisation usefulness and policy enforcement still require dedicated evaluators and reviewed human checks.
