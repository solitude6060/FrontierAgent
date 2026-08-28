# Subscription Controller Milestone Plan

Date: 2026-08-29
Status: Complete
Branch: `feat/subscription-controller`

## Goal

Allow the `frontier-agent` command to run one complete, read-only task through
an authenticated Claude Code, Codex CLI, Cursor CLI, or Grok Build subscription
without constructing an API-backed `LLMClient` or requiring `OPENAI_API_KEY`.

## Decision boundary

The subscription provider is a full external agent for this path. FrontierAgent
passes it the task, workspace, provider-specific model, timeout, and an optional
read-only planning instruction. The provider's own read/search tools perform the
investigation and the adapter returns one normalized final message.

This milestone does not translate provider prose into FrontierAgent tool calls.
The normal `react` and `agent_team` workflows retain their existing API-backed
controller and preflight behavior when no explicit subscription provider is
selected.

## CLI contract

```text
frontier-agent TASK
  --subscription-provider {claude,codex,cursor,grok}
  [--subscription-model MODEL]
  [--subscription-timeout SECONDS]
  [--plan]
  [--cwd PATH]
```

- Selecting `--subscription-provider` explicitly enters the direct controller
  path before native runtime, TUI, and API configuration setup.
- `TASK` is required because the adapter contract is one-shot.
- `--plan` adds a controller-specific instruction that permits investigation
  and planning only. It does not advertise a write-unlock operation.
- Adapter status maps to the process exit code (`0`, `1`, `2`, or `124`).
- Without `--subscription-provider`, the existing CLI behavior is unchanged.

## TDD sequence

1. Add failing CLI tests for explicit preflight bypass and unchanged API
   preflight.
2. Add failing controller tests for argument forwarding, plan prompting, exit
   status, and no FrontierAgent-created target-workspace state.
3. Implement the smallest direct controller module and CLI dispatch.
4. Run focused tests, the relevant CLI/profile suite, Ruff, Pyright, and
   `git diff --check` through `uv`.

## Live verification

Run one authenticated read-only smoke task through each provider using the new
`frontier-agent` entry point. Record versions, model identifiers, commands,
exit codes, normalized markers, and before/after workspace hashes. Provider
failures are not approvals.

After all four smoke tasks pass, run the same repository-analysis prompt twice
against `rl-gan-recsys/causal-rec-develop`:

1. Grok Build with `grok-4.6`.
2. Codex CLI with `gpt-5.6-sol`.

Keep the prompts and outputs isolated, then compare cited evidence, proposed
experiments, validity risks, sequencing, and compute cost assumptions. No
training or repository mutation is authorized.

## Exit criteria

- [x] Explicit subscription runs do not require API configuration.
- [x] Normal API-backed runs still fail closed on missing configuration.
- [x] Unit and integration checks are green under `uv` (87 passed).
- [x] All four authenticated providers pass a real read-only smoke task.
- [x] Independent review has zero unresolved CRITICAL, HIGH, or MEDIUM findings.
- [x] Grok 4.6 and GPT-5.6 Sol analysis artifacts and a source-checked comparison
  are stored outside the analyzed repository.
- [x] `status.md`, `tracker.md`, and `handover.md` describe the verified milestone
  and its limitations.

## First-principles audit

### 1. Need / constraint

- Stated need: avoid `OPENAI_API_KEY` while using FrontierAgent with subscription
  providers.
- Actual need: one stable FrontierAgent command that delegates a complete
  read-only research task through an already authenticated provider CLI.
- The needs match for the requested analysis workflow.

### 2. Inherited assumption check

- Prior assumption: a bounded subscription tool was sufficient.
- Verification: `apodex/profiles/react.yaml` constructs the API-backed
  controller before the tool can run, so the assumption is false for an
  API-free invocation.

### 3. Ground-truth verification

- Claim: bypassing only preflight would leave the workflow without a
  controller.
- Verification: `workflows/stateful_react_agent/profile.py` constructs its
  `LLMClient` from the API profile; the adapter exposes only a one-shot final
  message.
- Result: true.

### 4. Verdict

- The direct full-agent path is the root-cause fix for API-free one-shot
  research. Synthetic tool-call translation remains rejected.

### 5. Review

- Claude Opus 5 and two independent GPT-5.6 reviewer contexts approved the
  final head after the fail-closed remediation cycle.
- AGY2, OpenCode, Cursor, and Grok Build reviewer attempts failed their runtime
  lanes and were recorded without being counted as approvals.
- Review records: `docs/reviews/2026-08-29-subscription-controller.md` and
  `docs/reviews/2026-08-29-subscription-controller_FIX_LOG.md`.
