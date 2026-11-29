# The Golden Atlas Forge

The Golden Atlas Forge is a development workspace for the GAIA / NEXUS system architecture.

## Current implementation: MoE Core v1.0

The first executable Mixture-of-Experts core lives in `moe_core/`.

- Capability-based expert registry.
- Deterministic system-level routing with risk-based K=1/2/3.
- Mandatory verifier inclusion; the verifier runs last and checks preceding expert evidence.
- Explicit adapter boundary for local engines and external model-provider interfaces.
- Bounded worker scheduler with independent execution authorization.
- SHA-256 evidence digests and a hash-chained JSONL receipt ledger.
- Optional PyTorch sparse token router: 8 experts, top-2 by default.
- Frozen base module with a separately trainable LoRA residual adapter.

### Start here

- [MoE Core implementation guide](docs/MOE_CORE_V1.md)
- [MoE package](moe_core/)
- [Core and neural tests](tests/test_moe_core.py)
- [Runnable local integration example](examples/moe_core_demo.py)

Install the package and run from the repository root:

    python -m pip install -e .
    python -m unittest discover -s tests -v
    python examples/moe_core_demo.py

The neural router is optional. Install `requirements-moe.txt` when PyTorch functionality is required.

## Safety and execution boundaries

A route proposal is not an execution permit. Authorization is checked before routing and rechecked before execution. The scheduler has bounded capacity and rejects overflow. A required verifier runs after the other selected experts and must affirm its check before the receipt can be marked completed. Model outputs and consensus votes do not replace deterministic verification.

The MoE package does not autonomously update model weights, promote checkpoints, mutate memory, or execute arbitrary generated code. Provider credentials and external API calls must be configured at the deployment boundary.

## Project invariant

**Learn ≠ Remember ≠ Execute**

© 2026 TDOC. All rights reserved.

The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul / SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274
