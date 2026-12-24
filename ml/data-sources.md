# Salsabil data sourcing strategy

Salsabil needs two distinct data streams:

1. **Operational context:** the user's live, opt-in sources (mail, calendar, project events). These are private application data, not training data.
2. **Research and training corpora:** synthetic tasks, openly licensed benchmark fixtures and carefully reviewed public metadata. Each training row needs documented provenance and permitted use.

Do not mix these streams. A Gmail connection does not grant permission to train on its contents.

## Source registry

| Source | What it contributes | Licence / access note | Salsabil use |
|---|---|---|---|
| [AssistantEval](https://github.com/ORO-AI/assistanteval) | Synthetic multi-turn personal assistant worlds: mailbox, calendar, marketplace, simulated users, approval rules and recorded tool outcomes | Repository code Apache-2.0. The dataset terms state that AI training/evaluation and dataset redistribution require written permission. | External evaluation only until written permission is obtained. Do not include its tasks in Salsabil training splits or copy its task files into our dataset. |
| [Assistant Bench](https://huggingface.co/datasets/arcada-labs/assistant-bench) | Multi-turn speech assistant tasks covering email, calendar, reminders and tool use | Dataset card declares MIT; 62 rows | Small voice regression set, not a large SFT corpus. |
| [ToolBench](https://github.com/OpenBMB/ToolBench) | 126,486 automatically generated tool-use instances across 3,451 tools / 16,464 APIs; single-tool and multi-tool tasks | Dataset says Apache-2.0 but also describes research/educational purpose and uses RapidAPI API descriptions; third-party API terms need review | Optional offline tool-use research/evaluation only until commercial training rights and source terms are independently cleared. Do not import its API catalogue wholesale. |
| [Berkeley Function Calling Leaderboard (BFCL)](https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard) | Single-turn, multi-turn and agentic function-calling scenarios | Public dataset card declares Apache-2.0; use the published data and retain attribution/version | Tool-selection and schema-valid argument evaluation; preserve a held-out test split. |
| [Grants.gov Search2 API](https://www.grants.gov/api/common/search2) | Public US funding-opportunity metadata, statuses and dates | Search2 does not require authentication; it is US-focused | Build grant-extraction examples and later a public-opportunity connector. Do not treat metadata as full application rules. |
| [EU Funding & Tenders Portal APIs](https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/support/apis) | Public REST search for calls, tenders, organisations, topics and grant updates | Official public API documentation; follow the portal's usage guidance | Strong international funding connector and opportunity-extraction source. |
| [UKRI Gateway to Research API](https://gtr.ukri.org/find-research-and-innovation/getting-started-with-the-gtr-api) | JSON metadata about UKRI-funded projects, organisations, researchers and outputs | Public HTTP API; scope is content hosted on GTR | Research/project graph and organisation-linking scenarios, not private personal records. |
| [OpenAlex API](https://docs.openalex.org/) | Open scholarly graph: works, authors, sources, institutions and topics; free API requires no key to start | OpenAlex records carry per-record licence/rights values; use the record-level licence and source terms before reuse | Research discovery and entity linking. Prefer live metadata retrieval; train only from clearly reusable records. |
| [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) | DOI, funder, licence, publication and some abstract metadata | No sign-up required; Crossref says almost all deposited metadata is not copyright-restricted, but check individual licence fields and source terms for abstracts | Research discovery metadata and source-linking scenarios. |
| [PTDF Research Grant Portal](https://oilandgasresearch.ptdf.gov.ng/) | Official Nigerian oil-and-gas research grant portal and public call information | Portal supports account-based applications; no public API is documented in the source checked | Monitor public call pages only. Do not scrape authenticated applicant records or assume an API exists. |
| [African Development Bank MapAfrica](https://mapafrica.afdb.org/en/docs) | Published African development projects, budgets, locations and results in IATI-aligned data | Official project data is open to view/download; programmatic access is better through IATI Datastore | Build African organisation/project relationship scenarios and context enrichment, not inbox-style SFT examples. |
| [Enron email on Hugging Face](https://huggingface.co/datasets/LLM-PBE/enron-email) | Historic corporate email threads | Hosting card declares Apache-2.0, but underlying messages raise separate privacy/rights questions and some original corpus terms have non-commercial research restrictions | **Excluded from training** pending rights, privacy and provenance review. Do not treat the hosting card as clearance for every source message. |

AssistantEval is a strong external benchmark for Salsabil's core workflow because its tasks run against synthetic services, simulated users, explicit approvals and recorded outcomes. Its data terms restrict AI training/evaluation and dataset redistribution without written permission, so we will use it only as an external benchmark after confirming the permitted evaluation route, or obtain written permission first. Its repository code licence does not override the dataset terms. BFCL is another external function-call evaluation source. Neither is part of our default training corpus.

Assistant Bench currently lists 62 rows. Use it for voice regression only; it is far too small to support a 27B/31B fine-tuning run by itself.

Public opportunity/research APIs serve a different purpose from an SFT dataset. They should be used to build live connectors and to generate lawful, evidence-linked evaluation examples with source IDs, timestamps and terms—not copied wholesale into training targets.

## Data we should create ourselves

The main Salsabil dataset should be **SalsabilOpsBench**, a project-execution corpus inside the wider SalsabilBench suite—not a scraped mailbox dump. Build original scenarios from templates with deterministic expected outcomes and independent human review.

Initial SalsabilBench task families:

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

The generator creates 15 project and execution task families. Its default output is 1,500 original synthetic draft records, all marked `draft`; it is an annotation queue, not yet a training corpus. After review, target at least 1,000 reviewed training examples plus separate validation and test splits, then expand from measured model failures. Keep at least 100 reviewed held-out examples per high-priority task family where feasible. Freeze the test split before training. Store source IDs and evidence spans, not private raw messages.

## Label and split rules

Each example needs:
- stable ID, task type, scenario-family ID and dataset version;
- synthetic / public-licensed / explicitly-consented origin;
- licence URI or a consent-record reference;
- source record IDs and evidence spans;
- expected structured output;
- reviewer status, reviewer reference(s), review timestamp and reviewer count;
- dataset and schema version.

Split by `scenario_family_id` so related paraphrases and templates remain in a single partition. The preparation script enforces group-disjoint train, validation and test sets. Do not randomly split near-duplicate prompts.

## Private account data

Gmail, calendar, contacts and project content must remain operational context by default. If a future research study ever uses private data, it needs a separate opt-in, explicit scope, purpose limitation, data minimisation, de-identification, retention schedule, withdrawal/deletion process and review of all third-party content. A normal OAuth connection is not research consent.

## What not to do

- Do not train on all email text just because it is downloadable.
- Do not confuse a dataset-hosting repository licence with the rights attached to underlying third-party messages.
- Do not use search result snippets or publisher abstracts as model targets without checking their terms.
- Do not put user account exports into the public repository.
- Do not use benchmark test examples as training examples.
