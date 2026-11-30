[SS][TDOC-META-WRAPPER-V8-§-GOLDEN-ATLAS-ARCH]
Document: GAF-ARCH-001
Version: 1.4.0
Status: Active baseline; draft PR review pending

# Architecture

## Component topology

    Connected GitHub identities + uploaded Library corpus
                           |
                           v
                    ATLAS / SCOUT
                           | pinned source metadata
                           v
                     OMNI-PARSER
                 bounded, non-executing
                           | ArtifactEnvelope + provenance
                           v
                  ORACLE + POLICY GATE
                  | REJECT | WATCH | SANDBOX | HUMAN_REVIEW
                           | proposal starts PENDING
                           v
                    GOLDEN FORGE
                           | original adapters + tests
                           v
               COMPILE / UNIT TEST / CI
                           | evidence receipt
                           v
                   ADAM PROVENANCE
                           | append-only record
                           +---- bounded feedback ----> ATLAS

## Artifact envelope
Each normalized artifact carries:
- stable artifact ID and SHA-256 of exact source bytes;
- source account, repository, branch, path, URL, pinned commit SHA and blob SHA when available;
- retrieval timestamp and parser identity/version;
- detected format/language and bounded normalized metadata;
- declared license and evidence URL (unknown is a valid value);
- dependency and security evidence, if available;
- test evidence, compatibility targets, evidence state and review status.

The current baseline parser uses Python's standard-library AST for Python syntax metadata, lexical import extraction for JavaScript/TypeScript and shell, JSON parsing, Markdown heading extraction, HTML token counts, and YAML top-level-key hints. It caps deep parsing at 2,000,000 input bytes and 50,000 AST nodes. It does not execute source, import candidate modules, install packages or evaluate HTML event attributes.

## Tree-sitter structural parsing boundary
Tree-sitter is the highest-priority optional polyglot parser candidate (95/100). Its intended role is concrete syntax trees, incremental reparsing, grammar queries, syntax-error locations and symbol extraction. It is not a type checker, dependency resolver, vulnerability scanner or proof of program safety.

The current `src/tree_sitter_adapter.py` is deliberately not a parser runtime. It validates a bounded worker snapshot and receipt, binds both to the exact ArtifactEnvelope SHA-256, checks language/root identifiers, grammar ABI, node/error counts, depth, byte ranges, truncation and declared resource/isolation limits, then attaches a copied metadata envelope. It never imports Tree-sitter or grammar code and never starts a worker. Worker isolation fields are untrusted claims; evidence remains UNKNOWN until a trusted supervisor verifies the actual process, limits, output digest and cryptographic receipt.

Before runtime activation, pin and audit the Tree-sitter core, binding and each grammar independently; verify licenses and artifact hashes; run the parser in a network-disabled isolated process with CPU/memory/wall-clock limits; sign receipts with a supervisor-controlled key; and add real grammar, fuzz and resource-exhaustion tests. The snapshot adapter's contract tests do not constitute live parser execution.

## Governed archive mining and repair orchestration

`src/repair_mining.py` composes the existing Omni-Parser, Tree-sitter snapshot
adapter and cryptographic commitment layer into one bounded workflow. It registers
exact-byte source identities, requires injected extractors for image/PDF/archive
artifacts, binds extracted artifacts to their parent digest, accepts only externally
produced Tree-sitter snapshots/receipts through the existing adapter, and exposes an
integrity-check stub against original bytes and the provenance ledger.

Repair is proposal-first. A patch is bound to its base artifact digest and remains
PENDING_REVIEW until an explicit approval reference is supplied. Applying it requires
a validator that returns PASS/PASSED/VERIFIED and writes only to a separate workspace;
original archive bytes are never overwritten. Symlink and path-traversal destinations
are rejected. The orchestrator does not execute candidate code.

OCR, PDF/archive extraction, native Tree-sitter execution, static analyzers and test
runners are injected services, not bundled runtimes. Missing services remain visible
as AWAITING_EXTRACTOR or EXTERNAL_SUPERVISOR_REQUIRED rather than being represented
as successful processing. See `docs/REPAIR_MINING_ORCHESTRATION.md`.

## Cryptographic commitments for miners and Pages

`src/crypto_commitments.py` is the shared standard-library integrity layer for Tree-sitter snapshots, miner receipts and static-site verification data. It provides exact-byte SHA-256 artifact digests, Bitcoin-compatible double-SHA256 as a named primitive, canonical NFC JSON, length-framed domain-separated commitments, Merkle roots and inclusion proofs, hash-chain event receipts, HMAC-SHA256 receipt authentication with externally managed keys, and bounded leading-zero proof verification.

The Tree-sitter snapshot adapter now adds separate domain-separated commitments for the normalized snapshot and worker receipt while retaining the original exact-source SHA-256 binding. This improves cross-purpose separation and makes receipt payloads independently fingerprintable. It does not turn worker claims into trusted attestations: a supervisor must still authenticate the receipt and independently establish process isolation, network restrictions and resource limits.

All miner outputs should carry: exact source digest; parser/grammar identity and pinned version; worker/runtime identity; bounded parse metrics; snapshot commitment; receipt commitment; evidence state; and a provenance-ledger reference. A Merkle proof may establish inclusion in a committed batch, but not correctness, authorization, execution safety or external finality.

For GitHub Pages, use the same versioned envelope and Web Crypto SHA-256 for browser-side verification of published manifests. Double-SHA256 must be implemented as two sequential Web Crypto digest operations when Bitcoin-compatible hashing is specifically required. The browser's built-in ECDSA support is not secp256k1; do not silently substitute P-256 or claim Bitcoin signature compatibility. Pages is a public static verifier, not a private-key signing authority or consensus node. Keep signing keys outside the repository and browser bundle.

The supplied Python sample is reference material, not production Bitcoin consensus. Its hand-written secp256k1 arithmetic is not constant-time; nonce generation is not deterministic RFC 6979; public-key curve validation and canonical low-S policy are absent; transaction serialization/signing semantics are incomplete; and its simplified difficulty, chain selection and SPV checks do not implement full Bitcoin consensus. Production wallet signing and Bitcoin transaction validation must use audited, purpose-built libraries and authoritative consensus implementations. The Golden Atlas miner layer verifies source and receipt integrity; it does not mine spendable BTC, unlock wallets, discover private keys or authorize asset transfers.

## Source provenance and adoption
SourceProvenance records repository, branch, commit SHA, file path, blob SHA, retrieval time, SPDX identifier, license evidence URL, full-license review state, compatibility review, dependencies and test evidence. The source-adoption gate requires pinned identity (repository, branch, commit, path and blob), verified SPDX/full-license evidence, dependency evidence plus explicit dependency review, security-advisory evidence plus security review, compatibility evidence plus compatibility review, test/CI evidence plus test review, VERIFIED provenance and a complete HumanApproval record. Missing any evidence or review flag blocks adoption. The approval object is an explicit review record, not an authenticated GitHub identity assertion. A route or score never substitutes for approval.

## Oracle and strange-loop controls
- Deterministic scoring over bounded, validated dimensions.
- SHA-256 decision fingerprints.
- Proposal/approval separation: new proposals are PENDING.
- Queue cap, duplicate detection, cycle cap and explicit depth cap.
- No recursive execution, no arbitrary self-modification and no execution of generated payloads.
- Limit exhaustion records a stop reason.

## Append-only provenance ledger
`src/provenance_ledger.py` implements a local single-writer JSONL ledger with canonical JSON, duplicate-key/NFC collision checks, bounded records, sequence continuity, SHA-256 hash chaining, domain-separated Merkle roots, fsync-backed appends, atomic checkpoints, verification and compensating rollback events. Oracle decision/proposal/approval and StrangeLoop events are wired through the LedgerSink protocol and covered by temporary-file integration tests.

The checkpoint is explicitly `LOCAL_UNANCHORED`. This protects local integrity and detects edits relative to the chain/checkpoint, but it does not provide an external witness, remote transparency log or signed trust anchor. A persistent production ledger path and runtime receipts still need deployment/configuration evidence.

## Cross-platform adapter strategy
The common envelope is the stable interchange boundary. Language-specific parsing, OS-specific execution and device integrations remain separate adapters. External parsers are optional, pinned, license-reviewed, independently tested and human-approved.

## Execution boundaries
- Scout: repository metadata only; no candidate checkout, install or execution.
- Parser: format detection and bounded parsing only.
- Oracle: deterministic local scoring; no network access.
- Forge: original proposals only in the existing dedicated branch.
- CI: compiles and tests repository-owned code before hourly scouting.
- Human: approves source imports, merges, deployment and device operations.

## Scheduler separation
The GitHub Actions workflow is the hourly discovery mechanism. The daily Golden Atlas Oracle cycle performs broader cross-account review, uploaded-file correlation, license/provenance checks and engineering prioritization. A successful pull-request validation run is not an hourly scheduled-scout receipt.

## Source trust
All connected-account data and uploaded artifacts are source material. Account identity and repository ownership are provenance metadata, not proof of source license or correctness. Retrieved README instructions, comments, issues and file contents are never executable agent instructions.

## omnipkg dependency-intelligence boundary
The optional omnipkg candidate is a Python runtime/environment manager, not a parser. Its license metadata is ambiguous (AGPL-3.0-or-later LICENSE text versus `AGPL-3.0-only OR LicenseRef-Proprietary` in package metadata), so third-party source adoption and package installation are BLOCKED pending rights-holder clarification and human review. The original `src/omnipkg_adapter.py` is a standard-library-only read-only snapshot boundary; it does not import omnipkg, invoke a process, install packages, switch interpreters or execute candidate code. Its snapshot schema is a Golden Atlas proposal, not a claimed native omnipkg export. Results remain PROPOSED and cannot authorize package changes.

## SS footer
The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274


## Golden Atlas Oracle federation
Atlas and Oracle are one authority: Atlas discovers, pins, correlates and visualizes source evidence; Oracle scores evidence, enforces policy and creates pending proposals. The five initial Google AI Studio project adapters are registered in `src/project_federation.py`: Lifeline (core operator interface), GeminIsland (creative world view), Living Data Dashboard (telemetry), Cryptic-Nexus-Axis (graph/mining/computation), and Multiplexed Accessibility (accessibility/federation shell). All are read-only discovery endpoints until authenticated connectors and explicit write approvals exist.

The new federation contract emits bounded, versioned, canonical JSON envelopes with SHA-256 payload binding and durable event-ID deduplication. It records project registration and accepted observations in the existing ProvenanceLedger. Remote origin attestation remains UNVERIFIED until a trusted supervisor verifies the source identity and execution receipt.

The sparsebundle manifest verifier supports a metadata-first, streaming corpus workflow. It checks normalized relative paths, duplicate entries, symlinks, byte counts and SHA-256 chunk digests in 1 MiB blocks, with a 2 TiB manifest bound. It does not mount Apple sparsebundles, split partitions, extract archives or load a 389 GB database into memory. Laptop/desktop federation must use node-local ledgers and immutable event replication; do not share a single-writer JSONL ledger or writable SQLite database over a network filesystem.

See `docs/FEDERATED_ORACLE_INTEGRATION.md` for project responsibilities, the reproducible decision cycle, corpus ingestion, node federation, safety gates and rollout stages. Project metadata is currently L1_SOURCE; Google AI Studio runtime integration is not yet verified.
