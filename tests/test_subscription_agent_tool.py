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
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "true")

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
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "yes")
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
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "on")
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
    assert captured == {
        "provider": "cursor",
        "cwd": tmp_path.resolve(),
        "prompt": "inspect the repository",
        "model": "cursor-grok-4.6-high",
        "timeout": 114.0,
    }


@pytest.mark.asyncio
async def test_subscription_agent_returns_generic_failures_without_adapter_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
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
async def test_subscription_agent_handles_missing_adapter_without_import_details(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module()
    monkeypatch.setenv("SUBSCRIPTION_AGENT_ENABLED", "1")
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
