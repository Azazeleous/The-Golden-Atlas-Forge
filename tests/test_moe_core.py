"""Standard-library tests for the MoE core contracts and execution boundary."""

from __future__ import annotations

import tempfile
import threading
import unittest
from pathlib import Path

from moe_core.adapters import FunctionAdapter
from moe_core.contracts import RouteProposal, TaskEnvelope, TaskRisk
from moe_core.registry import ExpertRegistry, ExpertSpec
from moe_core.router import DeterministicRouter, RoutingError
from moe_core.scheduler import BoundedScheduler, ReceiptLedger, SchedulerFull


def make_task(
    task_id: str = "task-001",
    *,
    risk: TaskRisk = TaskRisk.MEDIUM,
    require_verifier: bool = False,
) -> TaskEnvelope:
    return TaskEnvelope(
        task_id=task_id,
        intent="calculate and verify a bounded result",
        required_capabilities=("math",),
        payload={"expression": "6 * 7"},
        risk=risk,
        authorization_proof="test-grant",
        require_verifier=require_verifier,
    )


def make_registry(blocker=None) -> ExpertRegistry:
    registry = ExpertRegistry()
    for index in range(8):
        verifier = index == 7
        function = blocker if index == 0 and blocker else (lambda task, i=index: {"expert": i, "value": 42})
        registry.register(ExpertSpec(
            expert_id=f"expert-{index:02d}",
            capabilities=frozenset({"math"}),
            adapter=FunctionAdapter(function),
            priority=2.0 if index < 2 else 1.0,
            reliability=0.99,
            estimated_latency_ms=10 + index,
            verifier=verifier,
        ))
    return registry


def make_verification_registry(second_value: int) -> ExpertRegistry:
    registry = ExpertRegistry()
    registry.register(ExpertSpec(
        expert_id="math.primary",
        capabilities=frozenset({"math"}),
        adapter=FunctionAdapter(lambda _task: {"value": 42}),
        priority=2.0,
    ))
    registry.register(ExpertSpec(
        expert_id="math.independent",
        capabilities=frozenset({"math"}),
        adapter=FunctionAdapter(lambda _task: {"value": second_value}),
        priority=1.9,
    ))

    def verify(task):
        previous = task.payload["expert_results"]
        values = [item["value"] for item in previous.values()]
        return {"verified": bool(values) and all(value == 42 for value in values), "observed": values}

    registry.register(ExpertSpec(
        expert_id="math.verifier",
        capabilities=frozenset({"math", "verification"}),
        adapter=FunctionAdapter(verify),
        priority=1.0,
        verifier=True,
    ))
    return registry


class ContractTests(unittest.TestCase):
    def test_task_contract_and_read_only_payload(self):
        task = make_task()
        self.assertEqual(task.contract, "SOV-MOE-TASK-1.0")
        with self.assertRaises(TypeError):
            task.payload["expression"] = "changed"

    def test_proposal_cannot_name_an_unselected_verifier(self):
        with self.assertRaisesRegex(ValueError, "verifier must be selected"):
            RouteProposal(
                contract="SOV-MOE-PROPOSAL-1.0",
                task_id="task-x",
                route_id="route-x",
                selected_experts=("expert-a",),
                scores=(),
                k=1,
                verifier_expert="expert-b",
            )


class RouterTests(unittest.TestCase):
    def test_deterministic_top_k(self):
        router = DeterministicRouter(make_registry(), authorize=lambda task: True)
        first = router.propose(make_task())
        second = router.propose(make_task())
        self.assertEqual(first.selected_experts, second.selected_experts)
        self.assertEqual(first.route_id, second.route_id)
        self.assertEqual(first.k, 2)

    def test_risk_selects_k_one_two_or_three(self):
        router = DeterministicRouter(make_registry(), authorize=lambda _: True)
        self.assertEqual(router.propose(make_task("low", risk=TaskRisk.LOW)).k, 1)
        self.assertEqual(router.propose(make_task("medium", risk=TaskRisk.MEDIUM)).k, 2)
        self.assertEqual(router.propose(make_task("high", risk=TaskRisk.HIGH)).k, 3)

    def test_verifier_is_mandatory_and_separate_from_k(self):
        router = DeterministicRouter(make_registry(), authorize=lambda task: True)
        proposal = router.propose(make_task(require_verifier=True))
        self.assertEqual(proposal.k, 2)
        self.assertEqual(proposal.verifier_expert, "expert-07")
        self.assertIn("expert-07", proposal.selected_experts)

    def test_authorization_precedes_routing(self):
        router = DeterministicRouter(make_registry(), authorize=lambda task: False)
        with self.assertRaisesRegex(RoutingError, "authorization denied"):
            router.propose(make_task())


class SchedulerTests(unittest.TestCase):
    def test_proposal_is_not_execution_authorization(self):
        called = []
        registry = ExpertRegistry()
        registry.register(ExpertSpec(
            expert_id="only",
            capabilities=frozenset({"math"}),
            adapter=FunctionAdapter(lambda task: called.append(task.task_id) or {"ok": True}),
        ))
        task = make_task()
        proposal = DeterministicRouter(registry, authorize=lambda _: True).propose(task)
        with BoundedScheduler(registry, authorize_execution=lambda _t, _p: False) as scheduler:
            receipt = scheduler.submit(task, proposal).result(timeout=3)
        self.assertEqual(receipt.status, "denied")
        self.assertEqual(called, [])

    def test_verifier_runs_last_and_receives_expert_evidence(self):
        registry = make_verification_registry(second_value=42)
        task = make_task(require_verifier=True)
        proposal = DeterministicRouter(registry, authorize=lambda _: True).propose(task)
        with BoundedScheduler(registry, authorize_execution=lambda _t, _p: True) as scheduler:
            receipt = scheduler.submit(task, proposal).result(timeout=3)
        self.assertEqual(receipt.status, "completed")
        verifier = receipt.results["math.verifier"]
        self.assertTrue(verifier["verified"])
        self.assertEqual(verifier["observed"], [42, 42])

    def test_failed_verification_rejects_completion(self):
        registry = make_verification_registry(second_value=43)
        task = make_task(require_verifier=True)
        proposal = DeterministicRouter(registry, authorize=lambda _: True).propose(task)
        with BoundedScheduler(registry, authorize_execution=lambda _t, _p: True) as scheduler:
            receipt = scheduler.submit(task, proposal).result(timeout=3)
        self.assertEqual(receipt.status, "rejected")
        self.assertIn("math.verifier", receipt.errors)

    def test_execution_receipt_and_hash_chain_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "receipts.jsonl"
            ledger = ReceiptLedger(path)
            registry = make_registry()
            task = make_task()
            proposal = DeterministicRouter(registry, authorize=lambda _: True).propose(task)
            with BoundedScheduler(registry, authorize_execution=lambda _t, _p: True, ledger=ledger) as scheduler:
                receipt = scheduler.submit(task, proposal).result(timeout=3)
            self.assertEqual(receipt.status, "completed")
            self.assertEqual(len(receipt.evidence_hash), 64)
            recovered = ReceiptLedger(path)
            self.assertEqual(recovered.receipts[0].receipt_hash, receipt.receipt_hash)

    def test_bounded_queue_rejects_overflow(self):
        started = threading.Event()
        release = threading.Event()

        def slow(_task):
            started.set()
            if not release.wait(timeout=3):
                raise TimeoutError("test gate timed out")
            return {"released": True}

        registry = make_registry(blocker=slow)
        router = DeterministicRouter(registry, authorize=lambda _: True)
        first = make_task("first")
        second = make_task("second")
        scheduler = BoundedScheduler(
            registry,
            authorize_execution=lambda _t, _p: True,
            max_workers=1,
            max_pending=0,
        )
        try:
            future = scheduler.submit(first, router.propose(first))
            self.assertTrue(started.wait(timeout=2))
            with self.assertRaises(SchedulerFull):
                scheduler.submit(second, router.propose(second))
            release.set()
            self.assertEqual(future.result(timeout=3).status, "completed")
        finally:
            release.set()
            scheduler.close()


try:
    import torch
    from torch import nn
    from moe_core.neural import DynamicBrainRouter, FrozenBaseWithLoRA
except ImportError:
    torch = None
    nn = None


@unittest.skipIf(torch is None, "optional PyTorch dependency is not installed")
class NeuralRouterTests(unittest.TestCase):
    def test_batched_sparse_routing_and_gradients(self):
        router = DynamicBrainRouter(d_model=16, num_experts=8, experts_per_token=2)
        inputs = torch.randn(2, 5, 16, requires_grad=True)
        output, auxiliary_loss, trace = router(inputs)
        self.assertEqual(tuple(output.shape), (2, 5, 16))
        self.assertEqual(tuple(trace["expert_indices"].shape), (2, 5, 2))
        self.assertTrue(torch.allclose(trace["expert_weights"].sum(dim=-1), torch.ones(2, 5)))
        (output.square().mean() + auxiliary_loss).backward()
        self.assertIsNotNone(router.gatekeeper.weight.grad)

    def test_frozen_base_and_trainable_lora(self):
        base = nn.Linear(16, 16)
        wrapped = FrozenBaseWithLoRA(base, input_dim=16, output_dim=16, rank=4)
        output = wrapped(torch.randn(3, 16))
        output.sum().backward()
        self.assertFalse(base.weight.requires_grad)
        self.assertIsNotNone(wrapped.lora_a.weight.grad)
        self.assertIsNotNone(wrapped.lora_b.weight.grad)


if __name__ == "__main__":
    unittest.main()
