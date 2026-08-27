# Subscription Agent Integration Specification

Status: Initial integration milestone

## Purpose

Allow an interactive FrontierAgent run to delegate one read-only task to an
installed, subscription-authenticated Claude Code, Codex CLI, Cursor CLI, or
Grok Build process through the separate `subscription-agent-adapter` package.
Provider credentials remain owned by the provider CLI and are not copied into
FrontierAgent configuration.

## Integration boundary

The adapter is exposed as a FrontierAgent tool named `subscription_agent`.
It is not an `LLMClient` implementation. The one-shot adapter returns final
text and does not emit the streaming deltas or FrontierAgent tool calls required
by `LLMClient`. FrontierAgent therefore retains its configured primary model for
workflow control and uses the subscription provider as a bounded delegate.

The integration imports the adapter's public `run_provider` function. The
adapter remains a separate package so its provider command contract and live
read-only probes are maintained in one place.

Provider calls run one at a time. Each call owns a single-worker executor rather
than using the event loop's default executor. On this project's Python 3.12
runtime, a completed `asyncio.to_thread()` call can leave
`shutdown_default_executor()` waiting during loop teardown. Reusing one custom
executor across separate test event loops can also lose a completion callback.
The tool submits to a per-call executor and polls its concurrent future from an
event-loop timer instead of depending on executor completion callbacks. This
avoids both runtime failures and keeps the synchronous adapter off the event
loop.

## Tool contract

```text
subscription_agent(provider, prompt, model="", timeout=300) -> str
```

- `provider` must be `claude`, `codex`, `cursor`, or `grok`.
- `prompt` must contain a non-empty task and is never written to logs.
- `model` is optional and is passed to the selected provider by the adapter.
- `timeout` is finite, positive, and capped by the active FrontierAgent tool
  budget.
- The workspace comes from FrontierAgent's execution context. The model cannot
  provide or override it.
- A completed adapter result returns only its normalized final message.
- Adapter import, validation, timeout, and provider failures return generic
  tool diagnostics without provider stdout, stderr, or credentials.

## Security requirements

1. `SUBSCRIPTION_AGENT_ENABLED=1` is required before any provider process can
   start.
2. The TUI classifies every call as `confirm` because the provider may receive
   the task prompt and read workspace files.
3. The tool is present only in interactive TUI profiles for the initial
   milestone. Benchmark and unattended profiles do not receive it.
4. The adapter's unconditional read-only provider flags remain the local-write
   boundary.
5. FrontierAgent supplies a verified local workspace directory. Remote
   sandboxes without a local workspace are rejected.
6. Logs contain provider, status, and timing metadata, but no prompt, result,
   raw stdout, or raw stderr.

## Installation and enablement

The adapter package must be installed in the same Python environment as
FrontierAgent. A sibling checkout can be installed with:

```bash
uv pip install -e ../subscription-agent-adapter
export SUBSCRIPTION_AGENT_ENABLED=1
```

Each selected provider CLI must already be installed and authenticated through
its supported subscription login.

## Initial profile scope

- Generic `coding` and `research` TUI profiles.
- Native Stateful ReAct `tui` profile.
- Native Agent Team `tui` coordinator profile.

Agent Team sub-agents do not receive the tool in this milestone. The
coordinator owns external delegation and remains the single point where the
interactive approval observer can present the disclosure decision.

## Deferred scope

- Replacing the primary `LLMClient` with a subscription CLI.
- Provider streaming and persistent ACP sessions.
- Write-capable provider delegation.
- Benchmark, server, SDK, or unattended workflow exposure.
- Bundling or publishing the private adapter package from this fork.

## Acceptance criteria

1. Registry and profile tests prove the tool is available only on the declared
   interactive surfaces.
2. Risk tests prove calls require confirmation and are not classified as local
   read-only operations.
3. Unit tests cover disabled mode, missing adapter, invalid input, workspace
   derivation, timeout capping, completed results, and generic failures.
4. Existing project tests remain green.
5. A local fake-adapter integration test completes without a provider login.
6. At least one authenticated provider completes a read-only smoke call from
  the fork when external connectivity is available.
