# Security policy

Salsabil handles sensitive personal context. Security reports are welcome and should be handled privately.

## Reporting a vulnerability

Please do not publish exploitable details in a public issue or pull request. Use GitHub's **Report a vulnerability** option under the repository's Security tab (private vulnerability reporting / GitHub Security Advisories) when it is available.

Include:
- A clear description and affected files or versions.
- Reproduction steps or a minimal proof of concept.
- The practical impact and any known mitigations.

Do not include real user inbox contents, access tokens, OAuth refresh tokens, passwords, private keys or phone numbers in a report. Replace them with synthetic values.

## Security expectations

- Never commit secrets or real personal data.
- Keep integrations opt-in and use minimum OAuth scopes.
- Keep provider tokens in encrypted secret storage, not browser storage or public database rows.
- Enforce authentication and user ownership on every user-data endpoint.
- Use both table grants and row-level security for exposed Supabase tables.
- Require explicit approval for external actions.
- Keep outbound calling disabled until destination allowlists, local quiet hours, call caps, duration limits, spending caps and a kill switch are in place.

The current foundation build does not connect personal accounts or execute external actions. Please do not treat the dashboard or draft database schema as a production-ready integration service.
