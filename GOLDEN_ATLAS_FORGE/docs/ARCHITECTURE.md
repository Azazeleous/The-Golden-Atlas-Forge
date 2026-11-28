[SS][TDOC-META-WRAPPER-V8-§-GOLDEN-ATLAS-ARCH]
Document: GAF-ARCH-001
Version: 1.0.0
Status: Active baseline

# Architecture

## Component topology

```text
Connected GitHub identities + repository corpus
                    │
                    ▼
             ATLAS / SCOUT
                    │ candidate metadata
                    ▼
             OMNI-PARSER
                    │ normalized ArtifactEnvelope
                    ▼
             ORACLE + POLICY GATE
             ├── REJECT
             ├── WATCH
             ├── SANDBOX
             └── HUMAN_REVIEW
                    │ approved proposal only
                    ▼
              GOLDEN FORGE
                    │ patch + tests + docs
                    ▼
          VERIFY / CI / HUMAN REVIEW
                    │
                    ▼
             ADAM PROVENANCE
                    │
                    └──── bounded feedback ────► ATLAS
```

## Artifact envelope
Each parsed artifact should carry:
- stable artifact ID and SHA-256 of exact source bytes;
- source account, repository, path, URL and pinned commit SHA;
- retrieval timestamp and parser identity/version;
- detected format/language and normalized metadata;
- declared license and evidence URL (unknown is a valid value);
- dependency and security evidence, if available;
- test evidence, compatibility targets and review status.

## Execution boundaries
- Scout: HTTP metadata only; no checkout, install or execution of candidate code.
- Parser: format detection and bounded text parsing only.
- Oracle: deterministic scoring; no network access.
- Forge: generates changes only in a dedicated branch.
- CI: runs repository-owned tests with least privilege.
- Human: approves source imports, merges, deployment and device operations.

## Strange-loop controls
Defaults: maximum 4 research categories per run, 20 candidates, 3 retries, 2 build proposals per run, 1-hour job timeout, maximum 8 feedback cycles per scheduled invocation. Duplicate fingerprints are not re-enqueued. Any limit reached ends the run with a recorded reason.

## Source trust
All connected account data is treated as source material. Account identity and repository ownership are provenance metadata, not proof of license or correctness. The existence of a file in a user's repository does not imply that third-party code may be redistributed or executed.

## SS footer
The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul  
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274
