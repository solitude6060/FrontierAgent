# Project Status

## Current state

- Integration track: Subscription-agent MVP implementation, verification, and
  remediation review are complete on branch `feat/subscription-agent-adapter`.
- Repository isolation: `origin` is `solitude6060/FrontierAgent`; `upstream` is
  fetch-only and its push URL is `DISABLED`.
- Runtime decision: subscription providers will be exposed as an interactive,
  read-only delegation tool rather than as a primary `LLMClient`.
- Extension-point survey: Completed in
  `docs/research/APODEXAI_ADAPTER_INTEGRATION.md` against baseline `76ac16b`.
- Implementation: `subscription_agent` requires exact opt-in and a real
  `TerminalObserver`, uses a runtime-derived workspace and outer budget,
  prevents canceled queued dispatch, and returns generic failures.
- Automated verification: 52 focused, registry, profile, and resolver tests
  pass; Ruff and Pyright are clean for the changed surface.
- Live verification: The authenticated Codex path returned
  `FRONTIER_SUBSCRIPTION_READY` from an isolated one-file read-only workspace.
- Delivery gate: Independent remediation review returned `APPROVE` with zero
  unresolved CRITICAL or HIGH findings. Fork-only pull request #1 is open and
  remains unmerged.

## Decisions

- Keep the adapter in its separate repository and import its public API.
- Require `SUBSCRIPTION_AGENT_ENABLED=1`.
- Derive the provider workspace from FrontierAgent runtime state.
- Bind the tool only to interactive TUI profiles in the initial milestone.
- Require a real interactive observer at binding and execution; generic allow
  policies do not authorize external disclosure.
- Keep Agent Team external delegation on the coordinator.

## Risks

- Provider CLIs can read workspace content and send it to their provider. The
  TUI confirmation gate must identify that disclosure.
- The adapter is a separate package and must be installed in the active Python
  environment.
- Provider CLI output formats can change; the adapter repository owns those
  compatibility tests and live probes.
- The baseline `apodex` smoke suite waits in an unrelated
  `asyncio.to_thread()` teardown on this host; focused and profile suites pass.
