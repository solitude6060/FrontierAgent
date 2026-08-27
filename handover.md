# Session Handover

## Current objective

Integrate the existing read-only subscription agent adapter into the user's
FrontierAgent fork without modifying or opening a pull request against the
original author's repository.

## Resume point

1. Complete and verify the extension-point research note.
2. Add failing tests for the `subscription_agent` tool, registry exposure,
   profile scope, and TUI disclosure classification.
3. Implement the smallest code needed to make those tests pass.

## Operational notes

- Fork path: `/home/ma/Research/PhD/research/FrontierAgent`
- Adapter path: `/home/ma/Research/PhD/research/subscription-agent-adapter`
- Feature branch: `feat/subscription-agent-adapter`
- Fork remote: `git@github.com:solitude6060/FrontierAgent.git`
- Upstream fetch remote: `git@github.com:ApodexAI/FrontierAgent.git`
- Upstream push URL: `DISABLED`
- Delivery target: a pull request in `solitude6060/FrontierAgent` only
