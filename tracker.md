# Task Tracker

| Work item | Status | Evidence |
| --- | --- | --- |
| Fork and isolate upstream | Completed | `origin` is the user fork; upstream push URL is `DISABLED` |
| Deliver interactive subscription tool | Completed | Pull request #1; `docs/SUBSCRIPTION_AGENT_MVP_2026-08-28.md` |
| Define direct-controller boundary | Completed | `docs/plans/2026-08-29-subscription-controller.md`; ADR 0003 |
| Add direct-controller Red tests | Completed | Commits `58dc610`, `8810ccc`, `6299f11`, `251f8db` |
| Implement and remediate direct controller | Completed | Commits `2ec70bd`, `c66030c`, `85e8adc`, `264a1f5` |
| Run automated verification under uv | Completed | 87 tests passed; Ruff and Pyright clean; diff check passed |
| Smoke Claude Code | Completed | `FrontierAgent-controller-artifacts/smoke/claude_escalated.out` |
| Smoke Codex CLI with `gpt-5.6-sol` | Completed | `FrontierAgent-controller-artifacts/smoke/codex.out` |
| Smoke Cursor CLI with Grok 4.6 | Completed | `FrontierAgent-controller-artifacts/smoke/cursor.out` |
| Smoke Grok Build with `grok-4.6` | Completed | `FrontierAgent-controller-artifacts/smoke/grok.out` |
| Analyze causal-rec project with Grok Build and Codex | Completed | `FrontierAgent-controller-artifacts/causal-rec-analysis/` |
| Compare analysis results | Completed | `FrontierAgent-controller-artifacts/causal-rec-analysis/comparison.md` |
| Complete independent review and remediation | Completed | `docs/reviews/2026-08-29-subscription-controller.md` and fix log |
| Open fork-only direct-controller pull request | Completed | `solitude6060/FrontierAgent#2`; remains unmerged |
| Merge pull requests | Deferred | Requires a separate explicit user instruction |
| Add a structured `LLMClient` bridge | Deferred | Outside the one-shot read-only MVP boundary |
