"""Read-only dependency metadata adapter for Golden Atlas Forge.

[SS][TDOC-META-WRAPPER-V8-§-OMNIPKG-ADAPTER]

This is an original adapter contract, not an omnipkg dependency or wrapper.
It never imports omnipkg, invokes a shell, starts a process, installs packages,
changes interpreters, swaps environments, or executes package code. It accepts
bounded metadata snapshots and can inventory installed distribution metadata
through Python's standard-library importlib.metadata API.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import importlib.metadata
import json
import re
from collections.abc import Iterable, Mapping
from typing import Any

ADAPTER_ID = "golden-atlas-omnipkg-readonly"
ADAPTER_VERSION = "0.1.0"
SNAPSHOT_SCHEMA = "golden-atlas-dependency-snapshot/v1"
MAX_PACKAGES = 5_000
MAX_REQUIREMENTS_PER_PACKAGE = 500
MAX_TEXT = 2_000
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$")
_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.!+_-]{0,199}$")


class DependencyAdapterError(ValueError):
    """Raised when an untrusted dependency snapshot violates the contract."""


@dataclass(frozen=True)
class PackageRecord:
    name: str
    normalized_name: str
    version: str
    requirements: tuple[str, ...]


@dataclass(frozen=True)
class DependencyReport:
    schema: str
    adapter_id: str
    adapter_version: str
    source_tool: str
    source_tool_version: str
    captured_at: str
    packages: tuple[PackageRecord, ...]
    conflicts: tuple[str, ...]
    evidence_state: str
    snapshot_sha256: str

    @property
    def package_count(self) -> int:
        return len(self.packages)

    @property
    def conflict_count(self) -> int:
        return len(self.conflicts)


def normalize_distribution_name(name: str) -> str:
    """Apply the PEP 503 separator normalization without importing packaging."""
    if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
        raise DependencyAdapterError("invalid distribution name")
    return re.sub(r"[-_.]+", "-", name).lower()


def _text(value: Any, field: str, *, pattern: re.Pattern[str] | None = None) -> str:
    if not isinstance(value, str) or not value or len(value) > MAX_TEXT or value.strip() != value:
        raise DependencyAdapterError(f"{field} must be a bounded, trimmed string")
    if pattern is not None and not pattern.fullmatch(value):
        raise DependencyAdapterError(f"{field} has an invalid format")
    return value


class OmnipkgSnapshotAdapter:
    """Normalize an explicitly read-only omnipkg metadata export.

    The adapter trusts no claimed action result. It rejects snapshots that
    report mutations, executed commands, or proposed package-changing actions.
    A successful adaptation is PROPOSED evidence, never an approval to adopt.
    """

    def adapt(self, snapshot: Mapping[str, Any]) -> DependencyReport:
        if not isinstance(snapshot, Mapping):
            raise DependencyAdapterError("snapshot must be a mapping")
        if snapshot.get("schema") != SNAPSHOT_SCHEMA:
            raise DependencyAdapterError("unsupported dependency snapshot schema")
        if snapshot.get("source_tool") != "omnipkg":
            raise DependencyAdapterError("source_tool must be omnipkg")
        if snapshot.get("mode") != "read-only" or snapshot.get("mutations") is not False:
            raise DependencyAdapterError("snapshot must explicitly attest read-only mode and zero mutations")
        if snapshot.get("commands_executed") is not False:
            raise DependencyAdapterError("snapshot must attest that no commands were executed")
        actions = snapshot.get("proposed_actions", [])
        if not isinstance(actions, list) or actions:
            raise DependencyAdapterError("package-changing actions are not accepted by this adapter")

        tool_version = _text(snapshot.get("source_tool_version"), "source_tool_version", pattern=_VERSION_RE)
        captured_at = _text(snapshot.get("captured_at"), "captured_at")
        raw_packages = snapshot.get("packages")
        raw_conflicts = snapshot.get("conflicts", [])
        if not isinstance(raw_packages, list) or len(raw_packages) > MAX_PACKAGES:
            raise DependencyAdapterError(f"packages must be a list of at most {MAX_PACKAGES} records")
        if not isinstance(raw_conflicts, list) or len(raw_conflicts) > MAX_PACKAGES:
            raise DependencyAdapterError("conflicts must be a bounded list")

        packages: list[PackageRecord] = []
        seen: set[str] = set()
        for index, raw in enumerate(raw_packages):
            if not isinstance(raw, Mapping):
                raise DependencyAdapterError(f"package {index} must be a mapping")
            name = _text(raw.get("name"), f"packages[{index}].name", pattern=_NAME_RE)
            version = _text(raw.get("version"), f"packages[{index}].version", pattern=_VERSION_RE)
            normalized = normalize_distribution_name(name)
            if normalized in seen:
                raise DependencyAdapterError(f"duplicate normalized distribution: {normalized}")
            seen.add(normalized)
            requirements = raw.get("requirements", [])
            if not isinstance(requirements, list) or len(requirements) > MAX_REQUIREMENTS_PER_PACKAGE:
                raise DependencyAdapterError(f"packages[{index}].requirements exceeds its bound")
            clean_requirements = tuple(
                _text(item, f"packages[{index}].requirements[{req_index}]")
                for req_index, item in enumerate(requirements)
            )
            packages.append(PackageRecord(name, normalized, version, clean_requirements))

        clean_conflicts = tuple(_text(item, "conflicts[]") for item in raw_conflicts)
        canonical = {
            "schema": SNAPSHOT_SCHEMA,
            "source_tool": "omnipkg",
            "source_tool_version": tool_version,
            "captured_at": captured_at,
            "packages": [
                {"name": p.name, "version": p.version, "requirements": list(p.requirements)}
                for p in packages
            ],
            "conflicts": list(clean_conflicts),
            "mode": "read-only",
            "mutations": False,
            "commands_executed": False,
            "proposed_actions": [],
        }
        digest = sha256(json.dumps(
            canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")).hexdigest()
        return DependencyReport(
            schema=SNAPSHOT_SCHEMA,
            adapter_id=ADAPTER_ID,
            adapter_version=ADAPTER_VERSION,
            source_tool="omnipkg",
            source_tool_version=tool_version,
            captured_at=captured_at,
            packages=tuple(packages),
            conflicts=clean_conflicts,
            evidence_state="PROPOSED",
            snapshot_sha256=digest,
        )


def inventory_installed_metadata(*, max_packages: int = MAX_PACKAGES) -> tuple[PackageRecord, ...]:
    """Read installed distribution metadata only; never import package modules."""
    if isinstance(max_packages, bool) or not isinstance(max_packages, int) or not 1 <= max_packages <= MAX_PACKAGES:
        raise ValueError(f"max_packages must be between 1 and {MAX_PACKAGES}")
    records: list[PackageRecord] = []
    seen: set[str] = set()
    for index, distribution in enumerate(importlib.metadata.distributions()):
        if index >= max_packages:
            raise DependencyAdapterError("installed distribution inventory exceeded configured cap")
        name = distribution.metadata.get("Name")
        version = distribution.version
        normalized = normalize_distribution_name(name)
        if normalized in seen:
            raise DependencyAdapterError(f"duplicate normalized installed distribution: {normalized}")
        seen.add(normalized)
        requirements = distribution.requires or []
        if len(requirements) > MAX_REQUIREMENTS_PER_PACKAGE:
            raise DependencyAdapterError(f"{normalized} declares too many requirements")
        clean = tuple(_text(item, f"{normalized}.requirements") for item in requirements)
        records.append(PackageRecord(name, normalized, _text(version, f"{normalized}.version", pattern=_VERSION_RE), clean))
    return tuple(sorted(records, key=lambda item: item.normalized_name))
