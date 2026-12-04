from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "GOLDEN_ATLAS_FORGE" / "src"))

from citizen_forge import (
    BLUEPRINT_SCHEMA,
    CITIZEN_SCHEMA,
    CitizenBlueprint,
    CitizenForge,
    CitizenForgeError,
    load_blueprints,
)


class MemoryLedger:
    def __init__(self):
        self.rows = []

    def append(self, event_type, payload, *, evidence_state="UNKNOWN", evidence_level="L0_CONCEPT", approval_ref=None):
        row = {
            "event_type": event_type,
            "payload": payload,
            "evidence_state": evidence_state,
            "evidence_level": evidence_level,
            "approval_ref": approval_ref,
        }
        self.rows.append(row)
        return row


class CitizenForgeTests(unittest.TestCase):
    def setUp(self):
        self.registry = ROOT / "GOLDEN_ATLAS_FORGE" / "blueprints" / "city-citizens.v1.json"
        self.blueprints = load_blueprints(self.registry)

    def mapping(self, blueprint):
        row = asdict(blueprint)
        row["skills"] = list(row["skills"])
        row["capabilities"] = list(row["capabilities"])
        return row

    def test_registry_schema_and_eight_roles(self):
        self.assertEqual(BLUEPRINT_SCHEMA, "gaia.citizen-blueprints.v1")
        self.assertEqual(len(self.blueprints), 8)
        self.assertEqual({item.role for item in self.blueprints}, {
            "Cartographer", "Archivist", "Engineer", "Gardener",
            "Mediator", "Sentinel", "Oracle", "Builder",
        })

    def test_forge_creates_proposed_software_agent_record(self):
        forge = CitizenForge(
            id_factory=lambda: "a" * 32,
            clock=lambda: datetime(2026, 12, 4, tzinfo=timezone.utc),
        )
        citizen = forge.forge(self.blueprints[0])
        data = citizen.to_dict()
        self.assertEqual(data["schema"], CITIZEN_SCHEMA)
        self.assertEqual(data["citizen_id"], "citizen-" + ("a" * 32))
        self.assertEqual(data["lifecycle_state"], "PROPOSED")
        self.assertEqual(data["evidence_state"], "PROPOSED")
        self.assertEqual(data["enclave_state"], "NOT_PROVISIONED")
        self.assertEqual(data["memory_ref"], "UNASSIGNED")
        self.assertFalse(data["secret_material_present"])

    def test_blueprint_digest_is_stable(self):
        forge_a = CitizenForge(id_factory=lambda: "1" * 32)
        forge_b = CitizenForge(id_factory=lambda: "2" * 32)
        a = forge_a.forge(self.blueprints[0])
        b = forge_b.forge(self.blueprints[0])
        self.assertEqual(a.blueprint_sha256, b.blueprint_sha256)
        self.assertEqual(len(a.blueprint_sha256), 64)

    def test_unique_identity_per_forged_citizen(self):
        tokens = iter(("1" * 32, "2" * 32))
        forge = CitizenForge(id_factory=lambda: next(tokens))
        a, b = forge.forge_many(self.blueprints[:2])
        self.assertNotEqual(a.citizen_id, b.citizen_id)

    def test_ledger_receipt_is_redacted_and_proposed(self):
        ledger = MemoryLedger()
        forge = CitizenForge(ledger=ledger, id_factory=lambda: "3" * 32)
        citizen = forge.forge(self.blueprints[1])
        receipt = ledger.rows[0]
        self.assertEqual(receipt["event_type"], "citizen.forged")
        self.assertEqual(receipt["evidence_state"], "PROPOSED")
        self.assertEqual(receipt["evidence_level"], "L1_SOURCE")
        self.assertEqual(receipt["payload"]["citizen_id"], citizen.citizen_id)
        self.assertNotIn("memory", receipt["payload"])
        self.assertNotIn("api_key", receipt["payload"])

    def test_invalid_blueprint_id_is_rejected(self):
        row = self.mapping(self.blueprints[0])
        row["blueprint_id"] = "../escape"
        with self.assertRaises(CitizenForgeError):
            CitizenBlueprint.from_mapping(row)

    def test_unknown_blueprint_fields_are_rejected(self):
        row = self.mapping(self.blueprints[0])
        row["shell_command"] = "not allowed"
        with self.assertRaises(CitizenForgeError):
            CitizenBlueprint.from_mapping(row)

    def test_duplicate_skills_are_rejected(self):
        row = self.mapping(self.blueprints[0])
        row["skills"] = ["mapping", "mapping"]
        with self.assertRaises(CitizenForgeError):
            CitizenBlueprint.from_mapping(row)

    def test_batch_limit_is_checked_before_ledger_writes(self):
        ledger = MemoryLedger()
        forge = CitizenForge(max_citizens=1, ledger=ledger, id_factory=lambda: "4" * 32)
        with self.assertRaises(CitizenForgeError):
            forge.forge_many(self.blueprints[:2])
        self.assertEqual(ledger.rows, [])
        self.assertEqual(forge.created_count, 0)

    def test_invalid_identity_factory_is_rejected(self):
        forge = CitizenForge(id_factory=lambda: "not-a-token")
        with self.assertRaises(CitizenForgeError):
            forge.forge(self.blueprints[0])

    def test_registry_rejects_duplicate_blueprint_ids(self):
        import json
        import tempfile

        data = json.loads(self.registry.read_text(encoding="utf-8"))
        data["blueprints"][1]["blueprint_id"] = data["blueprints"][0]["blueprint_id"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(CitizenForgeError):
                load_blueprints(path)

    def test_batch_validates_every_blueprint_before_ledger_writes(self):
        ledger = MemoryLedger()
        forge = CitizenForge(ledger=ledger, id_factory=lambda: "5" * 32)
        invalid = self.mapping(self.blueprints[0])
        invalid["blueprint_id"] = "../invalid"
        with self.assertRaises(CitizenForgeError):
            forge.forge_many([self.blueprints[0], invalid])
        self.assertEqual(ledger.rows, [])
        self.assertEqual(forge.created_count, 0)


if __name__ == "__main__":
    unittest.main()
