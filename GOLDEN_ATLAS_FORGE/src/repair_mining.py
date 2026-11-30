"""Governed archive-mining and repair orchestration for Golden Atlas Forge.

This is an orchestration layer, not a parser/OCR runtime. Extractors and the
Tree-sitter worker are injected by trusted supervisors. Originals are immutable;
repairs are proposals until explicitly approved and written to a separate workspace.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Mapping
import tempfile

from crypto_commitments import domain_hash, canonical_json_bytes
from omni_parser import normalize, to_dict
from tree_sitter_adapter import TreeSitterSnapshotAdapter

ENGINE_ID = "gaia-repair-mining-orchestrator"
ENGINE_VERSION = "1.0.0"
MAX_ARTIFACT_BYTES = 20 * 1024 * 1024
MAX_BATCH_ITEMS = 10_000
SUPPORTED_EXTRACTED_KINDS = {"source", "text", "document", "data"}
SOURCE_LANGUAGES = {
    "python", "python-stub", "javascript", "typescript", "typescript-react",
    "javascript-react", "shell", "powershell", "windows-batch", "rust", "go",
    "java", "kotlin", "kotlin-script", "swift", "c", "c-header", "cpp",
    "csharp", "ruby", "php", "sql", "css", "scss",
}
_SAFE_ID = re.compile(r"^[a-f0-9]{24}$")


class WorkflowError(ValueError):
    """Raised when an intake, receipt, proposal, or approval violates policy."""


@dataclass
class MiningJob:
    job_id: str
    source_path: str
    source_sha256: str
    source_format: str
    source_language: str
    byte_length: int
    status: str
    artifact: dict[str, Any] | None = None
    extracted_from_sha256: str | None = None
    extraction_method: str | None = None
    tree_sitter: dict[str, Any] | None = None
    findings: list[dict[str, Any]] = field(default_factory=list)
    receipt_ref: str | None = None


@dataclass(frozen=True)
class RepairProposal:
    proposal_id: str
    artifact_id: str
    source_path: str
    base_sha256: str
    proposed_sha256: str
    patch_bytes: bytes = field(repr=False, compare=False)
    rationale: str = ""
    status: str = "PENDING_REVIEW"


class RepairMiningOrchestrator:
    """Bounded, non-executing intake, evidence validation and repair proposal flow.

    extractor(path, bytes) -> (extracted_path, extracted_bytes, method)
    validator(path, bytes) -> mapping with test status/details
    ledger must expose append(event_type, payload, evidence_state=..., evidence_level=...)
    """

    def __init__(
        self,
        *,
        ledger: Any = None,
        tree_sitter_adapter: TreeSitterSnapshotAdapter | None = None,
        max_artifact_bytes: int = MAX_ARTIFACT_BYTES,
        max_batch_items: int = MAX_BATCH_ITEMS,
    ) -> None:
        if not 1 <= max_artifact_bytes <= MAX_ARTIFACT_BYTES:
            raise WorkflowError("max_artifact_bytes exceeds the hard safety bound")
        if not 1 <= max_batch_items <= MAX_BATCH_ITEMS:
            raise WorkflowError("max_batch_items exceeds the hard safety bound")
        self.ledger = ledger
        self.tree_sitter = tree_sitter_adapter or TreeSitterSnapshotAdapter()
        self.max_artifact_bytes = max_artifact_bytes
        self.max_batch_items = max_batch_items
        self.jobs: dict[str, MiningJob] = {}
        self.proposals: dict[str, RepairProposal] = {}

    @staticmethod
    def _safe_path(path: str) -> str:
        if not isinstance(path, str) or not path.strip() or "\\" in path:
            raise WorkflowError("path must be a non-empty normalized relative path")
        candidate = PurePosixPath(path)
        if candidate.is_absolute() or any(part in {"", ".", ".."} for part in candidate.parts):
            raise WorkflowError("absolute paths and traversal segments are forbidden")
        return candidate.as_posix()

    def _record(self, event_type: str, payload: dict[str, Any], state: str = "PROPOSED") -> str | None:
        if self.ledger is None:
            return None
        record = self.ledger.append(
            event_type, payload, evidence_state=state, evidence_level="L1_SOURCE"
        )
        return str(record.get("record_hash")) if isinstance(record, Mapping) else None

    def intake(
        self,
        path: str,
        raw_bytes: bytes,
        *,
        extractor: Callable[[str, bytes], tuple[str, bytes, str]] | None = None,
        snapshot: Mapping[str, Any] | None = None,
        worker_receipt: Mapping[str, Any] | None = None,
    ) -> MiningJob:
        """Register one exact-byte artifact; optionally extract and validate evidence.

        PDF/image/archive extraction is never guessed. An injected extractor must
        return extracted bytes plus a method label; the original digest is retained.
        """
        safe_path = self._safe_path(path)
        if not isinstance(raw_bytes, bytes):
            raise TypeError("raw_bytes must be bytes")
        if len(raw_bytes) > self.max_artifact_bytes:
            raise WorkflowError("artifact exceeds configured byte limit")
        if len(self.jobs) >= self.max_batch_items:
            raise WorkflowError("batch item limit reached")

        original_digest = sha256(raw_bytes).hexdigest()
        original = normalize(safe_path, raw_bytes, {
            "source_sha256": original_digest,
            "source_kind": "archive_or_repository",
            "evidence_state": "PROPOSED",
        })
        job = MiningJob(
            job_id=original.artifact_id,
            source_path=safe_path,
            source_sha256=original_digest,
            source_format=original.format,
            source_language=original.language,
            byte_length=len(raw_bytes),
            status="REGISTERED",
            artifact=to_dict(original),
        )

        if original.format in {"image", "archive"} or original.language == "pdf":
            if extractor is None:
                job.status = "AWAITING_EXTRACTOR"
            else:
                extracted_path, extracted_bytes, method = extractor(safe_path, raw_bytes)
                extracted_path = self._safe_path(extracted_path)
                if not isinstance(extracted_bytes, bytes) or len(extracted_bytes) > self.max_artifact_bytes:
                    raise WorkflowError("extractor returned invalid or oversized bytes")
                if not isinstance(method, str) or not method.strip() or len(method) > 80:
                    raise WorkflowError("extractor method must be a short non-empty label")
                extracted = normalize(extracted_path, extracted_bytes, {
                    "parent_source_sha256": original_digest,
                    "extraction_method": method,
                    "evidence_state": "PROPOSED",
                })
                if extracted.format not in SUPPORTED_EXTRACTED_KINDS:
                    raise WorkflowError("extractor output is not a supported text/code artifact")
                job.artifact = to_dict(extracted)
                job.extracted_from_sha256 = original_digest
                job.extraction_method = method
                job.status = "EXTRACTED"
        else:
            job.status = "NORMALIZED"

        if snapshot is not None or worker_receipt is not None:
            if snapshot is None or worker_receipt is None or not job.artifact:
                raise WorkflowError("Tree-sitter snapshot and worker receipt must be supplied together")
            if job.artifact.get("language") not in SOURCE_LANGUAGES:
                raise WorkflowError("Tree-sitter snapshots are accepted only for recognized source languages")
            # Tree-sitter evidence must bind to the exact extracted/source bytes.
            from types import SimpleNamespace
            artifact_obj = SimpleNamespace(**{
                "sha256": job.artifact["sha256"],
                "byte_length": job.artifact["byte_length"],
                "metadata": job.artifact["metadata"],
            })
            adapted = self.tree_sitter.adapt(artifact_obj, snapshot, worker_receipt)
            job.tree_sitter = adapted.metadata["tree_sitter"]
            job.status = "SNAPSHOT_VALIDATED"
            job.findings.append({
                "kind": "syntax_snapshot",
                "error_node_count": job.tree_sitter["error_node_count"],
                "truncated": job.tree_sitter["truncated"],
                "evidence_state": "UNKNOWN",
            })

        job.receipt_ref = self._record("mining.artifact.registered", {
            "engine": ENGINE_ID,
            "engine_version": ENGINE_VERSION,
            "job_id": job.job_id,
            "source_path": safe_path,
            "source_sha256": original_digest,
            "source_format": original.format,
            "source_language": original.language,
            "extracted_from_sha256": job.extracted_from_sha256,
            "extraction_method": job.extraction_method,
            "tree_sitter_snapshot_commitment": (
                job.tree_sitter.get("snapshot_commitment") if job.tree_sitter else None
            ),
            "status": job.status,
        })
        self.jobs[job.job_id] = job
        return job

    def propose_repair(
        self,
        job_id: str,
        patch_bytes: bytes,
        *,
        rationale: str,
        validator: Callable[[str, bytes], Mapping[str, Any]] | None = None,
    ) -> RepairProposal:
        """Create a repair proposal and run optional validation; never edits originals."""
        job = self.jobs.get(job_id)
        if job is None or not job.artifact:
            raise WorkflowError("unknown job or artifact is unavailable")
        if job.status == "AWAITING_EXTRACTOR":
            raise WorkflowError("cannot repair an artifact before text/code extraction")
        if not isinstance(patch_bytes, bytes) or len(patch_bytes) > self.max_artifact_bytes:
            raise WorkflowError("patch must be bytes within the configured size limit")
        if not isinstance(rationale, str) or not rationale.strip():
            raise WorkflowError("repair rationale is required")
        candidate = normalize(job.source_path, patch_bytes, {
            "parent_source_sha256": job.artifact["sha256"],
            "repair_engine": ENGINE_ID,
            "evidence_state": "PROPOSED",
        })
        validation: Mapping[str, Any] = {"status": "NOT_RUN"}
        if validator is not None:
            validation = validator(job.source_path, patch_bytes)
            if not isinstance(validation, Mapping):
                raise WorkflowError("validator must return a mapping")
        proposal_id = domain_hash("repair/proposal", canonical_json_bytes({
            "job_id": job_id,
            "base_sha256": job.artifact["sha256"],
            "proposed_sha256": candidate.sha256,
            "rationale": rationale.strip(),
        })).hex()[:24]
        proposal = RepairProposal(
            proposal_id=proposal_id,
            artifact_id=job_id,
            source_path=job.artifact["source_path"],
            base_sha256=job.artifact["sha256"],
            proposed_sha256=candidate.sha256,
            patch_bytes=patch_bytes,
            rationale=rationale.strip(),
        )
        self.proposals[proposal_id] = proposal
        self._record("repair.proposal.created", {
            "proposal_id": proposal_id,
            "job_id": job_id,
            "source_path": job.source_path,
            "base_sha256": proposal.base_sha256,
            "proposed_sha256": proposal.proposed_sha256,
            "rationale": proposal.rationale,
            "validation": dict(validation),
            "parse_status": candidate.metadata.get("parse_status", "unknown"),
        })
        return proposal

    def apply_approved_repair(
        self,
        proposal_id: str,
        *,
        approval_ref: str,
        workspace_root: str | Path,
        validator: Callable[[str, bytes], Mapping[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Write only to a separate workspace, requiring explicit approval and retest."""
        proposal = self.proposals.get(proposal_id)
        if proposal is None:
            raise WorkflowError("unknown repair proposal")
        if not isinstance(approval_ref, str) or not approval_ref.strip():
            raise WorkflowError("explicit approval_ref is required")
        root = Path(workspace_root).resolve()
        relative = PurePosixPath(proposal.source_path)
        lexical_destination = root.joinpath(*relative.parts)
        cursor = root
        for part in relative.parts:
            cursor = cursor / part
            if cursor.is_symlink():
                raise WorkflowError("symlink paths are forbidden in repair workspace")
        destination = lexical_destination.resolve()
        if destination == root or root not in destination.parents:
            raise WorkflowError("repair destination escapes workspace root")
        job = self.jobs[proposal.artifact_id]
        if job.artifact is None or job.artifact["sha256"] != proposal.base_sha256:
            raise WorkflowError("base artifact changed; proposal is stale")
        if validator is None:
            raise WorkflowError("a validation runner is required before applying a repair")
        validation = validator(proposal.source_path, proposal.patch_bytes)
        if not isinstance(validation, Mapping):
            raise WorkflowError("validator must return a mapping")
        if validation.get("status") not in {"PASS", "PASSED", "VERIFIED"}:
            raise WorkflowError("validator did not explicitly pass; refusing write")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            raise WorkflowError("refusing to overwrite an existing workspace file")
        fd, temporary = tempfile.mkstemp(prefix=".gaia-repair-", dir=str(destination.parent))
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(proposal.patch_bytes)
                stream.flush()
                os.fsync(stream.fileno())
            # Hard-link creation is atomic and fails if the destination already exists.
            os.link(temporary, destination)
            os.unlink(temporary)
        except Exception:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise
        result = {
            "proposal_id": proposal_id,
            "approval_ref": approval_ref,
            "workspace_path": str(destination),
            "base_sha256": proposal.base_sha256,
            "written_sha256": sha256(proposal.patch_bytes).hexdigest(),
            "validation": dict(validation),
            "original_preserved": True,
        }
        self._record("repair.approved.applied", result, state="PROPOSED")
        return result

    def integrity_check(self, job_id: str, original_bytes: bytes) -> dict[str, Any]:
        """Check exact original bytes, extraction parent binding and optional ledger chain."""
        job = self.jobs.get(job_id)
        if job is None:
            raise WorkflowError("unknown mining job")
        if not isinstance(original_bytes, bytes):
            raise TypeError("original_bytes must be bytes")
        observed = sha256(original_bytes).hexdigest()
        source_match = observed == job.source_sha256
        artifact_digest = job.artifact.get("sha256") if job.artifact else None
        parent_match = (
            job.extracted_from_sha256 is None
            or job.extracted_from_sha256 == job.source_sha256
        )
        ledger_status: Any = "NOT_CONFIGURED"
        if self.ledger is not None:
            try:
                ledger_status = self.ledger.verify()
            except Exception as exc:
                ledger_status = {"status": "ERROR", "error": type(exc).__name__}
        ledger_valid = (
            ledger_status == "NOT_CONFIGURED"
            or (
                isinstance(ledger_status, Mapping)
                and ledger_status.get("valid") is True
                and ledger_status.get("checkpoint_status") != "MISMATCH"
            )
        )
        passed = source_match and parent_match and ledger_valid
        result = {
            "job_id": job_id,
            "source_sha256_expected": job.source_sha256,
            "source_sha256_observed": observed,
            "source_digest_match": source_match,
            "extracted_artifact_sha256": artifact_digest,
            "extracted_parent_match": parent_match,
            "tree_sitter_snapshot_commitment": (
                job.tree_sitter.get("snapshot_commitment") if job.tree_sitter else None
            ),
            "ledger_verification": ledger_status,
            "status": "PASS" if passed else "FAIL",
        }
        self._record("integrity.check.completed", result, state="PROPOSED" if passed else "BLOCKED")
        return result

    def status(self) -> dict[str, Any]:
        counts: dict[str, int] = {}
        for job in self.jobs.values():
            counts[job.status] = counts.get(job.status, 0) + 1
        return {
            "engine": ENGINE_ID,
            "version": ENGINE_VERSION,
            "job_count": len(self.jobs),
            "proposal_count": len(self.proposals),
            "jobs_by_status": dict(sorted(counts.items())),
            "tree_sitter_runtime": "EXTERNAL_SUPERVISOR_REQUIRED",
            "ocr_runtime": "INJECTED_EXTRACTOR_REQUIRED",
            "automatic_original_mutation": False,
        }
