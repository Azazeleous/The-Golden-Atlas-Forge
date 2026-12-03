"""Unit tests for the read-only omnipkg dependency adapter."""
import unittest

from GOLDEN_ATLAS_FORGE.src.omnipkg_adapter import (
    DependencyAdapterError,
    OmnipkgSnapshotAdapter,
    SNAPSHOT_SCHEMA,
    normalize_distribution_name,
)


def sample(**updates):
    value = {
        "schema": SNAPSHOT_SCHEMA,
        "source_tool": "omnipkg",
        "source_tool_version": "3.4.1",
        "captured_at": "2026-11-29T19:14:00Z",
        "mode": "read-only",
        "mutations": False,
        "commands_executed": False,
        "proposed_actions": [],
        "packages": [
            {"name": "Example_Pkg", "version": "1.2.3", "requirements": ["requests>=2"]},
            {"name": "urllib3", "version": "2.6.3", "requirements": []},
        ],
        "conflicts": ["example_pkg requires a different urllib3 range"],
    }
    value.update(updates)
    return value


class OmnipkgSnapshotAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = OmnipkgSnapshotAdapter()

    def test_normalizes_distribution_names(self):
        self.assertEqual(normalize_distribution_name("Example_Pkg.Name"), "example-pkg-name")

    def test_adapts_read_only_snapshot_and_hashes_it(self):
        report = self.adapter.adapt(sample())
        self.assertEqual(report.evidence_state, "PROPOSED")
        self.assertEqual(report.package_count, 2)
        self.assertEqual(report.conflict_count, 1)
        self.assertEqual(report.packages[0].normalized_name, "example-pkg")
        self.assertEqual(len(report.snapshot_sha256), 64)

    def test_rejects_mutating_or_executed_snapshot(self):
        for changes in (
            {"mutations": True},
            {"commands_executed": True},
            {"mode": "execute"},
            {"proposed_actions": ["install requests"]},
        ):
            with self.subTest(changes=changes):
                with self.assertRaises(DependencyAdapterError):
                    self.adapter.adapt(sample(**changes))

    def test_rejects_duplicate_normalized_names(self):
        payload = sample()
        payload["packages"].append({"name": "example-pkg", "version": "9", "requirements": []})
        with self.assertRaises(DependencyAdapterError):
            self.adapter.adapt(payload)

    def test_rejects_unbounded_package_lists(self):
        payload = sample()
        payload["packages"] = [{"name": "pkg", "version": "1", "requirements": []}] * 5001
        with self.assertRaises(DependencyAdapterError):
            self.adapter.adapt(payload)

    def test_rejects_unknown_schema_or_tool(self):
        with self.assertRaises(DependencyAdapterError):
            self.adapter.adapt(sample(schema="unknown/v9"))
        with self.assertRaises(DependencyAdapterError):
            self.adapter.adapt(sample(source_tool="other-tool"))


if __name__ == "__main__":
    unittest.main()
