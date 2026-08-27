from __future__ import annotations

import asyncio
import importlib
import stat
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest


def _module() -> Any:
    try:
        return importlib.import_module("plugins.tools.subscription_agent")
    except ModuleNotFoundError as exc:
        pytest.fail(
            "subscription_agent tool is not implemented",
            pytrace=False,
        )
        raise AssertionError from exc


def _authorize_runtime(module: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        module,
        "_runtime_allows_subscription_agent",
        lambda: True,
        raising=False,
    )


@pytest.mark.asyncio
async def test_subscription_agent_is_disabled_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.delenv("SUBSCRIPTION_AGENT_ENABLED", raising=False)
    monkeypatch.setattr(
        module,
        "_load_run_provider",
        lambda: pytest.fail("disabled tool must not load the adapter"),
    )

    result = await module.subscription_agent.ainvoke({
        "provider": "codex",
        "prompt": "inspect the repository",
    })

    assert result == (
        "subscription_agent is disabled; set "
        "SUBSCRIPTION_AGENT_ENABLED=1 to enable external delegation"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("provider", ["", "openai", "Claude"])
async def test_subscription_agent_rejects_unknown_provider(
    provider: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")

    result = await module.subscription_agent.ainvoke({
        "provider": provider,
        "prompt": "inspect the repository",
    })

    assert result == (
        "subscription_agent rejected the request: provider must be one of "
        "claude, codex, cursor, grok"
    )


@pytest.mark.asyncio
async def test_subscription_agent_rejects_empty_prompt_and_invalid_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")

    empty = await module.subscription_agent.ainvoke({
        "provider": "codex",
        "prompt": "  ",
    })
    invalid_timeout = await module.subscription_agent.ainvoke({
        "provider": "codex",
        "prompt": "inspect",
        "timeout": 0,
    })

    assert empty == "subscription_agent rejected the request: prompt must not be empty"
    assert invalid_timeout == (
        "subscription_agent rejected the request: timeout must be finite and positive"
    )


@pytest.mark.asyncio
async def test_subscription_agent_requires_a_local_runtime_workspace(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
    _authorize_runtime(module, monkeypatch)
    monkeypatch.setattr(module, "_workspace_root", lambda: None)

    result = await module.subscription_agent.ainvoke({
        "provider": "claude",
        "prompt": "inspect",
    })

    assert result == "subscription_agent unavailable: no verified local workspace"


@pytest.mark.asyncio
async def test_subscription_agent_invokes_public_adapter_api(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
    _authorize_runtime(module, monkeypatch)
    monkeypatch.setattr(module, "_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(module, "get_current_tool_budget", lambda: 120.0)
    captured: dict[str, Any] = {}

    def fake_run_provider(
        provider: str,
        cwd: Path,
        prompt: str,
        model: str | None,
        timeout: float,
    ) -> Any:
        captured.update({
            "provider": provider,
            "cwd": cwd,
            "prompt": prompt,
            "model": model,
            "timeout": timeout,
        })
        return SimpleNamespace(
            status="completed",
            message="adapter result",
            exit_code=0,
        )

    monkeypatch.setattr(module, "_load_run_provider", lambda: fake_run_provider)

    result = await module.subscription_agent.ainvoke({
        "provider": "cursor",
        "prompt": "inspect the repository",
        "model": "cursor-grok-4.6-high",
        "timeout": 300,
    })

    assert result == "adapter result"
    timeout_received = captured.pop("timeout")
    assert captured == {
        "provider": "cursor",
        "cwd": tmp_path.resolve(),
        "prompt": "inspect the repository",
        "model": "cursor-grok-4.6-high",
    }
    assert timeout_received == pytest.approx(114.0, abs=0.05)


@pytest.mark.asyncio
async def test_subscription_agent_returns_generic_failures_without_adapter_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
    _authorize_runtime(module, monkeypatch)
    monkeypatch.setattr(module, "_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(module, "get_current_tool_budget", lambda: None)

    def failed_provider(*args: Any, **kwargs: Any) -> Any:
        return SimpleNamespace(
            status="failed",
            message="access_token=provider-secret",
            exit_code=1,
        )

    monkeypatch.setattr(module, "_load_run_provider", lambda: failed_provider)
    result = await module.subscription_agent.ainvoke({
        "provider": "grok",
        "prompt": "inspect",
    })

    assert result == "subscription_agent failed: provider=grok status=failed exit_code=1"
    assert "provider-secret" not in result


@pytest.mark.asyncio
async def test_subscription_agent_normalizes_untrusted_result_metadata(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
    _authorize_runtime(module, monkeypatch)
    monkeypatch.setattr(module, "_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(module, "get_current_tool_budget", lambda: None)
    monkeypatch.setattr(
        module,
        "_load_run_provider",
        lambda: lambda *args: SimpleNamespace(
            status="access_token=STATUS_SECRET",
            message="provider-secret",
            exit_code="cookie=EXIT_SECRET",
        ),
    )

    result = await module.subscription_agent.ainvoke({
        "provider": "grok",
        "prompt": "inspect",
    })

    assert result == (
        "subscription_agent failed: provider=grok status=unknown exit_code=unknown"
    )
    assert "SECRET" not in result


def test_workspace_resolution_failure_is_generic(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setattr(
        module,
        "current_local_workspace",
        lambda: "~frontier-agent-user-that-does-not-exist/workspace",
    )

    assert module._workspace_root() is None


@pytest.mark.asyncio
async def test_subscription_agent_handles_missing_adapter_without_import_details(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
    _authorize_runtime(module, monkeypatch)
    monkeypatch.setattr(module, "_workspace_root", lambda: tmp_path)

    def missing_adapter() -> Any:
        raise ImportError("private-path-or-package-detail")

    monkeypatch.setattr(module, "_load_run_provider", missing_adapter)
    result = await module.subscription_agent.ainvoke({
        "provider": "codex",
        "prompt": "inspect",
    })

    assert result == (
        "subscription_agent unavailable: install subscription-agent-adapter "
        "in the FrontierAgent environment"
    )
    assert "private-path" not in result


@pytest.mark.asyncio
async def test_subscription_agent_serializes_calls_globally(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
    _authorize_runtime(module, monkeypatch)
    monkeypatch.setattr(module, "_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(module, "get_current_tool_budget", lambda: None)
    state_lock = threading.Lock()
    active = 0
    max_active = 0

    def slow_provider(*args: Any, **kwargs: Any) -> Any:
        nonlocal active, max_active
        with state_lock:
            active += 1
            max_active = max(max_active, active)
        time.sleep(0.03)
        with state_lock:
            active -= 1
        return SimpleNamespace(status="completed", message="done", exit_code=0)

    monkeypatch.setattr(module, "_load_run_provider", lambda: slow_provider)
    first, second = await asyncio.gather(
        module.subscription_agent.ainvoke({"provider": "codex", "prompt": "one"}),
        module.subscription_agent.ainvoke({"provider": "codex", "prompt": "two"}),
    )

    assert (first, second) == ("done", "done")
    assert max_active == 1


@pytest.mark.asyncio
async def test_installed_adapter_runs_a_fake_provider_end_to_end(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pytest.importorskip("subscription_agent_adapter")
    module = _module()
    provider = tmp_path / "fake_claude.py"
    provider.write_text(
        "#!/usr/bin/env python3\n"
        "import json\n"
        "print(json.dumps({\"type\": \"result\", \"subtype\": \"success\", "
        "\"is_error\": False, \"result\": \"FAKE_ADAPTER_READY\"}))\n",
        encoding="utf-8",
    )
    provider.chmod(provider.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
    _authorize_runtime(module, monkeypatch)
    monkeypatch.setenv("SUBSCRIPTION_AGENT_CLAUDE_BIN", str(provider))
    monkeypatch.setattr(module, "_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(module, "get_current_tool_budget", lambda: 30.0)

    result = await module.subscription_agent.ainvoke({
        "provider": "claude",
        "prompt": "return the integration marker",
        "timeout": 10,
    })

    assert result == "FAKE_ADAPTER_READY"


def test_subscription_agent_requires_external_disclosure_confirmation() -> None:
    from apodex.agent_tools import RISK_CONFIRM, assess_tool_risk

    risk = assess_tool_risk(
        "subscription_agent",
        {"provider": "claude", "prompt": "inspect"},
        "/workspace",
    )

    assert risk.level == RISK_CONFIRM
    assert risk.target == "claude"
    assert "external subscription agent" in risk.reason


@pytest.mark.parametrize("value", ["true", "yes", "on", "TRUE"])
@pytest.mark.asyncio
async def test_subscription_agent_requires_exact_opt_in(
    value: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", value)
    monkeypatch.setattr(
        module,
        "_load_run_provider",
        lambda: pytest.fail("non-exact opt-in must not load the adapter"),
    )

    result = await module.subscription_agent.ainvoke({
        "provider": "codex",
        "prompt": "inspect",
    })

    assert "is disabled" in result


@pytest.mark.asyncio
async def test_subscription_agent_requires_an_interactive_runtime_capability(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
    monkeypatch.setattr(module, "_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(
        module,
        "_load_run_provider",
        lambda: pytest.fail("unattended runtime must not load the adapter"),
    )

    result = await module.subscription_agent.ainvoke({
        "provider": "codex",
        "prompt": "inspect",
    })

    assert result == (
        "subscription_agent unavailable: interactive TUI approval is required"
    )


def test_terminal_observer_grants_the_runtime_capability(tmp_path: Path) -> None:
    from apodex.observers import Approver, TerminalObserver
    from apodex.render import Renderer
    from frontier_agent.core.execution_context import (
        ExecutionScope,
        reset_current_execution_scope,
        set_current_execution_scope,
    )

    module = _module()
    observer = TerminalObserver(
        Renderer(theme="mono"),
        Approver(interactive=False),
        str(tmp_path),
    )
    token = set_current_execution_scope(ExecutionScope(metadata={
        "sdk_extra_observers": [observer],
    }))
    try:
        assert module._runtime_allows_subscription_agent() is True
    finally:
        reset_current_execution_scope(token)


@pytest.mark.asyncio
async def test_execute_tools_publishes_the_outer_budget_to_subscription_agent(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from frontier_agent.core.runtime.loop.tool_exec import execute_tools

    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
    _authorize_runtime(module, monkeypatch)
    monkeypatch.setattr(module, "_workspace_root", lambda: tmp_path)
    captured: dict[str, float] = {}

    def provider(*args: Any) -> Any:
        captured["timeout"] = float(args[-1])
        return SimpleNamespace(status="completed", message="done", exit_code=0)

    monkeypatch.setattr(module, "_load_run_provider", lambda: provider)
    results = await execute_tools(
        [{"id": "budget", "name": "subscription_agent", "args": {
            "provider": "codex", "prompt": "inspect", "timeout": 300,
        }}],
        {"subscription_agent": module.subscription_agent},
        timeout=10,
        turn=1,
        count_offset=0,
    )

    assert results[0].result == "done"
    assert captured["timeout"] == pytest.approx(4.0, abs=0.05)


@pytest.mark.asyncio
async def test_cancelled_queued_call_never_starts_the_provider(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
    _authorize_runtime(module, monkeypatch)
    monkeypatch.setattr(module, "_workspace_root", lambda: tmp_path)
    monkeypatch.setattr(module, "get_current_tool_budget", lambda: 30.0)
    started = threading.Event()

    def provider(*args: Any) -> Any:
        started.set()
        return SimpleNamespace(status="completed", message="done", exit_code=0)

    monkeypatch.setattr(module, "_load_run_provider", lambda: provider)
    module._RUN_LOCK.acquire()
    try:
        queued = asyncio.create_task(module.subscription_agent.ainvoke({
            "provider": "codex", "prompt": "must not run",
        }))
        await asyncio.sleep(0.1)
        queued.cancel()
        with pytest.raises(asyncio.CancelledError):
            await queued
    finally:
        module._RUN_LOCK.release()

    await asyncio.sleep(0.1)
    assert not started.is_set()


@pytest.mark.asyncio
async def test_unexpected_adapter_load_error_is_generic_through_executor(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from frontier_agent.core.runtime.loop.tool_exec import execute_tools

    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
    _authorize_runtime(module, monkeypatch)
    monkeypatch.setattr(module, "_workspace_root", lambda: tmp_path)

    def broken_load() -> Any:
        raise RuntimeError("access_token=IMPORT_SECRET")

    monkeypatch.setattr(module, "_load_run_provider", broken_load)
    results = await execute_tools(
        [{"id": "load", "name": "subscription_agent", "args": {
            "provider": "codex", "prompt": "inspect",
        }}],
        {"subscription_agent": module.subscription_agent},
        timeout=10,
        turn=1,
        count_offset=0,
    )

    assert results[0].result == (
        "subscription_agent unavailable: install subscription-agent-adapter "
        "in the FrontierAgent environment"
    )
    assert "IMPORT_SECRET" not in results[0].result


def test_disclosure_confirmation_ignores_generic_allow_policies(tmp_path: Path) -> None:
    from apodex.agent_tools import RISK_CONFIRM, assess_with_rules
    from apodex.permissions import PermissionStore

    args = {"provider": "claude", "prompt": "inspect"}
    rules = PermissionStore(allow={"subscription_agent"})

    assert assess_with_rules(
        "subscription_agent", args, str(tmp_path), auto_for_me=True,
    ).level == RISK_CONFIRM
    assert assess_with_rules(
        "subscription_agent", args, str(tmp_path), rules,
    ).level == RISK_CONFIRM


@pytest.mark.asyncio
async def test_session_auto_approval_does_not_approve_external_disclosure(
    tmp_path: Path,
) -> None:
    from apodex.observers import Approver, TerminalObserver
    from frontier_agent.core.loop_types import TurnContext

    observer = TerminalObserver(
        SimpleNamespace(
            activity_call=lambda *args, **kwargs: None,
            tool_call=lambda *args, **kwargs: None,
            note=lambda *args, **kwargs: None,
        ),
        Approver(auto_approve=True, interactive=False),
        str(tmp_path),
    )
    turn = TurnContext(
        turn=1, max_turns=2, task_id="", role_id="", ai_text="",
        thinking="", tool_calls=[], messages=[], usage=None, metadata={},
    )
    intervention = await observer.on_tool_call(turn, {
        "id": "approval",
        "name": "subscription_agent",
        "args": {"provider": "codex", "prompt": "inspect"},
    })

    assert intervention is not None
    assert "user rejected" in (intervention.skip_with_result or "")


@pytest.mark.asyncio
async def test_tui_auto_approval_does_not_approve_external_disclosure() -> None:
    from apodex.tui.sink import TuiApprover

    class Presentation:
        current_tool = None

        def transition(self, *args: Any, **kwargs: Any) -> None:
            pass

    class App:
        presentation = Presentation()
        asked = False

        async def push_screen_wait(self, screen: Any) -> None:
            self.asked = True
            return None

    app = App()
    decision = await TuiApprover(app, auto_approve=True).confirm(
        "subscription_agent", "codex", "external disclosure",
    )

    assert app.asked is True
    assert decision.approved is False


def test_request_profiles_cannot_bind_subscription_agent_without_tui_capability() -> None:
    from workflows.agent_team.nodes.main_agent import _resolve_profile_tools
    from workflows.stateful_react_agent.nodes.main_agent import (
        _tools_for_stateful_react,
    )

    class Resources:
        global_tool_policy = None

        def __init__(self) -> None:
            self.all_tools = {
                "subscription_agent": SimpleNamespace(name="subscription_agent"),
            }

        def get_tools_for_role(self, role_id: str) -> list[Any]:
            return list(self.all_tools.values())

    resources = Resources()
    react = _tools_for_stateful_react(
        resources,
        {"agent_tools": ["subscription_agent"]},
        allow_subscription_agent=False,
    )
    _, team = _resolve_profile_tools(
        resources,
        role_id="main",
        override=["subscription_agent"],
        label="main_agent_tools",
        allow_subscription_agent=False,
    )

    assert react == []
    assert team == []
    assert _tools_for_stateful_react(
        resources, {}, allow_subscription_agent=False,
    ) == []
    _, fallback_team = _resolve_profile_tools(
        resources,
        role_id="main",
        override=None,
        label="main_agent_tools",
        allow_subscription_agent=False,
    )
    assert fallback_team == []

    react_allowed = _tools_for_stateful_react(
        resources,
        {"agent_tools": ["subscription_agent"]},
        allow_subscription_agent=True,
    )
    _, team_allowed = _resolve_profile_tools(
        resources,
        role_id="main",
        override=["subscription_agent"],
        label="main_agent_tools",
        allow_subscription_agent=True,
    )
    assert [tool.name for tool in react_allowed] == ["subscription_agent"]
    assert team_allowed == ["subscription_agent"]


def test_subscription_agent_schema_restricts_provider_values() -> None:
    module = _module()

    provider_schema = module.subscription_agent.parameters["properties"]["provider"]

    assert provider_schema["enum"] == ["claude", "codex", "cursor", "grok"]


def test_subscription_agent_is_bound_only_to_interactive_profiles() -> None:
    root = Path(__file__).resolve().parents[1]
    expected = (
        root / "apodex/profiles/coding.yaml",
        root / "apodex/profiles/research.yaml",
        root / "workflows/stateful_react_agent/profiles/tui.yaml",
        root / "workflows/agent_team/profiles/tui.yaml",
    )
    excluded = (
        root / "workflows/stateful_react_agent/profiles/benchmark.yaml",
        root / "workflows/stateful_react_agent/profiles/simple.yaml",
        root / "workflows/agent_team/profiles/benchmark.yaml",
        root / "workflows/agent_team/profiles/simple.yaml",
    )

    for path in expected:
        assert "subscription_agent" in path.read_text(encoding="utf-8"), path
    for path in excluded:
        assert "subscription_agent" not in path.read_text(encoding="utf-8"), path

    agent_team_tui = expected[-1].read_text(encoding="utf-8")
    main_line = next(
        line for line in agent_team_tui.splitlines() if "main_agent_tools:" in line
    )
    sub_line = next(
        line for line in agent_team_tui.splitlines() if "sub_agent_tools:" in line
    )
    assert "subscription_agent" in main_line
    assert "subscription_agent" not in sub_line
