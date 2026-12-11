import hashlib
import sys
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/"GOLDEN_ATLAS_FORGE"/"src"
sys.path.insert(0,str(SRC))

from crypto_commitments import double_sha256
from provenance_ledger import ProvenanceLedger
from usb_mining_adapter import MiningReceiptError, ingest_usb_sha256d_receipt, verify_usb_sha256d_receipt


def receipt_fixture():
    nonce=7
    header=bytes(range(76))+nonce.to_bytes(4,"little")
    digest=double_sha256(header)
    pow_value=int.from_bytes(digest,"little")
    return {
        "schema":"cryptic.usb-sha256d-receipt.v1","receipt_id":"receipt-001","job_id":"job-001",
        "network_id":"bitcoin-mainnet","adapter_id":"vendor-usb-driver",
        "nonce_start":0,"nonce_end_exclusive":16,"header_hex":header.hex(),"nonce":nonce,
        "block_hash_display_order":digest[::-1].hex(),"pow_value_hex":f"{pow_value:064x}",
        "share_target_hex":"f"*64,"network_target_hex":"0"*63+"1","status":"WORK_VERIFIED",
        "attempts_reported_by_driver":8,"gateway_started_at":100,"gateway_finished_at":101,
        "driver_evidence":{"device_serial":"TEST-VECTOR-ONLY","firmware_version":"fixture"},
        "verification":{"method":"independent_bitcoin_header_sha256d","header_bytes":80,
            "nonce_encoding":"uint32_little_endian","pow_integer_encoding":"little_endian_digest",
            "share_target_met":True,"network_target_met":False},
        "pool_submission":"NOT_ATTEMPTED","network_acceptance":"NOT_ESTABLISHED",
        "chain_confirmation":"NOT_ESTABLISHED",
        "persistence":{"sequence":1,"previous_hash":"0"*64,"event_hash":"1"*64}
    }


class UsbMiningAtlasTests(unittest.TestCase):
    def test_independent_header_recomputation(self):
        verified=verify_usb_sha256d_receipt(receipt_fixture())
        self.assertEqual(verified.status,"WORK_VERIFIED")
        self.assertTrue(verified.share_target_met)
        self.assertFalse(verified.network_target_met)
        self.assertEqual(len(verified.receipt_sha256),64)
        self.assertEqual(verified.hardware_attestation_state,"UNATTESTED")

    def test_nonce_header_and_hash_tampering_are_rejected(self):
        item=receipt_fixture()
        item["nonce"]=8
        with self.assertRaisesRegex(MiningReceiptError,"header_nonce_mismatch"):
            verify_usb_sha256d_receipt(item)
        item=receipt_fixture()
        item["block_hash_display_order"]="0"*64
        with self.assertRaisesRegex(MiningReceiptError,"block_hash_mismatch"):
            verify_usb_sha256d_receipt(item)

    def test_pool_and_chain_claims_cannot_be_smuggled_in_usb_receipt(self):
        item=receipt_fixture()
        item["chain_confirmation"]="CHAIN_CONFIRMED"
        with self.assertRaisesRegex(MiningReceiptError,"chain_confirmation_must_be_a_separate_event"):
            verify_usb_sha256d_receipt(item)

    def test_atlas_ingestion_appends_verified_source_level_event(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger=ProvenanceLedger(Path(tmp)/"atlas.jsonl")
            result=ingest_usb_sha256d_receipt(receipt_fixture(),ledger=ledger,source_ref="r2://cryptics/mining-receipts/v1/example.json")
            self.assertTrue(result["verified"])
            records=ledger.read_records()
            self.assertEqual(len(records),1)
            self.assertEqual(records[0]["event_type"],"mining.usb_sha256d.receipt.verified")
            self.assertEqual(records[0]["evidence_state"],"VERIFIED")
            self.assertEqual(records[0]["evidence_level"],"L1_SOURCE")
            self.assertEqual(records[0]["payload"]["chain_confirmation"],"NOT_ESTABLISHED")


if __name__=="__main__":
    unittest.main()
