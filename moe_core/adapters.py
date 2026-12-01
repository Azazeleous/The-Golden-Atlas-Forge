"""Adapter boundary for local engines and external model providers."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Protocol

from .contracts import TaskEnvelope


class ProviderAdapter(Protocol):
    def execute(self, task: TaskEnvelope) -> Any:
        """Translate a task into one provider request and return its structured result."""


class FunctionAdapter:
    """Wrap an explicitly supplied local function as an expert adapter."""

    def __init__(self, function: Callable[[TaskEnvelope], Any]) -> None:
        self._function = function

    def execute(self, task: TaskEnvelope) -> Any:
        return self._function(task)
