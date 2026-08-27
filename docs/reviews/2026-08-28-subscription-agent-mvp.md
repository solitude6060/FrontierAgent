# Subscription Agent MVP Review

Date: 2026-08-28
Pull request: <https://github.com/solitude6060/FrontierAgent/pull/1>
Base: `main` at `76ac16b6a88c2bb6ae45095b4896fdfc643519cb`
Frozen implementation head: `7872468`
Status: Approved after remediation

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
| Claude Code | Claude Opus 5, high | Completed | REQUEST CHANGES |
| Native fallback | GPT-5.6 Sol, high | Completed | REQUEST CHANGES |
| AGY2 | Gemini 3.1 Pro High, high | Invalid | Modified a read-only target, then timed out |
| OpenCode | DeepSeek V4 Flash Free, max | Invalid | Configured model was unavailable |
| Cursor CLI | Grok 4.6 High | Invalid | Connection stalled without a review |
| Native remediation review | GPT-5.6 Sol, high | Completed | APPROVE |
| Claude remediation review | Claude Opus 5, high | Invalid | Request timed out |

Codex is the orchestrator. The native fallback ran as a separate read-only
review context after the OpenCode lane failed. The AGY2 edit was reverted and
did not enter the frozen target. Invalid lanes do not count as approval.

## Triage

| Finding | Source | Severity | Verified evidence | Action |
| --- | --- | --- | --- | --- |
| Outer budget and canceled queued dispatch | Native fallback; Claude | HIGH | Reproduced through `execute_tools`; a canceled queued provider started after the lock released | Resolved in `00c27dc`; remediation reviewer reproduced bounded timeout and no stale start |
| Disclosure confirmation bypass | Native fallback | HIGH | `auto_for_me`, saved allow, and session auto-approval bypass the intended per-call decision | Resolved in `00c27dc`; line and TUI approval paths retain per-call confirmation |
| Request-supplied workflow profiles bind the global tool | Native fallback | HIGH | Stateful ReAct and Agent Team resolve `profile_inline` tool names from the global registry | Resolved in `00c27dc`; binding and execution require a real `TerminalObserver` |
| Unexpected adapter-load failure exposes exception text | Native fallback; Claude | HIGH | A non-`ImportError` reaches the shared executor's raw exception result | Resolved in `00c27dc`; canary-secret reproduction returns a generic diagnostic |
| Exact opt-in, integration-boundary coverage, and durable claims | Native fallback | MEDIUM | Current aliases and tests do not match the frozen contract | Resolved in `00c27dc`, `29b7438`, and the milestone records |
| Unvalidated adapter status/exit fields and workspace resolution errors | Claude | MEDIUM/LOW | Adapter-owned values can enter generic diagnostics; path resolution catches only `OSError` | Resolved in `00c27dc`; regression coverage added in `29b7438` |
| Provider schema lacks an enum | Native fallback | LOW | Runtime validates providers but the model schema accepts any string | Resolved in `00c27dc` |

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

## Remediation gate

The independent remediation review returned `APPROVE` for
`0ecd539...00c27dc` with zero unresolved CRITICAL or HIGH findings. It
reproduced the real outer budget, canceled queued call, approval-policy,
request-profile, and exception-canary cases. The later `29b7438` and `86393a0`
commits contain regression coverage and documentation only; the reviewed
runtime files are unchanged.

The Claude remediation request timed out and is recorded as an invalid lane,
not an approval. The original Claude review remains a valid source for the
findings it reported.
