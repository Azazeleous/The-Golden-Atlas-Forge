import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "GOLDEN_ATLAS_FORGE" / "src"))

from omni_parser import MAX_PARSE_BYTES, normalize


class OmniParserTests(unittest.TestCase):
    def test_python_ast_extracts_imports_and_symbols_without_execution(self):
        source = b"import json\nfrom pathlib import Path\nraise RuntimeError('not executed')\nclass Atlas:\n    def route(self):\n        return json.dumps({'ok': True})\n"
        artifact = normalize("atlas.py", source)
        self.assertEqual(artifact.language, "python")
        self.assertEqual(artifact.metadata["parse_status"], "parsed")
        self.assertIn("json", artifact.metadata["imports"])
        self.assertIn("pathlib", artifact.metadata["imports"])
        self.assertIn("Atlas", artifact.metadata["symbols"])

    def test_javascript_imports_are_extracted(self):
        artifact = normalize("bridge.mjs", b"import { createServer } from 'node:http';\nexport class Bridge {}\n")
        self.assertIn("node:http", artifact.metadata["imports"])
        self.assertIn("Bridge", artifact.metadata["symbols"])

    def test_html_listener_and_strong_tokens_are_counted(self):
        source = b"<html><head><title>Atlas</title></head><body><strong>code</strong><div data-artifact-listener='on:telemetry'></div><script>window.x=1</script></body></html>"
        artifact = normalize("index.html", source)
        self.assertEqual(artifact.metadata["title"], "Atlas")
        self.assertEqual(artifact.metadata["listener_token_count"], 1)
        self.assertEqual(artifact.metadata["strong_tag_count"], 1)
        self.assertEqual(artifact.metadata["script_count"], 1)

    def test_json_top_level_keys_are_normalized(self):
        artifact = normalize("manifest.json", b'{"z": 1, "a": 2}')
        self.assertEqual(artifact.metadata["top_level_keys"], ["a", "z"])

    def test_provenance_is_preserved(self):
        provenance = {
            "repository": "owner/repo",
            "commit_sha": "a" * 40,
            "blob_sha": "b" * 40,
            "evidence_state": "VERIFIED",
        }
        artifact = normalize("source.py", b"VALUE = 1\n", provenance)
        self.assertEqual(artifact.provenance, provenance)
        self.assertEqual(artifact.evidence_state, "VERIFIED")

    def test_oversized_source_skips_deep_parse(self):
        artifact = normalize("large.py", b"x" * (MAX_PARSE_BYTES + 1))
        self.assertEqual(artifact.metadata["parse_status"], "skipped_size_limit")
        self.assertEqual(artifact.byte_length, MAX_PARSE_BYTES + 1)

    def test_empty_path_is_rejected(self):
        with self.assertRaises(ValueError):
            normalize(" ", b"data")


if __name__ == "__main__":
    unittest.main()
