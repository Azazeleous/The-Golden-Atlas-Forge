[SS][TDOC-META-WRAPPER-V8-§-GOLDEN-ATLAS-SOURCES]
Document: GAF-SOURCES-001
Version: 1.2.0
Status: Cross-account snapshot 2026-11-28; inventory remains open

# Source Register

## Canonical write target
- Identity: Azazeleous
- Repository: Azazeleous/The-Golden-Atlas-Forge
- Default branch: main
- Target access: admin / maintain / push verified.
- Active review branch: golden-atlas-forge/initial-integration
- Existing pull request: [#1 — Build Golden Atlas Forge governed discovery baseline](https://github.com/Azazeleous/The-Golden-Atlas-Forge/pull/1), draft; continue this PR, do not create a duplicate.
- Root source corpus: preserved. The PR also updates the repository README.md; original root source-corpus files are unchanged. Engineering changes remain within GOLDEN_ATLAS_FORGE/ plus the existing Golden Atlas workflow.

## Connected identity and repository inventory
The account identities and affiliation-scoped listings were inspected before writes:
- Azazeleous (profile ID 263797083): 19 visible repositories; connected installations include the user account and NexusCryptic organization. Used for the canonical target and PR writes only.
- machackabook (profile ID 219579651): 100 owned repositories (page offsets 0 and 100 checked; second page returned 0), 1 collaborator repository and 11 organization-member repositories. Connected installations include the user account and NexusCryptic. Used for read-only discovery and correlation.
- crypticmetaverse (profile ID 238898575): affiliation-scoped listing surfaced 1 owned public repository (crypticmetaverse/curriculum), 0 collaborator and 0 organization-member repositories. Its generic repository listing returned 0 and no app installation accounts were listed; get_repo confirmed access. Permissions are recorded as provenance only; this identity was used read-only.
- Counts are per identity/affiliation and may overlap across accounts or roles; do not sum them as unique repositories.

Full paginated names and observed permissions: reports/github-account-inventory-2026-11-28.json.

## Uploaded project-file inventory
- The latest five-query paginated Files search returned 104 unique Library file references across 2 pages. The merged manifest preserves 148 unique records from current and prior targeted searches.
- The broader Library pagination previously traversed 1,312 file entries across 14 pages; 410 entries matched broad project-name keywords. The current conversation surface had 0 attached files.
- Of the 148 manifest records: 8 were fully opened and assessed, 5 partially opened, 3 read attempts failed, and 132 remain metadata-only.
- The user-referenced 89-file corpus is not yet confirmed as a closed, complete set. The current targeted search returned 104 refs, 15 more than the reference count, but this does not identify the exact 89-file subset. No claim is made that all 89 were inspected.
- Content SHA-256 values were not available in Files search metadata and were not computed. Fourteen groups (30 records) are low-confidence possible duplicates based only on normalized filename and size; all file IDs are retained and no records were collapsed.

Manifest: reports/uploaded-file-manifest.json.

## Cross-repository research findings

### Highest-value candidates and pinned evidence
| Candidate | Pinned source | License evidence | Reusable pattern | Oracle score / route | Current decision |
|---|---|---|---|---|---|
| Tree-sitter | tree-sitter/tree-sitter, master, 6b2178659900dc1cc9ad3368ad199c0f6653413c; parser source blob 4e9a587db4f8265997ead561108dd9c294823595; parser test blob b30f15e56a500fc2501e7ea5fc133c2aa33f0ffb | MIT; LICENSE blob 971b81f9a86c0c91827e225aeac9159a13bfd3c1 | Incremental polyglot parsing and grammar adapters | 95 / SANDBOX | Highest-priority optional adapter; approval pending; isolate untrusted grammars |
| OPA | open-policy-agent/opa, main, 58d46831e4c419a710ae729756e84f5a0706e1a1; v1/ast/compile.go blob aa8763cf1722d5dee4de3c52b2cc7a9e2929e87a; test blob 356084334203312490a92c5aa0331b5fbcfb487d | Apache-2.0; LICENSE blob 8f71f43fee3f78649d238238cbde51e6d7055c82 | Policy-as-code and explicit policy evaluation | 83 / HUMAN_REVIEW | High unsigned-bundle advisory; verify patched version 1.21.3+ and keyid |
| LangGraph | langchain-ai/langgraph, main, 3e3dbd42c5329dd404669ccd923c005c814bee3a; state.py blob c23c4c9006edd5c4c8d5e8f0b6b3e146a6da41a3; checkpoint test blob bf50f73e1ee9089f340ecdbf021d83db9b6b31fa | MIT; LICENSE blob fc0602feecdd6748623c852ab534e1ca612673c7 | Stateful graphs, checkpointing and human-in-the-loop | 82 / HUMAN_REVIEW | Multiple deserialization/auth advisories; require serializer and deployment review |
| Temporal | temporalio/temporal, main, 2babb62c2c4bf358775eee17ebdeda554f0990e8; chasm/context.go blob 6c953734cc330f60bdd86edc7efbfdc96a69bb1a; test blob b36593da1e19d5a1890bf2191b09dc9432dca33e | MIT; LICENSE blob 3349f76795f4409cba6ae18ea56adf9fbd8346f3 | Durable workflows and retries | 79 / SANDBOX | Reference only; verify server version and namespace authorization |
| GAIA Atlas planner | [PRIVATE REPOSITORY REDACTED], main, 8c228de2ee458df2c7f7ac83ea1cd361944613ff; contracts.py blob 7595d116a85ec23be971f1e7b4661197d18986ff; dependencies.py blob b4a755fda561a67d8dfe0b9e729073efcf2ede92 | MIT; LICENSE blob d692c1188c8925a2a50bddccead4c13f5205ccb8 | Canonical envelopes and fail-closed dependency planning; two test files | 86 / SANDBOX | Highest-value internal pattern; no code copied |
| GAIASiris | machackabook/GAIASiris, main, 385fccc65c9ef797d65c00b8da61673cffaf914c; multi-agent ARS source blob 7edb4ed7f18ac073584af82b7e5ab9a2985bb619; test blob 2f398e4c9ac5f8e01a843896c23f5458c72ae7ef | Apache-2.0; LICENSE blob 7a4a3ea2424c09fbe48d455aed1eaa94d9124835 | Multi-agent evolutionary optimization | 61 / WATCH | Latest commit 2025-06-04; TensorFlow/Launchpad dependency cost is high |

Oracle score is only a prioritization signal. SANDBOX means isolated evaluation, not source adoption. Every candidate remains unapproved. Repository tests were inspected but not executed by this Oracle cycle. No external dependency was installed or imported.

### GAIA/NEXUS cross-repository correlation
- [PRIVATE REPOSITORY REDACTED], main, commit 8c228de2ee458df2c7f7ac83ea1cd361944613ff: MIT license text reviewed (blob d692c1188c8925a2a50bddccead4c13f5205ccb8); Atlas envelope source macro-studio/atlas/contracts.py blob 7595d116a85ec23be971f1e7b4661197d18986ff; fail-closed dependency planner macro-studio/atlas/dependencies.py blob b4a755fda561a67d8dfe0b9e729073efcf2ede92; tests test_atlas.py blob 42acda9ef1853698598986d02a079b23dcb4ad6e and test_dependencies.py blob 65afa6abed09351d8680809a8c82e09abea04cf3. Useful pattern: validate envelopes and plan dependencies without executing providers. No source copied.
- NexusCryptic/Welcome-Sentience, main, commit c8a838...: Unlicense full text reviewed (blob fdddb29aa445bf3d6a5d843d6dd77e10a9f99657); public mesh manifest blob ad2c10167d5bae90dcfaf1f467dcad62b3aabe1b. Useful data-manifest pattern; no tests found and no code imported.
- Azazeleous/CRYPTIC, main, commit c4708f92d8aa1489e78c2e75aebb26623de1df6c: no LICENSE file/API SPDX evidence. Bounded ingestion contract blob 0fe146779f8cd044348bad55066080da78f6a681, Merkle ledger design blob f06eb651f39c77f86e418f55e0a1e57e844f0cfd, seed-ledger implementation blob 91e9810b7c27182c0c0a0b3c05d6241c26416cb7, gate tests blob a9ad2e87443eb201890179532f8bcf701326e525. Valuable patterns include absolute monotonic deadlines, bounded in-flight work, ordered journal writes, deterministic replay and explicit local-unanchored roots. Source adoption is BLOCKED by unknown license.
- machackabook/HyperPolyGlot-SOS-, main, commit b1fb100...: no LICENSE file. Autocomplete service blob 1e509e8112d6b23a50101755bcabc753592830cb, test blob 20eb8a3b52b79db4960ca5995282922edd8abf14, OmniNexus service blob bd6bfb17a686ebc0bb927ba1a19307167bb53479, package manifest blob 566ea8d866757e68f1e0c81ffa14d7d7479d324a. Useful autocomplete/registry pattern, but source adoption is BLOCKED; the pseudo-hash and auto-heal claims in the service are not treated as proof.
- [PRIVATE REPOSITORY REDACTED], main, commit 28f4099b63bb3f4e49f15ef1bf1e2e681cb53a91: no LICENSE file. Existing Golden Atlas core blob 0be505e9cad912de438e8e59f8967d7bdbf017d3, tests blob 0180598ebccd02cdd6f3c2d631c09ad76f49c17a, hourly workflow blob ff2935f8aaa8a0375197e133d510c469748c5169. It has a queue/depth cap, but no proposal approval object in that snapshot; no code copied.
- Azazeleous/-z-m, main, commit 16517e4bf7ef7a574cbbd10ff5aa5ac15800b1e3 (2026-11-28): no LICENSE file. Bridge source blob 8749914bcb4fa9076ba79606a173f9b84d6db760, test blob 54627fb3a8de60adb0dea1d20ac4ae46cefde07d, package manifest blob 45d9f49af19ad23b00b46e21b5379c0fd65189c; Node >=20, no external runtime packages; source adoption BLOCKED.
- Azazeleous/OMNI-KERNEL-The-Oracle-Singularity, main, commit 7d70b6107665056851f41208610158522ef72f8d: no LICENSE file. Singularity loop blob 413b036b4ea3205464c225b98d34376e9e4277c7, security workflow blob d77fa81aaf240f462d7fe29615d2bef301071436; no first-party test file verified; source adoption BLOCKED.
- machackabook/Nexus_Core, main, commit a6c793...: no LICENSE file; federation test blob ca92a2...; no source adopted.
- [PRIVATE REPOSITORY REDACTED]US_CORE, main, commit 7ed522...: no LICENSE file, stale commit and no first-party test paths observed; source adoption BLOCKED.
- [PRIVATE REPOSITORY REDACTED]US, main, commit e0bbd86ace4b13f6e3fcd11fc292927ed46af4ae: MIT license text reviewed, but only 15 tree entries and no tests/workflows; documentation/history correlation only.
- [PRIVATE REPOSITORY REDACTED]US_Protocol, main, commit 975f867da23a645714914ba4a7fb26f600ccef79: MIT license text reviewed, but only README/LICENSE and no tests/workflows; low-priority reference.
- NexusCryptic/The-Ledger, main, commit 03f66d5168ad8d9e91371161a2e489b15858f9a5: no LICENSE file; 18,245 tree entries, including vendored module-cache content; dependency/provenance hygiene requires investigation before any use.
- [PRIVATE REPOSITORY REDACTED], main, commit 52eaaf...: no LICENSE file and no test paths observed; workflow/ledger pattern only, source adoption BLOCKED.
- machackabook/Gaia-The-Nexus-Generation, main, commit 53f2e5164cacdd487ffec99485e358ba4cd78b9d: MIT license file present, workflow files present, no tests observed; reference only.

- [PRIVATE REPOSITORY REDACTED], main, commit 24863bc6e221fb06ad5b47140d7cf8bd60e4c729: no LICENSE or test paths in the 9-entry tree. src/server.js blob 00ddf769e29a0813d25807e2cc5157c6a0190032; package manifest blob bf115af3346dd22b55b494420670decbe976605f; Node >=20 / Express 5.1.0; source adoption BLOCKED.
- [PRIVATE REPOSITORY REDACTED] and [PRIVATE REPOSITORY REDACTED]: GitHub returned 409 empty repositories; no commit/source tree exists to assess.
- crypticmetaverse/curriculum: master tree contains 120 entries; README blob 59c56e5be81eab4fafa29652ad137b28f07ed047 describes CNCF certification curriculum and states CC-BY 4.0+. No direct GAIA runtime-code relevance; read-only.
- machackabook/GAIASiris is a fork-style repository whose README identifies Google DeepMind Iris and whose algorithm files retain Google LLC copyright. Account ownership is not treated as authorship; Apache-2.0 license text was inspected.

Full commit/path/blob/dependency/test/CI evidence, uploaded-file correlations and provisional Oracle dimensions: reports/cross-repository-correlation.json. Human-readable review: reports/oracle-review-2026-11-28.md.

## Current engineering changes
- Added EvidenceState, SourceProvenance, HumanApproval, PatchProposal and explicit proposal/approval separation. Source adoption now also requires dependency, security, compatibility and test evidence plus all four review flags.
- Added deterministic decision fingerprints and queue, cycle, duplicate and depth limits.
- Expanded Omni-Parser with bounded Python AST metadata, JavaScript/TypeScript import extraction, shell dependency hints, JSON, Markdown, HTML listener/strong-tag counts and YAML key hints.
- Added tests for queue cap, cycle detection, depth cap, deterministic scoring, proposal approval separation, provenance adoption gates and parser non-execution.
- Hourly workflow now separates a contents:read validation job (compileall + unit tests) from a scheduled/manual discovery job that receives contents:write only after validation succeeds. PR validation run 46159249723 completed SUCCESS on commit 8446a930a62ce7cab6ea29885f8bcd087c2a886d; the validate job passed compileall and unit tests, and discovery was skipped as expected for pull_request. No scheduled hourly discovery receipt has yet been observed.

## Evidence and action status
- No third-party source code imported.
- No external packages installed.
- No device operations, credential changes, merge or deployment.
- All source imports remain pending human approval.
- Root source corpus unchanged.



### omnipkg — dependency/environment intelligence candidate (2026-11-29)
| Candidate | Pinned source | License evidence | Dependencies / tests | Oracle route | Decision |
|---|---|---|---|---|---|
| 1minds3t/omnipkg | main, commit `2ec359fa5ac7e3fc0ea121e0d1abd94117417362`; README blob `15e3f867e8b205f0a2dfefb0be609b2c3184b23a`; LICENSE blob `555a8614b150b79de13837b0c4d6bef5ef75dd7d`; pyproject blob `8bad17bd23e12b76f5b962de8a8201e2f3a396bd`; setup.py blob `af86eb04ebe9fdaa9a7c61d6c0a598b2a0766924`; dispatcher test blob `2209433d6fa60af77426d7e6eaa1529dbc0b93ca`; adoption workflow blob `75250cc7b983d4b923173e9ffce55294b817c72b` | LICENSE text says AGPL-3.0-or-later; pyproject says `AGPL-3.0-only OR LicenseRef-Proprietary`; classifier says AGPLv3+. **Ambiguous; rights-holder/SPDX clarification required.** | Broad Python runtime dependencies; setup.py builds/installs a C dispatcher; workflow installs packages and adopts interpreters. Tests/workflows inspected, not executed. | HUMAN_REVIEW | External source adoption and package installation BLOCKED; original read-only adapter PROPOSED. |

Retrieval time: 2026-11-29T19:14:00Z. Azazeleous connection has pull-only access to 1minds3t/omnipkg (push=false); repository was read-only. The source is a Python runtime/environment manager, not a polyglot parser. Potential value is dependency metadata, compatibility and environment diagnostics. The original `src/omnipkg_adapter.py` does not import omnipkg or execute commands; it accepts a bounded read-only snapshot contract and inventories standard-library distribution metadata. This schema is an Atlas proposal and is not represented as an existing omnipkg export format. No third-party source was copied, no package was installed, and no remote tests were run.

### Review artifacts added on the existing PR #1 branch
- `src/omnipkg_adapter.py` — original read-only metadata adapter (commit `a34330a3457ee52ba9a54f71eac416f439b38a29`).
- `tests/test_omnipkg_adapter.py` — deterministic contract tests (commit `8a0717606da40bc1ba87264eff880b4cb1448c99`).
- `docs/OMNIPKG_ADAPTER_REVIEW.md` — pinned evidence, risks, decision and rollback (commit `a4213fb016ee47ddc7765048c8df40d7809f532a`).
- The existing hourly workflow already runs `compileall` and unittest discovery before scheduled discovery; the new test is included by its existing test discovery command.
- No human approval is recorded. Adapter status remains PROPOSED; third-party adoption remains BLOCKED.



### omnipkg release provenance and security follow-up
- Latest inspected PyPI release: 3.4.1, published 2026-06-09. PyPI Trusted Publishing attestation references GitHub Actions publishing commit `6f80cd9febfc47aaccd59bd29ebbefad2332858a` and source-distribution SHA-256 `9b51d447078e3d547ebe340a3458dc4ed8b79b84d78fbf5a64b9320e94549245`. PyPI flags a change of provenance from the previous release. Current GitHub main is separately pinned at `2ec359fa5ac7e3fc0ea121e0d1abd94117417362`; do not conflate branch-head evidence with the published artifact.
- Additional files inspected: COMMERCIAL_LICENSE.md blob `00ea49911a334a6e4980b1abaf81bbff29710b67`; SECURITY.md blob `4c329875016919d5387cf4f80a84216426795552`; requirements.txt blob `d2b34b4e082b0773db20f4ebcfd4a39f2789b002`; CHANGELOG.md blob `6e291953119c89d7829484e0d2fb16ce63eb7c34`.
- SECURITY.md discloses 20 unpatched aiohttp CVEs on Python 3.7 (aiohttp 3.8.6), 9 on Python 3.8 (aiohttp 3.10.11), and unknown Authlib CVE status for Python 3.7/3.8. Current lockfile versions differ by interpreter marker, but legacy support branches remain a risk. Complete advisory scan remains UNKNOWN.
- COMMERCIAL_LICENSE.md describes a separate commercial license path; no such license is granted. README describes a daemon, concurrent workers, package/interpreter switching and atomic directory swaps. This is not safe to wire into the Forge's normal execution path without a separately authorized, isolated runner.
- Revised Oracle score: 64/100; HUMAN_REVIEW. External package install/source import remain BLOCKED.

### Tree-sitter integration boundary (2026-11-29)
- Existing Tree-sitter candidate remains 95/100 and SANDBOX in the candidate register. The score vector in the Oracle contract test is relevance 25/25, maintenance 15/15, license clarity 15/15, tests/CI 15/15, security/provenance 12/15, portability 9/10 and integration cost 4/5. This is a review-priority score, not a permission or safety certificate.
- Existing adapter: `src/tree_sitter_adapter.py`, blob `420cc36a893398ea315fb3fcb5707fb5194d33b2`. It validates a bounded external worker snapshot and receipt, binds both to the exact source SHA-256, validates node/depth/byte/resource fields and attaches metadata. It does not import Tree-sitter, load a grammar, start a worker or execute source.
- Contract tests: `tests/test_tree_sitter_adapter.py`, blob `f54b974b1863babd00fe94e02d915591c45d9d7b`. They validate snapshot/receipt structure, not live parser execution or real isolation.
- Review: `docs/TREESITTER_INTEGRATION_REVIEW.md`; system workup: `docs/ORACLE_SYSTEM_WORKUP.md`.
- Worker isolation, network-disabled status and resource limits are unverified claims until a trusted supervisor validates actual process evidence and a signed receipt. Evidence remains UNKNOWN.
- No Tree-sitter package or grammar was installed or executed. Activation remains gated on exact package/artifact pinning, per-grammar license review, native build provenance, real grammar tests, fuzz/resource-exhaustion tests and human approval.

## SS footer
The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274


## Project federation — Google AI Studio application metadata
Observed through the connected browser session on 2026-11-30 UTC. These are project-level discovery references, not source-code provenance records and not authenticated app API integrations.

| Project | Application ID | Assigned role | Evidence state |
|---|---|---|---|
| lifeline | 18e67d98-3096-4f81-a634-b5f0942f63e9 | Core operator interface | L1_SOURCE |
| Remix GeminIsland | 94e27435-a47c-4e0a-8001-00e07816e5f9 | Creative world / spatial view | L1_SOURCE |
| The Living Data Dashboard | b3d64cc7-96d2-4856-aa90-0923eb40cea3 | Telemetry and data presentation | L1_SOURCE |
| Cryptic-Nexus-Axis | b7da95cb-d093-48f1-b8cb-ac8eaa16f311 | Graph, mining and computation | L1_SOURCE |
| Multiplexed Accessibility Term | 27b46e99-dd93-405e-93b2-62c316e5a61a | Accessibility and federation shell | L1_SOURCE |

The registry is implemented in src/project_federation.py. Browser-visible action histories and file inventories were inspected, but source files were not exported from Google AI Studio and no remote runtime connector has been authenticated. Capability labels are discovery metadata, not independently verified runtime claims. See docs/FEDERATED_ORACLE_INTEGRATION.md.
