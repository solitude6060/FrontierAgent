# Subscription Controller MVP Verification

Date: 2026-08-29
Branch: `feat/subscription-controller`
Status: Implementation and four-provider smoke verification complete; independent
review pending.

## Result

The explicit subscription-controller path runs one read-only task through an
authenticated Claude Code, Codex CLI, Cursor CLI, or Grok Build subscription
without constructing the API-backed FrontierAgent controller and without
requiring `OPENAI_API_KEY`.

The normal API-backed path remains unchanged and continues to fail closed when
its provider configuration is missing.

## Automated verification

The final focused command was:

```bash
uv --cache-dir .local/uv-cache run pytest -q \
  apodex/tests/test_subscription_controller.py \
  apodex/tests/test_config_preflight.py \
  apodex/tests/test_native.py \
  tests/test_subscription_agent_tool.py \
  tests/test_tool_registry.py \
  apodex/tests/test_profiles.py
```

Result: `80 passed in 0.71s`.

Additional checks:

```text
uv --cache-dir .local/uv-cache run ruff check ...   All checks passed
uv --cache-dir .local/uv-cache run pyright ...      0 errors, 0 warnings
git diff --check                                    passed
```

The Red phase initially produced 11 failures and one pass because the new CLI
arguments did not exist. Two later regression tests failed before unsupported
API `--model` and native-runtime combinations were rejected. The implementation
made those tests Green without weakening the API preflight tests.

## Authenticated provider smoke matrix

All commands used the new `frontier-agent` entry point, `--plan`, a 300-second
adapter timeout, and the isolated workspace
`../FrontierAgent-controller-artifacts/smoke-workspace`. The prompt required the
provider to read the single marker file and return a provider-specific success
marker without changing the workspace.

| Provider | CLI version | Requested model | Result | Output evidence |
| --- | --- | --- | --- | --- |
| Claude Code | `2.1.250` | provider default | Exit 0; `CLAUDE_SMOKE_OK FRONTIER_CONTROLLER_SMOKE_20260829` | `../FrontierAgent-controller-artifacts/smoke/claude_escalated.out` |
| Codex CLI | `0.150.1` | `gpt-5.6-sol` | Exit 0; `CODEX_SMOKE_OK FRONTIER_CONTROLLER_SMOKE_20260829` | `../FrontierAgent-controller-artifacts/smoke/codex.out` |
| Cursor CLI | `2026.08.25-3e8eec8` | `cursor-grok-4.6-high` | Exit 0; `CURSOR_SMOKE_OK FRONTIER_CONTROLLER_SMOKE_20260829` | `../FrontierAgent-controller-artifacts/smoke/cursor.out` |
| Grok Build | `1.0.5 (5115b46bc9)` | `grok-4.6` | Exit 0; `GROK_SMOKE_OK FRONTIER_CONTROLLER_SMOKE_20260829` | `../FrontierAgent-controller-artifacts/smoke/grok.out` |

The first sandboxed attempts could not access provider runtime state. The live
probes were repeated with the same command under the approved host execution
boundary. This changes only where the provider CLI can read its authenticated
state; the adapter still supplied each provider's read-only command contract.

## Workspace integrity

Before and after all four provider runs, the only target file was
`SMOKE_MARKER.txt`. Its SHA-256 was unchanged:

```text
9e180cdba05cc2ca76b1a61ae1e10ccf66c2befa84d7b9dcc1583a7005afb5b1
```

Provider outputs and errors were written to the persistent sibling artifact
directory, not into the target workspace.

## Operational contract

```bash
uv --cache-dir .local/uv-cache run frontier-agent \
  "YOUR TASK" \
  --subscription-provider grok \
  --subscription-model grok-4.6 \
  --subscription-timeout 1200 \
  --plan \
  --cwd /absolute/path/to/repository
```

Replace `grok` with `claude`, `codex`, or `cursor` and select a model supported
by that provider CLI. Omitting `--subscription-provider` keeps the original API
controller behavior and therefore still requires its API model and credentials.

## Limitations

- This is a one-shot direct provider-agent path. It does not run FrontierAgent's
  internal ReAct or Agent Team controller.
- The adapter records the requested model passed to each CLI. Its normalized
  result does not independently prove which serving model processed the request.
- The direct path is permanently read-only in this milestone. It has no plan
  approval transition that unlocks writes.
- Provider CLI output and flag compatibility remain owned by the separate
  `subscription-agent-adapter` package.

## 繁體中文摘要

這個里程碑已讓 `frontier-agent` 可直接使用四種已登入的訂閱 CLI，不需要
`OPENAI_API_KEY`。四條實機 smoke test 均以 exit code 0 完成，測試 workspace 的
檔案清單與 SHA-256 前後一致。這條路徑是一次性、唯讀的 provider agent 呼叫；它
不會執行 FrontierAgent 內部的 ReAct 或 Agent Team，也不會在規劃完成後開放寫入。
既有 API 路徑沒有被繞過或放寬。
