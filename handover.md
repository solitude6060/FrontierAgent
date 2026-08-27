# Session Handover

## Current objective

Integrate the existing read-only subscription agent adapter into the user's
FrontierAgent fork without modifying or opening a pull request against the
original author's repository.

## Resume point

1. Run independent review against the frozen MVP target and verify every
   finding against source.
2. Remediate any verified CRITICAL or HIGH finding with a regression test.
3. Update the review/fix log, push only to `origin`, and open a pull request
   against `solitude6060/FrontierAgent:main`.

## Operational notes

- Fork path: `/home/ma/Research/PhD/research/FrontierAgent`
- Adapter path: `/home/ma/Research/PhD/research/subscription-agent-adapter`
- Feature branch: `feat/subscription-agent-adapter`
- Fork remote: `git@github.com:solitude6060/FrontierAgent.git`
- Upstream fetch remote: `git@github.com:ApodexAI/FrontierAgent.git`
- Upstream push URL: `DISABLED`
- Delivery target: a pull request in `solitude6060/FrontierAgent` only
- MVP evidence: `docs/SUBSCRIPTION_AGENT_MVP_2026-08-28.md`
- uv adapter install: `uv pip install --python .venv/bin/python -e
  ../subscription-agent-adapter`
- Known baseline gap: `apodex/tests/test_smoke.py::test_end_to_end_read_create_edit`
  waits in existing `asyncio.to_thread()` teardown on this host
