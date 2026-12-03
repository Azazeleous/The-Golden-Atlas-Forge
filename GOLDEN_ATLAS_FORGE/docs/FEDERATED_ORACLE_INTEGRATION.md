[SS][TDOC-META-WRAPPER-V8-§-FEDERATED-ORACLE-INTEGRATION]
Document: GAF-FEDERATION-001
Version: 1.0.0
Status: Implemented local contracts; external connectors and runtime federation remain gated

# Golden Atlas Oracle — federated project integration

## 1. Unification decision

Atlas is the discovery, graph, and orchestration surface. Oracle is the deterministic
decision, policy, and evidence core. They are one system under the name
**Golden Atlas Oracle**. Atlas is not a second decision authority; it supplies
pinned observations to the Oracle. The Oracle does not silently convert a graph
edge, parser result, score, or mining observation into an authorized action.

The initial application federation contains five Google AI Studio projects:

| Project ID | Project | Assigned role | Current adapter posture |
|---|---|---|---|
| lifeline | lifeline | Core operator interface / visual terminal | Read-only discovery |
| geminisland | Remix GeminIsland | Creative world / spatial experience | Read-only discovery |
| living-data-dashboard | The Living Data Dashboard | Telemetry and data presentation | Read-only discovery |
| cryptic-nexus-axis | Cryptic-Nexus-Axis | Graph, mining and computation | Read-only discovery |
| multiplexed-accessibility | Multiplexed Accessibility Term | Accessibility shell and module federation | Read-only discovery |

Project URLs and declared capabilities are stored in src/project_federation.py.
These records were derived from the connected browser tabs and visible project
action histories. They are not authenticated API bindings to the AI Studio apps.
The current registry does not read or write their source code.

## 2. Functional ownership

- **Lifeline:** primary operator surface. Existing project history describes the
  NexusCanvas, terminal visual bus, voice command router, 280-bead scene, FM
  oscilloscope/sonar, Quantum Hash Monitor and sparsebundle UI.
- **Cryptic-Nexus-Axis:** graph/mining and computational substrate. Its visible
  project history describes a versioned module registry, event contracts,
  accessibility kernel, mining orchestration, arbitrage analysis and browser
  underlay.
- **Multiplexed Accessibility:** keyboard, screen-reader, tripane overlay,
  underlay-browser and capability-discovery shell. It is the accessibility
  contract provider, not a privileged execution host.
- **GeminIsland:** spatial/creative world view. It can consume approved graph
  projections and display navigable project/data spaces.
- **Living Data Dashboard:** read-only telemetry and reproducibility view.

The project roles are intentionally asymmetric. Lifeline is the core experience;
Atlas/Oracle owns discovery, evidence, policy and the durable decision record;
the remaining projects are specialized views/providers.

## 3. Implemented local functionality

src/project_federation.py currently provides:

1. A bounded, typed registry for the five known projects.
2. Explicit provider, role, HTTPS URL, access mode and capability metadata.
3. A versioned JSON event envelope (golden-atlas-federation-event/v1).
4. An allowlist of project observation event types.
5. Canonical JSON serialization and payload SHA-256 binding.
6. A 256 KiB event payload limit.
7. Stable event IDs with duplicate rejection, including rehydration from the
   durable ledger after process restart.
8. Ledger records for project registration and accepted observations.
9. Explicit origin_attestation = UNVERIFIED; a remote project cannot self-assert
   a verified execution receipt.
10. A bounded sparsebundle-style manifest parser and streaming chunk verifier.
11. Relative-path enforcement, traversal rejection, duplicate path rejection,
    symlink rejection, exact byte-size checks and SHA-256 verification.
12. A 2 TiB total corpus bound, allowing a 389 GB corpus without loading it into
    memory as one object.

The module is standard-library-only and uses the existing ProvenanceLedger.
It does not import application code, evaluate scripts, launch workers, mount a
disk image, extract archives, open remote AI Studio sessions, or issue commands
to any connected project.

## 4. Reproducible decision cycle

    DISCOVER
       |
       v
    PIN SOURCE IDENTITY + RETRIEVAL TIME
       |
       v
    NORMALIZE BOUNDED OBSERVATION
       |
       v
    HASH CANONICAL PAYLOAD
       |
       v
    APPEND FEDERATION EVENT TO LEDGER
       |
       v
    ATLAS BUILDS GRAPH / RELATIONSHIPS
       |
       v
    ORACLE SCORES EVIDENCE + POLICY
       |
       +---- REJECT / WATCH / HUMAN_REVIEW
       |
       +---- SANDBOX PROPOSAL (still PENDING)
                         |
                         v
                  HUMAN APPROVAL
                         |
                         v
                COMPENSATABLE ACTION
                         |
                         v
                  VERIFY + CHECKPOINT

The project event hash proves which canonical payload was recorded. It does not
prove that the remote app generated the payload truthfully. A future connector
must bind the observation to a source revision, authenticated app identity,
retrieval timestamp and independently verified execution receipt.

## 5. Sparsebundle and 389 GB corpus strategy

Do not mount or recursively ingest the entire incoming corpus as the first step.
Use a staged, metadata-first process:

1. Inventory: record media identity, filesystem, partition table, total bytes,
   directory metadata, file count, and access/ownership status.
2. Manifest: partition the corpus into bounded bands/chunks; record relative path,
   byte size, content SHA-256, source partition, sequence and optional parent hash.
3. Verify: stream each chunk in 1 MiB blocks; never concatenate the full corpus.
4. Classify: use file signatures and bounded parser limits; quarantine unknown,
   executable, encrypted or malformed objects.
5. Deduplicate: compare content hashes, not filenames.
6. Index: create a separate read-only index and graph projection; retain original
   bytes unchanged.
7. Reconcile: compare per-node inventories and manifest roots before any replication.
8. Promote: only approved, license-cleared, privacy-reviewed artifacts become
   eligible for deeper analysis.

The current SparsebundleManifest verifies an already prepared manifest and its
listed files. It is not an Apple DiskImages sparsebundle mount implementation and
does not create partitions, split a source disk or interpret proprietary database
formats. A format-specific importer is a later adapter.

## 6. Laptop + desktop data federation

Do not have two computers concurrently write the same SQLite database or the
same single-writer JSONL ledger over a network share. That creates locking,
partial-write and corruption risks.

Use a node-local write model:

- Each node owns a local append-only ledger and local content-addressed chunk cache.
- Nodes exchange immutable, hash-bound event envelopes through an authenticated
  relay or explicit synchronization process.
- A receiving node verifies schema, size, event ID, payload digest, source node,
  sequence and parent-chain continuity before recording a replication receipt.
- Conflicting observations are retained as separate evidence; never silently
  overwrite one node with another.
- A deterministic merged view is a projection over immutable events, not a
  shared writable database file.
- Checkpoints remain LOCAL_UNANCHORED until an independent witness/signature
  service is implemented.

This permits laptop and desktop to pool storage and computation without
pretending that a network-mounted database is a safe multi-writer engine.

## 7. Security and permission model

Default project adapters are read-only. The initial event allowlist contains
observations, health, capability, build/test receipts, accessibility and graph
observations. It does not contain arbitrary command execution.

No project connector may:
- run a shell command because a graph node requested it;
- install packages, change interpreter versions or mount an image automatically;
- access Coinbase, Stripe, ACH, bank, wallet or payment credentials;
- initiate a transfer, trade, payout or account change;
- treat a simulated mining/reward counter as verified external mining income;
- ingest personal, health, financial or identity records before rights, purpose,
  retention, encryption and access controls are established.

The visible Cryptic-Nexus-Axis project history explicitly labels some reward
confirmations as simulated test data and describes real payout verification as
future backend work. Mining telemetry, arbitrage analysis and payment-rail UI are
not proof of external pool shares, settled funds or live payment execution.

## 8. Evidence levels

- L0_CONCEPT: architecture proposal.
- L1_SOURCE: project URL, metadata or source snapshot observed.
- L2_EXECUTABLE: bounded component has executed under a recorded test/runtime.
- L3_INTEGRATED: authenticated adapter exchanged validated events with a project.
- L4_RELEASE: reviewed, reproducibly built and released.
- L5_DISTRIBUTED: independently witnessed deployment/replication.

The current project registry is L1_SOURCE. The local adapter contract is L2_EXECUTABLE
only after CI runs its tests. The Google AI Studio projects are not yet L3_INTEGRATED.
No distributed mount, shared live database, native Tree-sitter worker, external
ledger witness or sovereign boot environment is claimed.

## 9. Next implementation gates

1. CI must run test_project_federation.py and the entire existing suite.
2. Add authenticated, read-only AI Studio/GitHub export adapters where supported.
3. Define a signed supervisor receipt and remote identity binding.
4. Add a content-addressed corpus inventory and chunk replication protocol.
5. Build graph projections from verified event records and source relationships.
6. Add the Lifeline operator API as the single human-facing control surface.
7. Implement accessibility event routing and screen-reader announcements.
8. Add a boot-status renderer only after the runtime health API is stable.

## 10. Rollback and recovery

- Never edit or delete original corpus chunks during ingestion.
- Quarantine malformed chunks; preserve the manifest and failure reason.
- Reverse integration state with compensating ledger events, not history deletion.
- Rebuild graph projections from verified ledger events.
- Restore node state from its last verified local checkpoint.
- A failed remote sync must leave the source node's ledger and corpus unchanged.

## Immutable footer

The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul / SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274
