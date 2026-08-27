# Project Status

## Current state

- Integration track: Subscription-agent adapter integration is specified on
  branch `feat/subscription-agent-adapter`.
- Repository isolation: `origin` is `solitude6060/FrontierAgent`; `upstream` is
  fetch-only and its push URL is `DISABLED`.
- Runtime decision: subscription providers will be exposed as an interactive,
  read-only delegation tool rather than as a primary `LLMClient`.
- Extension-point survey: Completed in
  `docs/research/APODEXAI_ADAPTER_INTEGRATION.md` against baseline `76ac16b`.
- Implementation: Not started. Red tests are the next gate.

## Decisions

- Keep the adapter in its separate repository and import its public API.
- Require `SUBSCRIPTION_AGENT_ENABLED=1`.
- Derive the provider workspace from FrontierAgent runtime state.
- Bind the tool only to interactive TUI profiles in the initial milestone.
- Keep Agent Team external delegation on the coordinator.

## Risks

- Provider CLIs can read workspace content and send it to their provider. The
  TUI confirmation gate must identify that disclosure.
- The adapter is a separate package and must be installed in the active Python
  environment.
- Provider CLI output formats can change; the adapter repository owns those
  compatibility tests and live probes.
