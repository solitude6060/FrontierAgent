# ADR 0001: Integrate subscription agents as a delegation tool

Date: 2026-08-28
Status: Accepted for the initial milestone

## Context

FrontierAgent's `LLMClient` protocol supports multi-turn chat, streaming deltas,
and model-emitted tool calls. The existing `subscription-agent-adapter` exposes
a one-shot `run_provider` operation that returns one normalized final message.
Its provider processes can inspect a supplied workspace under provider-specific
read-only controls.

## Decision

Expose the adapter through an opt-in `subscription_agent` tool. Keep the
configured FrontierAgent model as the workflow controller. Bind the tool only
to interactive TUI profiles, derive its workspace from runtime context, and
require the existing TUI confirmation gate before external delegation.

The integration imports the adapter package instead of copying its provider
command builders into this repository.

Provider calls use a per-call single-worker `ThreadPoolExecutor`, with one
in-flight subscription call per event loop. A direct Python 3.12 probe showed that
`asyncio.to_thread(lambda: "ok")` completed its function but waited in
`shutdown_default_executor()` during loop teardown in this environment. The
per-call executor preserves asynchronous FrontierAgent execution without that
default-executor lifecycle dependency.

A second probe submitted two executor futures concurrently. Both workers
returned to the executor queue, but the event loop did not receive every
completion callback. A third probe found that reusing one custom executor
across pytest's separate event loops can lose a later callback. Event-loop
scoped serialization plus a fresh single-worker executor per call prevents
worker reuse. The event loop polls the concurrent future instead of awaiting an
executor completion callback. A process-wide thread lock retains serialization
when an outer cancellation leaves the adapter finishing its bounded cleanup.
Cross-provider concurrency is deferred.

## Consequences

- Existing ReAct and Agent Team tool orchestration remains unchanged.
- Subscription CLIs can contribute bounded read-only analyses but cannot serve
  as the initial milestone's primary FrontierAgent model.
- The adapter must be installed separately in the FrontierAgent environment.
- The operator sees a disclosure confirmation before every call. ADR 0002
  defines why generic approval policies cannot authorize this disclosure.
- Unattended benchmarks and SDK workflows do not gain this external execution
  surface.

## Rejected alternatives

### Implement `LLMClient` over one-shot CLI output

Rejected because final text cannot reliably represent streaming deltas and
structured FrontierAgent tool calls. Prompt conventions that ask a provider to
print synthetic tool-call JSON would create a second, fragile protocol.

### Copy the adapter implementation into FrontierAgent

Rejected because provider command flags, output parsers, and read-only probes
would then have two maintenance locations.

### Register the tool in every workflow profile

Rejected because benchmark and unattended runs have no interactive disclosure
decision and should not silently gain access to subscription-authenticated
external providers.
