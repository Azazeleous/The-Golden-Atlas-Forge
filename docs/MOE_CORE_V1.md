# GAIA / NEXUS MoE Core — v1.0

## Scope

This implementation adds a real, isolated Mixture-of-Experts core to The Golden Atlas Forge. It has two connected but separately testable layers:

1. **System router:** selects registered model/provider adapters, local services, tools, or deterministic engines using declared capabilities and deterministic metadata scoring.
2. **Neural router:** an optional PyTorch token-level sparse MoE with eight experts and top-two routing by default.

The package does not claim that an expert is a running model merely because it is registered. Provider adapters must implement the explicit adapter contract.

## Runtime flow

    TaskEnvelope
       |
       v
    Authorization check  -- deny --> stop
       |
       v
    ExpertRegistry --> capability filter --> deterministic ranking
       |                                      |
       |                                      v
       |                                RouteProposal
       |                                (not a permit)
       |                                      |
       v                                      v
    Execution authorization check <----------+
       |
       v
    BoundedScheduler --> selected adapters --> verifier gate
       |                                      |
       +--------------------------------------v
                                     SOV-EXECUTION-RECEIPT-1.0
                                     hash-chained append-only ledger

Authorization is checked before routing and checked again before execution. A proposal never authorizes execution. The scheduler has a finite worker count and a finite pending capacity; overflow is rejected rather than silently accumulating work.

## Contracts

- `SOV-MOE-TASK-1.0`: represented by the frozen `TaskEnvelope` contract with a read-only payload mapping.
- `SOV-MOE-PROPOSAL-1.0`: selected expert IDs, deterministic route ID, scores, K, and optional mandatory verifier.
- `SOV-EXECUTION-RECEIPT-1.0`: status, results/errors, evidence digest, previous receipt digest, and receipt digest.

The proposal contract is deliberately distinct from the execution receipt. An authorization decision is not inferred from a model response, a majority vote, or a route score.

## Routing policy

- K is explicitly requested as 1, 2, or 3; otherwise it is risk-derived: LOW=1, MEDIUM=2, HIGH=3.
- Experts are eligible only when enabled and when their declared capabilities cover every required task capability.
- Ranking uses declared priority, reliability, estimated latency, and estimated cost. Equal scores break by stable expert ID.
- Tasks requiring verification must include a registered verifier in the proposal. The verifier may be added in addition to K.
- The scheduler runs the verifier after the other selected experts and passes it their structured outputs under `payload["expert_results"]`.
- A verifier must return a mapping with `verified: true`. A missing, false, or failed verification produces a `rejected` receipt rather than a successful completion.
- This is deterministic policy routing, not learned gating. The learned neural gate is a separate subsystem.

## Neural cortex

`DynamicBrainRouter(d_model, num_experts=8, experts_per_token=2)` accepts [tokens, d_model] and [batch, sequence, d_model] tensors. It computes learned gate probabilities, selects top-k experts per token, dispatches only tokens assigned to each expert, and combines outputs with normalized selected gate weights. It also returns an auxiliary load-balancing loss and routing trace.

`FrozenBaseWithLoRA` freezes the supplied base module and exposes a separately trainable low-rank residual adapter. Training, evaluation, approval, and checkpoint promotion remain separate operations; this module does not autonomously update or promote weights.

## Memory and learning boundary

The core intentionally does not write to episodic or consolidated memory. The integration contract is:

- **Learn:** produce a candidate update or adapter delta.
- **Remember:** store a provenance-bearing memory record through the memory subsystem.
- **Execute:** invoke a tool/provider only after a separate execution authorization check.

These are distinct permissions and distinct lifecycle operations. A model-generated proposal cannot mutate the registry, memory, or runtime policy.

## Animus integration map

The registry can represent the planned Animus stages as capabilities and expert IDs:

- OBSERVER
- MEMORY
- KNOWLEDGE
- PREDICTOR
- VERIFIER
- EXECUTOR
- PLANNER
- SECURITY
- BUILDER
- MULTIMODAL
- CONSENSUS

The sequence and stage-specific policies belong to the orchestrator layer. In particular, CONSENSUS may summarize disagreement but must not replace formal verification or determine truth by majority vote.

## Run tests and example

From the repository root:

    python -m pip install -e .
    python -m unittest discover -s tests -v
    python examples/moe_core_demo.py

Install `requirements-moe.txt` only when using the optional PyTorch neural router. The CI workflow has separate standard-library and CPU-PyTorch jobs.

## Current limitations

- No provider credentials or external model calls are bundled.
- No training loop, autonomous weight update, or checkpoint promotion is enabled.
- The system-level router uses deterministic metadata policy; it is not a learned model router.
- Receipt hashing establishes integrity of the recorded chain, not signer identity or non-repudiation. Add authenticated signatures at the deployment boundary before treating receipts as signed attestations.
- The JSONL ledger is append-only by application convention; filesystem permissions, backups, and external anchoring are deployment responsibilities.

© 2026 TDOC. All rights reserved.

The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul / SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274
