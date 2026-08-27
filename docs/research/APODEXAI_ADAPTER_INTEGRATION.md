# ApodexAI Subscription CLI Adapter Integration

Research date: 2026-08-28
Repository baseline: 76ac16b6a88c2bb6ae45095b4896fdfc643519cb, also checked-out upstream/main.

## Direct Answer

Integrate the separately tested local adapter as an opt-in FrontierAgent tool plugin. Call the adapter package's exported `run_provider(...)` function on a dedicated worker executor; that package owns the host-side provider subprocess. Do not register `claude -p`, `codex exec`, Cursor `agent --print`, or Grok Build as an `LLMClient` backend.

Each program is already an agent runtime with its own file and shell tools, permissions, state, and subscription login. FrontierAgent's model boundary accepts OpenAI-style function schemas and must return an LLMResponse or StreamDelta. The loop binds tool schemas to every model call [frontier_agent/core/runtime/loop/_bind.py:132-145] and executes authorized tools [docs/framework.md:23-43]. Treating a nested CLI agent as the model would bypass FrontierAgent's authorization, sandbox, task board, and trajectory contracts.

Phase one should expose one `subscription_agent` tool. It invokes the adapter with an enum-selected provider and a bounded prompt, then returns the normalized final message. Enable it only on interactive TUI surfaces. In Agent Team, bind it to the coordinator so external delegation remains centralized and does not multiply inside FrontierAgent sub-agents.

## Request Type

Implementation reference lookup plus current best-practice research. Sources are checked-out upstream code and official provider CLI documentation current on 2026-08-28.

## Current Integration Map

### LLM contract and configuration resolution

- LLMClient requires async chat(...) -> LLMResponse and stream(...) -> AsyncIterator[StreamDelta]; both accept tool schemas, sampling, headers, and timeout [frontier_agent/core/llm.py:34-71]. StreamDelta carries text, reasoning, tool-call fragments, usage, finish reason, model, and provider attribution [frontier_agent/core/llm.py:22-31].
- Generic configuration loads .env, optionally overlays config.yaml, and lets environment values win [frontier_agent/infra/config.py:19-35] [frontier_agent/infra/config.py:287-325]. Its built-in provider model is HTTP/API oriented (openai, anthropic, qwen, deepseek) [frontier_agent/infra/config.py:123-149], so it should not store subscription CLI login state.
- Agent Team profiles expand environment values and inject api_key/base_url from config/providers.yaml [workflows/agent_team/profile.py:132-178] [workflows/agent_team/profile.py:223-335]. That registry intentionally models API key/base-URL providers [config/providers.yaml:1-20]. Keep the adapter command and non-secret policy values outside it.
- ResourceManager resolves role LLMs and separately filters tool permissions [frontier_agent/core/runtime/resources/manager.py:21-37] [frontier_agent/core/runtime/resources/manager.py:144-180]. This is the existing split that makes the adapter a tool, not a model.

### Workflow client construction

| Workflow | Client construction | Integration implication |
| --- | --- | --- |
| Stateful ReAct | create_react_llm selects a protocol client or OpenAI-compatible client [workflows/stateful_react_agent/profile.py:108-153]. The node loads/caches it, otherwise resolving the role LLM through ResourceManager [workflows/stateful_react_agent/nodes/main_agent.py:342-377]. | No model construction needs changing. agent.agent_tools is explicitly selected and policy-filtered [workflows/stateful_react_agent/nodes/main_agent.py:543-597]. |
| Agent Team | create_swarm_llm builds the profile client and optional API fallback [workflows/agent_team/profile.py:371-492]; the main node loads/caches it or uses agent_team_main [workflows/agent_team/nodes/main_agent.py:226-276]. | No model construction needs changing. Coordinator/sub-agent tool lists resolve independently [workflows/agent_team/nodes/main_agent.py:540-595] [workflows/agent_team/nodes/main_agent.py:1129-1161]. Sub-agent sessions receive their own loop config/model profile [workflows/agent_team/subagent_runtime.py:1090-1166] [workflows/agent_team/subagent_runtime.py:1316-1328]. |

## Category Decision

### Recommended: tool plugin plus the adapter's public Python API

Implement a `plugins/tools` tool that calls the separately tested adapter's exported `run_provider(...)` function on a per-call single-worker `ThreadPoolExecutor`. The adapter already invokes each provider with an argument vector rather than a shell, creates and cleans up the provider process group, parses provider event streams, and returns a `RunResult`. Direct import avoids adding a second wrapper process whose cancellation could leave the adapter's provider child running. The plugin is the FrontierAgent capability; the adapter owns provider-specific invocation and parsing. This matches the repository boundary: tools and sandbox policy belong in `plugins/tools` [docs/framework.md:9-14], builtin tools are explicitly imported and allowlisted [plugins/tools/__init__.py:7-63], and a Python module is not exposed merely by existing [docs/framework.md:68-71].

### Rejected: model backend

A direct LLMClient backend would need to translate arbitrary FrontierAgent conversation history and function schemas into a provider CLI's private agent protocol, then recover provider-agent actions as FrontierAgent tool calls. The stream assembler expects ordered function-call ID/name/argument fragments [frontier_agent/core/runtime/loop/_streaming.py:264-312] [frontier_agent/core/runtime/loop/_streaming.py:358-390]. It intentionally drops unnamed calls because malformed tool history can poison later turns [tests/test_streaming_nameless_tool_calls.py:1-14]. No provider CLI documentation promises that cross-runtime translation.

Making this a fifth WireProtocol also changes a closed literal guard plus both profile factories [frontier_agent/core/runtime/loop/model_profile.py:43-65] [tests/test_profile_literal_validation.py:65-115], without fixing the semantic mismatch.

### Rejected: ordinary bash delegation

Do not expose an arbitrary command or provider flags. In bubblewrap, normal task shell execution hides the rest of $HOME [apodex/sandbox.py:11-17]. Subscription-authenticated CLIs normally need provider-owned login/config state, so putting them in the generic task sandbox either fails or tempts an unsafe home mount. The adapter must instead be a narrow host broker with a fixed policy.

## Minimal Adapter Contract

The installed adapter exports this public function:

```python
run_provider(
    provider: str,
    cwd: Path,
    prompt: str,
    model: str | None = None,
    timeout: float = 300,
) -> RunResult
```

`RunResult` contains `schema_version`, `provider`, `status`, `message`, `session_id`, and `exit_code`. The adapter accepts only `claude`, `codex`, `cursor`, and `grok`; resolves and validates `cwd`; applies unconditional provider-specific read-only flags; discards raw provider diagnostics; and accepts content only after the provider's terminal success event. FrontierAgent returns `message` only for a completed result. Failures expose provider, status, and exit code without copying the adapter's diagnostic text.

## Provider Evidence and Phase-One Policies

| Provider CLI | Official evidence | Adapter policy |
| --- | --- | --- |
| Claude Code | [CLI reference](https://code.claude.com/docs/en/cli-usage) documents -p, text/json/stream-json, tool allow/deny, permission modes, and --add-dir. | Use print mode and an allowlist limited to read-only operations; never use --dangerously-skip-permissions. The adapter owns cwd and allowed directories. |
| Codex | [Developer commands](https://developers.openai.com/codex/cli/reference/) documents stable codex exec as non-interactive with stdout/JSONL output and read-only/workspace-write/danger-full-access sandbox policies. | Use codex exec --json --cd <approved-cwd> --sandbox read-only; reject bypass approvals/sandbox requests. |
| Cursor Agent | [Output format](https://docs.cursor.com/en/cli/reference/output-format) documents final JSON and NDJSON stream-json with a terminal result event. [CLI modes](https://cursor.com/docs/cli/overview) documents --mode ask as read-only and --sandbox. | Use agent --print --output-format json --mode ask --sandbox enabled --workspace <approved-cwd>; do not use --force, because print mode otherwise has write/shell capability. |
| Grok Build | [Overview](https://docs.x.ai/build/overview) documents browser authentication and grok -p/streaming-json headless use. [Modes and Commands](https://docs.x.ai/build/modes-and-commands) documents permission modes and was last updated 2026-08-08. | Use single-turn JSON mode only with restrictive permission/sandbox configuration proven against the installed CLI version. The public overview does not specify a complete headless read-only flag matrix. |

## Async and Streaming Expectations

The tool is one asynchronous operation. A per-call executor prevents the synchronous adapter from blocking FrontierAgent's event loop. Direct Python 3.12 probes on this host found that `asyncio.to_thread` waited in `shutdown_default_executor()` during loop teardown, concurrent executor futures could lose a completion callback, and a custom executor reused across separate test loops could lose a later callback. The integration therefore serializes calls, gives every call its own single-worker executor, and polls the concurrent future from an event-loop timer instead of awaiting an executor callback. The timeout passed to the adapter must be shorter than the active FrontierAgent tool budget so the adapter can perform its own bounded process-group cleanup before the outer loop cancels the tool. Do not surface provider NDJSON as `StreamDelta` in phase one. `StreamDelta` is a model-client protocol whose tool fragments drive the local loop [frontier_agent/core/llm.py:22-71]; a tool result is already one completed value.

Initially allow one adapter process globally. Agent Team's total calls already multiply benchmark concurrency and the spawn limit [workflows/agent_team/README.md:125-127]; without a limiter, one run could exhaust a subscription, CPU, or provider session quota. Cross-provider parallelism is deferred until the host runtime reliably completes multiple simultaneous executor futures.

## Security and CWD Requirements

- Resolve cwd before spawning; it must be a real directory under an approved task workspace/project root. Reject arbitrary paths, relative escapes, symlink escapes, and provider --add-dir equivalents.
- Let the adapter resolve provider executables from its fixed provider map and optional provider-specific executable environment variables. The adapter constructs argument vectors and kills its provider process group on timeout. FrontierAgent must not add arbitrary command or cwd arguments.
- Initial mode is read-only. Reject host writes, provider worktrees, provider-native subagents, and automatic approvals. A later writable design needs a separate approval/rollback model because it bypasses FrontierAgent authorization and /outputs controls [docs/framework.md:73-95].
- Keep OAuth/session files host-local. Do not mount $HOME, copy tokens, or serialize credentials into profiles, traces, tool results, or normalized JSON.
- Add output and elapsed-time caps. The normal shell runner collects both streams under a timeout [apodex/sandbox.py:233-264]; the broker needs equivalent control without inheriting its broad shell interface.

## Required Implementation Changes

1. Add the plugin under `plugins/tools`; register only that tool in the explicit builtin list [plugins/tools/__init__.py:34-63].
2. Require `SUBSCRIPTION_AGENT_ENABLED=1`. Keep provider login and model configuration out of `config/providers.yaml` and LLM fallback chains.
3. Add `subscription_agent` only to the generic coding/research profiles and native ReAct/Agent Team `tui` profiles. Shipped lists are explicit [workflows/stateful_react_agent/profiles/tui.yaml:72-80] [workflows/agent_team/profiles/tui.yaml:93-99]. Keep it out of benchmark/simple profiles and Agent Team `sub_agent_tools`.
4. Give the TUI risk classifier a provider-specific `confirm` message that states the prompt and workspace may be disclosed to an external subscription agent.
5. Document installation/login prerequisites, read-only behavior, provider enablement, errors, timeout/concurrency, and the fact that this is an external-agent tool. Workflow guidance belongs in workflow READMEs [docs/workflows.md:56-78].

## Required Tests

1. Unit tests with a fake `run_provider`: feature flag, provider and prompt validation, runtime-derived cwd, tool-budget timeout cap, completed result, generic failure, missing package, unexpected exception, and global serialization.
2. Registration, TUI disclosure-risk, and interactive-profile scope tests. Preserve the invalid-protocol guards [tests/test_profile_literal_validation.py:1-115] and tool-call stream assembly tests [tests/test_streaming_nameless_tool_calls.py:45-117].
3. Keep provider argv, event-parser, stderr, interrupted-stream, timeout, and process-group coverage in the adapter repository, which owns those behaviors.
4. Manual operator smoke test: one read-only prompt per authenticated provider, verify cwd, confirm no changed files, and retain only normalized output. This is not a continuous-integration test.

## Upstream Update Risk

The checked-out branch and upstream/main are both 76ac16b6a88c2bb6ae45095b4896fdfc643519cb (2026-08-27), so this survey has no unmerged upstream delta at its baseline. The recommended path has moderate but localized conflict risk in plugins/tools/__init__.py and workflow profile allowlists. Avoiding LLMClient, WireProtocol, protocol_client.py, and both workflow model factories keeps it away from the higher-churn model/streaming compatibility seam. Upstream baseline: [ApodexAI/FrontierAgent@76ac16b](https://github.com/ApodexAI/FrontierAgent/tree/76ac16b6a88c2bb6ae45095b4896fdfc643519cb).

## Explicit Non-Goals

- Replacing FrontierAgent's primary OpenAI/Anthropic/Responses model client with a subscription CLI.
- Translating provider-agent internal tool calls into FrontierAgent function calls, task-board events, approvals, or trajectories.
- Enabling host writes, provider worktrees, provider subagents, automatic approvals, arbitrary flags/executables, or arbitrary cwd paths.
- Shipping, copying, or logging API keys, OAuth tokens, session cookies, or provider home directories.
- Claiming a portable token-usage or streaming schema across providers.

## Caveats / Unresolved Ambiguity

1. Grok Build's official overview confirms headless JSON/streaming, but does not publish a complete version-pinned restrictive headless permission/sandbox matrix. Do not enable its preset until the installed version passes adapter contract tests.
2. Provider CLIs evolve independently. Pin supported CLI version ranges and fail closed on an unknown major version or incompatible output event.
3. Transparent multi-turn function calling is a separate architecture decision requiring an ADR and an agent-to-agent protocol; it is outside this integration.

## Reusable Takeaway

Use subscription CLI agents as a constrained, opt-in external-agent tool. Keep FrontierAgent's own `LLMClient` and sandboxed tool loop authoritative; call the separately tested adapter package only behind a fixed provider set, read-only policy, runtime-derived cwd, strict timeout, global concurrency limit, explicit disclosure confirmation, and interactive profile allowlist.
