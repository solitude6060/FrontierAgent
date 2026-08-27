# Subscription Agent MVP Review

Date: 2026-08-28
Pull request: <https://github.com/solitude6060/FrontierAgent/pull/1>
Base: `main` at `76ac16b6a88c2bb6ae45095b4896fdfc643519cb`
Frozen implementation head: `7872468`
Status: Review in progress

## Scope

Review `main...7872468` for correctness, security, external-disclosure
controls, async lifecycle behavior, adapter interface compatibility, profile
scope, tests, documentation, and fork-only delivery isolation.

## Invariants

- The original `ApodexAI/FrontierAgent` repository remains fetch-only and must
  receive no push or pull request.
- Subscription providers remain one-shot read-only delegates, not primary
  `LLMClient` implementations.
- Provider, prompt, model, and timeout are model-visible; workspace and
  executable policy remain operator/runtime-owned.
- External delegation is disabled by default and requires the TUI confirmation
  path on every shipped profile that exposes it.
- Benchmark, simple, SDK, and Agent Team sub-agent profiles remain excluded.
- Adapter failure text, raw stdout, and raw stderr do not reach FrontierAgent
  tool results or logs.
- Acceptance requires zero unresolved CRITICAL or HIGH findings.

## Reviewer lanes

| Lane | Model | Status | Verdict |
| --- | --- | --- | --- |
| Claude Code | Claude Opus 5, high | Pending | Pending |
| AGY2 | Gemini 3.1 Pro High, high | Pending | Pending |
| OpenCode | DeepSeek V4 Flash Free, max | Pending | Pending |

Codex is the orchestrator and is excluded from the initial three lanes.
Cursor is left out because the project review rule selects three of the four
remaining families and the fixed local lane set is Claude, AGY2, and OpenCode.

## Triage

| Finding | Source | Severity | Verified evidence | Action |
| --- | --- | --- | --- | --- |
| Pending | Pending | Pending | Pending | Pending |

## Verification before review

- Focused tool and registry tests: 15 passed.
- Profile tests: 12 passed.
- Ruff: passed on changed Python and test files.
- Pyright: 0 errors and 0 warnings on the new tool.
- Fake installed-adapter path: `FAKE_ADAPTER_READY`.
- Authenticated Codex path: `FRONTIER_SUBSCRIPTION_READY` from the isolated
  public-marker workspace.

The baseline `apodex/tests/test_smoke.py::test_end_to_end_read_create_edit`
waits in its existing `asyncio.to_thread()` teardown on this host. The captured
stack does not enter the new tool.
