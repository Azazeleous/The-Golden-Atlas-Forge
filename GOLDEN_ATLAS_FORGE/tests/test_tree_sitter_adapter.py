import hashlib
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "GOLDEN_ATLAS_FORGE" / "src"))

from omni_parser import normalize
from crypto_commitments import canonical_json_bytes, domain_hash
from tree_sitter_adapter import (
    AdapterValidationError,
    TreeSitterSnapshotAdapter,
    RECEIPT_SCHEMA,
    SNAPSHOT_SCHEMA,
)


class TreeSitterSnapshotAdapterTests(unittest.TestCase):
    def setUp(self):
        self.source = b"print('Golden Atlas')\n"
        self.artifact = normalize(
            "src/example.py",
            self.source,
            {"evidence_state": "PROPOSED", "source_kind": "uploaded"},
        )
        self.snapshot = {
            "schema": SNAPSHOT_SCHEMA,
            "language_id": "python",
            "root_type": "module",
            "grammar_abi": 15,
            "node_count": 8,
            "error_node_count": 0,
            "max_depth": 3,
            "start_byte": 0,
            "end_byte": len(self.source),
            "source_sha256": hashlib.sha256(self.source).hexdigest(),
            "truncated": False,
        }
        self.receipt = {
            "schema": RECEIPT_SCHEMA,
            "worker_id": "isolated-parser-worker",
            "receipt_id": "receipt-001",
            "completed_at": "2026-11-29T09:14:33Z",
            "source_sha256": hashlib.sha256(self.source).hexdigest(),
            "process_isolated": True,
            "network_disabled": True,
            "memory_limit_bytes": 268435456,
            "cpu_time_ms": 2500,
        }
        self.adapter = TreeSitterSnapshotAdapter()

    def test_valid_snapshot_is_attached_without_promoting_evidence(self):
        adapted = self.adapter.adapt(self.artifact, self.snapshot, self.receipt)
        result = adapted.metadata["tree_sitter"]
        self.assertEqual(result["status"], "snapshot_validated")
        self.assertEqual(result["node_count"], 8)
        self.assertEqual(result["source_sha256"], self.artifact.sha256)
        self.assertEqual(result["snapshot_commitment"], domain_hash("tree-sitter/snapshot", canonical_json_bytes(self.snapshot)).hex())
        self.assertEqual(result["worker_receipt_commitment"], domain_hash("tree-sitter/worker-receipt", canonical_json_bytes(self.receipt)).hex())
        self.assertEqual(result["evidence_state"], "UNKNOWN")
        self.assertEqual(adapted.evidence_state, "PROPOSED")
        self.assertNotIn("tree_sitter", self.artifact.metadata)

    def test_source_digest_mismatch_is_rejected(self):
        snapshot = dict(self.snapshot, source_sha256="0" * 64)
        with self.assertRaisesRegex(AdapterValidationError, "does not match"):
            self.adapter.adapt(self.artifact, snapshot, self.receipt)

    def test_worker_receipt_must_bind_the_same_source(self):
        receipt = dict(self.receipt, source_sha256="f" * 64)
        with self.assertRaisesRegex(AdapterValidationError, "not bound"):
            self.adapter.adapt(self.artifact, self.snapshot, receipt)

    def test_node_count_limit_is_enforced(self):
        snapshot = dict(self.snapshot, node_count=50_001)
        with self.assertRaisesRegex(AdapterValidationError, "node_count"):
            self.adapter.adapt(self.artifact, snapshot, self.receipt)

    def test_depth_limit_is_enforced(self):
        snapshot = dict(self.snapshot, max_depth=257)
        with self.assertRaisesRegex(AdapterValidationError, "max_depth"):
            self.adapter.adapt(self.artifact, snapshot, self.receipt)

    def test_byte_span_must_stay_inside_source(self):
        snapshot = dict(self.snapshot, end_byte=len(self.source) + 1)
        with self.assertRaisesRegex(AdapterValidationError, "end_byte"):
            self.adapter.adapt(self.artifact, snapshot, self.receipt)

    def test_reversed_byte_span_is_rejected(self):
        snapshot = dict(self.snapshot, start_byte=5, end_byte=2)
        with self.assertRaisesRegex(AdapterValidationError, "reversed"):
            self.adapter.adapt(self.artifact, snapshot, self.receipt)

    def test_boolean_is_not_accepted_as_node_count(self):
        snapshot = dict(self.snapshot, node_count=True)
        with self.assertRaisesRegex(AdapterValidationError, "node_count"):
            self.adapter.adapt(self.artifact, snapshot, self.receipt)

    def test_worker_must_declare_isolation_and_no_network(self):
        receipt = dict(self.receipt, process_isolated=False)
        with self.assertRaisesRegex(AdapterValidationError, "process isolation"):
            self.adapter.adapt(self.artifact, self.snapshot, receipt)

    def test_worker_resource_limits_are_bounded(self):
        receipt = dict(self.receipt, memory_limit_bytes=2_000_000_000)
        with self.assertRaisesRegex(AdapterValidationError, "memory_limit_bytes"):
            self.adapter.adapt(self.artifact, self.snapshot, receipt)

    def test_truncated_snapshot_remains_explicitly_incomplete(self):
        snapshot = dict(self.snapshot, truncated=True)
        adapted = self.adapter.adapt(self.artifact, snapshot, self.receipt)
        result = adapted.metadata["tree_sitter"]
        self.assertEqual(result["status"], "truncated_snapshot")
        self.assertTrue(result["truncated"])
        self.assertEqual(result["evidence_state"], "UNKNOWN")

    def test_source_size_limit_is_enforced(self):
        large = normalize("large.py", b"x" * 2_000_001)
        with self.assertRaisesRegex(AdapterValidationError, "byte_length"):
            self.adapter.adapt(large, self.snapshot, self.receipt)


if __name__ == "__main__":
    unittest.main()
