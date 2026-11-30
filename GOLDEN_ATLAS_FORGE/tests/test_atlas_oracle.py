"""Tests for the unified Golden Atlas Oracle facade and graph projection."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "GOLDEN_ATLAS_FORGE" / "src"))

from atlas_oracle import GoldenAtlasOracle
from golden_atlas import Candidate
from provenance_ledger import ProvenanceLedger


class GoldenAtlasOracleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.ledger = ProvenanceLedger(Path(self.temp.name) / "oracle.jsonl")
        self.system = GoldenAtlasOracle(self.ledger)

    def tearDown(self):
        self.temp.cleanup()

    def test_one_facade_registers_projects_ingests_and_evaluates(self):
        projects = self.system.initialize_projects()
        self.assertIn("lifeline", projects)
        self.system.ingest_project_observation(
            "lifeline", "project.health", {"health": "observed"},
            event_id="lifeline:health:facade01",
            source_ref="browser-tab:1364474643",
        )
        decision = self.system.evaluate(Candidate(
            "tree-sitter", 25, 15, 15, 15, 12, 9, 4,
            license_known=True, provenance_known=True,
        ))
        self.assertEqual(decision.route.value, "SANDBOX")
        events = [row["event_type"] for row in self.ledger.read_records()]
        self.assertIn("federation.event.accepted", events)
        self.assertIn("oracle.decision", events)

    def test_graph_snapshot_is_deterministic_and_payload_minimized(self):
        self.system.initialize_projects()
        self.system.ingest_project_observation(
            "lifeline", "project.snapshot",
            {"private_note": "must not be copied into graph", "metric": 12},
            event_id="lifeline:snapshot:facade01",
        )
        first = self.system.graph_snapshot()
        second = self.system.graph_snapshot()
        self.assertEqual(first, second)
        self.assertEqual(first["schema"], "golden-atlas-graph-snapshot/v1")
        self.assertEqual(first["boot_scene"]["entry_node"], "project:lifeline")
        rendered = repr(first)
        self.assertNotIn("private_note", rendered)
        self.assertNotIn("must not be copied", rendered)
        self.assertEqual(len(first["graph_sha256"]), 64)

    def test_graph_contains_oracle_decision_and_evidence_edges(self):
        self.system.initialize_projects()
        self.system.evaluate(Candidate(
            "candidate-x", 20, 12, 12, 12, 10, 8, 4,
            license_known=True, provenance_known=True,
        ))
        graph = self.system.graph_snapshot()
        kinds = {node["kind"] for node in graph["nodes"]}
        self.assertIn("candidate", kinds)
        self.assertIn("decision", kinds)
        self.assertTrue(any(edge["kind"] == "evaluated_as" for edge in graph["edges"]))


if __name__ == "__main__":
    unittest.main()
