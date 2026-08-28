# Subscription Controller Review Fix Log

Date: 2026-08-29
Pull request: `solitude6060/FrontierAgent#2`
Base: `origin/feat/subscription-agent-adapter`

## Remediation history

| Finding | Red evidence | Green evidence | Files |
| --- | --- | --- | --- |
| Explicit `react` and explicit default timeout were ambiguous | `8810ccc` | `c66030c` | `apodex/tests/test_subscription_controller.py`, `apodex/cli.py` |
| Bare provider resume, consent documentation, and explicit empty mode were incorrect | `6299f11` | `85e8adc` | Controller tests, CLI, specification, ADR |
| Orphan subscription options could return through bare resume | `251f8db` | `264a1f5` | Controller tests and CLI validation ordering |
| Canonical records described only pull request #1 | Independent reviewer finding | Final documentation commit | `status.md`, `tracker.md`, `handover.md` |

Each code finding had a regression test that failed for the intended assertion
before the minimal implementation change. The final combined suite completed
with 87 passing tests under `uv`; Ruff, Pyright, and `git diff --check` passed.

## Deferred low-severity follow-ups

- Align timeout status vocabulary between the controller and tool paths.
- Share adapter loading and calling logic between both paths.
- Avoid loading unrelated `.env` credentials before direct dispatch.
- Verify interrupt cleanup for long-running provider subprocesses.
- Clarify `--plan` help text for the permanently read-only direct path.
- Provide actionable output when the adapter package is missing.
- Add a regression case for a completed adapter result with an empty message.
- Avoid changing the process working directory before rejected direct-path
  invocations when called in-process.

These items do not alter the verified exit codes, read-only provider commands,
API fail-closed behavior, or workspace-integrity evidence for this milestone.

## Final result

All CRITICAL, HIGH, and MEDIUM findings are resolved. The independent final
verdict is `APPROVE`.
