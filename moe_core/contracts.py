"""Versioned, serializable contracts for routing and execution."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from types import MappingProxyType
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
    contract: str = "SOV-MOE-TASK-1.0"
    risk: TaskRisk = TaskRisk.LOW
    authorization_proof: str = ""
    requested_k: int | None = None
    require_verifier: bool = False

    def __post_init__(self) -> None:
        if self.contract != "SOV-MOE-TASK-1.0":
            raise ValueError("unsupported task contract")
        if not self.task_id.strip():
            raise ValueError("task_id must be non-empty")
        if not self.intent.strip():
            raise ValueError("intent must be non-empty")
        if self.requested_k is not None and self.requested_k not in (1, 2, 3):
            raise ValueError("requested_k must be 1, 2, 3, or None")
        capabilities = tuple(self.required_capabilities)
        if not capabilities or not all(item.strip() for item in capabilities):
            raise ValueError("capabilities must be non-empty strings")
        object.__setattr__(self, "required_capabilities", capabilities)
        object.__setattr__(self, "payload", MappingProxyType(dict(self.payload)))
        object.__setattr__(self, "risk", TaskRisk(self.risk))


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
        selected = tuple(self.selected_experts)
        if not self.task_id.strip() or not self.route_id.strip():
            raise ValueError("proposal task_id and route_id must be non-empty")
        if self.k not in (1, 2, 3):
            raise ValueError("proposal K must be 1, 2, or 3")
        if not selected:
            raise ValueError("proposal must select at least one expert")
        if len(set(selected)) != len(selected):
            raise ValueError("proposal contains duplicate experts")
        if self.verifier_expert is not None and self.verifier_expert not in selected:
            raise ValueError("proposal verifier must be selected")
        object.__setattr__(self, "selected_experts", selected)
        object.__setattr__(self, "scores", tuple(self.scores))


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
