from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "GOLDEN_ATLAS_FORGE" / "src"
sys.path.insert(0, str(SRC))

from crypto_commitments import (
    HashChain, artifact_digest, canonical_json_bytes, double_sha256,
    hmac_attest, merkle_proof, merkle_root, sha256,
    verify_hmac_attestation, verify_leading_zero_pow, verify_merkle_proof,
)


class CryptoCommitmentTests(unittest.TestCase):
    def test_sha256_and_double_sha256_known_vectors(self):
        self.assertEqual(sha256(b"abc").hex(),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        self.assertEqual(double_sha256(b"").hex(),
            "5df6e0e2761359d30a8275058e299fcc0381534545f55cf43e41983f5d4c9456")

    def test_artifact_digest_hashes_exact_bytes(self):
        self.assertNotEqual(artifact_digest(b"line1\n"), artifact_digest(b"line1\r\n"))

    def test_canonical_json_normalizes_strings_and_rejects_key_collisions(self):
        self.assertEqual(canonical_json_bytes({"label": "e\u0301"}), b'{"label":"\xc3\xa9"}')
        with self.assertRaisesRegex(ValueError, "NFC"):
            canonical_json_bytes({"é": 1, "e\u0301": 2})

    def test_canonical_json_matches_ecmascript_number_format(self):
        expected = b'{"a":1,"b":0.000001,"c":1e-7,"d":-2.5}'
        self.assertEqual(canonical_json_bytes({"a": 1.0, "b": 1e-6, "c": 1e-7, "d": -2.5}), expected)
        with self.assertRaisesRegex(ValueError, "safe-integer"):
            canonical_json_bytes({"large": 1e20})

    def test_domain_separation_prevents_cross_purpose_reuse(self):
        from crypto_commitments import domain_hash
        self.assertNotEqual(domain_hash("artifact", b"x"), domain_hash("receipt", b"x"))

    def test_merkle_proofs_cover_even_and_odd_leaf_counts(self):
        for values in ([b"a"], [b"a", b"b"], [b"a", b"b", b"c"], [b"a", b"b", b"c", b"d", b"e"]):
            root = merkle_root(values)
            for index, value in enumerate(values):
                self.assertTrue(verify_merkle_proof(value, merkle_proof(values, index), root))
        proof = merkle_proof([b"a", b"b", b"c"], 1)
        self.assertFalse(verify_merkle_proof(b"changed", proof, merkle_root([b"a", b"b", b"c"])))

    def test_hash_chain_detects_mutation(self):
        chain = HashChain()
        chain.append("miner.snapshot", {"source_sha256": "a" * 64})
        chain.append("miner.result", {"nodes": 17})
        self.assertTrue(chain.verify())
        chain._records[0]["payload"]["source_sha256"] = "b" * 64
        self.assertFalse(chain.verify())

    def test_hmac_receipt_authentication(self):
        key = b"k" * 32
        mac = hmac_attest(key, b"receipt")
        self.assertTrue(verify_hmac_attestation(key, b"receipt", mac))
        self.assertFalse(verify_hmac_attestation(key, b"altered", mac))

    def test_proof_of_work_verifier_is_bounded_and_does_not_mine(self):
        self.assertTrue(verify_leading_zero_pow(bytes(32), 255))
        self.assertFalse(verify_leading_zero_pow(bytes(32), 256))
        self.assertFalse(verify_leading_zero_pow(b"short", 1))
        self.assertFalse(verify_leading_zero_pow(bytes(32), True))


if __name__ == "__main__":
    unittest.main()
