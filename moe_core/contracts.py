"""Versioned, serializable contracts for routing and execution."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Mapping


class TaskRisk(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass(frozen=True)
class TaskEnvelope:
    task_id: str
    intent: str
    required_capabilities: tuple[str, ...]
    payload: Mapping[str, Any]
    risk: TaskRisk = TaskRisk.LOW
    authorization_proof: str = ""
    requested_k: int | None = None
    require_verifier: bool = False

    def __post_init__(self) -> None:
        if not self.task_id.strip():
            raise ValueError("task_id must be non-empty")
        if not self.intent.strip():
            raise ValueError("intent must be non-empty")
        if self.requested_k is not None and self.requested_k not in (1, 2, 3):
            raise ValueError("requested_k must be 1, 2, 3, or None")
        if not all(item.strip() for item in self.required_capabilities):
            raise ValueError("capabilities must be non-empty strings")


@dataclass(frozen=True)
class RouteProposal:
    contract: str
    task_id: str
    route_id: str
    selected_experts: tuple[str, ...]
    scores: tuple[tuple[str, float], ...]
    k: int
    verifier_expert: str | None = None

    def __post_init__(self) -> None:
        if self.contract != "SOV-MOE-PROPOSAL-1.0":
            raise ValueError("unsupported proposal contract")
        if not self.selected_experts:
            raise ValueError("proposal must select at least one expert")
        if len(set(self.selected_experts)) != len(self.selected_experts):
            raise ValueError("proposal contains duplicate experts")


@dataclass(frozen=True)
class ExecutionReceipt:
    contract: str
    task_id: str
    route_id: str
    status: str
    results: Mapping[str, Any]
    errors: Mapping[str, str]
    evidence_hash: str
    previous_receipt_hash: str
    receipt_hash: str
    started_at: str
    completed_at: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)
