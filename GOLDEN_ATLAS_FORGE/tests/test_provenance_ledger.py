from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "GOLDEN_ATLAS_FORGE" / "src"
sys.path.insert(0, str(SRC))

from golden_atlas import (
    ApprovalState,
    Candidate,
    EvidenceLevel,
    EvidenceState,
    HumanApproval,
    OracleDecisionEngine,
    Route,
    StrangeLoop,
    create_proposal,
)
from provenance_ledger import ProvenanceLedger, canonical_json_bytes, merkle_root


class ProvenanceLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.ledger = ProvenanceLedger(self.root / "ledger.jsonl")

    def tearDown(self):
        self.temp.cleanup()

    def test_append_verify_and_checkpoint(self):
        first = self.ledger.append(
            "source.discovered",
            {"repository": "example/project", "commit": "a" * 40},
            evidence_state=EvidenceState.INFERRED.value,
            evidence_level=EvidenceLevel.L1_SOURCE.value,
        )
        checkpoint = self.ledger.checkpoint()
        report = self.ledger.verify()
        self.assertEqual(first["sequence"], 0)
        self.assertTrue(report["valid"])
        self.assertEqual(report["checkpoint_status"], "CURRENT")
        self.assertEqual(checkpoint["checkpoint_status"], "LOCAL_UNANCHORED")
        self.assertEqual(report["record_count"], 1)

    def test_tamper_is_detected(self):
        self.ledger.append("source.discovered", {"name": "safe"})
        path = self.root / "ledger.jsonl"
        record = json.loads(path.read_text("utf-8"))
        record["payload"]["name"] = "altered"
        path.write_text(json.dumps(record, separators=(",", ":")) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "record hash mismatch"):
            self.ledger.verify()

    def test_checkpoint_becomes_stale_after_append_without_losing_integrity(self):
        self.ledger.append("source.discovered", {"name": "first"})
        self.ledger.checkpoint()
        self.ledger.append("source.reviewed", {"name": "first", "result": "watch"})
        report = self.ledger.verify()
        self.assertTrue(report["valid"])
        self.assertEqual(report["checkpoint_status"], "STALE")
        self.assertEqual(report["record_count"], 2)

    def test_rollback_is_a_compensating_append(self):
        original = self.ledger.append("patch.proposed", {"proposal_id": "p-1"})
        rollback = self.ledger.append_compensation(
            original["record_hash"],
            "Superseded by a verified replacement.",
            {"replacement_proposal_id": "p-2"},
        )
        records = self.ledger.read_records()
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["record_hash"], original["record_hash"])
        self.assertEqual(records[1]["record_hash"], rollback["record_hash"])
        self.assertEqual(records[1]["event_type"], "rollback.compensating")
        self.assertEqual(records[1]["rollback_of"], original["record_hash"])
        self.assertTrue(self.ledger.verify()["valid"])

    def test_merkle_root_changes_when_a_leaf_changes(self):
        first = merkle_root(["1" * 64, "2" * 64])
        second = merkle_root(["1" * 64, "3" * 64])
        self.assertNotEqual(first, second)

    def test_canonical_json_rejects_nfc_key_collisions_and_nonfinite_numbers(self):
        with self.assertRaisesRegex(ValueError, "NFC"):
            canonical_json_bytes({"é": 1, "e\u0301": 2})
        with self.assertRaisesRegex(ValueError, "non-finite"):
            canonical_json_bytes({"value": float("nan")})

    def test_duplicate_json_keys_are_rejected(self):
        self.ledger.append("source.discovered", {"name": "safe"})
        path = self.root / "ledger.jsonl"
        raw = path.read_text("utf-8").replace('"event_type":"source.discovered"', '"event_type":"source.discovered","event_type":"source.discovered"')
        path.write_text(raw, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            self.ledger.verify()

    def test_payload_limit_is_enforced(self):
        small = ProvenanceLedger(self.root / "small.jsonl", max_record_bytes=256)
        with self.assertRaisesRegex(ValueError, "payload exceeds"):
            small.append("source.discovered", {"large": "x" * 1000})

    def test_approval_event_requires_a_human_evidence_reference(self):
        with self.assertRaisesRegex(ValueError, "approval_ref"):
            self.ledger.append("proposal.approved", {"proposal_id": "p-1"})
        accepted = self.ledger.append(
            "proposal.approved",
            {"proposal_id": "p-1", "approver": "reviewer"},
            evidence_state="VERIFIED",
            evidence_level="L0_CONCEPT",
            approval_ref="human-review-record-001",
        )
        self.assertEqual(accepted["approval_ref"], "human-review-record-001")


class OracleLedgerIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.ledger = ProvenanceLedger(Path(self.temp.name) / "oracle.jsonl")

    def tearDown(self):
        self.temp.cleanup()

    def test_decision_proposal_and_approval_are_separate_ledger_events(self):
        candidate = Candidate(
            "candidate-a", 25, 15, 15, 15, 12, 9, 4,
            license_known=True, provenance_known=True,
        )
        decision = OracleDecisionEngine().decide(candidate, ledger=self.ledger)
        proposal = create_proposal(decision, "Evaluate a bounded adapter", ledger=self.ledger)
        self.assertEqual(proposal.state, ApprovalState.PENDING)
        approval = HumanApproval("reviewer", "human-review-record-002", "2026-11-29T16:00:00Z")
        proposal.approve(approval, ledger=self.ledger)
        records = self.ledger.read_records()
        self.assertEqual([row["event_type"] for row in records], [
            "oracle.decision", "proposal.created", "proposal.approved"
        ])
        self.assertEqual(records[0]["payload"]["route"], Route.SANDBOX.value)
        self.assertEqual(records[2]["approval_ref"], approval.evidence_ref)
        self.assertEqual(records[2]["evidence_state"], EvidenceState.VERIFIED.value)

    def test_strange_loop_records_queue_cycle_and_completion_without_executing_payloads(self):
        loop = StrangeLoop()
        processed = loop.run(["observe-a", "observe-a", "observe-b"], ledger=self.ledger)
        self.assertEqual(processed, ["observe-a", "observe-b"])
        records = self.ledger.read_records()
        events = [row["event_type"] for row in records]
        self.assertIn("oracle.observation.queued", events)
        self.assertIn("oracle.observation.rejected", events)
        self.assertIn("oracle.observation.processed", events)
        self.assertEqual(events[-1], "oracle.cycle.completed")
        self.assertTrue(self.ledger.verify()["valid"])


if __name__ == "__main__":
    unittest.main()
