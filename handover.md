# Session Handover

## Milestone result

The explicit subscription-controller MVP is implemented, smoke-tested, and
reviewed in the user's FrontierAgent fork. It runs authenticated Claude Code,
Codex CLI, Cursor CLI, or Grok Build subscriptions without requiring API
configuration. The path is one-shot and read-only; ReAct and Agent Team remain
API-backed.

Pull request #2 targets the user's `feat/subscription-agent-adapter` branch and
remains unmerged. Pull request #1 also remains unmerged. The original author's
repository was not modified and has no pull request from this work.

## Resume point

1. Stop at this completed MVP until the user explicitly requests another
   milestone or merge action.
2. If requested, review pull request #2 and merge it into the pull request #1
   feature branch before considering pull request #1 for the user's `main`.
3. Keep `upstream` fetch-only with its push URL set to `DISABLED`.
4. Treat a FrontierAgent-native structured `LLMClient` bridge as a separate
   milestone with its own specification and tests.

## Operational notes

- Fork path: `/home/ma/Research/PhD/research/FrontierAgent`
- Adapter path: `/home/ma/Research/PhD/research/subscription-agent-adapter`
- Feature branch: `feat/subscription-controller`
- Fork remote: `git@github.com:solitude6060/FrontierAgent.git`
- Upstream fetch remote: `git@github.com:ApodexAI/FrontierAgent.git`
- Upstream push URL: `DISABLED`
- Fork pull request #2:
  `https://github.com/solitude6060/FrontierAgent/pull/2`
- MVP evidence: `docs/SUBSCRIPTION_CONTROLLER_MVP_2026-08-29.md`
- Review record: `docs/reviews/2026-08-29-subscription-controller.md`
- Provider smoke artifacts:
  `/home/ma/Research/PhD/research/FrontierAgent-controller-artifacts/smoke`
- Dual-analysis artifacts:
  `/home/ma/Research/PhD/research/FrontierAgent-controller-artifacts/causal-rec-analysis`
- Review artifacts:
  `/home/ma/Research/PhD/research/FrontierAgent-review-artifacts/pr2`

## Usage

```bash
uv --cache-dir .local/uv-cache run frontier-agent \
  "YOUR TASK" \
  --subscription-provider grok \
  --subscription-model grok-4.6 \
  --subscription-timeout 1200 \
  --plan \
  --cwd /absolute/path/to/repository
```

Use provider values `claude`, `codex`, `cursor`, or `grok`. Do not add
`--mode react`; explicitly selecting a subscription provider chooses the direct
controller path.
