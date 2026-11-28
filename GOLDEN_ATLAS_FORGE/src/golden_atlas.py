"""Deterministic Oracle and bounded strange-loop controller.

[SS][TDOC-META-WRAPPER-V8-§-GOLDEN-ATLAS-CORE]
No candidate source code is executed by this module.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from hashlib import sha256
from typing import Iterable


class Route(str, Enum):
    REJECT = "REJECT"
    WATCH = "WATCH"
    SANDBOX = "SANDBOX"
    HUMAN_REVIEW = "HUMAN_REVIEW"


@dataclass(frozen=True)
class Candidate:
    name: str
    relevance: int
    maintenance: int
    license_clarity: int
    tests_ci: int
    security_provenance: int
    portability: int
    integration_cost: int
    archived: bool = False
    license_known: bool = False
    provenance_known: bool = False

    def validate(self) -> None:
        bounds = (
            ("relevance", self.relevance, 25),
            ("maintenance", self.maintenance, 15),
            ("license_clarity", self.license_clarity, 15),
            ("tests_ci", self.tests_ci, 15),
            ("security_provenance", self.security_provenance, 15),
            ("portability", self.portability, 10),
            ("integration_cost", self.integration_cost, 5),
        )
        for label, value, maximum in bounds:
            if not 0 <= value <= maximum:
                raise ValueError(f"{label} must be between 0 and {maximum}")


@dataclass(frozen=True)
class Decision:
    route: Route
    score: int
    reasons: tuple[str, ...]


class OracleDecisionEngine:
    def decide(self, candidate: Candidate) -> Decision:
        candidate.validate()
        score = sum((
            candidate.relevance, candidate.maintenance,
            candidate.license_clarity, candidate.tests_ci,
            candidate.security_provenance, candidate.portability,
            candidate.integration_cost,
        ))
        reasons: list[str] = []
        if candidate.archived:
            return Decision(Route.REJECT, score, ("repository is archived",))
        if not candidate.license_known or not candidate.provenance_known:
            return Decision(Route.HUMAN_REVIEW, score, ("license or provenance is unverified",))
        if candidate.security_provenance < 8:
            return Decision(Route.HUMAN_REVIEW, score, ("security/provenance evidence is weak",))
        if score >= 75 and candidate.tests_ci >= 9:
            reasons.append("strong candidate; isolated evaluation only")
            return Decision(Route.SANDBOX, score, tuple(reasons))
        if score >= 45:
            return Decision(Route.WATCH, score, ("promising but evidence or fit is incomplete",))
        return Decision(Route.REJECT, score, ("below minimum research threshold",))


@dataclass
class BoundedState:
    max_cycles: int = 8
    max_queue: int = 20
    cycles: int = 0
    queue: list[str] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)
    stop_reason: str | None = None

    def enqueue(self, payload: str) -> bool:
        fingerprint = sha256(payload.encode("utf-8")).hexdigest()
        if fingerprint in self.seen or len(self.queue) >= self.max_queue:
            return False
        self.seen.add(fingerprint)
        self.queue.append(payload)
        return True

    def next_cycle(self) -> bool:
        if self.stop_reason:
            return False
        if self.cycles >= self.max_cycles:
            self.stop_reason = (
                "queue remains after cycle budget" if self.queue
                else "cycle budget exhausted"
            )
            return False
        self.cycles += 1
        return True


class StrangeLoop:
    """Finite controller: it schedules observations, never executes payloads."""

    def __init__(self, state: BoundedState | None = None):
        self.state = state or BoundedState()

    def run(self, observations: Iterable[str]) -> list[str]:
        for item in observations:
            self.state.enqueue(item)
        processed: list[str] = []
        while self.state.queue and self.state.next_cycle():
            processed.append(self.state.queue.pop(0))
        if self.state.queue and self.state.stop_reason is None:
            self.state.stop_reason = "queue remains after cycle budget"
        return processed
