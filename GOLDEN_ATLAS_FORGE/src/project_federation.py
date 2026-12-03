"""Federated project and sparse-corpus integration for Golden Atlas Oracle.

[SS][TDOC-META-WRAPPER-V8-§-GOLDEN-ATLAS-FEDERATION]

This module registers project adapters, normalizes bounded observations, and
records them in the local provenance ledger. It does not connect to Google AI
Studio, mount disk images, execute project code, move funds, or claim remote
attestation. Network and UI adapters must be supplied by separately reviewed
connectors.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
from typing import Any, Mapping

from provenance_ledger import ProvenanceLedger, canonical_json_bytes

SCHEMA = "golden-atlas-federation-event/v1"
MANIFEST_SCHEMA = "golden-atlas-sparsebundle-manifest/v1"
MAX_EVENT_BYTES = 256 * 1024
MAX_PROJECTS = 64
MAX_CHUNKS = 1_000_000
MAX_CORPUS_BYTES = 2 * 1024 * 1024 * 1024 * 1024
MAX_CHUNK_BYTES = 64 * 1024 * 1024
HEX_256 = re.compile(r"^[0-9a-f]{64}$")
PROJECT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")
EVENT_TYPES = {
    "project.snapshot",
    "project.health",
    "project.capability",
    "project.build_receipt",
    "project.test_receipt",
    "project.accessibility",
    "project.graph_observation",
    "corpus.inventory",
    "corpus.chunk_verified",
}
EVIDENCE_STATES = {"UNKNOWN", "PROPOSED", "INFERRED", "VERIFIED", "BLOCKED"}
EVIDENCE_LEVELS = {"L0_CONCEPT", "L1_SOURCE", "L2_EXECUTABLE", "L3_INTEGRATED", "L4_RELEASE", "L5_DISTRIBUTED"}


@dataclass(frozen=True)
class ProjectEndpoint:
    project_id: str
    title: str
    provider: str
    role: str
    url: str
    access_mode: str = "read_only"
    capabilities: tuple[str, ...] = ()
    status: str = "DISCOVERED"

    def validate(self) -> None:
        if not PROJECT_ID.fullmatch(self.project_id):
            raise ValueError("invalid project_id")
        if self.provider not in {"google_ai_studio", "github", "local_node", "custom"}:
            raise ValueError("unsupported provider")
        if self.access_mode not in {"read_only", "proposal_only", "human_gated_write"}:
            raise ValueError("invalid access_mode")
        if not self.title.strip() or not self.role.strip() or not self.url.startswith("https://"):
            raise ValueError("project title, role and HTTPS URL are required")
        if len(self.capabilities) > 32 or any(not item.strip() or len(item) > 80 for item in self.capabilities):
            raise ValueError("invalid capabilities")


INITIAL_PROJECTS = (
    ProjectEndpoint(
        "lifeline", "lifeline", "google_ai_studio", "core_lifeline_interface",
        "https://aistudio.google.com/apps/18e67d98-3096-4f81-a634-b5f0942f63e9",
        "read_only", ("voice_transcription", "terminal_visual_bus", "nexus_canvas",
        "quantum_hash_monitor", "sparsebundle_ui", "voice_command_router"),
    ),
    ProjectEndpoint(
        "geminisland", "Remix GeminIsland", "google_ai_studio", "creative_world_engine",
        "https://aistudio.google.com/apps/94e27435-a47c-4e0a-8001-00e07816e5f9",
        "read_only", ("world_store", "voxel_world", "navigation", "space_view"),
    ),
    ProjectEndpoint(
        "living-data-dashboard", "The Living Data Dashboard", "google_ai_studio",
        "telemetry_and_data_views",
        "https://aistudio.google.com/apps/b3d64cc7-96d2-4856-aa90-0923eb40cea3",
        "read_only", ("data_dashboard", "telemetry", "data_visualization"),
    ),
    ProjectEndpoint(
        "cryptic-nexus-axis", "Cryptic-Nexus-Axis", "google_ai_studio",
        "graph_mining_and_computation",
        "https://aistudio.google.com/apps/b7da95cb-d093-48f1-b8cb-ac8eaa16f311",
        "read_only", ("module_registry", "mining_orchestration", "arbitrage_analysis",
        "merkle_graph", "accessibility_kernel", "sparsebundle_types"),
    ),
    ProjectEndpoint(
        "multiplexed-accessibility", "Multiplexed Accessibility Term",
        "google_ai_studio", "accessibility_and_federation_shell",
        "https://aistudio.google.com/apps/27b46e99-dd93-405e-93b2-62c316e5a61a",
        "read_only", ("screen_reader_overlay", "underlay_browser", "voice_access",
        "module_registry", "versioned_event_contracts", "vfs"),
    ),
)


class FederationError(ValueError):
    """Raised when an untrusted project event or corpus manifest is invalid."""


class ProjectFederation:
    """Bounded registry and event ingress for connected project adapters."""

    def __init__(self, ledger: ProvenanceLedger, *, max_projects: int = MAX_PROJECTS):
        if not isinstance(ledger, ProvenanceLedger):
            raise TypeError("ledger must be a ProvenanceLedger")
        if not 1 <= max_projects <= MAX_PROJECTS:
            raise ValueError("max_projects is outside the supported bound")
        self.ledger = ledger
        self.max_projects = max_projects
        self._projects: dict[str, ProjectEndpoint] = {}
        rows = self.ledger.read_records()
        # Rehydrate registry and idempotency state after process restart.
        for row in rows:
            payload = row.get("payload", {})
            if row.get("event_type") == "federation.project.registered" and isinstance(payload, dict):
                try:
                    endpoint = ProjectEndpoint(
                        project_id=payload["project_id"],
                        title=payload.get("title", payload["project_id"]),
                        provider=payload["provider"],
                        role=payload["role"],
                        url=payload["url"],
                        access_mode=payload["access_mode"],
                        capabilities=tuple(payload.get("capabilities", ())),
                        status=payload.get("status", "DISCOVERED"),
                    )
                    endpoint.validate()
                    self._projects[endpoint.project_id] = endpoint
                except (KeyError, TypeError, ValueError):
                    # Legacy or malformed registration rows remain in the ledger
                    # but are not promoted into the active in-memory registry.
                    continue
        self._event_ids: set[str] = {
            row["payload"]["event_id"]
            for row in rows
            if row.get("event_type") == "federation.event.accepted"
            and isinstance(row.get("payload"), dict)
            and isinstance(row["payload"].get("event_id"), str)
        }

    def register(self, endpoint: ProjectEndpoint) -> str:
        endpoint.validate()
        if endpoint.project_id not in self._projects and len(self._projects) >= self.max_projects:
            raise FederationError("project registry capacity reached")
        existing = self._projects.get(endpoint.project_id)
        if existing is not None and existing != endpoint:
            raise FederationError("project_id already registered with different metadata")
        if existing == endpoint:
            return endpoint.project_id
        self._projects[endpoint.project_id] = endpoint
        self.ledger.append(
            "federation.project.registered",
            {"project_id": endpoint.project_id, "title": endpoint.title,
             "provider": endpoint.provider, "role": endpoint.role, "url": endpoint.url,
             "access_mode": endpoint.access_mode, "capabilities": list(endpoint.capabilities),
             "status": endpoint.status},
            evidence_state="PROPOSED", evidence_level="L1_SOURCE",
        )
        return endpoint.project_id

    def register_initial_projects(self) -> list[str]:
        return [self.register(endpoint) for endpoint in INITIAL_PROJECTS]

    def list_projects(self) -> list[dict[str, Any]]:
        return [
            {"project_id": item.project_id, "title": item.title, "provider": item.provider,
             "role": item.role, "url": item.url, "access_mode": item.access_mode,
             "capabilities": list(item.capabilities), "status": item.status}
            for item in sorted(self._projects.values(), key=lambda value: value.project_id)
        ]

    def ingest(self, project_id: str, event_type: str, payload: Mapping[str, Any],
               *, event_id: str, evidence_state: str = "UNKNOWN",
               evidence_level: str = "L1_SOURCE", source_ref: str | None = None) -> dict[str, Any]:
        endpoint = self._projects.get(project_id)
        if endpoint is None:
            raise FederationError("unknown project_id")
        if endpoint.access_mode == "read_only" and event_type.endswith(".command"):
            raise FederationError("read-only project adapter cannot submit commands")
        if event_type not in EVENT_TYPES:
            raise FederationError("event_type is not in the federation allowlist")
        if not isinstance(event_id, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{8,128}", event_id):
            raise FederationError("event_id must be a bounded stable identifier")
        if event_id in self._event_ids:
            raise FederationError("duplicate event_id")
        if evidence_state not in EVIDENCE_STATES or evidence_level not in EVIDENCE_LEVELS:
            raise FederationError("invalid evidence classification")
        if not isinstance(payload, Mapping):
            raise FederationError("payload must be an object")
        normalized_payload = dict(payload)
        try:
            encoded = canonical_json_bytes(normalized_payload)
        except (TypeError, ValueError) as exc:
            raise FederationError(f"payload is not canonical JSON: {exc}") from exc
        if len(encoded) > MAX_EVENT_BYTES:
            raise FederationError("event payload exceeds the configured byte limit")
        envelope = {
            "schema": SCHEMA,
            "event_id": event_id,
            "project_id": project_id,
            "event_type": event_type,
            "payload_sha256": sha256(encoded).hexdigest(),
            "payload": normalized_payload,
            "source_ref": source_ref,
            "origin_attestation": "UNVERIFIED",
        }
        record = self.ledger.append(
            "federation.event.accepted", envelope,
            evidence_state=evidence_state, evidence_level=evidence_level,
        )
        self._event_ids.add(event_id)
        return record


@dataclass(frozen=True)
class ChunkRecord:
    path: str
    size_bytes: int
    sha256_hex: str


class SparsebundleManifest:
    """Validate and stream-verify a manifest without mounting or extracting it."""

    def __init__(self, manifest: Mapping[str, Any]):
        if not isinstance(manifest, Mapping) or manifest.get("schema") != MANIFEST_SCHEMA:
            raise FederationError("unsupported sparsebundle manifest schema")
        bundle_id = manifest.get("bundle_id")
        partition_id = manifest.get("partition_id")
        band_size = manifest.get("band_size_bytes")
        chunks = manifest.get("chunks")
        if not isinstance(bundle_id, str) or not PROJECT_ID.fullmatch(bundle_id):
            raise FederationError("invalid bundle_id")
        if not isinstance(partition_id, str) or not PROJECT_ID.fullmatch(partition_id):
            raise FederationError("invalid partition_id")
        if isinstance(band_size, bool) or not isinstance(band_size, int) or not 4096 <= band_size <= MAX_CHUNK_BYTES:
            raise FederationError("band_size_bytes must be between 4 KiB and 64 MiB")
        if not isinstance(chunks, list) or not 1 <= len(chunks) <= MAX_CHUNKS:
            raise FederationError("chunks must be a bounded non-empty list")
        parsed: list[ChunkRecord] = []
        seen: set[str] = set()
        for item in chunks:
            if not isinstance(item, Mapping):
                raise FederationError("chunk entries must be objects")
            path = item.get("path")
            size = item.get("size_bytes")
            digest = item.get("sha256")
            if not isinstance(path, str) or not path or len(path) > 512:
                raise FederationError("invalid chunk path")
            relative = PurePosixPath(path)
            if relative.is_absolute() or any(part in {"", ".", ".."} for part in relative.parts):
                raise FederationError("chunk path must be normalized and relative")
            if path in seen:
                raise FederationError("duplicate chunk path")
            if isinstance(size, bool) or not isinstance(size, int) or not 0 <= size <= band_size:
                raise FederationError("chunk size exceeds band limit")
            if not isinstance(digest, str) or not HEX_256.fullmatch(digest):
                raise FederationError("chunk sha256 must be lowercase SHA-256 hex")
            seen.add(path)
            parsed.append(ChunkRecord(path, size, digest))
        self.bundle_id = bundle_id
        self.partition_id = partition_id
        self.band_size_bytes = band_size
        self.chunks = tuple(parsed)
        self.total_bytes = sum(chunk.size_bytes for chunk in parsed)
        if self.total_bytes > MAX_CORPUS_BYTES:
            raise FederationError("manifest exceeds the 2 TiB corpus bound")
        self.manifest_sha256 = sha256(canonical_json_bytes(dict(manifest))).hexdigest()

    def verify_files(self, root: str | Path) -> list[dict[str, Any]]:
        """Hash each listed file in bounded blocks; reject symlinks and path escapes."""
        base = Path(root).resolve(strict=True)
        results = []
        for chunk in self.chunks:
            candidate = base.joinpath(*PurePosixPath(chunk.path).parts)
            current = base
            for part in PurePosixPath(chunk.path).parts:
                current = current / part
                if current.is_symlink():
                    raise FederationError(f"symlink chunk rejected: {chunk.path}")
            resolved = candidate.resolve(strict=True)
            if os.path.commonpath((str(base), str(resolved))) != str(base):
                raise FederationError(f"chunk escapes corpus root: {chunk.path}")
            if not resolved.is_file():
                raise FederationError(f"chunk is not a regular file: {chunk.path}")
            size = resolved.stat().st_size
            if size != chunk.size_bytes:
                raise FederationError(f"chunk size mismatch: {chunk.path}")
            digest = sha256()
            with resolved.open("rb") as stream:
                while True:
                    block = stream.read(1024 * 1024)
                    if not block:
                        break
                    digest.update(block)
            actual = digest.hexdigest()
            if actual != chunk.sha256_hex:
                raise FederationError(f"chunk digest mismatch: {chunk.path}")
            results.append({"path": chunk.path, "size_bytes": size, "sha256": actual,
                            "status": "VERIFIED"})
        return results
