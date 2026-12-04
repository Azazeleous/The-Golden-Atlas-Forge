# Golden Atlas Forge — Phase X Integration Baseline

**Status:** Canonical engine source / integration baseline  
**Revision:** 1.0.0  
**Branch:** `phase-x/genesis-reconciliation-20261204`  
**Mode:** AUDIT-FIRST / GATED-EVOLUTION

## Canonical responsibility

The standalone repository `Azazeleous/The-Golden-Atlas-Forge` is the authoritative source for Golden Atlas engine changes. The embedded copy in `machackabook/NEXUS/GOLDEN_ATLAS_FORGE` remains a compatibility mirror until a pinned, file-level reconciliation proves equivalence.

## Verified execution boundary

The scheduled workflow separates:
1. `validate`: compile and run the full Golden Atlas test suite;
2. `discover`: run metadata-only candidate discovery after validation succeeds.

The scout's output is a research lead, not source approval. Candidate source is not downloaded or executed by the metadata scout. Adoption remains subject to provenance, license, security, compatibility, test and human approval gates.

## Integration rules

- Pin the engine source to an exact commit SHA before mirroring.
- Compare path, blob SHA, and file mode; report additions, removals and divergent files.
- Never overwrite divergent files automatically.
- Preserve reports and historical receipts.
- Do not elevate a successful metadata scout run into proof of runtime deployment or production readiness.
- Keep the provenance ledger's trust limits explicit: local hash chaining is not an independent external trust anchor.

## Downstream consumers

- `machackabook/NEXUS`: control plane and embedded compatibility mirror.
- `machackabook/Gaia-The-Nexus-Generation`: factory architecture and bounded job lifecycle.
- `machackabook/Nexus_Core`: core runtime adapters and federation.

## Acceptance criteria

- [ ] Standalone CI remains green.
- [ ] NEXUS embedded copy is compared against this pinned engine commit.
- [ ] Divergent files are reported, not silently replaced.
- [ ] Shared event and receipt contracts pass compatibility tests.
- [ ] Human review authorizes any mirror update or promotion.

This document does not authorize deployment, automatic source import, or destructive synchronization.
