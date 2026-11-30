import hashlib
import sys
import tempfile
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "GOLDEN_ATLAS_FORGE" / "src"))

from repair_mining import RepairMiningOrchestrator, WorkflowError


class RepairMiningTests(unittest.TestCase):
    def test_source_intake_registers_exact_digest(self):
        engine = RepairMiningOrchestrator()
        raw = b"print('hello')\n"
        job = engine.intake("src/hello.py", raw)
        self.assertEqual(job.source_sha256, hashlib.sha256(raw).hexdigest())
        self.assertEqual(job.status, "NORMALIZED")

    def test_image_waits_for_real_extractor(self):
        engine = RepairMiningOrchestrator()
        job = engine.intake("captures/code.webp", b"RIFFxxxxWEBP")
        self.assertEqual(job.status, "AWAITING_EXTRACTOR")

    def test_extractor_preserves_parent_binding(self):
        engine = RepairMiningOrchestrator()
        raw = b"RIFFxxxxWEBP"
        job = engine.intake(
            "captures/code.webp", raw,
            extractor=lambda path, data: ("extracted/code.py", b"print(1)\n", "ocr-v1"),
        )
        self.assertEqual(job.status, "EXTRACTED")
        self.assertEqual(job.extracted_from_sha256, hashlib.sha256(raw).hexdigest())
        self.assertEqual(job.extraction_method, "ocr-v1")

    def test_repair_is_proposal_until_approved(self):
        engine = RepairMiningOrchestrator()
        job = engine.intake("src/a.py", b"print(1)\n")
        proposal = engine.propose_repair(job.job_id, b"print(2)\n", rationale="Correct output")
        self.assertEqual(proposal.status, "PENDING_REVIEW")
        with self.assertRaisesRegex(WorkflowError, "approval_ref"):
            engine.apply_approved_repair(proposal.proposal_id, approval_ref="", workspace_root="/tmp")

    def test_approved_repair_writes_only_to_separate_workspace(self):
        engine = RepairMiningOrchestrator()
        original = b"print(1)\n"
        job = engine.intake("src/a.py", original)
        proposal = engine.propose_repair(job.job_id, b"print(2)\n", rationale="Correct output")
        with tempfile.TemporaryDirectory() as directory:
            result = engine.apply_approved_repair(
                proposal.proposal_id,
                approval_ref="human-review-001",
                workspace_root=directory,
                validator=lambda path, data: {"status": "PASS", "checks": ["syntax"]},
            )
            self.assertTrue(result["original_preserved"])
            self.assertEqual((Path(directory) / "src/a.py").read_bytes(), b"print(2)\n")

    def test_integrity_check_detects_original_mutation(self):
        engine = RepairMiningOrchestrator()
        job = engine.intake("src/a.py", b"print(1)\\n")
        result = engine.integrity_check(job.job_id, b"tampered")
        self.assertEqual(result["status"], "FAIL")
        self.assertFalse(result["source_digest_match"])

    def test_apply_requires_a_validation_runner(self):
        engine = RepairMiningOrchestrator()
        job = engine.intake("src/a.py", b"print(1)\\n")
        proposal = engine.propose_repair(job.job_id, b"print(2)\\n", rationale="Fix")
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(WorkflowError, "validation runner"):
                engine.apply_approved_repair(
                    proposal.proposal_id, approval_ref="review-1", workspace_root=directory
                )

    def test_rejects_path_traversal(self):
        engine = RepairMiningOrchestrator()
        with self.assertRaisesRegex(WorkflowError, "traversal"):
            engine.intake("../escape.py", b"x")


if __name__ == "__main__":
    unittest.main()
