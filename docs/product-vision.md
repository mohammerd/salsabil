# Salsabil — Product vision

## Category

**Salsabil is a privacy-first personal intelligence platform.** It turns fragmented information across email, calendars, research, opportunities and work tools into an organised, evidence-linked picture of what matters, what is changing and what deserves attention next.

Salsabil is not intended to be another general-purpose chatbot. Conversation and voice are interfaces. The product is the persistent intelligence system behind them.

## The problem

Important personal information is scattered across systems. A funding opportunity arrives by email, its eligibility requirements live on a website, the application deadline belongs in a calendar, and the next action may depend on a project update or a previous conversation. People spend time switching between these places, remembering context and deciding what to do next.

A useful personal system must connect those facts without silently taking control of the user's accounts.

## The product

Salsabil has six connected capabilities:

1. **Personal context graph** — a structured, user-owned map of projects, people, organisations, commitments, deadlines, preferences and sources. Each fact has provenance, timestamps and confidence.
2. **Continuous information intake** — opt-in connectors for email, calendar, repositories, saved research and public opportunity feeds. Sources remain attributable.
3. **Temporal and priority intelligence** — identify deadlines, changes, dependencies, conflicts, stale commitments and items that require attention.
4. **Personal memory and retrieval** — remember user-approved facts and decisions in a controllable store; retrieve the relevant context when a task needs it.
5. **Briefing and interaction layer** — dashboard, conversational assistant, notifications and eventually voice calls. The same underlying state powers every interface.
6. **Approved execution** — prepare next steps and exact action previews. A separate deterministic policy gateway enforces permissions, approval, expiry and audit before an external action can run.

## What makes it different

- **Evidence before confidence:** important claims link to the source record and the relevant passage.
- **Cross-source understanding:** a deadline can be connected to the email that announced it, the project it affects and the calendar event that protects time for it.
- **Memory the user controls:** persistent memory is inspectable, correctable and deletable; the model is not trained on private personal data by default.
- **Proactive, not noisy:** prioritisation accounts for urgency, impact, confidence, user-defined focus and notification limits.
- **Action without unchecked autonomy:** the model can recommend and prepare; policy code authorises; the provider confirms the actual result.
- **Model-agnostic:** the platform can compare hosted and open-weight models and use a specialist fine-tuned model where it measurably helps.

## Product surfaces

- **Today:** the most important items, why they matter, source evidence and next actions.
- **Inbox intelligence:** prioritised messages, commitments, follow-ups and opportunities.
- **Personal graph:** projects, relationships, organisations and dependencies.
- **Research and opportunity radar:** saved sources, new announcements, eligibility and deadlines.
- **Briefings:** scheduled summaries and urgent alerts with a reason for inclusion.
- **Action centre:** proposed actions, approvals, execution status and audit history.
- **Memory settings:** facts Salsabil stores, their sources, expiry and correction controls.

## Long-term research direction

Develop a family of specialist components under the **Salsabil Intelligence** programme: a compact model for structured extraction and triage, a stronger reasoning model for multi-source synthesis, and an evaluation suite for personal-workflow reliability. The platform's context graph, source provenance, policy gateway and evaluation data remain valuable regardless of which foundation model is used.

## What we will not do

- Train on personal inboxes, calendars, contact lists or private project data without a separate, explicit opt-in and a clear purpose.
- Give a language model direct access to credentials or unrestricted database operations.
- Claim that an opportunity, deadline, call or external action is verified without evidence.
- Optimise for message volume or autonomous actions instead of useful outcomes and user trust.
