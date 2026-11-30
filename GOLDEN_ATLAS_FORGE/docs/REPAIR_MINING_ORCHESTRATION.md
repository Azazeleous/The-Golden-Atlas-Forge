[SS][TDOC-META-WRAPPER-V8-§-GAIA-REPAIR-MINING]
Document: GAF-REPAIR-MINING-001
Version: 1.0.0
Status: Integrated proposal; runtime workers remain external
Owner: The Architect / Nexus / Cryptic News LLC
Project: The Nexus Generation: GaiaSSoul
Series: The Nexus of Gaia

# GAIA Repair & Mining Orchestration

## Purpose
Unify archive intake, source normalization, Tree-sitter snapshot/receipt validation,
integrity commitments, repair proposals, approval, isolated validation and provenance
recording. This is an orchestration contract, not a claim that OCR, PDF decoding,
Tree-sitter runtime workers or a repair service are already deployed.

## Existing Tree-sitter adapter reuse
The workflow reuses \`src/tree_sitter_adapter.py\` unchanged. It consumes the existing
source snapshot and worker receipt, checks their source SHA-256 binding and bounds,
and computes the existing domain-separated snapshot and receipt commitments.
The adapter remains a snapshot validator; it does not launch Tree-sitter or attest
that a worker was actually isolated. A trusted supervisor must verify worker identity,
signature, process isolation, network policy and resource telemetry.

## Pipeline
1. **Discover** — enumerate files from an explicitly supplied archive/repository root.
   Preserve path, size, media type, source identity and exact-byte SHA-256.
2. **Classify** — use \`omni_parser.detect_format\`; deduplicate by exact digest without
   deleting or collapsing distinct source paths.
3. **Extract** — source/text files flow directly to normalization. PDF, PNG, JPEG,
   WebP and archive files require an injected, bounded extractor. Each extraction
   records the original digest, extracted digest, extractor/version and method.
4. **Parse** — send only supported source artifacts to an externally supervised
   Tree-sitter worker. Return a bounded snapshot and receipt to the existing adapter.
5. **Audit** — combine syntax findings with language-specific static analysis,
   dependency/license checks, secret scanning and test evidence. Tree-sitter alone
   is not a semantic/security auditor.
6. **Repair proposal** — generate a patch against a pinned base digest. Store it as
   a proposal; never modify the original artifact.
7. **Approval and validation** — require a human approval reference, re-run parser,
   static analyzers and tests in an isolated workspace, and reject failed/unknown checks.
8. **Commit and report** — record original/extracted/proposed/output digests, receipt
   commitments, approval reference, test evidence and ledger record hash.

## Integrity check stub
The integrity check is a gate, not a decorative status:
- Recompute SHA-256 over exact original bytes and compare to the registered digest.
- Verify extracted output is bound to its parent source digest.
- Validate Tree-sitter snapshot and worker receipt through the existing adapter.
- Recompute snapshot and receipt commitments from canonical payloads.
- Verify ledger hash chain/checkpoint before append and after batch completion.
- Treat missing OCR provenance, worker attestation, test results or external trust
  anchors as UNKNOWN/BLOCKED; never promote a claim to VERIFIED by parsing alone.

## Mining/repair dashboard contract
The UI should expose:
- Intake: files discovered, bytes scanned, duplicates, unsupported formats, extraction queue.
- Parsing: language/grammar version, worker ID, node count, error nodes, truncation,
  CPU/memory limits, snapshot and receipt commitments.
- Audit: syntax, static-analysis, dependency, license, secrets, tests and review status.
- Repair: proposed patches, base digest, changed digest, rationale, approval reference,
  validator result and stale-proposal state.
- Ledger: sequence, record hash, chain tip, Merkle batch root and checkpoint state.

## 16-page document batches
Document rendering is a separate reporting stage. A report builder may paginate a
catalog/audit report into 16 sequential pages per PDF batch (not 16-up printing unless
explicitly selected). PDF-to-WebP rendering happens after PDF creation and preserves
the PDF as the canonical document. Rendered WebP pages are evidence/preview images,
not source code; OCR must extract code/text before language parsing.

## Safety and non-goals
- Never execute candidate source during discovery, parsing or repair.
- Never overwrite the original archive entry.
- Never auto-apply patches without explicit approval and successful validation.
- Never treat screenshots/PDF/WebP as executable code or claim Tree-sitter parses pixels.
- No wallet unlocking, private-key discovery, spendable-coin mining or transaction signing.
- Bound archive entry count, decompressed size, nesting depth, OCR pixels, page count,
  parser CPU/memory and total wall-clock time; defend against ZIP bombs and path traversal.
- Keep signing keys outside the repository and browser bundles.

## Runtime truth
The Python orchestrator is an integration layer. Image/PDF/archive extraction and the
native Tree-sitter worker are injected dependencies and are not activated by this commit.
The dashboard can truthfully show WAITING_FOR_EXTRACTOR / WORKER_NOT_CONNECTED until
those services supply verifiable receipts.

## SS footer
The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274
