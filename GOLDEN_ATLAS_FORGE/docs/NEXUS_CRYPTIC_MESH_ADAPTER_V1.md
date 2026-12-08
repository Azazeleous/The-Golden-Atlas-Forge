# NEXUS / CRYPTIC Mesh Adapter — Golden Atlas Repair & Evidence v1

**Role:** bounded discovery, archive intake, repair proposal, validation evidence, and provenance handoff.

## Existing pipeline

Golden Atlas Forge documents the governed loop:

`ATLAS / DISCOVER → OMNI-PARSER / NORMALIZE → ORACLE / SCORE + CHALLENGE → POLICY GATE / ROUTE → FORGE / BUILD PROPOSAL → VERIFY / TEST + REVIEW → ADAM / RECORD PROVENANCE`.

Its repair-mining orchestration is an integration contract. OCR, archive extraction, Tree-sitter workers, and repair workers remain external until their own runtime receipts are supplied.

## Mesh event mapping

- `repair.source.observed`: exact source path, source digest, media type, source repository/archive identity, extractor revision, and observation ID.
- `repair.patch.proposed`: pinned base digest, proposed patch digest, rationale digest, tool revision, and approval state `PENDING`.
- `repair.patch.validated`: output digest, test report digest, parser/static-analysis report digests, approval reference, and validator identity.

The mesh stores references and commitments; original source bytes and full repair artifacts remain in their authorized source stores. A patch proposal never overwrites the original.

## Important distinction

Golden Atlas “repair mining” is repository/archive discovery and repair workflow orchestration. It is not Bitcoin proof-of-work and does not generate cryptocurrency mining shares. If a discovered repository contains a real PoW implementation, route that repository to its own explicit mining profile and verifier.

## Safety and ADAM

- Discovery is not authorization.
- Never execute third-party source during discovery or parsing.
- Bound archive expansion, parser resources, and extraction.
- Require human approval and isolated validation before applying a patch.
- Missing worker attestation or test evidence remains UNKNOWN/BLOCKED.
- ADAM promotion follows Observe → Propose → Validate → Promote.

## Activation

The adapter is a contract until external extractors/workers publish authenticated receipts and the ledger confirms durable append. A declared mesh edge is not proof of deployed connectivity.
