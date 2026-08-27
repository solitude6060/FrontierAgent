# Subscription Agent MVP Fix Log

Date: 2026-08-28
Review: `docs/reviews/2026-08-28-subscription-agent-mvp.md`
Status: Complete

## Triage

| Finding | Severity | Risk | This pull request | Reason |
| --- | --- | --- | --- | --- |
| Outer budget and stale queued dispatch | HIGH | External work can continue after the caller returns | Yes | Required for bounded execution and disclosure control |
| Disclosure confirmation bypass | HIGH | External disclosure can occur without a per-call decision | Yes | Required by the MVP contract |
| SDK and request-profile binding | HIGH | Unattended callers can bind the subscription tool | Yes | Required by the MVP scope |
| Adapter-load exception disclosure | HIGH | Exception text can expose configuration or credential data | Yes | Required by the failure-privacy contract |
| Exact opt-in and missing boundary tests | MEDIUM | Enablement and verification differ from the documented contract | Yes | Small corrections on the same security boundary |
| Durable evidence overstates the current result | MEDIUM | Project records can authorize an unsafe milestone | Yes | Update after remediation verification |
| Provider schema enum | LOW | Invalid provider calls consume a turn and approval attention | Yes | Small schema correction |

## Remediation record

| Finding | Failing test or reproduction | Fix | Files |
| --- | --- | --- | --- |
| Outer budget and stale queued dispatch | `execute_tools(timeout=10)` passed `300` seconds; canceled queued call started after lock release | Added the tool to the real budget-aware set, deducted queue time, and checked a cancellation event under the process lock | `frontier_agent/core/runtime/loop/tool_exec.py`; `plugins/tools/subscription_agent.py` |
| Disclosure confirmation bypass | `auto_for_me`, saved allow, and line/TUI session auto-approval returned safe or approved | Preserved `confirm` before generic allow policies and exempted this tool from session auto-approval | `apodex/agent_tools.py`; `apodex/observers.py`; `apodex/tui/sink.py` |
| SDK and request-profile binding | Inline Stateful ReAct and Agent Team profiles resolved the global tool | Required a real `TerminalObserver` at workflow binding and tool execution; sub-agents remain excluded | `apodex/task_runner.py`; both workflow `nodes/main_agent.py` files; `plugins/tools/subscription_agent.py` |
| Adapter-load exception disclosure | `RuntimeError("access_token=IMPORT_SECRET")` entered the shared tool result | Caught all adapter-load exceptions and logged only the exception type | `plugins/tools/subscription_agent.py` |
| Exact opt-in and provider schema | Truthy aliases enabled the tool; provider schema accepted any string | Required the exact value `1` and supplied a four-provider enum | `plugins/tools/subscription_agent.py` |
| Generic diagnostics | Adapter-owned status and exit fields could contain arbitrary text | Allowlisted status values and integer exit codes; widened workspace resolution guards | `plugins/tools/subscription_agent.py` |

## Verification

- Red commit `0ecd539`: 13 failed and 13 passed for the intended boundary
  assertions.
- Green commit `00c27dc`: 49 focused/profile/resolver tests passed; Ruff passed;
  Pyright reported zero errors and zero warnings.
- Final regression set: 52 passed through the project uv environment.
- Independent remediation review: `APPROVE`; zero unresolved CRITICAL or HIGH
  findings.
