import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "GOLDEN_ATLAS_FORGE" / "src"))

from golden_atlas import BoundedState, Candidate, OracleDecisionEngine, Route, StrangeLoop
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

    def test_strange_loop_is_bounded_and_deduplicates(self):
        state = BoundedState(max_cycles=2, max_queue=4)
        loop = StrangeLoop(state)
        self.assertEqual(loop.run(["a", "a", "b", "c"]), ["a", "b"])
        self.assertEqual(state.stop_reason, "queue remains after cycle budget")

    def test_parser_hash_and_markdown_headings(self):
        artifact = normalize("notes.md", b"# Title\n## Section\n")
        self.assertEqual(artifact.language, "markdown")
        self.assertEqual(artifact.metadata["headings"], ["Title", "Section"])
        self.assertEqual(len(artifact.sha256), 64)


if __name__ == "__main__":
    unittest.main()
