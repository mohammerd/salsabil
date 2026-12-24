# Dataset workspace

This directory is reserved for versioned, provenance-tracked datasets. Do not commit real inbox, calendar, contact or user-project exports here.

## Current state

- `../evals/fixtures/seed_cases.jsonl` is a small set of synthetic **draft** examples for schema and pipeline testing.
- It is not a training dataset.
- The training script rejects draft records and requires at least 1,000 reviewed examples plus a separate reviewed evaluation set.

## Data admission checklist

Before a record is admitted to a training split:
1. Verify that its source licence or consent allows this exact use.
2. Remove secrets, direct identifiers and unnecessary sensitive content.
3. Preserve the source identifier and evidence span needed to audit the label.
4. Validate against `../schemas/benchmark-example.schema.json`.
5. Require reviewed labels and record the reviewer count.
6. Check for near-duplicate leakage against development and test splits.
7. Record the dataset version and file hash.

See [data sources](../data-sources.md) for the source registry and use restrictions.
