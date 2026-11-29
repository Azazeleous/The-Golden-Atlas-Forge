[SS][TDOC-META-WRAPPER-V8-§-GOLDEN-ATLAS-ARCH]
Document: GAF-ARCH-001
Version: 1.2.0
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
                           | original adapter + tests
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

The current parser uses Python's standard-library AST for Python syntax metadata, lexical import extraction for JavaScript/TypeScript and shell, JSON parsing, Markdown heading extraction, HTML token counts, and YAML top-level-key hints. It caps deep parsing at 2,000,000 input bytes and 50,000 AST nodes. It does not execute source, import candidate modules, install packages or evaluate HTML event attributes.

## Source provenance and adoption
SourceProvenance records repository, branch, commit SHA, file path, blob SHA, retrieval time, SPDX identifier, license evidence URL, full-license review state, compatibility review, dependencies and test evidence. The source-adoption gate requires pinned identity (repository, branch, commit, path and blob), verified SPDX/full-license evidence, dependency evidence plus explicit dependency review, security-advisory evidence plus security review, compatibility evidence plus compatibility review, test/CI evidence plus test review, VERIFIED provenance and a complete HumanApproval record. Missing any evidence or review flag blocks adoption. The approval object is an explicit review record, not an authenticated GitHub identity assertion. A route or score never substitutes for approval.

## Oracle and strange-loop controls
- Deterministic scoring over bounded, validated dimensions.
- SHA-256 decision fingerprints.
- Proposal/approval separation: new proposals are PENDING.
- Queue cap, duplicate detection, cycle cap and explicit depth cap.
- No recursive execution, no arbitrary self-modification and no execution of generated payloads.
- Limit exhaustion records a stop reason.

## Cross-platform adapter strategy
The common envelope is the stable interchange boundary. Language-specific parsing, OS-specific execution and device integrations remain separate adapters. Tree-sitter is the highest-priority optional polyglot parser candidate, but no external dependency is installed or imported. A future adapter must be feature-gated, pinned, license-reviewed, independently tested and human-approved.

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



### omnipkg dependency-intelligence boundary
The optional omnipkg candidate is a Python runtime/environment manager, not a parser. Its license metadata is ambiguous (AGPL-3.0-or-later LICENSE text versus `AGPL-3.0-only OR LicenseRef-Proprietary` in package metadata), so third-party source adoption and package installation are BLOCKED pending rights-holder clarification and human review. The original `src/omnipkg_adapter.py` is a standard-library-only read-only snapshot boundary; it does not import omnipkg, invoke a process, install packages, switch interpreters or execute candidate code. Its snapshot schema is a Golden Atlas proposal, not a claimed native omnipkg export. Results remain PROPOSED and cannot authorize package changes.

## SS footer
The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274
