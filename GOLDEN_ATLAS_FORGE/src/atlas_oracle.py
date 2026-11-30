"""Unified Atlas + Oracle facade and deterministic graph projection.

[SS][TDOC-META-WRAPPER-V8-§-GOLDEN-ATLAS-ORACLE]

Atlas owns discovery and graph projections; Oracle owns deterministic scoring,
policy routing and proposal governance. This facade composes both over one
ProvenanceLedger without making remote project observations trusted by default.
"""
from __future__ import annotations

from hashlib import sha256
from typing import Any

from golden_atlas import Candidate, OracleDecisionEngine
from project_federation import ProjectFederation
from provenance_ledger import ProvenanceLedger, canonical_json_bytes


class AtlasGraphProjector:
    """Build a deterministic, payload-minimized graph from ledger evidence."""

    def __init__(self, ledger: ProvenanceLedger):
        self.ledger = ledger

    def snapshot(self, federation: ProjectFederation) -> dict[str, Any]:
        records = self.ledger.read_records()
        projects = {row["project_id"]: row for row in federation.list_projects()}
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, str]] = []

        for project_id, project in sorted(projects.items()):
            nodes.append({
                "id": f"project:{project_id}",
                "kind": "project",
                "label": project["title"],
                "role": project["role"],
                "status": project["status"],
                "access_mode": project["access_mode"],
            })

        for record in records:
            event_type = record["event_type"]
            payload = record["payload"]
            if event_type == "federation.event.accepted":
                project_id = payload.get("project_id")
                event_id = payload.get("event_id")
                if not isinstance(project_id, str) or not isinstance(event_id, str):
                    continue
                node_id = f"event:{event_id}"
                nodes.append({
                    "id": node_id,
                    "kind": "observation",
                    "label": payload.get("event_type", "observation"),
                    "evidence_state": record["evidence_state"],
                    "sequence": record["sequence"],
                    "record_hash": record["record_hash"],
                    "payload_sha256": payload.get("payload_sha256"),
                    "origin_attestation": payload.get("origin_attestation", "UNVERIFIED"),
                })
                edges.append({"source": f"project:{project_id}", "target": node_id, "kind": "emitted"})
            elif event_type == "oracle.decision":
                fingerprint = payload.get("fingerprint")
                if not isinstance(fingerprint, str):
                    continue
                candidate_id = f"candidate:{payload.get('candidate', 'unknown')}"
                decision_id = f"decision:{fingerprint}"
                nodes.append({
                    "id": candidate_id,
                    "kind": "candidate",
                    "label": str(payload.get("candidate", "unknown")),
                })
                nodes.append({
                    "id": decision_id,
                    "kind": "decision",
                    "label": str(payload.get("route", "UNKNOWN")),
                    "score": payload.get("score"),
                    "policy_version": payload.get("policy_version"),
                    "evidence_state": record["evidence_state"],
                    "sequence": record["sequence"],
                    "record_hash": record["record_hash"],
                })
                edges.append({"source": candidate_id, "target": decision_id, "kind": "evaluated_as"})

        # Stable IDs can appear more than once in historical ledger records.
        unique_nodes = {node["id"]: node for node in nodes}
        unique_edges = {
            (edge["source"], edge["target"], edge["kind"]): edge for edge in edges
        }
        ordered_nodes = [unique_nodes[key] for key in sorted(unique_nodes)]
        ordered_edges = [unique_edges[key] for key in sorted(unique_edges)]
        ledger_status = self.ledger.verify()
        graph_body = {
            "schema": "golden-atlas-graph-snapshot/v1",
            "ledger_tip": ledger_status["chain_tip"],
            "ledger_merkle_root": ledger_status["merkle_root"],
            "ledger_valid": ledger_status["valid"],
            "nodes": ordered_nodes,
            "edges": ordered_edges,
        }
        graph_body["graph_sha256"] = sha256(canonical_json_bytes(graph_body)).hexdigest()
        graph_body["boot_scene"] = {
            "renderer": "graph_projection",
            "entry_node": "project:lifeline" if "lifeline" in projects else None,
            "node_count": len(ordered_nodes),
            "edge_count": len(ordered_edges),
            "trust_state": "LOCAL_UNANCHORED",
        }
        return graph_body


class GoldenAtlasOracle:
    """One entry point for project discovery, graphing and Oracle decisions."""

    def __init__(self, ledger: ProvenanceLedger):
        self.ledger = ledger
        self.atlas = ProjectFederation(ledger)
        self.graph = AtlasGraphProjector(ledger)
        self.oracle = OracleDecisionEngine()

    def initialize_projects(self) -> list[str]:
        return self.atlas.register_initial_projects()

    def ingest_project_observation(self, project_id: str, event_type: str,
                                   payload: dict[str, Any], *, event_id: str,
                                   source_ref: str | None = None) -> dict[str, Any]:
        return self.atlas.ingest(
            project_id, event_type, payload, event_id=event_id,
            evidence_state="PROPOSED", evidence_level="L1_SOURCE",
            source_ref=source_ref,
        )

    def evaluate(self, candidate: Candidate):
        return self.oracle.decide(candidate, ledger=self.ledger)

    def graph_snapshot(self) -> dict[str, Any]:
        return self.graph.snapshot(self.atlas)
