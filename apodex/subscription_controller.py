"""One-shot controller for subscription-authenticated provider agents."""

from __future__ import annotations

import importlib
import math
import sys
from pathlib import Path

PROVIDERS = ("claude", "codex", "cursor", "grok")
_EXIT_CODES = frozenset({1, 2, 124})
_PLAN_INSTRUCTION = """

Controller policy: This is a read-only planning run. Investigate the workspace
and return evidence-backed findings plus an implementation plan. Do not attempt
to modify files or execute mutating commands. The run ends after this response.
""".strip()


def run_subscription_controller(
    *,
    provider: str,
    cwd: Path,
    task: str,
    model: str | None = None,
    timeout: float = 300,
    plan: bool = False,
) -> int:
    """Run one provider-native read-only task and print its normalized result."""
    if provider not in PROVIDERS:
        return _input_error("unsupported provider")
    if not task.strip():
        return _input_error("TASK is required")
    if not math.isfinite(timeout) or timeout <= 0:
        return _input_error("--subscription-timeout must be finite and positive")

    prompt = task.strip()
    if plan:
        prompt = f"{prompt}\n\n{_PLAN_INSTRUCTION}"

    try:
        adapter = importlib.import_module("subscription_agent_adapter")
        run_provider = adapter.run_provider

        result = run_provider(
            provider,
            cwd.resolve(),
            prompt,
            model=model.strip() if model and model.strip() else None,
            timeout=timeout,
        )
    except Exception as exc:
        print(
            "error: subscription controller unavailable "
            f"provider={provider} exception_type={type(exc).__name__}",
            file=sys.stderr,
        )
        return 1

    status = str(getattr(result, "status", "unknown"))
    exit_code = getattr(result, "exit_code", 1)
    message = getattr(result, "message", "")
    if (
        status == "completed"
        and exit_code == 0
        and isinstance(message, str)
        and message.strip()
    ):
        print(message.strip())
        return 0

    safe_exit = exit_code if isinstance(exit_code, int) and exit_code in _EXIT_CODES else 1
    safe_status = status if status in {"failed", "timed_out"} else "unknown"
    print(
        "error: subscription controller failed "
        f"provider={provider} status={safe_status} exit_code={safe_exit}",
        file=sys.stderr,
    )
    return safe_exit


def _input_error(detail: str) -> int:
    print(f"error: subscription controller {detail}", file=sys.stderr)
    return 2


__all__ = ["PROVIDERS", "run_subscription_controller"]
