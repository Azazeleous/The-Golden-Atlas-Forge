"""Read-only NCBRE/CRYPTIC USB SHA256d receipt adapter for Golden Atlas.

This adapter independently recomputes Bitcoin header SHA256d and records a
provenance event. It does not verify physical hardware attestation, pool
acceptance, full-block consensus, propagation, or active-chain inclusion.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Mapping
import re

from crypto_commitments import artifact_digest, canonical_json_bytes, double_sha256
from provenance_ledger import ProvenanceLedger

RECEIPT_SCHEMA = "cryptic.usb-sha256d-receipt.v1"
HEX_64 = re.compile(r"^[0-9a-fA-F]{64}$")
ZERO_HASH = "0" * 64
MAX_U32 = (1 << 32) - 1
MAX_U256 = (1 << 256) - 1


class MiningReceiptError(ValueError):
    """Receipt failed exact Bitcoin header or provenance validation."""


@dataclass(frozen=True)
class VerifiedMiningReceipt:
    receipt_id: str
    job_id: str
    network_id: str
    adapter_id: str
    receipt_sha256: str
    status: str
    block_hash: str
    pow_value: int
    share_target: int
    network_target: int
    nonce: int
    nonce_start: int
    nonce_end_exclusive: int
    share_target_met: bool
    network_target_met: bool
    hardware_attestation_state: str
    local_ledger_reference: str


def _uint_target(value: Any, field: str) -> int:
    if not isinstance(value, str) or not HEX_64.fullmatch(value):
        raise MiningReceiptError(field + "_must_be_32_byte_hex")
    number = int(value, 16)
    if not 0 < number <= MAX_U256:
        raise MiningReceiptError(field + "_out_of_range")
    return number


def verify_usb_sha256d_receipt(receipt: Mapping[str, Any]) -> VerifiedMiningReceipt:
    if not isinstance(receipt, Mapping):
        raise MiningReceiptError("receipt_must_be_object")
    required = {
        "schema", "receipt_id", "job_id", "network_id", "adapter_id",
        "nonce_start", "nonce_end_exclusive", "header_hex", "nonce",
        "block_hash_display_order", "pow_value_hex", "share_target_hex",
        "network_target_hex", "status", "attempts_reported_by_driver",
        "gateway_started_at", "gateway_finished_at", "driver_evidence",
        "verification", "pool_submission", "network_acceptance",
        "chain_confirmation", "persistence",
    }
    missing = required - set(receipt)
    if missing:
        raise MiningReceiptError("receipt_fields_missing:" + ",".join(sorted(missing)))
    if receipt["schema"] != RECEIPT_SCHEMA:
        raise MiningReceiptError("receipt_schema_unsupported")
    for field in ("receipt_id", "job_id", "network_id", "adapter_id"):
        value = receipt[field]
        if not isinstance(value, str) or not value or len(value.encode("utf-8")) > 256:
            raise MiningReceiptError(field + "_invalid")

    nonce_start = receipt["nonce_start"]
    nonce_end = receipt["nonce_end_exclusive"]
    nonce = receipt["nonce"]
    for field, value in (("nonce_start", nonce_start), ("nonce_end_exclusive", nonce_end), ("nonce", nonce)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise MiningReceiptError(field + "_invalid")
    if not 0 <= nonce_start < nonce_end <= (1 << 32):
        raise MiningReceiptError("nonce_range_invalid")
    if not nonce_start <= nonce < nonce_end:
        raise MiningReceiptError("nonce_outside_assigned_range")

    header_hex = receipt["header_hex"]
    if not isinstance(header_hex, str) or len(header_hex) != 160:
        raise MiningReceiptError("bitcoin_header_must_be_80_bytes")
    try:
        header = bytes.fromhex(header_hex)
    except ValueError as exc:
        raise MiningReceiptError("header_hex_invalid") from exc
    if len(header) != 80:
        raise MiningReceiptError("bitcoin_header_must_be_80_bytes")
    if header[76:80] != nonce.to_bytes(4, "little"):
        raise MiningReceiptError("header_nonce_mismatch")

    digest = double_sha256(header)
    block_hash = digest[::-1].hex()
    pow_value = int.from_bytes(digest, "little")
    share_target = _uint_target(receipt["share_target_hex"], "share_target")
    network_target = _uint_target(receipt["network_target_hex"], "network_target")
    if network_target > share_target:
        raise MiningReceiptError("network_target_must_be_at_least_as_difficult_as_share_target")
    share_met = pow_value <= share_target
    network_met = pow_value <= network_target
    expected_status = "NETWORK_TARGET_CANDIDATE" if network_met else "WORK_VERIFIED" if share_met else "WORK_REJECTED"

    if receipt["block_hash_display_order"] != block_hash:
        raise MiningReceiptError("block_hash_mismatch")
    if receipt["pow_value_hex"] != f"{pow_value:064x}":
        raise MiningReceiptError("pow_value_mismatch")
    if receipt["status"] != expected_status:
        raise MiningReceiptError("receipt_status_mismatch")

    attempts = receipt["attempts_reported_by_driver"]
    if isinstance(attempts, bool) or not isinstance(attempts, int) or not 1 <= attempts <= nonce_end - nonce_start:
        raise MiningReceiptError("driver_attempt_count_invalid")
    started, finished = receipt["gateway_started_at"], receipt["gateway_finished_at"]
    if any(isinstance(x, bool) or not isinstance(x, int) for x in (started, finished)) or started > finished:
        raise MiningReceiptError("gateway_time_window_invalid")
    if not isinstance(receipt["driver_evidence"], Mapping):
        raise MiningReceiptError("driver_evidence_invalid")

    verification = receipt["verification"]
    if not isinstance(verification, Mapping):
        raise MiningReceiptError("verification_invalid")
    expected_verification = {
        "method": "independent_bitcoin_header_sha256d",
        "header_bytes": 80,
        "nonce_encoding": "uint32_little_endian",
        "pow_integer_encoding": "little_endian_digest",
        "share_target_met": share_met,
        "network_target_met": network_met,
    }
    if dict(verification) != expected_verification:
        raise MiningReceiptError("verification_claim_mismatch")

    # The USB gateway is not a pool or full-node authority.
    if receipt["pool_submission"] != "NOT_ATTEMPTED":
        raise MiningReceiptError("pool_evidence_must_be_a_separate_event")
    if receipt["network_acceptance"] != "NOT_ESTABLISHED":
        raise MiningReceiptError("network_acceptance_must_be_a_separate_event")
    if receipt["chain_confirmation"] != "NOT_ESTABLISHED":
        raise MiningReceiptError("chain_confirmation_must_be_a_separate_event")

    persistence = receipt["persistence"]
    if not isinstance(persistence, Mapping):
        raise MiningReceiptError("local_ledger_reference_missing")
    sequence = persistence.get("sequence")
    previous = persistence.get("previous_hash")
    event_hash = persistence.get("event_hash")
    if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
        raise MiningReceiptError("local_ledger_sequence_invalid")
    if not isinstance(previous, str) or not HEX_64.fullmatch(previous):
        raise MiningReceiptError("local_ledger_previous_hash_invalid")
    if not isinstance(event_hash, str) or not HEX_64.fullmatch(event_hash):
        raise MiningReceiptError("local_ledger_event_hash_invalid")

    raw = canonical_json_bytes(dict(receipt))
    receipt_hash = artifact_digest(raw)
    evidence = receipt["driver_evidence"]
    attestation = evidence.get("attestation_reference")
    hardware_state = "REFERENCE_PRESENT_NOT_VERIFIED" if isinstance(attestation, str) and attestation else "UNATTESTED"
    local_ref = f"{sequence}:{previous}:{event_hash}"
    return VerifiedMiningReceipt(
        receipt_id=receipt["receipt_id"], job_id=receipt["job_id"],
        network_id=receipt["network_id"], adapter_id=receipt["adapter_id"],
        receipt_sha256=receipt_hash, status=expected_status, block_hash=block_hash,
        pow_value=pow_value, share_target=share_target, network_target=network_target,
        nonce=nonce, nonce_start=nonce_start, nonce_end_exclusive=nonce_end,
        share_target_met=share_met, network_target_met=network_met,
        hardware_attestation_state=hardware_state, local_ledger_reference=local_ref,
    )


def ingest_usb_sha256d_receipt(
    receipt: Mapping[str, Any],
    *,
    ledger: ProvenanceLedger,
    source_ref: str,
) -> dict[str, Any]:
    """Verify the work proof and append one immutable Atlas event; never promote chain state."""
    if not isinstance(ledger, ProvenanceLedger):
        raise TypeError("ledger must be a ProvenanceLedger")
    if not isinstance(source_ref, str) or not source_ref.strip():
        raise ValueError("source_ref is required")
    verified = verify_usb_sha256d_receipt(receipt)
    payload = {
        "receipt_schema": RECEIPT_SCHEMA,
        "receipt_id": verified.receipt_id,
        "job_id": verified.job_id,
        "network_id": verified.network_id,
        "adapter_id": verified.adapter_id,
        "receipt_sha256": verified.receipt_sha256,
        "source_ref": source_ref,
        "status": verified.status,
        "header_hash": verified.block_hash,
        "pow_value_hex": f"{verified.pow_value:064x}",
        "share_target_hex": f"{verified.share_target:064x}",
        "network_target_hex": f"{verified.network_target:064x}",
        "nonce": verified.nonce,
        "nonce_start": verified.nonce_start,
        "nonce_end_exclusive": verified.nonce_end_exclusive,
        "share_target_met": verified.share_target_met,
        "network_target_met": verified.network_target_met,
        "hardware_attestation_state": verified.hardware_attestation_state,
        "local_ledger_reference": verified.local_ledger_reference,
        "pool_submission": "NOT_ATTEMPTED",
        "network_acceptance": "NOT_ESTABLISHED",
        "chain_confirmation": "NOT_ESTABLISHED",
    }
    record = ledger.append(
        "mining.usb_sha256d.receipt.verified",
        payload,
        evidence_state="VERIFIED",
        evidence_level="L1_SOURCE",
    )
    return {"verified": True, "receipt": verified, "atlas_record": record}
