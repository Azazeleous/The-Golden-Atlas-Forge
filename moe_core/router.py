"""Deterministic system-level expert routing. Proposals are not execution permits."""

from __future__ import annotations

import hashlib
from collections.abc import Callable

from .contracts import RouteProposal, TaskEnvelope, TaskRisk
from .registry import ExpertRegistry, ExpertSpec


class RoutingError(RuntimeError):
    pass


AuthorizationCheck = Callable[[TaskEnvelope], bool]


class DeterministicRouter:
    """Selects registered experts using explicit metadata and stable tie-breaking."""

    def __init__(
        self,
        registry: ExpertRegistry,
        authorize: AuthorizationCheck,
    ) -> None:
        self.registry = registry
        self.authorize = authorize

    @staticmethod
    def _k_for(task: TaskEnvelope) -> int:
        if task.requested_k is not None:
            return task.requested_k
        return {
            TaskRisk.LOW: 1,
            TaskRisk.MEDIUM: 2,
            TaskRisk.HIGH: 3,
        }[task.risk]

    @staticmethod
    def _score(expert: ExpertSpec) -> float:
        # Explicit policy: priority/reliability help; latency/cost penalize.
        return (
            expert.priority * 1000.0
            + expert.reliability * 100.0
            - expert.estimated_latency_ms * 0.01
            - expert.estimated_cost * 10.0
        )

    def propose(self, task: TaskEnvelope) -> RouteProposal:
        # Authorization is checked before capability discovery or routing.
        if not task.authorization_proof or not self.authorize(task):
            raise RoutingError("authorization denied before routing")

        candidates = list(self.registry.eligible(task))
        if not candidates:
            raise RoutingError("no enabled expert satisfies required capabilities")

        ranked = sorted(
            candidates,
            key=lambda expert: (-self._score(expert), expert.expert_id),
        )
        k = min(self._k_for(task), len(ranked))
        selected = [expert.expert_id for expert in ranked[:k]]
        verifier_id: str | None = None

        if task.require_verifier:
            verifiers = sorted(
                (item for item in self.registry.all() if item.verifier),
                key=lambda expert: (-self._score(expert), expert.expert_id),
            )
            if not verifiers:
                raise RoutingError("task requires a verifier but none is registered")
            verifier_id = verifiers[0].expert_id
            if verifier_id not in selected:
                selected.append(verifier_id)

        scores = tuple((item.expert_id, self._score(item)) for item in ranked)
        material = "|".join((task.task_id, str(k), *selected))
        route_id = hashlib.sha256(material.encode("utf-8")).hexdigest()
        return RouteProposal(
            contract="SOV-MOE-PROPOSAL-1.0",
            task_id=task.task_id,
            route_id=route_id,
            selected_experts=tuple(selected),
            scores=scores,
            k=k,
            verifier_expert=verifier_id,
        )
