[SS][TDOC-META-WRAPPER-V8-§-TREE-SITTER-INTEGRATION-REVIEW]
Document: GAF-TREESITTER-001
Version: 1.0.0
Status: PROPOSED; isolated worker integration boundary only

# Tree-sitter integration workup

## Why it ranks 95/100
The source register records Tree-sitter at 95/100 and routes it to SANDBOX. The existing Oracle unit test uses this score vector:
- Relevance: 25/25
- Maintenance: 15/15
- License clarity: 15/15
- Tests/CI: 15/15
- Security/provenance: 12/15
- Portability: 9/10
- Integration cost: 4/5
- Total: 95/100

This is a deterministic prioritization heuristic, not a security certification, source-adoption approval or production-readiness statement. The security/provenance and portability deductions remain open.

## What Tree-sitter actually does
Tree-sitter is a parser generator and incremental parsing library. It builds concrete syntax trees from source bytes, can preserve useful structure when syntax errors exist, and can update a prior tree after source edits. Nodes expose grammar-specific types, byte ranges and parent/child relationships; grammar queries can match syntax constructs.

Golden Atlas use cases:
1. Normalize syntax structure across multiple programming languages.
2. Extract declarations, imports, call sites, identifiers and syntax-error locations.
3. Build symbol maps and cross-file reference candidates.
4. Compare structural changes between commits and re-parse edited regions.
5. Run bounded grammar queries for policy-relevant constructs.
6. Feed hashed structural facts into ArtifactEnvelope and Oracle evidence.

It is not a type checker, dependency resolver, vulnerability scanner, sandbox, runtime or proof of safe behavior. Grammar coverage and query correctness vary by language and grammar version.

## Existing adapter design
`src/tree_sitter_adapter.py` is deliberately a snapshot-validation boundary, not an in-process Tree-sitter runtime:
- It never imports Tree-sitter or a grammar.
- It never starts a worker or executes source.
- It accepts a bounded JSON snapshot and a worker-receipt record.
- It binds both snapshot and receipt to the exact ArtifactEnvelope SHA-256.
- It validates language slug, root node type, grammar ABI, node count, error count, maximum depth, byte span and truncation flag.
- It validates declared process-isolation/network-disabled booleans and bounded memory/CPU claims.
- It copies the ArtifactEnvelope and attaches normalized Tree-sitter metadata.
- Worker isolation claims remain unverified and the parser evidence remains UNKNOWN.
- It does not promote the parent ArtifactEnvelope's evidence state.

The receipt is not a cryptographic attestation. A malicious or compromised worker could fabricate its own fields. A separate trusted supervisor must verify the worker identity, process isolation, network policy, actual resource limits, output bytes and signed receipt before changing evidence state.

## Current contract tests
`tests/test_tree_sitter_adapter.py` exercises digest binding, schema checks, node/depth/byte limits, boolean rejection, isolation declarations and truncation. These tests validate the snapshot adapter contract; they do not execute a real Tree-sitter grammar and do not prove a worker is isolated.

## Required next implementation stage
1. Define a supervisor-owned worker protocol with a pinned executable/container image and grammar set.
2. Run the parser in a separate process/container with no network, read-only source input, bounded output, CPU/memory/wall-clock limits and a kill path.
3. Generate a supervisor-signed receipt that binds source digest, worker image digest, grammar package hashes, grammar ABI, policy version, limits and output digest.
4. Verify the signature and compare reported limits with supervisor-observed limits.
5. Pin the Tree-sitter core, binding and each grammar independently; record exact package versions and artifact hashes.
6. Verify license and provenance for core, binding and each grammar separately.
7. Add real parse fixtures, malformed-input tests, fuzz/resource-exhaustion tests and CI on supported platforms.
8. Only then allow a human-reviewed configuration to enable the worker.

## Oracle interaction
Tree-sitter output is evidence, never a command. The Oracle may use it to enrich artifact metadata, compare syntax fingerprints, identify likely affected symbols, prioritize tests and create proposals. It cannot authorize source adoption, package installation, code execution, merge, deployment or device operations. SANDBOX means isolated evaluation only.

## Rollback
The adapter remains passive until a trusted supervisor exists. Disable the worker integration and retain all provenance records. Revert additive files only through a reviewed PR; never erase the audit trail.

## Evidence limits
No native Tree-sitter package or grammar was installed or executed by this change. No live polyglot parse is claimed. The adapter validates reports; it is not itself the parser.

## TDOC footer
The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274
