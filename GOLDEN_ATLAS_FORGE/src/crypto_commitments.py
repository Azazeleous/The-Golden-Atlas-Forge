"""Domain-separated cryptographic commitments for Golden Atlas miners.

Standard-library integrity primitives only. This module does not implement
Bitcoin consensus, wallet custody, production ECDSA, or a network consensus
protocol. Private-key signatures must be provided by a vetted cryptographic
provider or trusted supervisor, never by this module.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import json
import math
import unicodedata
from typing import Any, Iterable

SCHEMA = "gaia-crypto-commitment/v1"
MAX_TAG_BYTES = 128
MAX_MERKLE_LEAVES = 1_000_000
MAX_POW_ZERO_BITS = 255


def sha256(data: bytes) -> bytes:
    if not isinstance(data, bytes):
        raise TypeError("data must be bytes")
    return hashlib.sha256(data).digest()


def double_sha256(data: bytes) -> bytes:
    return sha256(sha256(data))


def sha256_hex(data: bytes) -> str:
    return sha256(data).hex()


def canonical_json_bytes(value: Any) -> bytes:
    """Cross-runtime canonical JSON serialization with NFC strings and safe numbers."""
    def normalize(item: Any) -> Any:
        if isinstance(item, str):
            result = unicodedata.normalize("NFC", item)
            if any(0xD800 <= ord(ch) <= 0xDFFF for ch in result):
                raise ValueError("unpaired Unicode surrogates are forbidden")
            return result
        if item is None or isinstance(item, bool):
            return item
        if isinstance(item, int):
            if abs(item) > 9_007_199_254_740_991:
                raise ValueError("integers must be within the JavaScript safe-integer range")
            return item
        if isinstance(item, float):
            if not math.isfinite(item):
                raise ValueError("non-finite numbers are forbidden")
            if item.is_integer() and abs(item) > 9_007_199_254_740_991:
                raise ValueError("integer-valued numbers must be within the JavaScript safe-integer range")
            return item
        if isinstance(item, list):
            return [normalize(v) for v in item]
        if isinstance(item, dict):
            out = {}
            for key, val in item.items():
                if not isinstance(key, str):
                    raise TypeError("JSON object keys must be strings")
                nkey = unicodedata.normalize("NFC", key)
                if any(0xD800 <= ord(ch) <= 0xDFFF for ch in nkey):
                    raise ValueError("unpaired Unicode surrogates are forbidden")
                if nkey in out:
                    raise ValueError("duplicate keys after NFC normalization")
                out[nkey] = normalize(val)
            return out
        raise TypeError(f"unsupported canonical JSON type: {type(item).__name__}")

    def number_text(number: int | float) -> str:
        if isinstance(number, int):
            return str(number)
        if number == 0:
            return "0"
        raw = repr(number).lower()
        if "e" not in raw:
            return raw[:-2] if raw.endswith(".0") else raw
        mantissa, exponent_text = raw.split("e", 1)
        exponent = int(exponent_text)
        if -6 <= exponent < 21:
            sign = ""
            if mantissa.startswith("-"):
                sign, mantissa = "-", mantissa[1:]
            whole, dot, fraction = mantissa.partition(".")
            digits = whole + fraction
            point = len(whole) + exponent
            if point <= 0:
                return sign + "0." + ("0" * (-point)) + digits
            if point >= len(digits):
                return sign + digits + ("0" * (point - len(digits)))
            return sign + digits[:point] + "." + digits[point:]
        mantissa = mantissa[:-2] if mantissa.endswith(".0") else mantissa
        return mantissa + "e" + (f"+{exponent}" if exponent >= 0 else str(exponent))

    def emit(item: Any) -> str:
        if item is None:
            return "null"
        if item is True:
            return "true"
        if item is False:
            return "false"
        if isinstance(item, (int, float)):
            return number_text(item)
        if isinstance(item, str):
            return json.dumps(item, ensure_ascii=False, separators=(",", ":"))
        if isinstance(item, list):
            return "[" + ",".join(emit(v) for v in item) + "]"
        return "{" + ",".join(
            json.dumps(key, ensure_ascii=False) + ":" + emit(item[key])
            for key in sorted(item)
        ) + "}"

    return emit(normalize(value)).encode("utf-8")


def domain_hash(tag: str, payload: bytes) -> bytes:
    """SHA-256 over a length-framed domain tag and payload."""
    if not isinstance(tag, str) or not tag:
        raise ValueError("tag must be a non-empty string")
    encoded = tag.encode("utf-8")
    if len(encoded) > MAX_TAG_BYTES:
        raise ValueError("tag is too long")
    if not isinstance(payload, bytes):
        raise TypeError("payload must be bytes")
    framed = len(encoded).to_bytes(2, "big") + encoded + len(payload).to_bytes(8, "big") + payload
    return sha256(b"GAIA\x00" + SCHEMA.encode("ascii") + b"\x00" + framed)


def artifact_digest(source: bytes) -> str:
    """SHA-256 of exact source bytes; do not hash decoded/reformatted text."""
    return sha256_hex(source)


@dataclass(frozen=True)
class MerkleProof:
    leaf_index: int
    leaf_count: int
    siblings: tuple[bytes, ...]


def _leaf_hash(data: bytes) -> bytes:
    return domain_hash("merkle/leaf", data)


def _node_hash(left: bytes, right: bytes) -> bytes:
    if len(left) != 32 or len(right) != 32:
        raise ValueError("Merkle nodes must be 32-byte digests")
    return domain_hash("merkle/node", left + right)


def merkle_root(items: Iterable[bytes]) -> bytes:
    leaves = list(items)
    if not leaves:
        return domain_hash("merkle/empty", b"")
    if len(leaves) > MAX_MERKLE_LEAVES:
        raise ValueError("Merkle tree exceeds leaf limit")
    level = [_leaf_hash(item) for item in leaves]
    while len(level) > 1:
        if len(level) & 1:
            level.append(level[-1])
        level = [_node_hash(level[i], level[i + 1]) for i in range(0, len(level), 2)]
    return level[0]


def merkle_proof(items: Iterable[bytes], leaf_index: int) -> MerkleProof:
    leaves = list(items)
    if not leaves or len(leaves) > MAX_MERKLE_LEAVES:
        raise ValueError("invalid Merkle leaf count")
    if isinstance(leaf_index, bool) or not 0 <= leaf_index < len(leaves):
        raise IndexError("leaf index out of range")
    index = leaf_index
    level = [_leaf_hash(item) for item in leaves]
    siblings: list[bytes] = []
    while len(level) > 1:
        if len(level) & 1:
            level.append(level[-1])
        siblings.append(level[index ^ 1])
        level = [_node_hash(level[i], level[i + 1]) for i in range(0, len(level), 2)]
        index //= 2
    return MerkleProof(leaf_index, len(leaves), tuple(siblings))


def verify_merkle_proof(item: bytes, proof: MerkleProof, expected_root: bytes) -> bool:
    if not isinstance(proof, MerkleProof) or len(expected_root) != 32:
        return False
    if proof.leaf_count < 1 or proof.leaf_count > MAX_MERKLE_LEAVES:
        return False
    if not 0 <= proof.leaf_index < proof.leaf_count:
        return False
    width, index = proof.leaf_count, proof.leaf_index
    current = _leaf_hash(item)
    sibling_pos = 0
    while width > 1:
        if sibling_pos >= len(proof.siblings):
            return False
        sibling = proof.siblings[sibling_pos]
        if len(sibling) != 32:
            return False
        # Odd final node is duplicated by the tree builder.
        if index & 1:
            current = _node_hash(sibling, current)
        else:
            if index + 1 >= width and sibling != current:
                return False
            current = _node_hash(current, sibling)
        index //= 2
        width = (width + 1) // 2
        sibling_pos += 1
    return sibling_pos == len(proof.siblings) and hmac.compare_digest(current, expected_root)


def verify_leading_zero_pow(digest: bytes, zero_bits: int) -> bool:
    """Verify a bounded leading-zero-bit work claim; never performs mining."""
    if not isinstance(digest, bytes) or len(digest) != 32:
        return False
    if isinstance(zero_bits, bool) or not isinstance(zero_bits, int):
        return False
    if not 0 <= zero_bits <= MAX_POW_ZERO_BITS:
        return False
    return int.from_bytes(digest, "big") < (1 << (256 - zero_bits))


def hmac_attest(key: bytes, message: bytes) -> str:
    """Create an HMAC-SHA256 receipt MAC using an externally managed secret."""
    if not isinstance(key, bytes) or len(key) < 32:
        raise ValueError("attestation key must contain at least 32 bytes")
    if not isinstance(message, bytes):
        raise TypeError("message must be bytes")
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def verify_hmac_attestation(key: bytes, message: bytes, signature_hex: str) -> bool:
    if not isinstance(signature_hex, str) or len(signature_hex) != 64:
        return False
    try:
        supplied = bytes.fromhex(signature_hex)
    except ValueError:
        return False
    try:
        expected = bytes.fromhex(hmac_attest(key, message))
    except (TypeError, ValueError):
        return False
    return hmac.compare_digest(supplied, expected)


class HashChain:
    """Small deterministic hash-chain helper for ordered miner event receipts."""
    def __init__(self) -> None:
        self._tip = bytes(32)
        self._records: list[dict[str, Any]] = []

    def append(self, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(event_type, str) or not event_type or len(event_type) > 128:
            raise ValueError("invalid event_type")
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dict")
        core = {
            "sequence": len(self._records),
            "event_type": event_type,
            "payload": payload,
            "previous_hash": self._tip.hex(),
        }
        digest = domain_hash("ledger/record", canonical_json_bytes(core))
        record = dict(core, record_hash=digest.hex())
        self._records.append(record)
        self._tip = digest
        return dict(record)

    @property
    def tip(self) -> str:
        return self._tip.hex()

    def verify(self) -> bool:
        previous = bytes(32)
        for index, record in enumerate(self._records):
            if record.get("sequence") != index or record.get("previous_hash") != previous.hex():
                return False
            core = {k: record[k] for k in ("sequence", "event_type", "payload", "previous_hash")}
            expected = domain_hash("ledger/record", canonical_json_bytes(core))
            if not hmac.compare_digest(expected.hex(), str(record.get("record_hash", ""))):
                return False
            previous = expected
        return hmac.compare_digest(previous, self._tip)
