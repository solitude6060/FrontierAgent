# ADR 0003: Use a direct full-agent path for subscription controllers

Date: 2026-08-29
Status: Accepted for the subscription controller milestone

## Context

ADR 0001 integrated subscription CLIs as a bounded FrontierAgent tool while
retaining an API-backed primary `LLMClient`. A real invocation showed that this
does not satisfy an API-free `frontier-agent` run: API preflight correctly stops
the process before the delegation tool can be selected.

The adapter returns one final message from a provider-native agent. It does not
return the streaming deltas or structured tool calls required to participate as
one turn inside FrontierAgent's ReAct loop.

## Decision

Add an explicit, one-shot subscription controller path to the terminal command.
When the operator selects a subscription provider, dispatch the complete task
through the adapter before API preflight or workspace runtime initialization.
The provider-native agent owns read-only investigation and returns the final
answer. Existing API-backed ReAct and Agent Team execution remains unchanged.

The direct path requires a task argument, prints the normalized final message,
maps adapter failures to process exit codes, and supports a dedicated read-only
planning instruction. Provider/model selection is explicit and never inferred
from missing API configuration. The operator's explicit
`--subscription-provider` selection is the disclosure-consent gate for this
direct path; the model-initiated tool's `SUBSCRIPTION_AGENT_ENABLED` gate does
not apply.

## Consequences

- Subscription-only runs require no API key.
- The analyzed workspace does not receive FrontierAgent runtime state.
- Provider-native read/search capabilities perform the investigation.
- FrontierAgent TUI sessions, internal ReAct tools, Agent Team, streaming,
  steering, resume, usage accounting, and write approval are unavailable on
  this one-shot path.
- The adapter's read-only process contract remains the filesystem boundary.

## Rejected alternatives

### Disable API preflight for the existing ReAct workflow

Rejected because the workflow would still attempt to construct and call an
API-backed controller. This hides the first error without supplying the missing
runtime capability.

### Translate provider prose into synthetic FrontierAgent tool calls

Rejected because not every provider offers the same enforceable output schema,
and prompt-only JSON would create a fragile second protocol. The external CLIs
already implement their own agent loop and read-only tools.

### Infer a subscription provider when API configuration is missing

Rejected because provider selection affects external disclosure, model choice,
cost, and authentication. The operator must select it explicitly.
