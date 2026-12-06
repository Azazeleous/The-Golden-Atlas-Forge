# Golden Atlas Forge — Citizen Forge

**State:** PROPOSED / isolated implementation  
**Schema:** gaia.citizen-blueprints.v1 and gaia.citizen-record.v1

## Purpose

Citizen Forge converts reviewed, bounded role blueprints into opaque software-agent records for GAIA/NEXUS. It is a deterministic factory stage, not an LLM and not a claim of sentience.

## Pipeline

BLUEPRINT REGISTRY → VALIDATE → COMMIT BLUEPRINT DIGEST → MATERIALIZE CITIZEN RECORD → APPEND REDACTED PROPOSED RECEIPT → ENCLAVE PENDING → HUMAN REVIEW.

## Boundaries

- Registry input is bounded to 128 KiB and 64 blueprints.
- A generation batch is capped at 256 records and checked before ledger writes.
- IDs are random opaque identifiers; blueprint digests use canonical JSON and SHA-256.
- No blueprint text is executed, imported, or interpreted as shell commands.
- Generated records remain PROPOSED and enclave state remains NOT_PROVISIONED.
- The factory does not invoke an LLM, create credentials, provision a volume, or activate an agent.
- Ledger receipts contain only opaque IDs, blueprint digests, and lifecycle metadata. Private memory and secrets are excluded.
- Model inference must be provided by a separately authenticated server-side adapter. Provider keys never belong in static pages or blueprint files.

## Integration

NEXUS consumes the versioned JSON registry as the public-safe role catalog. A future NEXUS_Core adapter may request a proposed citizen record from this module. ADAM promotion still requires source provenance, isolated tests, an append-only receipt, and explicit human approval.
