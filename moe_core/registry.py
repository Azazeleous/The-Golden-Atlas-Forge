"""Explicit expert registry. Registration never executes an expert."""

from __future__ import annotations

from dataclasses import dataclass
from threading import RLock
from typing import Any, Protocol

from .contracts import TaskEnvelope


class ExpertAdapter(Protocol):
    def execute(self, task: TaskEnvelope) -> Any:
        """Run one explicitly selected task through this adapter."""


@dataclass(frozen=True)
class ExpertSpec:
    expert_id: str
    capabilities: frozenset[str]
    adapter: ExpertAdapter
    priority: float = 1.0
    reliability: float = 1.0
    estimated_latency_ms: float = 100.0
    estimated_cost: float = 0.0
    verifier: bool = False
    enabled: bool = True

    def __post_init__(self) -> None:
        if not self.expert_id.strip():
            raise ValueError("expert_id must be non-empty")
        if not self.capabilities:
            raise ValueError("expert must declare at least one capability")
        if not 0.0 <= self.reliability <= 1.0:
            raise ValueError("reliability must be between 0 and 1")
        if self.estimated_latency_ms < 0 or self.estimated_cost < 0:
            raise ValueError("latency and cost estimates cannot be negative")


class ExpertRegistry:
    def __init__(self) -> None:
        self._experts: dict[str, ExpertSpec] = {}
        self._lock = RLock()

    def register(self, expert: ExpertSpec) -> None:
        with self._lock:
            if expert.expert_id in self._experts:
                raise ValueError(f"expert already registered: {expert.expert_id}")
            self._experts[expert.expert_id] = expert

    def replace(self, expert: ExpertSpec) -> None:
        """Explicit administrative replacement; callers should version the registry."""
        with self._lock:
            if expert.expert_id not in self._experts:
                raise KeyError(expert.expert_id)
            self._experts[expert.expert_id] = expert

    def get(self, expert_id: str) -> ExpertSpec:
        with self._lock:
            return self._experts[expert_id]

    def all(self, *, enabled_only: bool = True) -> tuple[ExpertSpec, ...]:
        with self._lock:
            values = tuple(self._experts.values())
        if enabled_only:
            values = tuple(item for item in values if item.enabled)
        return tuple(sorted(values, key=lambda item: item.expert_id))

    def eligible(self, task: TaskEnvelope) -> tuple[ExpertSpec, ...]:
        required = frozenset(task.required_capabilities)
        return tuple(
            expert for expert in self.all()
            if required.issubset(expert.capabilities)
        )
