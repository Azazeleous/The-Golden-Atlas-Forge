"""Validate bounded Tree-sitter worker snapshots without loading parser code.

[SS][TDOC-META-WRAPPER-V8-§-TREE-SITTER-ADAPTER]

This module is an adapter boundary, not a Tree-sitter runtime. It never imports
Tree-sitter, loads a grammar, executes source, or starts a worker. A separately
supervised process may submit a compact JSON snapshot and an isolation receipt.
Those receipt fields are treated as claims until an independent supervisor
verifies their signature and execution evidence.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
import re
from typing import Any

from crypto_commitments import canonical_json_bytes, domain_hash


ADAPTER_ID = "golden-atlas-tree-sitter-snapshot"
ADAPTER_VERSION = "1.0.0"
SNAPSHOT_SCHEMA = "tree-sitter-snapshot/v1"
RECEIPT_SCHEMA = "golden-atlas-parser-worker-receipt/v1"
MAX_SOURCE_BYTES = 2_000_000
MAX_NODES = 50_000
MAX_DEPTH = 256
MAX_MEMORY_LIMIT_BYTES = 1_073_741_824
MAX_CPU_TIME_MS = 30_000
_HEX_256 = re.compile(r"^[0-9a-f]{64}$")
_SLUG = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")


class AdapterValidationError(ValueError):
    """Raised when an untrusted parser snapshot violates the adapter contract."""


def _required_text(record: Mapping[str, Any], key: str, limit: int = 256) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise AdapterValidationError(f"{key} must be a non-empty string of at most {limit} characters")
    return value.strip()


def _bounded_int(value: Any, label: str, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise AdapterValidationError(f"{label} must be an integer")
    if not minimum <= value <= maximum:
        raise AdapterValidationError(f"{label} must be between {minimum} and {maximum}")
    return value


class TreeSitterSnapshotAdapter:
    """Attach a validated, bounded syntax summary to an existing ArtifactEnvelope.

    The worker receipt is not an attestation by itself. Even when its isolation
    claims are true, the result remains UNKNOWN until a separate supervisor
    verifies the receipt against a trusted key and the actual process evidence.
    """

    def __init__(
        self,
        *,
        max_source_bytes: int = MAX_SOURCE_BYTES,
        max_nodes: int = MAX_NODES,
        max_depth: int = MAX_DEPTH,
        max_memory_limit_bytes: int = MAX_MEMORY_LIMIT_BYTES,
        max_cpu_time_ms: int = MAX_CPU_TIME_MS,
    ) -> None:
        limits = (
            ("max_source_bytes", max_source_bytes, 1, MAX_SOURCE_BYTES),
            ("max_nodes", max_nodes, 1, MAX_NODES),
            ("max_depth", max_depth, 1, MAX_DEPTH),
            ("max_memory_limit_bytes", max_memory_limit_bytes, 1, MAX_MEMORY_LIMIT_BYTES),
            ("max_cpu_time_ms", max_cpu_time_ms, 1, MAX_CPU_TIME_MS),
        )
        for label, value, minimum, maximum in limits:
            _bounded_int(value, label, minimum, maximum)
        self.max_source_bytes = max_source_bytes
        self.max_nodes = max_nodes
        self.max_depth = max_depth
        self.max_memory_limit_bytes = max_memory_limit_bytes
        self.max_cpu_time_ms = max_cpu_time_ms

    def adapt(
        self,
        artifact: Any,
        snapshot: Mapping[str, Any],
        worker_receipt: Mapping[str, Any],
    ) -> Any:
        """Return a copied ArtifactEnvelope containing a validated snapshot summary."""
        if not hasattr(artifact, "sha256") or not hasattr(artifact, "byte_length"):
            raise AdapterValidationError("artifact must expose sha256 and byte_length")
        if not isinstance(artifact.sha256, str) or not _HEX_256.fullmatch(artifact.sha256):
            raise AdapterValidationError("artifact sha256 must be lowercase SHA-256 hex")
        source_bytes = _bounded_int(artifact.byte_length, "artifact byte_length", 0, self.max_source_bytes)
        if not isinstance(getattr(artifact, "metadata", None), Mapping):
            raise AdapterValidationError("artifact metadata must be a mapping")
        if not isinstance(snapshot, Mapping):
            raise AdapterValidationError("snapshot must be a mapping")
        if snapshot.get("schema") != SNAPSHOT_SCHEMA:
            raise AdapterValidationError("unsupported Tree-sitter snapshot schema")
        if not isinstance(worker_receipt, Mapping):
            raise AdapterValidationError("worker_receipt must be a mapping")
        if worker_receipt.get("schema") != RECEIPT_SCHEMA:
            raise AdapterValidationError("unsupported parser worker receipt schema")

        language_id = _required_text(snapshot, "language_id", 64)
        if not _SLUG.fullmatch(language_id):
            raise AdapterValidationError("language_id must be a lowercase slug")
        root_type = _required_text(snapshot, "root_type", 128)
        snapshot_digest = _required_text(snapshot, "source_sha256", 64)
        if not _HEX_256.fullmatch(snapshot_digest) or snapshot_digest != artifact.sha256:
            raise AdapterValidationError("snapshot source_sha256 does not match the artifact")
        receipt_digest = _required_text(worker_receipt, "source_sha256", 64)
        if not _HEX_256.fullmatch(receipt_digest) or receipt_digest != artifact.sha256:
            raise AdapterValidationError("worker receipt is not bound to the artifact digest")

        node_count = _bounded_int(snapshot.get("node_count"), "node_count", 1, self.max_nodes)
        error_node_count = _bounded_int(
            snapshot.get("error_node_count"), "error_node_count", 0, node_count
        )
        max_depth = _bounded_int(snapshot.get("max_depth"), "max_depth", 0, self.max_depth)
        start_byte = _bounded_int(snapshot.get("start_byte"), "start_byte", 0, source_bytes)
        end_byte = _bounded_int(snapshot.get("end_byte"), "end_byte", 0, source_bytes)
        if start_byte > end_byte:
            raise AdapterValidationError("snapshot byte range is reversed")
        truncated = snapshot.get("truncated")
        if not isinstance(truncated, bool):
            raise AdapterValidationError("truncated must be a boolean")

        grammar_abi = snapshot.get("grammar_abi")
        if grammar_abi is not None:
            grammar_abi = _bounded_int(grammar_abi, "grammar_abi", 1, 2**31 - 1)

        worker_id = _required_text(worker_receipt, "worker_id")
        receipt_id = _required_text(worker_receipt, "receipt_id")
        completed_at = _required_text(worker_receipt, "completed_at", 64)
        process_isolated = worker_receipt.get("process_isolated")
        network_disabled = worker_receipt.get("network_disabled")
        if not isinstance(process_isolated, bool) or not isinstance(network_disabled, bool):
            raise AdapterValidationError("worker isolation claims must be booleans")
        if not process_isolated or not network_disabled:
            raise AdapterValidationError("parser worker must declare process isolation and disabled networking")

        memory_limit_bytes = _bounded_int(
            worker_receipt.get("memory_limit_bytes"),
            "memory_limit_bytes",
            1,
            self.max_memory_limit_bytes,
        )
        cpu_time_ms = _bounded_int(
            worker_receipt.get("cpu_time_ms"),
            "cpu_time_ms",
            1,
            self.max_cpu_time_ms,
        )

        tree_sitter_metadata = {
            "adapter_id": ADAPTER_ID,
            "adapter_version": ADAPTER_VERSION,
            "snapshot_schema": SNAPSHOT_SCHEMA,
            "language_id": language_id,
            "root_type": root_type,
            "grammar_abi": grammar_abi,
            "node_count": node_count,
            "error_node_count": error_node_count,
            "max_depth": max_depth,
            "byte_range": [start_byte, end_byte],
            "truncated": truncated,
            "source_sha256": artifact.sha256,
            "snapshot_commitment": domain_hash("tree-sitter/snapshot", canonical_json_bytes(dict(snapshot))).hex(),
            "worker_receipt_commitment": domain_hash("tree-sitter/worker-receipt", canonical_json_bytes(dict(worker_receipt))).hex(),
            "worker": {
                "worker_id": worker_id,
                "receipt_id": receipt_id,
                "completed_at": completed_at,
                "process_isolated_claim": process_isolated,
                "network_disabled_claim": network_disabled,
                "memory_limit_bytes_claim": memory_limit_bytes,
                "cpu_time_ms_claim": cpu_time_ms,
            },
            "status": "truncated_snapshot" if truncated else "snapshot_validated",
            "evidence_state": "UNKNOWN",
            "verification_note": (
                "Snapshot fields and source binding validated locally. Worker isolation "
                "claims are unverified; no parser or grammar code was loaded by this adapter."
            ),
        }
        metadata = dict(artifact.metadata)
        metadata["tree_sitter"] = tree_sitter_metadata
        try:
            return replace(artifact, metadata=metadata)
        except TypeError as exc:
            raise AdapterValidationError("artifact must be a dataclass envelope") from exc
