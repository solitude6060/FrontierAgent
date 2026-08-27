# Subscription Agent Integration Plan

Date: 2026-08-28
Branch: `feat/subscription-agent-adapter`
Target repository: `solitude6060/FrontierAgent`

## Isolation invariant

All commits and pull requests target the user's fork. The `upstream` remote is
fetch-only and has its push URL set to `DISABLED`. No pull request will target
`ApodexAI/FrontierAgent` in this track.

## Pull request scope

### 1. Contract and decision record

- Record the one-shot adapter boundary and why it is a tool rather than an
  `LLMClient`.
- Define explicit enablement, workspace derivation, disclosure confirmation,
  and unattended-profile exclusions.
- Exit criterion: specification and ADR identify the exact public adapter API
  and security invariants.

### 2. Red tests

- Add tool behavior tests for input validation, workspace selection, adapter
  invocation, timeout handling, and generic failures.
- Add registry, TUI risk, and profile-scope tests.
- Exit criterion: new behavior tests fail for missing implementation rather
  than import or fixture errors.

### 3. Minimal implementation

- Add `plugins.tools.subscription_agent`.
- Register the tool globally and bind it only to the declared TUI profiles.
- Add explicit disclosure-oriented risk text.
- Exit criterion: new tests pass and no provider output reaches failure text or
  logs.

### 4. Verification and delivery

- Run focused tests, the relevant existing suites, formatting, static checks,
  and diff hygiene.
- Run a fake-adapter integration test, then an authenticated read-only smoke
  test when the local login is available.
- Run independent multi-model review and remediate verified findings.
- Update `status.md`, `tracker.md`, and `handover.md`.
- Push only to `origin` and open a pull request against the fork's `main`
  branch. Do not merge without explicit user approval.

## Stop conditions

- Stop before provider execution if the feature flag is disabled, no verified
  local workspace exists, or the adapter package is unavailable.
- Stop delivery if any CRITICAL or HIGH review finding remains unresolved.
- Stop before any write to the upstream repository or pull request targeting
  the upstream repository.
