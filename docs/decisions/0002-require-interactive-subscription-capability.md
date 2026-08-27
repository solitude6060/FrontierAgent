# ADR 0002: Require an interactive capability for subscription delegation

Date: 2026-08-28
Status: Accepted

## Context

ADR 0001 selected a tool integration and relied on the existing TUI approval
path. Independent review demonstrated that generic approval settings could
downgrade the disclosure decision and that request-supplied workflow profiles
could resolve the globally registered tool without a TUI observer.

The security boundary is the presence of a real interactive approval observer,
not a profile name. Profile names and inline tool lists are request data.

## Decision

`subscription_agent` requires a `TerminalObserver` in the runtime execution
scope. Generic terminal runs forward their observer into that scope. Stateful
ReAct and Agent Team resolvers require the same observer before binding the
tool, and Agent Team sub-agents remain excluded.

Every `subscription_agent` call remains `confirm` after saved-rule and
trusted-runtime assessment. Line and TUI approvers ignore session
auto-approval for this tool. A deny rule still blocks the call.

## Consequences

- Named and inline SDK profiles cannot enable provider execution without an
  interactive observer.
- Generic auto-approval remains available for local tools but does not approve
  external prompt and workspace disclosure.
- New interactive runtimes must forward their real `TerminalObserver` through
  execution metadata before they can expose this tool.

## Rejected alternatives

### Trust the profile name

Rejected because profile names and inline profile content are request-supplied
SDK inputs.

### Remove the tool from the global registry

Rejected because native TUI workflows resolve their declared tools through the
shared registry. Runtime capability checks preserve that integration while
denying unattended resolution and execution.
