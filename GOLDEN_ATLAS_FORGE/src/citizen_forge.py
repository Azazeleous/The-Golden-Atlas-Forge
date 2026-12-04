"""Governed citizen blueprint materialization for GAIA / NEXUS.

This module creates bounded software-agent records from reviewed blueprints.
It does not invoke an LLM, execute candidate code, provision storage, or claim
that a generated record is an active or conscious agent.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
import re
from typing import Callable, Iterable, Mapping, Protocol
import uuid

BLUEPRINT_SCHEMA = "gaia.citizen-blueprints.v1"
CITIZEN_SCHEMA = "gaia.citizen-record.v1"
MAX_BLUEPRINT_BYTES = 128 * 1024
MAX_BLUEPRINTS = 64
MAX_CITIZENS_PER_BATCH = 256
BLUEPRINT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")
CITIZEN_TOKEN = re.compile(r"^[0-9a-f]{32}$")


class CitizenForgeError(ValueError):
    """Raised when a blueprint or citizen-generation request is invalid."""


class LedgerSink(Protocol):
    def append(
        self,
        event_type: str,
        payload: dict,
        *,
        evidence_state: str = "UNKNOWN",
        evidence_level: str = "L0_CONCEPT",
        approval_ref: str | None = None,
    ) -> dict: ...


def canonical_json_bytes(value: object) -> bytes:
    """Serialize stable UTF-8 JSON for reproducible blueprint commitments."""
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


@dataclass(frozen=True)
class CitizenBlueprint:
    blueprint_id: str
    role: str
    district: str
    objective: str
    skills: tuple[str, ...]
    temperament: str
    capabilities: tuple[str, ...] = ()

    def validate(self) -> None:
        if not BLUEPRINT_ID.fullmatch(self.blueprint_id):
            raise CitizenForgeError("invalid blueprint_id")
        for label, value, limit in (
            ("role", self.role, 80),
            ("district", self.district, 80),
            ("objective", self.objective, 240),
            ("temperament", self.temperament, 80),
        ):
            if not isinstance(value, str) or not value.strip() or len(value) > limit:
                raise CitizenForgeError("invalid " + label)
        for label, values in (("skills", self.skills), ("capabilities", self.capabilities)):
            if len(values) > 16:
                raise CitizenForgeError(label + " exceeds the 16-item limit")
            if any(not isinstance(item, str) or not item.strip() or len(item) > 80 for item in values):
                raise CitizenForgeError("invalid " + label + " entry")
            if len(set(values)) != len(values):
                raise CitizenForgeError("duplicate " + label + " entry")

    @classmethod
    def from_mapping(cls, value: Mapping[str, object]) -> "CitizenBlueprint":
        allowed = {
            "blueprint_id", "role", "district", "objective",
            "skills", "temperament", "capabilities",
        }
        required = {"blueprint_id", "role", "district", "objective", "skills", "temperament"}
        if not isinstance(value, Mapping) or not required.issubset(value):
            raise CitizenForgeError("blueprint is missing required fields")
        if set(value) - allowed:
            raise CitizenForgeError("blueprint contains unsupported fields")
        skills = value["skills"]
        capabilities = value.get("capabilities", [])
        if not isinstance(skills, list) or not isinstance(capabilities, list):
            raise CitizenForgeError("skills and capabilities must be arrays")
        blueprint = cls(
            blueprint_id=str(value["blueprint_id"]),
            role=str(value["role"]),
            district=str(value["district"]),
            objective=str(value["objective"]),
            skills=tuple(skills),
            temperament=str(value["temperament"]),
            capabilities=tuple(capabilities),
        )
        blueprint.validate()
        return blueprint


@dataclass(frozen=True)
class CitizenRecord:
    schema: str
    citizen_id: str
    blueprint_id: str
    role: str
    district: str
    objective: str
    skills: tuple[str, ...]
    temperament: str
    capabilities: tuple[str, ...]
    lifecycle_state: str
    evidence_state: str
    cognition_mode: str
    enclave_state: str
    memory_ref: str
    blueprint_sha256: str
    created_at: str
    secret_material_present: bool = False

    def to_dict(self) -> dict:
        record = asdict(self)
        record["skills"] = list(self.skills)
        record["capabilities"] = list(self.capabilities)
        return record


class CitizenForge:
    """Bounded blueprint-to-record factory with optional provenance ledger."""

    def __init__(
        self,
        *,
        max_citizens: int = MAX_CITIZENS_PER_BATCH,
        ledger: LedgerSink | None = None,
        id_factory: Callable[[], str] | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        if not 1 <= max_citizens <= MAX_CITIZENS_PER_BATCH:
            raise CitizenForgeError("max_citizens is outside the supported bound")
        self.max_citizens = max_citizens
        self.ledger = ledger
        self.id_factory = id_factory or (lambda: uuid.uuid4().hex)
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self._created = 0

    @property
    def created_count(self) -> int:
        return self._created

    def forge(self, blueprint: CitizenBlueprint | Mapping[str, object]) -> CitizenRecord:
        if self._created >= self.max_citizens:
            raise CitizenForgeError("citizen generation budget exhausted")
        item = (
            blueprint if isinstance(blueprint, CitizenBlueprint)
            else CitizenBlueprint.from_mapping(blueprint)
        )
        item.validate()
        token = self.id_factory()
        if not isinstance(token, str) or not CITIZEN_TOKEN.fullmatch(token):
            raise CitizenForgeError("id_factory must return 32 lowercase hexadecimal characters")
        citizen_id = "citizen-" + token
        now = self.clock()
        if not isinstance(now, datetime):
            raise CitizenForgeError("clock must return datetime")
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        created_at = now.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        blueprint_payload = asdict(item)
        digest = sha256(canonical_json_bytes(blueprint_payload)).hexdigest()
        record = CitizenRecord(
            schema=CITIZEN_SCHEMA,
            citizen_id=citizen_id,
            blueprint_id=item.blueprint_id,
            role=item.role,
            district=item.district,
            objective=item.objective,
            skills=item.skills,
            temperament=item.temperament,
            capabilities=item.capabilities,
            lifecycle_state="PROPOSED",
            evidence_state="PROPOSED",
            cognition_mode="PROVIDER_PENDING",
            enclave_state="NOT_PROVISIONED",
            memory_ref="UNASSIGNED",
            blueprint_sha256=digest,
            created_at=created_at,
            secret_material_present=False,
        )
        if self.ledger is not None:
            self.ledger.append(
                "citizen.forged",
                {
                    "citizen_id": citizen_id,
                    "blueprint_id": item.blueprint_id,
                    "blueprint_sha256": digest,
                    "enclave_state": "NOT_PROVISIONED",
                    "secret_material_present": False,
                },
                evidence_state="PROPOSED",
                evidence_level="L1_SOURCE",
            )
        self._created += 1
        return record

    def forge_many(
        self, blueprints: Iterable[CitizenBlueprint | Mapping[str, object]]
    ) -> list[CitizenRecord]:
        """Materialize a bounded batch; reject oversized input before writing any records."""
        remaining = self.max_citizens - self._created
        if remaining < 1:
            raise CitizenForgeError("citizen generation budget exhausted")
        batch = list(islice(blueprints, remaining + 1))
        if len(batch) > remaining:
            raise CitizenForgeError("batch exceeds remaining citizen generation budget")
        validated = [
            item if isinstance(item, CitizenBlueprint) else CitizenBlueprint.from_mapping(item)
            for item in batch
        ]
        for item in validated:
            item.validate()
        return [self.forge(item) for item in validated]


def load_blueprints(path: str | Path) -> list[CitizenBlueprint]:
    """Load a bounded JSON registry; source content is data, never executable instructions."""
    raw = Path(path).read_bytes()
    if len(raw) > MAX_BLUEPRINT_BYTES:
        raise CitizenForgeError("blueprint registry exceeds size limit")
    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CitizenForgeError("blueprint registry is not valid UTF-8 JSON") from exc
    if not isinstance(document, dict) or document.get("schema") != BLUEPRINT_SCHEMA:
        raise CitizenForgeError("unsupported blueprint registry schema")
    rows = document.get("blueprints")
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_BLUEPRINTS:
        raise CitizenForgeError("blueprint registry count is outside the supported bound")
    blueprints = [CitizenBlueprint.from_mapping(row) for row in rows]
    ids = [item.blueprint_id for item in blueprints]
    if len(set(ids)) != len(ids):
        raise CitizenForgeError("duplicate blueprint_id in registry")
    return blueprints
