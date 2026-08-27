"""Opt-in delegation to subscription-authenticated read-only agent CLIs."""

from __future__ import annotations

import asyncio
import importlib
import logging
import math
import os
import threading
import time
import weakref
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, cast

from frontier_agent.core.execution_context import (
    get_current_execution_scope,
    get_current_tool_budget,
)
from frontier_agent.core.tool import tool
from plugins.tools._sandbox import current_local_workspace

logger = logging.getLogger(__name__)

_PROVIDERS = ("claude", "codex", "cursor", "grok")
_TIMEOUT_RESERVE_SECONDS = 6.0
_RUN_LOCK = threading.Lock()
_LOOP_LOCKS: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = (
    weakref.WeakKeyDictionary()
)

RunProvider = Callable[[str, Path, str, str | None, float], Any]

_PARAMETERS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "provider": {
            "type": "string",
            "enum": list(_PROVIDERS),
            "description": "Subscription provider.",
        },
        "prompt": {
            "type": "string",
            "description": "Bounded task for the external agent. Do not include credentials.",
        },
        "model": {
            "type": "string",
            "default": "",
            "description": "Optional provider-specific model identifier.",
        },
        "timeout": {
            "type": "number",
            "default": 300,
            "description": "Maximum provider runtime in seconds, capped by the tool budget.",
        },
    },
    "required": ["provider", "prompt"],
    "additionalProperties": False,
}


class _DispatchBudgetExpired(RuntimeError):
    """The call lost its execution budget before provider dispatch."""


def _load_run_provider() -> RunProvider:
    adapter = importlib.import_module("subscription_agent_adapter")
    run_provider = getattr(adapter, "run_provider", None)
    if not callable(run_provider):
        raise ImportError("subscription-agent-adapter does not export run_provider")
    return cast(RunProvider, run_provider)


def _workspace_root() -> Path | None:
    raw = current_local_workspace()
    if not raw:
        scope = get_current_execution_scope()
        metadata = scope.metadata if scope is not None else {}
        raw = str(
            metadata.get("coding_workspace_root")
            or metadata.get("workspace_root")
            or ""
        ).strip()
    if not raw:
        return None
    try:
        workspace = Path(raw).expanduser().resolve()
    except (OSError, RuntimeError, ValueError):
        return None
    return workspace if workspace.is_dir() else None


def _effective_timeout(requested: float) -> float | None:
    budget = get_current_tool_budget()
    if budget is None or not math.isfinite(budget):
        return requested
    available = budget - _TIMEOUT_RESERVE_SECONDS
    if available <= 0:
        return None
    return min(requested, available)


def _metadata_has_terminal_observer(metadata: dict[str, Any]) -> bool:
    try:
        from apodex.observers import TerminalObserver
    except ImportError:
        return False
    observers = metadata.get("sdk_extra_observers") or []
    return any(isinstance(observer, TerminalObserver) for observer in observers)


def _runtime_allows_subscription_agent() -> bool:
    scope = get_current_execution_scope()
    return bool(scope and _metadata_has_terminal_observer(scope.metadata))


def _loop_lock(loop: asyncio.AbstractEventLoop) -> asyncio.Lock:
    lock = _LOOP_LOCKS.get(loop)
    if lock is None:
        lock = asyncio.Lock()
        _LOOP_LOCKS[loop] = lock
    return lock


def _run_locked(
    run_provider: RunProvider,
    provider: str,
    workspace: Path,
    prompt: str,
    model: str | None,
    timeout: float,
    deadline: float,
    cancelled: threading.Event,
) -> Any:
    with _RUN_LOCK:
        if cancelled.is_set():
            raise _DispatchBudgetExpired
        remaining = min(timeout, deadline - time.monotonic())
        if remaining <= 0:
            raise _DispatchBudgetExpired
        return run_provider(provider, workspace, prompt, model, remaining)


@tool(parameters=_PARAMETERS)
async def subscription_agent(
    provider: str,
    prompt: str,
    model: str = "",
    timeout: float = 300,
) -> str:
    """Delegate one read-only task to a subscription-authenticated agent CLI.

    The selected provider receives the prompt and may read files in the current
    FrontierAgent workspace. The adapter launches it with read-only flags. The
    operator must enable this tool with ``SUBSCRIPTION_AGENT_ENABLED=1`` and an
    interactive TUI asks for confirmation before each external delegation.

    Args:
        provider: Subscription provider: claude, codex, cursor, or grok.
        prompt: Bounded task for the external agent. Do not include credentials.
        model: Optional provider-specific model identifier.
        timeout: Maximum provider runtime in seconds, capped by the tool budget.

    Returns:
        The provider's normalized final message or a generic failure diagnostic.
    """
    if os.environ.get("SUBSCRIPTION_AGENT_ENABLED", "").strip() != "1":
        return (
            "subscription_agent is disabled; set "
            "SUBSCRIPTION_AGENT_ENABLED=1 to enable external delegation"
        )

    if provider not in _PROVIDERS:
        return (
            "subscription_agent rejected the request: provider must be one of "
            "claude, codex, cursor, grok"
        )
    if not prompt.strip():
        return "subscription_agent rejected the request: prompt must not be empty"
    try:
        requested_timeout = float(timeout)
    except (TypeError, ValueError):
        requested_timeout = 0.0
    if not math.isfinite(requested_timeout) or requested_timeout <= 0:
        return (
            "subscription_agent rejected the request: timeout must be finite and positive"
        )

    if not _runtime_allows_subscription_agent():
        return "subscription_agent unavailable: interactive TUI approval is required"

    workspace = _workspace_root()
    if workspace is None:
        return "subscription_agent unavailable: no verified local workspace"

    try:
        run_provider = _load_run_provider()
    except Exception as exc:
        logger.warning(
            "subscription_agent adapter load failed exception_type=%s",
            type(exc).__name__,
        )
        return (
            "subscription_agent unavailable: install subscription-agent-adapter "
            "in the FrontierAgent environment"
        )

    effective_timeout = _effective_timeout(requested_timeout)
    if effective_timeout is None:
        return "subscription_agent unavailable: insufficient tool execution budget"
    selected_model = model.strip() or None
    logger.info(
        "subscription_agent dispatch provider=%s timeout_seconds=%g",
        provider,
        effective_timeout,
    )
    try:
        loop = asyncio.get_running_loop()
        async with _loop_lock(loop):
            cancelled = threading.Event()
            deadline = time.monotonic() + effective_timeout
            executor = ThreadPoolExecutor(
                max_workers=1,
                thread_name_prefix=f"subscription-agent-{provider}",
            )
            completed = False
            try:
                worker = executor.submit(
                    _run_locked,
                    run_provider,
                    provider,
                    workspace,
                    prompt,
                    selected_model,
                    effective_timeout,
                    deadline,
                    cancelled,
                )
                while not worker.done():
                    await asyncio.sleep(0.05)
                completed = True
                result = worker.result()
            finally:
                if not completed:
                    cancelled.set()
                executor.shutdown(wait=completed, cancel_futures=True)
    except _DispatchBudgetExpired:
        return "subscription_agent unavailable: execution budget expired before dispatch"
    except Exception as exc:
        logger.warning(
            "subscription_agent provider=%s raised exception_type=%s",
            provider,
            type(exc).__name__,
        )
        return f"subscription_agent failed: provider={provider} status=internal_error"

    status = str(getattr(result, "status", "invalid"))
    if status not in {"completed", "failed", "timeout", "invalid"}:
        status = "unknown"
    exit_code = getattr(result, "exit_code", 1)
    if not isinstance(exit_code, int):
        exit_code = "unknown"
    message = getattr(result, "message", "")
    if status == "completed" and exit_code == 0 and isinstance(message, str) and message:
        logger.info("subscription_agent completed provider=%s", provider)
        return message

    logger.warning(
        "subscription_agent failed provider=%s status=%s exit_code=%s",
        provider,
        status,
        exit_code,
    )
    return (
        f"subscription_agent failed: provider={provider} "
        f"status={status} exit_code={exit_code}"
    )


__all__ = ["subscription_agent"]
