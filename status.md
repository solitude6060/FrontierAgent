# Project Status

## Current state

- Pull request #2 implements an explicit, one-shot subscription controller on
  branch `feat/subscription-controller`. It targets the user's fork branch
  `feat/subscription-agent-adapter` and remains unmerged.
- Selecting `--subscription-provider` dispatches directly to the separate
  adapter before native runtime and API preflight. Claude Code, Codex CLI,
  Cursor CLI, and Grok Build are supported.
- The direct path is permanently read-only. Explicit provider selection is the
  operator's consent to send the task and readable workspace content to that
  provider. It does not use the model-initiated tool's
  `SUBSCRIPTION_AGENT_ENABLED` or TUI confirmation gates.
- Omitting `--subscription-provider` preserves the API-backed controller and
  its credential/model preflight.
- Automated verification completed with 87 focused tests, Ruff, Pyright, and
  `git diff --check` passing under `uv`.
- Authenticated smoke runs completed with exit code 0 for Claude Code, Codex
  CLI (`gpt-5.6-sol`), Cursor CLI (`cursor-grok-4.6-high`), and Grok Build
  (`grok-4.6`). The isolated smoke workspace hash was unchanged.
- Grok Build `grok-4.6` and Codex CLI `gpt-5.6-sol` completed independent,
  read-only analyses of `rl-gan-recsys/causal-rec-develop`. The target Git
  status was identical before and after both runs.
- Independent remediation review found zero unresolved CRITICAL, HIGH, or
  MEDIUM findings after the canonical records were updated.
- Repository isolation remains active: `origin` is
  `solitude6060/FrontierAgent`; `upstream` is fetch-only and its push URL is
  `DISABLED`.

## Decisions

- Keep provider command construction and read-only process policy in the
  separate `subscription-agent-adapter` repository.
- Use the direct subscription controller for API-free one-shot research.
- Keep ReAct and Agent Team on the existing API-backed `LLMClient` path.
- Reject subscription-only options unless a provider is explicitly selected.
- Reject API/runtime options that would make the direct path ambiguous.
- Keep the direct path read-only with no plan-approval write transition.

## Risks and limitations

- Provider CLIs can read workspace content and send it to their provider.
- The adapter package and selected provider CLI must be installed and the CLI
  must already be authenticated.
- The adapter proves which model identifier was passed to the provider CLI; it
  cannot independently attest the serving model used by the remote service.
- Provider output and flag compatibility can change and require periodic live
  smoke verification.
- Non-blocking follow-ups include interrupt cleanup, adapter-loader
  deduplication, plan help wording, adapter-missing guidance, status vocabulary
  alignment, and reducing `.env` inheritance on the direct path.
