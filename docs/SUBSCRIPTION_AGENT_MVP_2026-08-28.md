# Subscription Agent MVP Verification

Date: 2026-08-28
Branch: `feat/subscription-agent-adapter`

## Verified scope

- FrontierAgent registers `subscription_agent` as an opt-in tool.
- Interactive coding, research, Stateful ReAct, and Agent Team coordinator
  profiles expose the tool.
- Benchmark, simple, and Agent Team sub-agent profiles do not expose it.
  Request-supplied SDK profiles cannot bind or execute it without an actual
  `TerminalObserver`.
- The TUI classifies each call as `confirm` and identifies the selected
  provider. Generic approval policies cannot bypass this decision.
- FrontierAgent derives the workspace from runtime state and does not accept a
  workspace argument from the model.
- The separately maintained adapter owns provider flags, process groups,
  read-only enforcement, terminal-event parsing, and diagnostic removal.

## uv environment

The fork uses the project-local `.venv` managed by uv. The adapter was installed
as an editable sibling package with:

```bash
uv --cache-dir .local/uv-cache pip install \
  --python .venv/bin/python -e ../subscription-agent-adapter
```

Runtime import verification resolved
`subscription_agent_adapter.__file__` to
`/home/ma/Research/PhD/research/subscription-agent-adapter/subscription_agent_adapter/__init__.py`.

## Automated evidence

| Check | Result |
| --- | --- |
| Focused remediation, registry, profile, and resolver suite | 52 passed |
| Ruff on changed Python and test files | Passed |
| Pyright on `plugins/tools/subscription_agent.py` | 0 errors, 0 warnings |
| Fake-provider end-to-end path | Returned `FAKE_ADAPTER_READY` through the installed adapter |

Commands:

```bash
uv --cache-dir .local/uv-cache run --extra dev pytest -q \
  tests/test_subscription_agent_tool.py tests/test_tool_registry.py \
  apodex/tests/test_profiles.py tests/test_benchmark_sandbox_profiles.py
uv --cache-dir .local/uv-cache run --extra dev ruff check \
  plugins/tools/subscription_agent.py plugins/tools/__init__.py \
  apodex/agent_tools.py tests/test_subscription_agent_tool.py \
  tests/test_tool_registry.py
uv --cache-dir .local/uv-cache run --extra dev pyright \
  plugins/tools/subscription_agent.py
```

## Authenticated live evidence

The live call used the new FrontierAgent tool, the uv environment, the installed
adapter, and the authenticated Codex CLI. The isolated workspace contained one
file, `marker.txt`, with this content:

```text
FRONTIER_SUBSCRIPTION_READY
```

The provider was instructed to read that file without modifying any file and
return its single line. The tool returned:

```text
FRONTIER_SUBSCRIPTION_READY
```

Post-run inspection found one 28-byte file and no additional files. The marker
SHA-256 was
`293c5fe4aae77d5a7eb8d36a13a535239cec91adeff2cd65aa87f06c0a0794d5`.
The probe disclosed only this public marker. A prior attempt to use the fork's
`pyproject.toml` was rejected before provider execution because that payload was
not required for the milestone.

## Known verification gap

`apodex/tests/test_smoke.py::test_end_to_end_read_create_edit` does not complete
on this host's uv Python 3.12 runtime. Its stack waits in the baseline
`asyncio.to_thread()` default executor teardown and does not enter
`plugins/tools/subscription_agent.py`. The focused suite probes the same runtime
failure mode and verifies the new tool's callback-independent worker polling.
This MVP does not change the unrelated baseline test path.

## Milestone boundary

This MVP excludes primary `LLMClient` replacement, ACP sessions, streaming,
write-capable delegates, cross-provider concurrency, unattended profiles, and
main-branch merge. Those items require separate milestones.

## Review gate

Independent remediation review approved runtime commit `00c27dc` with zero
unresolved CRITICAL or HIGH findings. The review reproduced outer-budget
capping, canceled queued dispatch, mandatory disclosure confirmation,
request-profile exclusion, and adapter-load exception privacy. The pull request
remains open in the user's fork and is not merged.
