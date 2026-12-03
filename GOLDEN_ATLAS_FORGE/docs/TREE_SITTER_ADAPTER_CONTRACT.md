[SS][TDOC-META-WRAPPER-V8-§-TREE-SITTER-ADAPTER-CONTRACT]
Document: GAF-ADAPTER-TREESITTER-001
Version: 1.0.0
Status: Proposed adapter boundary; parser runtime not enabled

# Tree-sitter Adapter Contract

## Research pin

- Repository: https://github.com/tree-sitter/tree-sitter
- Branch: `master`
- Inspected commit: `c5dcc34221b206b3028d072eacff5fd149c3d81d`
- Commit time: 2026-11-29T09:14:33Z
- Latest inspected release: `v0.27.2`, published 2026-11-07
- Parser implementation: `lib/src/parser.c`, blob `4e9a587db4f8265997ead561108dd9c294823595`
- Parser tests: `crates/cli/src/tests/parser_test.rs`, blob `b30f15e56a500fc2501e7ea5fc133c2aa33f0ffb`
- Full license text: MIT, `LICENSE` blob `971b81f9a86c0c91827e225aeac9159a13bfd3c1`
- Workspace manifest: `Cargo.toml`, blob `88739c69c56473950e03a3e0a5941e343b58d104`
- Lockfile: `Cargo.lock`, blob `573d786b3bd066cbef4fe6ed10b1dee042c2e264`
- CI: `.github/workflows/ci.yml`, blob `894fedd13258119f16048e0be4829b8600aa4d8e`
- Declared Rust toolchain floor: 1.92; current workspace manifest version: 0.28.0.

The project describes an incremental parser generator and runtime. Its main branch is newer than the inspected v0.27.2 release tag. The Rust workspace has a lockfile and CI for lint, formatting, build and test. The MIT license text was opened at the pinned commit. No published repository security advisory was surfaced in the inspected security page, but the project has no SECURITY.md. Issue #5888, requesting sandboxing of generated parsers, is closed as wontfix. This is not evidence that every grammar or parser binary is safe.

## Implemented in this PR

`src/tree_sitter_adapter.py` adds a **snapshot adapter**, not a parser runtime. It:

1. Accepts an existing Omni-Parser ArtifactEnvelope plus a compact worker snapshot.
2. Requires the source SHA-256 to match both the artifact and worker receipt.
3. Bounds source bytes, node count, tree depth, byte spans, worker memory and CPU declarations.
4. Rejects malformed schemas, invalid types, reversed/out-of-range spans and missing worker fields.
5. Preserves the original ArtifactEnvelope evidence state.
6. Labels the adapted syntax summary UNKNOWN until an independent supervisor verifies the worker receipt.

The adapter imports no Tree-sitter package, loads no grammar, executes no candidate source and starts no process. It only validates structured data supplied by another component.

## Worker boundary

A future worker must run in a separately supervised process with:

- a pinned Tree-sitter build and pinned grammar revision;
- no network access;
- strict source-byte, node-count, depth, memory and CPU budgets;
- bounded request/response serialization;
- process termination by the supervisor on timeout or budget exhaustion;
- a signed receipt binding source digest, grammar identity, parser build, limits and result digest.

The current adapter validates receipt shape and declared limits; it **does not authenticate the worker or prove OS isolation**. The receipt's isolation fields are retained as claims. A separate verifier must validate the signature against a trusted supervisor key and independently confirm process telemetry before any result can be promoted to VERIFIED.

## Evidence boundary

- VERIFIED: exact repository commit, parser blob, test blob, license text, Cargo manifests and CI file were inspected.
- PROPOSED: this adapter contract and its original implementation.
- UNKNOWN: actual Tree-sitter parsing, grammar provenance, worker isolation, cross-platform runtime behavior and parser performance in Golden Atlas.
- BLOCKED: importing or enabling third-party parser/grammar binaries until a human approval record, pinned build, full license review, dependency/security review, isolated worker and rollback plan exist.

The Oracle score prioritizes investigation only. It is not a source-adoption decision.

## Validation

The adapter tests cover source digest binding, receipt binding, byte-span validity, node/depth limits, boolean-vs-integer type confusion, isolation declarations, resource ceilings, explicit truncation and evidence-state preservation. The repository CI remains responsible for running compileall and the complete unit-test suite before scheduled scouting.

## Rollback

Disable callers of `TreeSitterSnapshotAdapter` and remove the adapter module/tests/docs in a follow-up reviewed commit. No external package or parser binary is installed by this change.

## SS footer

The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274
