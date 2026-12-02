"""Regression tests for public GitHub inventory report redaction."""

from __future__ import annotations

import json
from pathlib import Path
import unittest


REPORTS = Path(__file__).resolve().parents[1] / "reports"
ACCOUNT_REPORTS = (
    "connected-github-accounts.json",
    "github-account-inventory-2026-11-28.json",
    "github-account-inventory-2026-11-29.json",
)


def _walk_dicts(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk_dicts(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_dicts(child)


def _load(name: str) -> dict:
    return json.loads((REPORTS / name).read_text(encoding="utf-8"))


class PublicReportPrivacyTests(unittest.TestCase):
    def test_account_reports_do_not_publish_email_values(self):
        for name in ACCOUNT_REPORTS:
            with self.subTest(report=name):
                report = _load(name)
                for item in _walk_dicts(report):
                    for key, value in item.items():
                        if "email" in key.lower():
                            self.assertFalse(
                                isinstance(value, str) and value.strip(),
                                f"{name} contains a non-redacted {key} value",
                            )

    def test_private_repository_identifiers_and_permissions_are_redacted(self):
        for name in (
            "connected-github-accounts.json",
            "github-account-inventory-2026-11-29.json",
        ):
            with self.subTest(report=name):
                report = _load(name)
                private_records = [
                    item for item in _walk_dicts(report)
                    if item.get("visibility") == "private"
                ]
                self.assertTrue(private_records)
                for item in private_records:
                    self.assertIs(item.get("redacted"), True)
                    for key in (
                        "full_name",
                        "repository_full_name",
                        "name",
                        "path",
                        "html_url",
                        "clone_url",
                    ):
                        if key in item:
                            self.assertIn(item[key], (None, "", "[REDACTED]"))
                    self.assertIn(item.get("permissions"), (None, {}))

    def test_historical_unknown_visibility_records_are_fully_withheld(self):
        report = _load("github-account-inventory-2026-11-28.json")
        records = [
            item for item in _walk_dicts(report)
            if "default_branch" in item and "redaction_reason" in item
        ]
        self.assertEqual(len(records), 132)
        for item in records:
            self.assertIs(item.get("redacted"), True)
            self.assertEqual(item.get("visibility"), "UNKNOWN")
            self.assertIsNone(item.get("full_name"))
            self.assertIsNone(item.get("permissions"))
        self.assertEqual(
            report["privacy_redaction"]["repository_identifiers_redacted"],
            132,
        )


if __name__ == "__main__":
    unittest.main()
