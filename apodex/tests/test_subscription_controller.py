"""Explicit subscription-controller CLI contract."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from apodex import cli


def _install_fake_adapter(monkeypatch, run_provider) -> None:
    module = ModuleType("subscription_agent_adapter")
    module.run_provider = run_provider  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "subscription_agent_adapter", module)


def _run(monkeypatch, tmp_path: Path, *arguments: str) -> int:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli, "_load_env", lambda: None)
    monkeypatch.setattr(
        "apodex.terminal.configure_terminal_keyboard", lambda _environ: None,
    )
    return asyncio.run(cli._amain([
        *arguments,
        "--cwd", str(tmp_path),
    ]))


def test_explicit_subscription_provider_bypasses_api_preflight(
    tmp_path, monkeypatch, capsys,
) -> None:
    calls: list[tuple[str, Path, str, str | None, float]] = []

    def fake_run(provider, cwd, prompt, model=None, timeout=300):
        calls.append((provider, cwd, prompt, model, timeout))
        return SimpleNamespace(
            status="completed", message="SUBSCRIPTION_OK", exit_code=0,
        )

    _install_fake_adapter(monkeypatch, fake_run)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.setattr(
        cli, "get_profile",
        lambda _mode: (_ for _ in ()).throw(
            AssertionError("subscription controller must bypass API profiles"),
        ),
    )
    monkeypatch.setattr(
        cli, "TerminalSession",
        lambda **_kwargs: (_ for _ in ()).throw(
            AssertionError("subscription controller must bypass TerminalSession"),
        ),
    )

    result = _run(
        monkeypatch,
        tmp_path,
        "analyze this repository",
        "--subscription-provider", "codex",
        "--subscription-model", "gpt-5.6-sol",
    )

    assert result == 0
    assert calls == [(
        "codex", tmp_path.resolve(), "analyze this repository",
        "gpt-5.6-sol", 300.0,
    )]
    captured = capsys.readouterr()
    assert captured.out == "SUBSCRIPTION_OK\n"
    assert "OPENAI_API_KEY" not in captured.err


def test_subscription_controller_forwards_plan_and_timeout(
    tmp_path, monkeypatch,
) -> None:
    captured: dict[str, object] = {}

    def fake_run(provider, cwd, prompt, model=None, timeout=300):
        captured.update(
            provider=provider, cwd=cwd, prompt=prompt, model=model, timeout=timeout,
        )
        return SimpleNamespace(status="completed", message="PLAN_OK", exit_code=0)

    _install_fake_adapter(monkeypatch, fake_run)

    result = _run(
        monkeypatch,
        tmp_path,
        "recommend experiments",
        "--subscription-provider", "grok",
        "--subscription-model", "grok-4.6",
        "--subscription-timeout", "42.5",
        "--plan",
    )

    assert result == 0
    assert captured["provider"] == "grok"
    assert captured["cwd"] == tmp_path.resolve()
    assert captured["model"] == "grok-4.6"
    assert captured["timeout"] == 42.5
    prompt = str(captured["prompt"])
    assert "recommend experiments" in prompt
    assert "read-only" in prompt
    assert "implementation plan" in prompt
    assert "exit_plan_mode" not in prompt


@pytest.mark.parametrize(
    ("status", "adapter_exit", "expected_exit"),
    [
        ("failed", 1, 1),
        ("failed", 2, 2),
        ("timed_out", 124, 124),
        ("unexpected", 99, 1),
    ],
)
def test_subscription_controller_maps_failures_without_provider_output(
    tmp_path, monkeypatch, capsys, status, adapter_exit, expected_exit,
) -> None:
    secret = "access_token=SHOULD_NOT_RENDER"

    def fake_run(*_args, **_kwargs):
        return SimpleNamespace(status=status, message=secret, exit_code=adapter_exit)

    _install_fake_adapter(monkeypatch, fake_run)

    result = _run(
        monkeypatch,
        tmp_path,
        "inspect",
        "--subscription-provider", "claude",
    )

    assert result == expected_exit
    rendered = capsys.readouterr()
    assert secret not in rendered.out
    assert secret not in rendered.err
    assert "provider=claude" in rendered.err
    assert f"exit_code={expected_exit}" in rendered.err


def test_subscription_controller_hides_adapter_exception_details(
    tmp_path, monkeypatch, capsys,
) -> None:
    secret = "oauth_token=SHOULD_NOT_RENDER"

    def fake_run(*_args, **_kwargs):
        raise RuntimeError(secret)

    _install_fake_adapter(monkeypatch, fake_run)

    result = _run(
        monkeypatch,
        tmp_path,
        "inspect",
        "--subscription-provider", "grok",
    )

    assert result == 1
    rendered = capsys.readouterr()
    assert secret not in rendered.out
    assert secret not in rendered.err
    assert "exception_type=RuntimeError" in rendered.err


@pytest.mark.parametrize(
    "arguments",
    [
        ("--subscription-provider", "codex"),
        ("task", "--subscription-provider", "codex", "--resume"),
        ("task", "--subscription-provider", "codex", "--resume", "saved"),
        ("task", "--subscription-provider", "codex", "--mode", "react"),
        ("task", "--subscription-provider", "codex", "--mode", "agent_team"),
        ("task", "--subscription-provider", "codex", "--subscription-timeout", "0"),
        ("task", "--subscription-provider", "codex", "--model", "gpt-5.6-sol"),
        ("task", "--subscription-provider", "codex", "--native"),
    ],
)
def test_subscription_controller_rejects_unsupported_invocations(
    tmp_path, monkeypatch, capsys, arguments,
) -> None:
    called = False

    def fake_run(*_args, **_kwargs):
        nonlocal called
        called = True
        return SimpleNamespace(status="completed", message="unexpected", exit_code=0)

    _install_fake_adapter(monkeypatch, fake_run)

    result = _run(monkeypatch, tmp_path, *arguments)

    assert result == 2
    assert not called
    assert "subscription controller" in capsys.readouterr().err


def test_subscription_controller_does_not_initialize_workspace_runtime(
    tmp_path, monkeypatch,
) -> None:
    sentinel = tmp_path / "sentinel.txt"
    sentinel.write_text("unchanged\n", encoding="utf-8")
    before = {
        path.relative_to(tmp_path): path.read_bytes()
        for path in tmp_path.rglob("*") if path.is_file()
    }

    def fake_run(*_args, **_kwargs):
        return SimpleNamespace(status="completed", message="READ_ONLY_OK", exit_code=0)

    _install_fake_adapter(monkeypatch, fake_run)
    monkeypatch.setattr(
        "apodex.native.prepare_native_runtime",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("direct controller must not initialize native runtime"),
        ),
    )

    result = _run(
        monkeypatch,
        tmp_path,
        "inspect",
        "--subscription-provider", "cursor",
    )

    after = {
        path.relative_to(tmp_path): path.read_bytes()
        for path in tmp_path.rglob("*") if path.is_file()
    }
    assert result == 0
    assert before == after
    assert not (tmp_path / ".apodex").exists()


def test_api_path_still_reaches_existing_preflight(
    tmp_path, monkeypatch, capsys,
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)

    result = _run(monkeypatch, tmp_path, "--no-tui", "--no-sandbox")

    assert result == 2
    assert "OPENAI_API_KEY" in capsys.readouterr().err


def test_api_path_rejects_explicit_empty_mode(
    tmp_path, monkeypatch, capsys,
) -> None:
    result = _run(
        monkeypatch,
        tmp_path,
        "task",
        "--mode", "",
        "--no-tui",
        "--no-sandbox",
    )

    assert result == 2
    assert "unknown --mode ''" in capsys.readouterr().err


@pytest.mark.parametrize(
    "arguments",
    [
        ("task", "--subscription-model", "gpt-5.6-sol"),
        ("task", "--subscription-timeout", "10"),
        ("task", "--subscription-timeout", "300"),
        ("task", "--subscription-timeout", "300.0"),
        ("task", "--resume", "--subscription-model", "gpt-5.6-sol"),
        ("task", "--resume", "--subscription-timeout", "300"),
    ],
)
def test_subscription_options_require_an_explicit_provider(
    tmp_path, monkeypatch, capsys, arguments,
) -> None:
    result = _run(monkeypatch, tmp_path, *arguments)

    assert result == 2
    assert "require --subscription-provider" in capsys.readouterr().err
