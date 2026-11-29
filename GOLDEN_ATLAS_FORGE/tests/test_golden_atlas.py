from dataclasses import replace
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "GOLDEN_ATLAS_FORGE" / "src"))

from golden_atlas import (
    ApprovalState,
    BoundedState,
    Candidate,
    EvidenceState,
    HumanApproval,
    OracleDecisionEngine,
    Route,
    SourceProvenance,
    StrangeLoop,
    create_proposal,
)
from omni_parser import normalize


class OracleTests(unittest.TestCase):
    def test_unknown_license_routes_to_human(self):
        c = Candidate("x", 20, 12, 0, 12, 12, 8, 4, license_known=False, provenance_known=True)
        self.assertEqual(OracleDecisionEngine().decide(c).route, Route.HUMAN_REVIEW)

    def test_archived_candidate_rejected(self):
        c = Candidate("x", 20, 12, 15, 12, 12, 8, 4, archived=True, license_known=True, provenance_known=True)
        self.assertEqual(OracleDecisionEngine().decide(c).route, Route.REJECT)

    def test_score_bounds_enforced(self):
        c = Candidate("x", 26, 12, 15, 12, 12, 8, 4, license_known=True, provenance_known=True)
        with self.assertRaises(ValueError):
            OracleDecisionEngine().decide(c)

    def test_scoring_and_fingerprint_are_deterministic(self):
        c = Candidate("tree-sitter", 25, 15, 15, 15, 12, 9, 4, license_known=True, provenance_known=True)
        engine = OracleDecisionEngine()
        first = engine.decide(c)
        second = engine.decide(c)
        self.assertEqual(first, second)
        self.assertEqual(len(first.fingerprint), 64)

    def test_queue_cap_is_enforced(self):
        state = BoundedState(max_queue=2)
        self.assertTrue(state.enqueue("a"))
        self.assertTrue(state.enqueue("b"))
        self.assertFalse(state.enqueue("c"))
        self.assertEqual(len(state.queue), 2)

    def test_cycle_detection_rejects_duplicate_payload(self):
        state = BoundedState()
        self.assertTrue(state.enqueue("same"))
        self.assertFalse(state.enqueue("same"))

    def test_depth_cap_is_enforced(self):
        state = BoundedState(max_depth=3)
        self.assertTrue(state.enqueue("near-bound", depth=2))
        self.assertFalse(state.enqueue("at-bound", depth=3))
        self.assertFalse(state.enqueue("negative", depth=-1))

    def test_strange_loop_is_bounded_and_deduplicates(self):
        state = BoundedState(max_cycles=2, max_queue=4)
        loop = StrangeLoop(state)
        self.assertEqual(loop.run(["a", "a", "b", "c"]), ["a", "b"])
        self.assertEqual(state.stop_reason, "queue remains after cycle budget")

    def test_proposal_stays_pending_until_explicit_human_review(self):
        c = Candidate("reviewable", 25, 15, 15, 15, 12, 9, 4, license_known=True, provenance_known=True)
        decision = OracleDecisionEngine().decide(c)
        proposal = create_proposal(decision, "Evaluate an isolated adapter")
        self.assertEqual(decision.route, Route.SANDBOX)
        self.assertEqual(proposal.state, ApprovalState.PENDING)
        with self.assertRaises(ValueError):
            proposal.approve(HumanApproval("", "", ""))
        approval = HumanApproval("reviewer", "human-review-record-001", "2026-11-29T09:14:33Z")
        proposal.approve(approval)
        self.assertEqual(proposal.state, ApprovalState.APPROVED)
        self.assertEqual(proposal.approval, approval)

    def test_rejected_route_cannot_be_approved(self):
        c = Candidate("archived", 0, 0, 0, 0, 0, 0, 0, archived=True)
        proposal = create_proposal(OracleDecisionEngine().decide(c), "Rejected candidate")
        with self.assertRaises(ValueError):
            proposal.approve(HumanApproval("reviewer", "review-002", "2026-11-28T14:00:00Z"))

    def test_source_adoption_requires_license_provenance_and_approval(self):
        source = SourceProvenance(
            repository="tree-sitter/tree-sitter",
            branch="master",
            commit_sha="c5dcc34221b206b3028d072eacff5fd149c3d81d",
            path="lib/src/parser.c",
            blob_sha="4e9a587db4f8265997ead561108dd9c294823595",
            retrieved_at="2026-11-28T14:00:00Z",
            license_spdx="MIT",
            license_evidence_url="https://github.com/tree-sitter/tree-sitter/blob/c5dcc34221b206b3028d072eacff5fd149c3d81d/LICENSE",
            license_text_verified=True,
            license_compatible=True,
            dependencies=("Rust 1.92 workspace; Cargo.lock pinned dependency set",),
            dependency_evidence=("Cargo.toml@88739c69c56473950e03a3e0a5941e343b58d104",),
            security_evidence=(
                "https://github.com/tree-sitter/tree-sitter/security",
                "https://github.com/tree-sitter/tree-sitter/issues/5888",
            ),
            compatibility_evidence=("Rust 1.92 toolchain; cross-platform target review",),
            test_evidence=("crates/cli/src/tests/parser_test.rs@b30f15e56a500fc2501e7ea5fc133c2aa33f0ffb",),
            dependencies_reviewed=True,
            security_reviewed=True,
            compatibility_reviewed=True,
            tests_reviewed=True,
            provenance_state=EvidenceState.VERIFIED,
        )
        self.assertFalse(source.can_adopt_source())
        approval = HumanApproval("reviewer", "human-review-record-003", "2026-11-28T14:00:00Z")
        self.assertTrue(source.can_adopt_source(approval))
        self.assertFalse(replace(source, security_reviewed=False).can_adopt_source(approval))
        self.assertFalse(replace(source, test_evidence=()).can_adopt_source(approval))

        unknown = SourceProvenance(
            repository="example/unknown",
            branch="main",
            commit_sha="6b2178659900dc1cc9ad3368ad199c0f6653413c",
            path="source.py",
            blob_sha="971b81f9a86c0c91827e225aeac9159a13bfd3c1",
            retrieved_at="2026-11-28T14:00:00Z",
            provenance_state=EvidenceState.UNKNOWN,
        )
        self.assertFalse(unknown.can_adopt_source(approval))

    def test_parser_hash_and_markdown_headings(self):
        artifact = normalize("notes.md", b"# Title\n## Section\n")
        self.assertEqual(artifact.language, "markdown")
        self.assertEqual(artifact.metadata["headings"], ["Title", "Section"])
        self.assertEqual(len(artifact.sha256), 64)


if __name__ == "__main__":
    unittest.main()
