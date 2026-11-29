"""Bounded execution scheduler and hash-chained evidence receipts."""

from __future__ import annotations

import hashlib
import json
import os
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .contracts import ExecutionReceipt, RouteProposal, TaskEnvelope
from .registry import ExpertRegistry


class SchedulerFull(RuntimeError):
    pass


ExecutionAuthorization = Callable[[TaskEnvelope, RouteProposal], bool]


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")


class ReceiptLedger:
    """Append-only JSONL ledger. Each receipt commits to the previous receipt hash."""

    def __init__(self, path: str | os.PathLike[str] | None = None) -> None:
        self.path = Path(path) if path is not None else None
        self._lock = threading.RLock()
        self._receipts: list[ExecutionReceipt] = []
        self._previous_hash = "0" * 64
        if self.path is not None and self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                item = json.loads(line)
                expected_previous = self._previous_hash
                if item["previous_receipt_hash"] != expected_previous:
                    raise ValueError("receipt ledger chain discontinuity")
                body = {key: value for key, value in item.items() if key != "receipt_hash"}
                expected_hash = hashlib.sha256(_canonical(body)).hexdigest()
                if item["receipt_hash"] != expected_hash:
                    raise ValueError("receipt ledger integrity check failed")
                receipt = ExecutionReceipt(**item)
                self._receipts.append(receipt)
                self._previous_hash = receipt.receipt_hash

    def commit(
        self,
        *,
        task_id: str,
        route_id: str,
        status: str,
        results: dict[str, Any],
        errors: dict[str, str],
        started_at: str,
        completed_at: str,
    ) -> ExecutionReceipt:
        with self._lock:
            evidence_hash = hashlib.sha256(_canonical({"results": results, "errors": errors})).hexdigest()
            body = {
                "contract": "SOV-EXECUTION-RECEIPT-1.0",
                "task_id": task_id,
                "route_id": route_id,
                "status": status,
                "results": results,
                "errors": errors,
                "evidence_hash": evidence_hash,
                "previous_receipt_hash": self._previous_hash,
                "started_at": started_at,
                "completed_at": completed_at,
            }
            receipt_hash = hashlib.sha256(_canonical(body)).hexdigest()
            receipt = ExecutionReceipt(**body, receipt_hash=receipt_hash)
            if self.path is not None:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a", encoding="utf-8") as handle:
                    handle.write(_canonical(receipt.as_dict()).decode("utf-8") + "\n")
                    handle.flush()
                    os.fsync(handle.fileno())
            self._receipts.append(receipt)
            self._previous_hash = receipt_hash
            return receipt

    @property
    def receipts(self) -> tuple[ExecutionReceipt, ...]:
        with self._lock:
            return tuple(self._receipts)


class BoundedScheduler:
    """Runs only proposed experts, with an independent execution authorization check."""

    def __init__(
        self,
        registry: ExpertRegistry,
        authorize_execution: ExecutionAuthorization,
        *,
        max_workers: int = 4,
        max_pending: int = 8,
        ledger: ReceiptLedger | None = None,
    ) -> None:
        if max_workers < 1 or max_pending < 0:
            raise ValueError("max_workers must be >= 1 and max_pending must be >= 0")
        self.registry = registry
        self.authorize_execution = authorize_execution
        self.ledger = ledger or ReceiptLedger()
        self._pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="gaia-moe")
        self._capacity = threading.BoundedSemaphore(max_workers + max_pending)
        self._closed = False
        self._lock = threading.Lock()

    def submit(self, task: TaskEnvelope, proposal: RouteProposal) -> Future[ExecutionReceipt]:
        with self._lock:
            if self._closed:
                raise RuntimeError("scheduler is closed")
        if proposal.task_id != task.task_id:
            raise ValueError("proposal/task identity mismatch")
        if not self._capacity.acquire(blocking=False):
            raise SchedulerFull("bounded scheduler capacity exhausted")
        try:
            future = self._pool.submit(self._run, task, proposal)
        except Exception:
            self._capacity.release()
            raise
        future.add_done_callback(lambda _future: self._capacity.release())
        return future

    def _run(self, task: TaskEnvelope, proposal: RouteProposal) -> ExecutionReceipt:
        started = datetime.now(timezone.utc).isoformat()
        results: dict[str, Any] = {}
        errors: dict[str, str] = {}
        try:
            # A route proposal is advisory. Fresh authorization is mandatory here.
            if not self.authorize_execution(task, proposal):
                raise PermissionError("execution authorization denied")
            for expert_id in proposal.selected_experts:
                expert = self.registry.get(expert_id)
                if not expert.enabled:
                    errors[expert_id] = "expert disabled after proposal"
                    continue
                try:
                    results[expert_id] = expert.adapter.execute(task)
                except Exception as exc:
                    errors[expert_id] = f"{type(exc).__name__}: {exc}"
            status = "completed" if not errors else ("partial" if results else "failed")
        except Exception as exc:
            status = "denied" if isinstance(exc, PermissionError) else "failed"
            errors["scheduler"] = f"{type(exc).__name__}: {exc}"
        completed = datetime.now(timezone.utc).isoformat()
        return self.ledger.commit(
            task_id=task.task_id,
            route_id=proposal.route_id,
            status=status,
            results=results,
            errors=errors,
            started_at=started,
            completed_at=completed,
        )

    def close(self, *, wait: bool = True) -> None:
        with self._lock:
            self._closed = True
        self._pool.shutdown(wait=wait, cancel_futures=not wait)

    def __enter__(self) -> "BoundedScheduler":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
