[SS][TDOC-META-WRAPPER-V8-§-ORACLE-SYSTEM-WORKUP]
Document: GAF-ORACLE-WORKUP-001
Version: 1.1.0
Status: Active technical workup; implementation remains in draft PR

# Golden Atlas Forge — Oracle system workup

## Project age and lineage
- 2026-11-28 13:34:59 UTC: first recorded explicit user initiation and naming of Golden Atlas Forge as a merged, living Oracle/Atlas/Omni-Parser system.
- 2026-11-28 13:37:09 UTC: user explicitly called this the Oracle creation and requested algorithms, integration and scheduled automation.
- 2026-11-28 13:39 UTC: first reported implementation in machackabook/NEXUS: deterministic scoring, bounded HYPHY/strange-loop controller, scouting, tests and scheduled workflow.
- 2026-11-28 13:53 UTC: canonical Azazeleous/The-Golden-Atlas-Forge draft integration was reported.
- 2026-11-29: current canonical branch gained provenance gates, explicit proposal/approval records, cross-repository source register, expanded parser, omnipkg read-only adapter and related review artifacts.

At 2026-11-29 21:17 CST (2026-11-30 03:17 UTC), the named Golden Atlas Forge/Oracle project has approximately 37 hours and 42 minutes of explicit documented history (from 2026-11-28 13:34:59 UTC). The canonical draft PR was opened at 2026-11-28 13:55:46 UTC, approximately 37 hours and 21 minutes earlier. The wider GAIA/NEXUS ecosystem contains older Oracle-adjacent experiments and predecessor repositories, but the available evidence does not establish that they were this same integrated system. Do not backdate the current Forge implementation to those predecessors.

## What the Oracle actually does today

### 1. Atlas / source discovery
The scouting layer gathers repository and artifact metadata, records source identity and selects bounded discovery work. It is not an unrestricted crawler and does not treat repository ownership as proof of authorship, license or safety.

### 2. Omni-Parser
The current parser identifies formats and extracts bounded metadata. It uses Python's standard-library AST, lexical import hints for selected languages, JSON normalization, Markdown headings, HTML token counts and other format-specific hints. The current parse cap is 2,000,000 input bytes and 50,000 Python AST nodes. It does not execute source, import candidate modules, install packages or evaluate embedded scripts.

### 3. Oracle decision engine
The current engine validates a fixed weighted candidate vector:
- relevance: 25 points;
- maintenance: 15;
- license clarity: 15;
- tests/CI: 15;
- security/provenance: 15;
- portability: 10;
- integration cost: 5.
Total: 100 points.

It calculates a deterministic score and SHA-256 decision fingerprint under policy version `golden-atlas-v1.1`. The score is a prioritization heuristic, not a probability, security certification or permission grant.

Routes:
- REJECT: archived or below-threshold candidates.
- WATCH: potentially useful candidates whose fit/evidence is incomplete.
- SANDBOX: strong candidates for isolated evaluation only.
- HUMAN_REVIEW: unknown license/provenance or weak security evidence.

### 4. Provenance/adoption gate
A source cannot pass the adoption gate unless repository, branch, commit, path, blob and retrieval time are pinned; license identifier and evidence URL are present; license text and compatibility are reviewed; provenance is VERIFIED; dependency, security, compatibility and test evidence are present and marked reviewed; and a complete HumanApproval record exists.

The current HumanApproval object is a structured review record. It is not cryptographic identity verification, GitHub reviewer authentication or a signed approval protocol. That is a known boundary.

### 5. Proposal/approval separation
The Oracle can create a deterministic proposal record, but it starts PENDING. A route or score never auto-approves it. Explicit approval/rejection requires approver, evidence reference and timestamp. Rejected routes cannot be approved.

### 6. Bounded feedback loop
The StrangeLoop processes observations only. Current defaults are maximum 8 cycles, 20 queued observations and depth 8. Duplicate payloads are rejected by SHA-256 fingerprint. Queue/cycle/depth limits stop work and record a reason. It does not recursively execute generated code or autonomously rewrite itself.

### 7. Append-only provenance ledger
The repository includes a concrete local JSONL `ProvenanceLedger`, not merely an interface. It provides canonical JSON normalization, duplicate-key and non-finite-number rejection, sequence numbers, a SHA-256 hash chain, domain-separated Merkle roots, `fsync` appends, atomic local checkpoints, verification, tamper detection and compensating rollback events. Oracle decisions, proposal creation/approval and StrangeLoop observations are covered by integration tests when a ledger instance is supplied.

The ledger is single-writer and locally anchored only. Its checkpoint status is `LOCAL_UNANCHORED`; there is no external transparency log, remote witness or independently signed checkpoint. The test suite proves local file behavior in temporary directories, not that a persistent production ledger is currently configured and receiving live events.

## What the Oracle does not currently do
- It does not independently prove source code safe or correct.
- It does not perform full semantic/type analysis or prove runtime behavior.
- It does not autonomously install packages, adopt interpreters, unlock wallets, move funds, execute arbitrary source, merge PRs, deploy services or change devices.
- It does not authenticate human approval cryptographically.
- It does not provide an external trust anchor or prove a production ledger instance is currently configured; local integrity is not the same as tamper-proof remote anchoring.
- A scheduled workflow definition is not a successful scheduled execution; use actual run receipts.

## Tree-sitter's place
Tree-sitter is the optional structural parsing layer. It can provide concrete syntax trees, incremental reparsing and grammar queries. The current Golden Atlas integration is a snapshot-validation boundary: it accepts a bounded worker report bound to the exact source SHA-256, checks resource-limit claims, and attaches the summary without importing Tree-sitter or trusting the worker's isolation claims. The summary remains UNKNOWN until an independent supervisor verifies actual process evidence and receipt authenticity.

## Operational maturity
Current maturity: working repository-owned deterministic decision and parser components under draft review; CI-tested code; partial integration boundaries; no merged release. Native Tree-sitter worker execution, cryptographically signed supervisor receipts, external ledger anchoring, full scheduler evidence, complete uploaded-corpus audit and production deployment are not established by this document.

## TDOC footer
The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274
