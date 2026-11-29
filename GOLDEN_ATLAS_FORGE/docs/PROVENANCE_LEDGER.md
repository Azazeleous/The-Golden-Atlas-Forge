[SS][TDOC-META-WRAPPER-V8-§-GOLDEN-ATLAS-PROVENANCE-LEDGER]
Document: GAF-PROVENANCE-LEDGER
Version: 1.0.0
Status: Implemented design; CI verification pending

# Golden Atlas provenance ledger

## Purpose

The provenance ledger connects Oracle decisions, patch proposals, explicit human approvals, cycle outcomes, and rollback notes without giving the automation permission to import or execute candidate source.

## Data path

```text
DISCOVERED SOURCE
      |
      v
OMNI-PARSER / SOURCE REGISTER
      |
      v
ORACLE DECISION -----> PROPOSAL (PENDING)
      |                       |
      |                       v
      |                HUMAN REVIEW
      |                       |
      |                 APPROVED / REJECTED
      |                       |
      +-----------------------+
                  |
                  v
       APPEND-ONLY JSONL LEDGER
                  |
           SHA-256 CHAIN
                  |
           MERKLE CHECKPOINT
                  |
       LOCAL-UNANCHORED RECEIPT
```

## Record contract

Each record stores:
- monotonic sequence number;
- UTC timestamp and event type;
- canonical JSON payload;
- evidence state: VERIFIED, INFERRED, PROPOSED, BLOCKED, or UNKNOWN;
- evidence level: L0_CONCEPT through L5_DISTRIBUTED;
- optional human approval reference;
- optional compensating rollback reference and note;
- previous-record hash and current record hash.

JSON is normalized to Unicode NFC, object keys are sorted, non-finite numbers and duplicate keys are rejected, and each record is size-capped. Record hashes use a domain-separated SHA-256 construction. Merkle leaves and nodes use separate domain labels.

## Approval and rollback invariants

A decision event does not create a proposal. A proposal remains PENDING until an explicit HumanApproval is supplied. Approval events require a non-empty evidence reference. The ledger records the approval; it does not independently authenticate the approver or authorize source import.

Rollback never deletes or rewrites an earlier event. It appends a `rollback.compensating` record that points to the target record hash and explains the compensating action.

## Checkpoints and trust limits

A checkpoint records the current record count, chain tip, and Merkle root. A later append makes the checkpoint STALE, not invalid. A changed checkpoint or broken record chain fails verification. Checkpoints are explicitly marked LOCAL_UNANCHORED: an attacker who can replace both the ledger and checkpoint can rewrite local history. Independent signatures or external transparency anchoring are future work and are not claimed here.

## Runtime and concurrency

The ledger uses only the Python standard library. It is designed for one writer process per ledger file. A thread lock protects concurrent calls through one instance; it is not a distributed lock. Multi-process writers must be serialized by a separately reviewed host service before use.

## Verification

Run from the repository root:

```bash
python -m compileall -q GOLDEN_ATLAS_FORGE
python -m unittest discover -s GOLDEN_ATLAS_FORGE/tests -v
```

Tests cover canonicalization, payload limits, tamper detection, stale checkpoints, Merkle sensitivity, compensating rollback, approval references, decision/proposal/approval separation, and bounded strange-loop receipts.

The ledger does not execute payloads, call external services, import third-party source, or provide a global trust anchor.

---

The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274
