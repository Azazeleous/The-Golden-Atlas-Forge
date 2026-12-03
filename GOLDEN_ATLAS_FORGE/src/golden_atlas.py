"""Deterministic Oracle, evidence gates and bounded strange-loop controller.

[SS][TDOC-META-WRAPPER-V8-§-GOLDEN-ATLAS-CORE]
No candidate source code is executed by this module.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from hashlib import sha256
import json
import re
from typing import Iterable, Protocol


class Route(str, Enum):
    REJECT = "REJECT"
    WATCH = "WATCH"
    SANDBOX = "SANDBOX"
    HUMAN_REVIEW = "HUMAN_REVIEW"


class EvidenceState(str, Enum):
    VERIFIED = "VERIFIED"
    INFERRED = "INFERRED"
    PROPOSED = "PROPOSED"
    BLOCKED = "BLOCKED"
    UNKNOWN = "UNKNOWN"


class EvidenceLevel(str, Enum):
    L0_CONCEPT = "L0_CONCEPT"
    L1_SOURCE = "L1_SOURCE"
    L2_EXECUTABLE = "L2_EXECUTABLE"
    L3_INTEGRATED = "L3_INTEGRATED"
    L4_RELEASE = "L4_RELEASE"
    L5_DISTRIBUTED = "L5_DISTRIBUTED"


class ApprovalState(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class LedgerSink(Protocol):
    def append(
        self,
        event_type: str,
        payload: dict,
        *,
        evidence_state: str = "UNKNOWN",
        evidence_level: str = "L0_CONCEPT",
        approval_ref: str | None = None,
        rollback_of: str | None = None,
        rollback_note: str | None = None,
    ) -> dict: ...


def _record_ledger_event(
    ledger: LedgerSink | None,
    event_type: str,
    payload: dict,
    evidence_state: str,
    evidence_level: str,
    approval_ref: str | None = None,
) -> None:
    if ledger is not None:
        ledger.append(
            event_type,
            payload,
            evidence_state=evidence_state,
            evidence_level=evidence_level,
            approval_ref=approval_ref,
        )


@dataclass(frozen=True)
class HumanApproval:
    approver: str
    evidence_ref: str
    approved_at: str

    def is_complete(self) -> bool:
        return all(value.strip() for value in (
            self.approver, self.evidence_ref, self.approved_at
        ))


@dataclass(frozen=True)
class SourceProvenance:
    repository: str
    branch: str
    commit_sha: str
    path: str
    blob_sha: str
    retrieved_at: str
    license_spdx: str | None = None
    license_evidence_url: str | None = None
    license_text_verified: bool = False
    license_compatible: bool = False
    dependencies: tuple[str, ...] = ()
    dependency_evidence: tuple[str, ...] = ()
    security_evidence: tuple[str, ...] = ()
    compatibility_evidence: tuple[str, ...] = ()
    test_evidence: tuple[str, ...] = ()
    dependencies_reviewed: bool = False
    security_reviewed: bool = False
    compatibility_reviewed: bool = False
    tests_reviewed: bool = False
    provenance_state: EvidenceState = EvidenceState.UNKNOWN

    def can_adopt_source(self, approval: HumanApproval | None = None) -> bool:
        """Require pinned identity, license, provenance, all review evidence and approval."""
        identity_complete = all((
            self.repository.strip(),
            self.branch.strip(),
            self.path.strip(),
            bool(re.fullmatch(r"[0-9a-f]{40}", self.commit_sha)),
            bool(re.fullmatch(r"[0-9a-f]{40}", self.blob_sha)),
            self.retrieved_at.strip(),
        ))
        license_complete = bool(self.license_spdx and self.license_evidence_url)
        license_reviewed = self.license_text_verified and self.license_compatible
        review_evidence_complete = all((
            self.dependencies_reviewed,
            self.security_reviewed,
            self.compatibility_reviewed,
            self.tests_reviewed,
            bool(self.dependency_evidence),
            bool(self.security_evidence),
            bool(self.compatibility_evidence),
            bool(self.test_evidence),
        ))
        human_gate = approval is not None and approval.is_complete()
        return (
            identity_complete
            and license_complete
            and license_reviewed
            and self.provenance_state is EvidenceState.VERIFIED
            and review_evidence_complete
            and human_gate
        )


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
    fingerprint: str


class OracleDecisionEngine:
    """Deterministic heuristic; a score prioritizes review, never grants permission."""

    POLICY_VERSION = "golden-atlas-v1.1"

    def decide(self, candidate: Candidate, *, ledger: LedgerSink | None = None) -> Decision:
        candidate.validate()
        score = sum((
            candidate.relevance, candidate.maintenance,
            candidate.license_clarity, candidate.tests_ci,
            candidate.security_provenance, candidate.portability,
            candidate.integration_cost,
        ))
        reasons: list[str] = []
        if candidate.archived:
            route = Route.REJECT
            reasons.append("repository is archived")
        elif not candidate.license_known or not candidate.provenance_known:
            route = Route.HUMAN_REVIEW
            reasons.append("license or provenance is unverified; source adoption blocked")
        elif candidate.security_provenance < 8:
            route = Route.HUMAN_REVIEW
            reasons.append("security/provenance evidence is weak")
        elif score >= 75 and candidate.tests_ci >= 9:
            route = Route.SANDBOX
            reasons.append("strong candidate; isolated evaluation only")
        elif score >= 45:
            route = Route.WATCH
            reasons.append("promising but evidence or fit is incomplete")
        else:
            route = Route.REJECT
            reasons.append("below minimum research threshold")

        fingerprint_input = {
            "candidate": asdict(candidate),
            "policy_version": self.POLICY_VERSION,
            "route": route.value,
            "score": score,
        }
        fingerprint = sha256(json.dumps(
            fingerprint_input, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")).hexdigest()
        decision = Decision(route, score, tuple(reasons), fingerprint)
        _record_ledger_event(
            ledger,
            "oracle.decision",
            {
                "candidate": candidate.name,
                "score": score,
                "route": route.value,
                "fingerprint": fingerprint,
                "policy_version": self.POLICY_VERSION,
            },
            EvidenceState.INFERRED.value,
            EvidenceLevel.L1_SOURCE.value,
        )
        return decision


@dataclass
class PatchProposal:
    proposal_id: str
    decision_fingerprint: str
    summary: str
    route: Route
    state: ApprovalState = ApprovalState.PENDING
    approval: HumanApproval | None = None

    def approve(self, approval: HumanApproval, *, ledger: LedgerSink | None = None) -> None:
        if self.state is not ApprovalState.PENDING:
            raise ValueError("proposal is no longer pending")
        if self.route is Route.REJECT:
            raise ValueError("a rejected candidate cannot be approved")
        if not approval.is_complete():
            raise ValueError("human approval requires approver, evidence reference and timestamp")
        _record_ledger_event(
            ledger,
            "proposal.approved",
            {
                "proposal_id": self.proposal_id,
                "decision_fingerprint": self.decision_fingerprint,
                "approver": approval.approver,
                "approved_at": approval.approved_at,
            },
            EvidenceState.VERIFIED.value,
            EvidenceLevel.L0_CONCEPT.value,
            approval_ref=approval.evidence_ref,
        )
        self.approval = approval
        self.state = ApprovalState.APPROVED

    def reject(self, approval: HumanApproval, *, ledger: LedgerSink | None = None) -> None:
        if self.state is not ApprovalState.PENDING:
            raise ValueError("proposal is no longer pending")
        if not approval.is_complete():
            raise ValueError("human rejection requires approver, evidence reference and timestamp")
        _record_ledger_event(
            ledger,
            "proposal.rejected",
            {
                "proposal_id": self.proposal_id,
                "decision_fingerprint": self.decision_fingerprint,
                "approver": approval.approver,
                "rejected_at": approval.approved_at,
            },
            EvidenceState.VERIFIED.value,
            EvidenceLevel.L0_CONCEPT.value,
            approval_ref=approval.evidence_ref,
        )
        self.approval = approval
        self.state = ApprovalState.REJECTED


def create_proposal(decision: Decision, summary: str, *, ledger: LedgerSink | None = None) -> PatchProposal:
    """Create a review record. It is always PENDING; no route auto-approves it."""
    normalized = summary.strip()
    if not normalized:
        raise ValueError("proposal summary is required")
    proposal_id = sha256(
        (decision.fingerprint + "\0" + normalized).encode("utf-8")
    ).hexdigest()[:24]
    proposal = PatchProposal(
        proposal_id=proposal_id,
        decision_fingerprint=decision.fingerprint,
        summary=normalized,
        route=decision.route,
    )
    _record_ledger_event(
        ledger,
        "proposal.created",
        {
            "proposal_id": proposal.proposal_id,
            "decision_fingerprint": proposal.decision_fingerprint,
            "route": proposal.route.value,
            "summary": proposal.summary,
        },
        EvidenceState.PROPOSED.value,
        EvidenceLevel.L0_CONCEPT.value,
    )
    return proposal


@dataclass
class BoundedState:
    max_cycles: int = 8
    max_queue: int = 20
    max_depth: int = 8
    cycles: int = 0
    queue: list[str] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)
    stop_reason: str | None = None
    # Lifetime ingress budget: counts accepted, duplicate, depth-rejected and
    # queue-rejected observations so an unbounded iterable cannot spin forever.
    max_observations: int = 100
    observations_seen: int = 0

    def __post_init__(self) -> None:
        if (
            self.max_cycles < 1
            or self.max_queue < 1
            or self.max_depth < 1
            or self.max_observations < 1
        ):
            raise ValueError("cycle, queue, depth and observation limits must be positive")

    def enqueue(self, payload: str, depth: int = 0) -> bool:
        if self.stop_reason is not None:
            return False
        if self.observations_seen >= self.max_observations:
            self.stop_reason = "observation budget exhausted"
            return False
        self.observations_seen += 1
        if depth < 0 or depth >= self.max_depth:
            return False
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

    def run(self, observations: Iterable[str], *, ledger: LedgerSink | None = None) -> list[str]:
        processed: list[str] = []
        observation_budget_reached = False
        if self.state.stop_reason is None:
            iterator = iter(observations)
            # Pull at most the remaining lifetime budget. Do not probe one
            # extra iterator item merely to discover whether more input exists.
            while self.state.observations_seen < self.state.max_observations:
                try:
                    item = next(iterator)
                except StopIteration:
                    break
                accepted = self.state.enqueue(item, depth=0)
                _record_ledger_event(
                    ledger,
                    "oracle.observation.queued" if accepted else "oracle.observation.rejected",
                    {
                        "payload_sha256": sha256(item.encode("utf-8")).hexdigest(),
                        "accepted": accepted,
                        "queue_size": len(self.state.queue),
                        "observations_seen": self.state.observations_seen,
                    },
                    EvidenceState.INFERRED.value if accepted else EvidenceState.BLOCKED.value,
                    EvidenceLevel.L1_SOURCE.value,
                )
            observation_budget_reached = (
                self.state.observations_seen >= self.state.max_observations
            )
        while self.state.queue and self.state.next_cycle():
            item = self.state.queue.pop(0)
            processed.append(item)
            _record_ledger_event(
                ledger,
                "oracle.observation.processed",
                {
                    "payload_sha256": sha256(item.encode("utf-8")).hexdigest(),
                    "cycle": self.state.cycles,
                },
                EvidenceState.INFERRED.value,
                EvidenceLevel.L2_EXECUTABLE.value,
            )
        if self.state.queue and self.state.stop_reason is None:
            self.state.stop_reason = "queue remains after cycle budget"
        elif observation_budget_reached and self.state.stop_reason is None:
            self.state.stop_reason = "observation budget exhausted"
        _record_ledger_event(
            ledger,
            "oracle.cycle.completed",
            {
                "processed_count": len(processed),
                "cycle_count": self.state.cycles,
                "queue_remaining": len(self.state.queue),
                "observations_seen": self.state.observations_seen,
                "max_observations": self.state.max_observations,
                "max_queue": self.state.max_queue,
                "max_cycles": self.state.max_cycles,
                "max_depth": self.state.max_depth,
                "stop_reason": self.state.stop_reason,
            },
            EvidenceState.VERIFIED.value,
            EvidenceLevel.L2_EXECUTABLE.value,
        )
        return processed
