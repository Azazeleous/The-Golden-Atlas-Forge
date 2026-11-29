"""Append-only, locally verifiable provenance ledger for Golden Atlas Forge.

The ledger records decisions, proposals, approvals and compensating rollback
events. It never authorizes source adoption by itself and does not claim an
external trust anchor. One writer process per ledger file is required.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
import threading
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SCHEMA = "golden-atlas-provenance-ledger/v1"
MAX_RECORD_BYTES = 1_048_576
ZERO_HASH = "0" * 64
EVENT_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,127}$")
HASH_RE = re.compile(r"^[0-9a-f]{64}$")
EVIDENCE_STATES = {"VERIFIED", "INFERRED", "PROPOSED", "BLOCKED", "UNKNOWN"}
EVIDENCE_LEVELS = {
    "L0_CONCEPT", "L1_SOURCE", "L2_EXECUTABLE",
    "L3_INTEGRATED", "L4_RELEASE", "L5_DISTRIBUTED",
}
DOMAIN_RECORD = b"GAIA/GOLDEN-ATLAS/LEDGER-RECORD/v1\\0"
DOMAIN_LEAF = b"GAIA/GOLDEN-ATLAS/MERKLE-LEAF/v1\\0"
DOMAIN_NODE = b"GAIA/GOLDEN-ATLAS/MERKLE-NODE/v1\\0"
DOMAIN_EMPTY = b"GAIA/GOLDEN-ATLAS/MERKLE-EMPTY/v1\\0"

RECORD_KEYS = {
    "sequence", "recorded_at", "event_type", "payload",
    "evidence_state", "evidence_level", "approval_ref",
    "rollback_of", "rollback_note", "previous_hash", "record_hash",
}
CORE_KEYS = RECORD_KEYS - {"record_hash"}


def _normalize_json(value: Any) -> Any:
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, list):
        return [_normalize_json(item) for item in value]
    if isinstance(value, dict):
        normalized = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError("JSON object keys must be strings")
            normalized_key = unicodedata.normalize("NFC", key)
            if normalized_key in normalized:
                raise ValueError("duplicate object keys after Unicode NFC normalization")
            normalized[normalized_key] = _normalize_json(item)
        return normalized
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("non-finite JSON numbers are not permitted")
        return value
    raise TypeError(f"unsupported JSON value type: {type(value).__name__}")


def canonical_json_bytes(value: Any) -> bytes:
    normalized = _normalize_json(value)
    return json.dumps(
        normalized,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _strict_json_loads(raw: str) -> Any:
    def reject_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError(f"invalid JSON constant: {value}")

    return json.loads(
        raw,
        object_pairs_hook=reject_duplicates,
        parse_constant=reject_constant,
    )


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _hash(domain: bytes, payload: bytes) -> str:
    return hashlib.sha256(domain + payload).hexdigest()


def merkle_root(record_hashes: list[str]) -> str:
    """Return a domain-separated Merkle root over ordered 32-byte record hashes."""
    if not record_hashes:
        return _hash(DOMAIN_EMPTY, b"")
    level = []
    for digest in record_hashes:
        if not isinstance(digest, str) or not HASH_RE.fullmatch(digest):
            raise ValueError("Merkle leaves must be 64-character lowercase SHA-256 hashes")
        level.append(hashlib.sha256(DOMAIN_LEAF + bytes.fromhex(digest)).digest())
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [
            hashlib.sha256(DOMAIN_NODE + level[index] + level[index + 1]).digest()
            for index in range(0, len(level), 2)
        ]
    return level[0].hex()


class ProvenanceLedger:
    """Single-writer JSONL ledger with hash-chain verification and local checkpoints."""

    def __init__(
        self,
        ledger_path: str | Path,
        checkpoint_path: str | Path | None = None,
        *,
        max_record_bytes: int = MAX_RECORD_BYTES,
    ):
        if max_record_bytes < 256:
            raise ValueError("max_record_bytes must be at least 256")
        self.ledger_path = Path(ledger_path)
        self.checkpoint_path = (
            Path(checkpoint_path)
            if checkpoint_path is not None
            else self.ledger_path.with_suffix(self.ledger_path.suffix + ".checkpoint.json")
        )
        self.max_record_bytes = max_record_bytes
        self._lock = threading.RLock()

    def _read_records(self) -> list[dict[str, Any]]:
        if not self.ledger_path.exists():
            return []
        raw = self.ledger_path.read_bytes()
        if raw and not raw.endswith(b"\\n"):
            raise ValueError("ledger ends with an incomplete record")
        records = []
        for line_number, line in enumerate(raw.splitlines(), start=1):
            if not line:
                raise ValueError(f"blank ledger line {line_number}")
            record = _strict_json_loads(line.decode("utf-8"))
            if not isinstance(record, dict) or canonical_json_bytes(record) != line:
                raise ValueError(f"non-canonical ledger record at line {line_number}")
            records.append(record)
        return records

    def _verify_records(self, records: list[dict[str, Any]]) -> dict[str, Any]:
        previous = ZERO_HASH
        hashes: list[str] = []
        seen: set[str] = set()
        for index, record in enumerate(records):
            if set(record) != RECORD_KEYS:
                raise ValueError(f"unexpected or missing fields at sequence {index}")
            if record["sequence"] != index:
                raise ValueError(f"sequence discontinuity at {index}")
            event_type = record["event_type"]
            if not isinstance(event_type, str) or not EVENT_RE.fullmatch(event_type):
                raise ValueError(f"invalid event_type at sequence {index}")
            if record["evidence_state"] not in EVIDENCE_STATES:
                raise ValueError(f"invalid evidence_state at sequence {index}")
            if record["evidence_level"] not in EVIDENCE_LEVELS:
                raise ValueError(f"invalid evidence_level at sequence {index}")
            if record["previous_hash"] != previous:
                raise ValueError(f"previous-hash mismatch at sequence {index}")
            timestamp = record["recorded_at"]
            try:
                parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
                    raise ValueError("timestamp must be UTC")
            except Exception as exc:
                raise ValueError(f"invalid UTC timestamp at sequence {index}") from exc
            if not isinstance(record["payload"], dict):
                raise ValueError(f"payload must be an object at sequence {index}")
            approval_ref = record["approval_ref"]
            if approval_ref is not None and (not isinstance(approval_ref, str) or not approval_ref.strip()):
                raise ValueError(f"invalid approval_ref at sequence {index}")
            if event_type.endswith(".approved") and not approval_ref:
                raise ValueError(f"approval reference required at sequence {index}")
            rollback_of = record["rollback_of"]
            rollback_note = record["rollback_note"]
            if event_type == "rollback.compensating":
                if not isinstance(rollback_of, str) or not HASH_RE.fullmatch(rollback_of):
                    raise ValueError(f"rollback target hash required at sequence {index}")
                if rollback_of not in seen or not isinstance(rollback_note, str) or not rollback_note.strip():
                    raise ValueError(f"rollback target/note invalid at sequence {index}")
            elif rollback_of is not None or rollback_note is not None:
                raise ValueError(f"rollback fields are reserved for compensating events at sequence {index}")
            core = {key: record[key] for key in CORE_KEYS}
            expected = _hash(DOMAIN_RECORD, canonical_json_bytes(core))
            if record["record_hash"] != expected:
                raise ValueError(f"record hash mismatch at sequence {index}")
            previous = expected
            hashes.append(expected)
            seen.add(expected)
        return {
            "record_count": len(records),
            "chain_tip": previous,
            "record_hashes": hashes,
            "merkle_root": merkle_root(hashes),
        }

    def read_records(self) -> list[dict[str, Any]]:
        with self._lock:
            return self._read_records()

    def append(
        self,
        event_type: str,
        payload: dict[str, Any],
        *,
        evidence_state: str = "UNKNOWN",
        evidence_level: str = "L0_CONCEPT",
        approval_ref: str | None = None,
        rollback_of: str | None = None,
        rollback_note: str | None = None,
    ) -> dict[str, Any]:
        if not isinstance(event_type, str) or not EVENT_RE.fullmatch(event_type):
            raise ValueError("event_type must match [a-z0-9][a-z0-9._-]{0,127}")
        if evidence_state not in EVIDENCE_STATES:
            raise ValueError("unknown evidence_state")
        if evidence_level not in EVIDENCE_LEVELS:
            raise ValueError("unknown evidence_level")
        if not isinstance(payload, dict):
            raise TypeError("payload must be an object")
        payload_bytes = canonical_json_bytes(payload)
        if len(payload_bytes) > self.max_record_bytes:
            raise ValueError("payload exceeds configured record limit")
        if event_type.endswith(".approved") and not approval_ref:
            raise ValueError("approval_ref is required for approval events")
        if event_type == "rollback.compensating":
            if not rollback_of or not rollback_note or not rollback_note.strip():
                raise ValueError("compensating rollback requires a target hash and note")
        elif rollback_of is not None or rollback_note is not None:
            raise ValueError("rollback fields are reserved for rollback.compensating")
        if approval_ref is not None and (not isinstance(approval_ref, str) or not approval_ref.strip()):
            raise ValueError("approval_ref must be a non-empty string")

        with self._lock:
            records = self._read_records()
            verified = self._verify_records(records)
            if self.checkpoint_path.exists():
                status = self.verify()["checkpoint_status"]
                if status == "MISMATCH":
                    raise ValueError("checkpoint mismatch; refusing to append")
            known_hashes = set(verified["record_hashes"])
            if rollback_of is not None and rollback_of not in known_hashes:
                raise ValueError("rollback target is not present in the verified ledger")
            core = {
                "sequence": len(records),
                "recorded_at": _utc_now(),
                "event_type": event_type,
                "payload": _normalize_json(payload),
                "evidence_state": evidence_state,
                "evidence_level": evidence_level,
                "approval_ref": approval_ref,
                "rollback_of": rollback_of,
                "rollback_note": rollback_note,
                "previous_hash": verified["chain_tip"],
            }
            record = {
                **core,
                "record_hash": _hash(DOMAIN_RECORD, canonical_json_bytes(core)),
            }
            encoded = canonical_json_bytes(record) + b"\\n"
            if len(encoded) > self.max_record_bytes:
                raise ValueError("record exceeds configured byte limit")
            self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(self.ledger_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            try:
                remaining = memoryview(encoded)
                while remaining:
                    written = os.write(fd, remaining)
                    if written <= 0:
                        raise OSError("short write while appending ledger record")
                    remaining = remaining[written:]
                os.fsync(fd)
            finally:
                os.close(fd)
            return record

    def _atomic_write(self, path: Path, content: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            if os.name != "nt":
                os.chmod(temporary, 0o600)
            os.replace(temporary, path)
            if os.name != "nt":
                directory_fd = os.open(path.parent, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
        except Exception:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise

    def checkpoint(self) -> dict[str, Any]:
        with self._lock:
            records = self._read_records()
            summary = self._verify_records(records)
            checkpoint = {
                "schema": SCHEMA,
                "created_at": _utc_now(),
                "record_count": summary["record_count"],
                "chain_tip": summary["chain_tip"],
                "merkle_root": summary["merkle_root"],
                "checkpoint_status": "LOCAL_UNANCHORED",
            }
            self._atomic_write(self.checkpoint_path, canonical_json_bytes(checkpoint) + b"\\n")
            return checkpoint

    def verify(self) -> dict[str, Any]:
        with self._lock:
            records = self._read_records()
            summary = self._verify_records(records)
            checkpoint_status = "MISSING"
            checkpoint_count = None
            if self.checkpoint_path.exists():
                checkpoint = _strict_json_loads(self.checkpoint_path.read_text("utf-8"))
                if checkpoint.get("schema") != SCHEMA:
                    checkpoint_status = "MISMATCH"
                else:
                    checkpoint_count = checkpoint.get("record_count")
                    if not isinstance(checkpoint_count, int) or not 0 <= checkpoint_count <= len(records):
                        checkpoint_status = "MISMATCH"
                    else:
                        prefix_hashes = summary["record_hashes"][:checkpoint_count]
                        prefix_tip = prefix_hashes[-1] if prefix_hashes else ZERO_HASH
                        prefix_root = merkle_root(prefix_hashes)
                        if (
                            checkpoint.get("chain_tip") != prefix_tip
                            or checkpoint.get("merkle_root") != prefix_root
                        ):
                            checkpoint_status = "MISMATCH"
                        elif checkpoint_count < len(records):
                            checkpoint_status = "STALE"
                        else:
                            checkpoint_status = "CURRENT"
            return {
                "valid": checkpoint_status != "MISMATCH",
                "record_count": summary["record_count"],
                "chain_tip": summary["chain_tip"],
                "merkle_root": summary["merkle_root"],
                "checkpoint_status": checkpoint_status,
                "checkpoint_record_count": checkpoint_count,
                "trust_anchor": "LOCAL_UNANCHORED",
            }

    def append_compensation(
        self,
        target_record_hash: str,
        note: str,
        compensation: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not isinstance(note, str) or not note.strip():
            raise ValueError("rollback note is required")
        return self.append(
            "rollback.compensating",
            {
                "target_record_hash": target_record_hash,
                "note": note.strip(),
                "compensation": compensation or {},
            },
            evidence_state="PROPOSED",
            evidence_level="L0_CONCEPT",
            rollback_of=target_record_hash,
            rollback_note=note.strip(),
        )
