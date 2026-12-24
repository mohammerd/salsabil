# Salsabil data sourcing strategy

Salsabil needs two distinct data streams:

1. **Operational context:** the user's live, opt-in sources (mail, calendar, project events). These are private application data, not training data.
2. **Research and training corpora:** synthetic tasks, openly licensed benchmark fixtures and carefully reviewed public metadata. Each training row needs documented provenance and permitted use.

Do not mix these streams. A Gmail connection does not grant permission to train on its contents.

## Source registry

| Source | What it contributes | License / access note | Salsabil use |
|---|---|---|---|
| [AssistantEval](https://github.com/ORO-AI/assistanteval) | Synthetic multi-turn personal assistant worlds: mailbox, calendar, marketplace, approvals, simulated users and verifiable grading | Repository code Apache-2.0; task fixtures CC BY 4.0 per repository notice | Highest-priority external evaluation source; adapt only with attribution and preserve task licence |
| [Assistant Bench](https://huggingface.co/datasets/arcada-labs/assistant-bench) | Multi-turn speech assistant tasks for email, calendar, reminders and tool use | Dataset card declares MIT; 62 rows, so small | Voice / dialogue regression evaluation, not a core SFT corpus |
| [Grants.gov Search API](https://www.grants.gov/api/common/search2) | Public opportunity metadata and dates | Search endpoint documents no authentication requirement; it is US-focused. Check each linked notice's reuse terms | Opportunity extraction and freshness integration tests; preserve canonical URL and timestamps |
| [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) | Scholarly metadata, DOI, funder and licence fields | API is public; Crossref says most metadata is not copyright-restricted, but some abstracts may be copyrighted | Research discovery metadata; don't train on abstracts unless their individual licence permits it |
| [Public GitHub API](https://docs.github.com/en/rest) | Public release, issue and pull-request metadata | Repository content remains subject to its own licence and platform terms | Project-update source simulation and metadata extraction tests |
| [Enron email on Hugging Face](https://huggingface.co/datasets/LLM-PBE/enron-email) | Historical email language and thread patterns | HF card declares Apache-2.0; underlying historic emails contain personal information and a corpus provider describes non-commercial research use | **Do not use for training** pending rights, privacy and redistribution review; consider only a tightly controlled research evaluation after approval |

The AssistantEval repository is particularly useful because a task is executed against synthetic services, a simulated user, explicit approval rules and a recorded outcome. It is closer to a real personal-workflow test than a pile of unlabelled chat transcripts. Its task fixtures carry CC BY 4.0 terms, while its code is Apache-2.0; keep those licences distinct.

Assistant Bench's dataset card shows 62 rows. It is a useful small voice regression set, not a meaningful source of model-scale training volume.

## Data we should create ourselves

The main Salsabil dataset should be **SalsabilBench**, not a scraped mailbox dump. Build it from scenario templates with deterministic ground truth and independent review.

Initial task families:

- message importance and attention classification;
- deadline extraction with timezone and uncertainty labels;
- opportunity eligibility, required documents and missing information;
- commitment and follow-up extraction;
- project, person and organisation linking;
- temporal change detection and contradictory source handling;
- evidence-grounded synthesis;
- tool selection and JSON-schema-valid arguments;
- memory consent, correction and deletion;
- privacy, permission and abstention tests.

Create 1,000–3,000 reviewed training examples for the first serious SFT experiment, then expand from measured gaps. Keep at least 100 reviewed held-out examples per high-priority task family where feasible. Freeze the test split before training. Store source IDs and evidence spans, not private raw messages.

## Label and split rules

Each example needs:
- stable ID and task type;
- synthetic / public-licensed / explicitly-consented origin;
- licence URI or a consent-record reference;
- source record IDs and evidence spans;
- expected structured output;
- reviewer status and reviewer count;
- dataset and schema version.

Split by scenario template and source pattern, not only randomly, to reduce leakage. The same underlying event or paraphrased template must not appear in both training and test.

## Private account data

Gmail, calendar, contacts and project content must remain operational context by default. If a future research study ever uses private data, it needs a separate opt-in, explicit scope, purpose limitation, data minimisation, de-identification, retention schedule, withdrawal/deletion process and review of all third-party content. A normal OAuth connection is not research consent.

## What not to do

- Do not train on all email text just because it is downloadable.
- Do not confuse a dataset-hosting repository licence with the rights attached to underlying third-party messages.
- Do not use search result snippets or publisher abstracts as model targets without checking their terms.
- Do not put user account exports into the public repository.
- Do not use benchmark test examples as training examples.
