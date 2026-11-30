"""Contract tests for the Golden Atlas project federation."""
from __future__ import annotations

import hashlib
import tempfile
import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "GOLDEN_ATLAS_FORGE" / "src"))

from provenance_ledger import ProvenanceLedger
from project_federation import (
    FederationError,
    INITIAL_PROJECTS,
    MANIFEST_SCHEMA,
    ProjectFederation,
    SparsebundleManifest,
)


class ProjectFederationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.ledger = ProvenanceLedger(self.root / "ledger.jsonl")
        self.federation = ProjectFederation(self.ledger)

    def tearDown(self):
        self.temp.cleanup()

    def test_registers_all_five_projects_with_lifeline_as_core(self):
        ids = self.federation.register_initial_projects()
        self.assertEqual(len(ids), 5)
        rows = self.federation.list_projects()
        self.assertEqual(len(rows), 5)
        lifeline = next(row for row in rows if row["project_id"] == "lifeline")
        self.assertEqual(lifeline["role"], "core_lifeline_interface")
        self.assertEqual(lifeline["access_mode"], "read_only")

    def test_registration_is_idempotent(self):
        self.federation.register(INITIAL_PROJECTS[0])
        count = len(self.ledger.read_records())
        self.federation.register(INITIAL_PROJECTS[0])
        self.assertEqual(len(self.ledger.read_records()), count)


    def test_registry_rehydrates_from_ledger_after_process_restart(self):
        self.federation.register_initial_projects()
        count = len(self.ledger.read_records())
        restarted = ProjectFederation(self.ledger)
        self.assertEqual(len(restarted.list_projects()), 5)
        restarted.register_initial_projects()
        self.assertEqual(len(self.ledger.read_records()), count)

    def test_ingest_records_hash_bound_event(self):
        self.federation.register(INITIAL_PROJECTS[0])
        record = self.federation.ingest(
            "lifeline", "project.snapshot",
            {"build": "observed", "tests": 24},
            event_id="lifeline:build:00000001",
            evidence_state="PROPOSED",
        )
        envelope = record["payload"]
        self.assertEqual(envelope["schema"], "golden-atlas-federation-event/v1")
        self.assertEqual(envelope["origin_attestation"], "UNVERIFIED")
        self.assertEqual(
            envelope["payload_sha256"],
            hashlib.sha256(b'{"build":"observed","tests":24}').hexdigest(),
        )

    def test_event_idempotency_survives_process_restart(self):
        self.federation.register(INITIAL_PROJECTS[0])
        self.federation.ingest(
            "lifeline", "project.health", {"state": "online"},
            event_id="lifeline:health:00000001",
        )
        restarted = ProjectFederation(self.ledger)
        restarted.register(INITIAL_PROJECTS[0])
        with self.assertRaisesRegex(FederationError, "duplicate event_id"):
            restarted.ingest(
                "lifeline", "project.health", {"state": "online"},
                event_id="lifeline:health:00000001",
            )

    def test_unknown_project_and_non_allowlisted_event_are_rejected(self):
        with self.assertRaisesRegex(FederationError, "unknown project_id"):
            self.federation.ingest(
                "missing", "project.snapshot", {}, event_id="missing:00000001"
            )
        self.federation.register(INITIAL_PROJECTS[0])
        with self.assertRaisesRegex(FederationError, "allowlist"):
            self.federation.ingest(
                "lifeline", "shell.execute", {}, event_id="lifeline:00000002"
            )

    def test_payload_limit_and_nonfinite_json_are_rejected(self):
        self.federation.register(INITIAL_PROJECTS[0])
        with self.assertRaisesRegex(FederationError, "canonical JSON"):
            self.federation.ingest(
                "lifeline", "project.snapshot", {"value": float("nan")},
                event_id="lifeline:nan:0000001",
            )
        with self.assertRaisesRegex(FederationError, "byte limit"):
            self.federation.ingest(
                "lifeline", "project.snapshot", {"blob": "x" * (256 * 1024)},
                event_id="lifeline:large:0000001",
            )

    def test_sparsebundle_manifest_verifies_chunk_incrementally(self):
        chunk = b"GAIA sparse band\x00payload"
        band = self.root / "bands" / "00000001.band"
        band.parent.mkdir()
        band.write_bytes(chunk)
        manifest = SparsebundleManifest({
            "schema": MANIFEST_SCHEMA,
            "bundle_id": "incoming-389gb",
            "partition_id": "inverse-record",
            "band_size_bytes": 8 * 1024 * 1024,
            "chunks": [{
                "path": "bands/00000001.band",
                "size_bytes": len(chunk),
                "sha256": hashlib.sha256(chunk).hexdigest(),
            }],
        })
        verified = manifest.verify_files(self.root)
        self.assertEqual(verified[0]["status"], "VERIFIED")
        self.assertEqual(manifest.total_bytes, len(chunk))
        self.assertEqual(len(manifest.manifest_sha256), 64)

    def test_sparsebundle_path_traversal_duplicate_and_hash_mismatch_rejected(self):
        base = {
            "schema": MANIFEST_SCHEMA,
            "bundle_id": "incoming-389gb",
            "partition_id": "inverse-record",
            "band_size_bytes": 8 * 1024 * 1024,
            "chunks": [],
        }
        with self.assertRaisesRegex(FederationError, "normalized and relative"):
            SparsebundleManifest({**base, "chunks": [{
                "path": "../escape", "size_bytes": 0, "sha256": "0" * 64,
            }]})
        with self.assertRaisesRegex(FederationError, "duplicate chunk path"):
            SparsebundleManifest({**base, "chunks": [
                {"path": "a.band", "size_bytes": 0, "sha256": "0" * 64},
                {"path": "a.band", "size_bytes": 0, "sha256": "0" * 64},
            ]})
        (self.root / "wrong.band").write_bytes(b"wrong")
        manifest = SparsebundleManifest({**base, "chunks": [{
            "path": "wrong.band", "size_bytes": 5, "sha256": "0" * 64,
        }]})
        with self.assertRaisesRegex(FederationError, "digest mismatch"):
            manifest.verify_files(self.root)


if __name__ == "__main__":
    unittest.main()
