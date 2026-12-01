"""Runnable local-only example of a deterministic MoE route and receipt."""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Allow direct execution from a source checkout without an editable install.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from moe_core.adapters import FunctionAdapter
from moe_core.contracts import TaskEnvelope, TaskRisk
from moe_core.registry import ExpertRegistry, ExpertSpec
from moe_core.router import DeterministicRouter
from moe_core.scheduler import BoundedScheduler, ReceiptLedger


def add_primary(task: TaskEnvelope) -> dict[str, object]:
    left, right = int(task.payload["left"]), int(task.payload["right"])
    return {"value": left + right, "method": "integer-add"}


def add_independent(task: TaskEnvelope) -> dict[str, object]:
    values = (int(task.payload["left"]), int(task.payload["right"]))
    return {"value": sum(values), "method": "independent-sum"}


def verify_arithmetic(task: TaskEnvelope) -> dict[str, object]:
    left, right = int(task.payload["left"]), int(task.payload["right"])
    expected = left + right
    previous = task.payload["expert_results"]
    observed = [item["value"] for item in previous.values() if isinstance(item, dict) and "value" in item]
    verified = bool(observed) and all(value == expected for value in observed)
    return {
        "verified": verified,
        "verified_expression": f"{left}+{right}",
        "expected_value": expected,
        "observed_values": observed,
    }


def main() -> None:
    registry = ExpertRegistry()
    registry.register(ExpertSpec(
        expert_id="engine.math.primary",
        capabilities=frozenset({"math", "deterministic"}),
        adapter=FunctionAdapter(add_primary),
        priority=2.0,
    ))
    registry.register(ExpertSpec(
        expert_id="engine.math.independent",
        capabilities=frozenset({"math", "deterministic"}),
        adapter=FunctionAdapter(add_independent),
        priority=1.8,
    ))
    registry.register(ExpertSpec(
        expert_id="engine.math.verifier",
        capabilities=frozenset({"math", "verification"}),
        adapter=FunctionAdapter(verify_arithmetic),
        priority=1.0,
        verifier=True,
    ))

    task = TaskEnvelope(
        task_id="demo-add-001",
        intent="Add two integers and independently verify both expert results",
        required_capabilities=("math",),
        payload={"left": 19, "right": 23},
        risk=TaskRisk.HIGH,
        authorization_proof="local-demo-grant",
        require_verifier=True,
    )
    authorize = lambda candidate: candidate.authorization_proof == "local-demo-grant"
    proposal = DeterministicRouter(registry, authorize=authorize).propose(task)

    ledger = ReceiptLedger(Path(".state") / "moe-receipts.jsonl")
    with BoundedScheduler(
        registry,
        authorize_execution=lambda candidate, _proposal: authorize(candidate),
        max_workers=3,
        max_pending=2,
        ledger=ledger,
    ) as scheduler:
        receipt = scheduler.submit(task, proposal).result(timeout=10)

    print(json.dumps(receipt.as_dict(), indent=2, default=str))
    if receipt.status != "completed":
        raise SystemExit("MoE task did not complete cleanly")


if __name__ == "__main__":
    main()
