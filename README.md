# The Golden Atlas Forge

[SS][TDOC-META-WRAPPER-V8-§-GOLDEN-ATLAS-FORGE]
Document: GAF-README-001
Status: Active engineering baseline
Owner: The Architect / Nexus / Cryptic News LLC
Project: The Nexus Generation: GaiaSSoul
Series: The Nexus of Gaia

**Golden Atlas Forge** is the governed discovery, parsing, evaluation, and integration workspace for the GAIA/NEXUS ecosystem.

## Operating loop

```text
ATLAS / DISCOVER
      ↓
OMNI-PARSER / NORMALIZE
      ↓
ORACLE / SCORE + CHALLENGE
      ↓
POLICY GATE / ROUTE
      ↓
FORGE / BUILD PROPOSAL
      ↓
VERIFY / TEST + REVIEW
      ↓
ADAM / RECORD PROVENANCE
      ↺ bounded learning cycle
```

## Repository map

- `GOLDEN_ATLAS_FORGE/docs/AGENT_PROFILE.md` — agent roles, authority and boundaries.
- `GOLDEN_ATLAS_FORGE/docs/ARCHITECTURE.md` — runtime architecture and contracts.
- `GOLDEN_ATLAS_FORGE/docs/SOURCE_REGISTER.md` — existing repository corpus and source-handling rules.
- `GOLDEN_ATLAS_FORGE/src/golden_atlas.py` — deterministic Oracle scoring and bounded strange-loop controller.
- `GOLDEN_ATLAS_FORGE/src/omni_parser.py` — safe format detection and normalized artifact envelopes.
- `GOLDEN_ATLAS_FORGE/src/crypto_commitments.py` — domain-separated SHA-256/double-SHA256, canonical commitments, Merkle proofs, miner hash chains and HMAC receipt verification.
- `GOLDEN_ATLAS_FORGE/src/repair_mining.py` — bounded archive intake, extractor handoff, Tree-sitter snapshot/receipt validation, integrity checks and approval-gated repair workspace.
- `GOLDEN_ATLAS_FORGE/docs/REPAIR_MINING_ORCHESTRATION.md` — mining, audit, repair, dashboard and reporting contracts.
- `GOLDEN_ATLAS_FORGE/tools/scout.py` — scheduled GitHub research scout.
- `GOLDEN_ATLAS_FORGE/tests/` — deterministic unit tests.
- `.github/workflows/golden-atlas-hourly.yml` — hourly discovery workflow.

## Governance

Discovery is not authorization. Third-party source code is never executed by the scout. Unknown licensing, unclear provenance, security concerns, or unverified compatibility route an item to human review. The system can create proposals and evidence; it does not self-merge, deploy, install packages on devices, or alter credentials.

## Run locally

```bash
python -m unittest discover -s GOLDEN_ATLAS_FORGE/tests -v
python -m compileall -q GOLDEN_ATLAS_FORGE
python GOLDEN_ATLAS_FORGE/tools/scout.py --output GOLDEN_ATLAS_FORGE/reports
```

The scout uses Python's standard library. Set `GITHUB_TOKEN` to improve GitHub API rate limits. No token is committed.

## SS footer

The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul  
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274

## CRYPTIC Universal Discovery Atlas

This repository now carries the additive six-domain Atlas contract for source-backed knowledge, repository, data, digital-asset, computational, and infrastructure discoveries. Duplicate observations and divergent sources remain independently addressable. See `docs/CRYPTIC_UNIVERSAL_MINING_ATLAS.md` and `atlas/cryptic-universal-mining-v1.json`.

## NEXUS NCBRE Integration

NEXUS NCBRE adds a Bitcoin-specific work-verification and provenance boundary. This is an additive, contract-first integration; it does not imply that a remote NCBRE service or worker is deployed. See the [NCBRE discovery and commitment contract](docs/integrations/NCBRE_CONTRACT_V1.md).