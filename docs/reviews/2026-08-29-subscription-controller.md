# Subscription Controller Review

Date: 2026-08-29
Pull request: `solitude6060/FrontierAgent#2`
Base: `origin/feat/subscription-agent-adapter`
Reviewed code head: `264a1f5`
Final verdict: `APPROVE`

## Scope

The review covered the explicit one-shot subscription controller, its CLI
boundary, API-path compatibility, failure normalization, read-only workspace
contract, tests, ADR, specification, verification report, and canonical project
records.

## Required invariants

1. An explicit provider dispatches before native runtime, API preflight,
   `LLMClient`, and `TerminalSession` construction.
2. Omitting a provider preserves the existing API path and fail-closed
   configuration checks.
3. The direct path is read-only, requires a task, and rejects ambiguous API,
   runtime, resume, or mode options.
4. Adapter results map to exit codes `0`, `1`, `2`, or `124` without exposing
   raw provider output or exception details.
5. FrontierAgent creates no runtime state in the target workspace before direct
   dispatch.
6. Provider process construction and provider-specific read-only flags remain
   in `subscription-agent-adapter`.

## Review lanes

| Lane | Result | Evidence |
| --- | --- | --- |
| Claude Code, Claude Opus 5 | Initial `REQUEST CHANGES`; final `APPROVE` | `FrontierAgent-review-artifacts/pr2/review_claude_retry.out`; `rereview_claude_final.out` |
| Native GPT-5.6 Sol reviewer | `APPROVE` after final remediation | Independent read-only review at code head `264a1f5` |
| Native GPT-5.6 Terra fallback reviewer | Initial `REQUEST CHANGES` for stale canonical records; final `APPROVE` after record update | Independent read-only review of code and milestone records |
| AGY2 Gemini | Invalid review lane; permission request was denied in headless mode | `FrontierAgent-review-artifacts/pr2/review_agy2_safe.out` |
| OpenCode DeepSeek | Invalid review lane; configured model was unavailable | `FrontierAgent-review-artifacts/pr2/review_opencode.out` |
| Cursor CLI | Invalid review lane; timed out with no verdict | `FrontierAgent-review-artifacts/pr2/review_cursor.out` and `.err` |
| Grok Build | Invalid review lane; timed out with no verdict | `FrontierAgent-review-artifacts/pr2/review_grok_build.out` and `.err` |

Failed or timed-out lanes were recorded as environment evidence and were not
counted as approvals. Because the third external model family could not produce
a valid verdict, two independent GPT-5.6 reviewer contexts were used as the
documented fallback in addition to Claude Opus 5.

## Triage

| Finding | Severity | Risk | Resolution |
| --- | --- | --- | --- |
| Bare `--resume` could return success before provider validation | MEDIUM | A task could be reported successful without dispatch | Resolved in `85e8adc` |
| Explicit `--mode react` was accepted on the direct path | MEDIUM | Ambiguous controller semantics | Resolved in `c66030c` |
| Explicit default timeout without a provider escaped validation | MEDIUM | Orphan subscription option silently reached the API path | Resolved in `c66030c` |
| Direct consent and tool environment-gate documentation conflicted | MEDIUM | Operators could infer the wrong disclosure boundary | Resolved in `85e8adc` |
| Explicit empty API mode was normalized to `react` | MEDIUM | Existing invalid input changed behavior | Resolved in `85e8adc` |
| Bare `--resume` returned before orphan model/timeout validation | MEDIUM | Invalid input returned success | Resolved in `264a1f5` |
| Canonical project records omitted pull request #2 | MEDIUM | Future sessions would resume from a stale milestone | Resolved in the final documentation commit |

## Verification

- Focused regression suite: 87 passed.
- Ruff: passed.
- Pyright: zero errors and zero warnings.
- `git diff --check`: passed.
- Four authenticated provider smoke runs: exit code 0.
- Smoke workspace: file list and marker SHA-256 unchanged.
- Research target Git status: identical before and after both analyses.

## Final gate

There are zero unresolved CRITICAL, HIGH, or MEDIUM findings. Pull request #2
is approved for the documented one-shot, read-only milestone. Merge remains a
separate user-authorized action.

