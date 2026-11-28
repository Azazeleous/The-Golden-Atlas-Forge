[SS][TDOC-META-WRAPPER-V8-§-GOLDEN-ATLAS-SOURCES]
Document: GAF-SOURCES-001
Version: 1.1.0
Status: Cross-account snapshot 2026-11-28; inventory remains open

# Source Register

## Canonical write target
- Identity: Azazeleous
- Repository: Azazeleous/The-Golden-Atlas-Forge
- Default branch: main
- Target access: admin / maintain / push verified.
- Active review branch: golden-atlas-forge/initial-integration
- Existing pull request: [#1 — Build Golden Atlas Forge governed discovery baseline](https://github.com/Azazeleous/The-Golden-Atlas-Forge/pull/1), draft; continue this PR, do not create a duplicate.
- Root source corpus: preserved. This cycle changes only files under GOLDEN_ATLAS_FORGE/ and the existing Golden Atlas workflow.

## Connected identity and repository inventory
The account identities and affiliation-scoped listings were inspected before writes:
- Azazeleous (profile ID 263797083): 19 visible repositories; connected installations include the user account and NexusCryptic organization. Used for the canonical target and PR writes only.
- machackabook (profile ID 219579651): 100 owned repositories (page offsets 0 and 100 checked; second page returned 0), 1 collaborator repository and 11 organization-member repositories. Connected installations include the user account and NexusCryptic. Used for read-only discovery and correlation.
- crypticmetaverse (profile ID 238898575): affiliation-scoped listing surfaced 1 owned repository (crypticmetaverse/curriculum), 0 collaborator and 0 organization-member repositories. Its generic repository listing returned 0 and no app installation accounts were listed. Used read-only.
- Counts are per identity/affiliation and may overlap across accounts or roles; do not sum them as unique repositories.

Full paginated names and observed permissions: reports/github-account-inventory-2026-11-28.json.

## Uploaded project-file inventory
- Targeted Files search returned 86 unique Library records across the GAIA/NEXUS, Polyglot Quine, finite-field/cryptographic and Termux/runtime queries.
- The broader Library pagination traversed 1,312 file entries across 14 pages; 410 entries matched broad project-name keywords. The current conversation surface had 0 attached files.
- Of the 86 targeted records: 6 were fully opened and assessed, 5 partially opened, 3 read attempts failed, and 72 remain metadata-only.
- The user-referenced 89-file corpus is not yet confirmed as a closed, complete set. The current targeted search is short by 3 records; the broader Library contains many additional candidates. No claim is made that all 89 were inspected.
- Content SHA-256 values were not available in search metadata and were not computed for this pass. Exact file IDs are retained; same-name/same-size matches are only low-confidence possible duplicates and were not collapsed.

Manifest: reports/uploaded-file-manifest.json.

## Cross-repository research findings

### Highest-value verified external candidates
| Candidate | Pinned source | License evidence | Reusable pattern | Current decision |
|---|---|---|---|---|
| Tree-sitter | tree-sitter/tree-sitter, master, 6b2178659900dc1cc9ad3368ad199c0f6653413c; parser test blob b30f15e56a500fc2501e7ea5fc133c2aa33f0ffb | MIT; full LICENSE reviewed, blob 971b81f9a86c0c91827e225aeac9159a13bfd3c1 | Incremental polyglot parsing and grammar adapters | Highest-priority optional adapter; approval pending |
| OPA | open-policy-agent/opa, main, 58d46831e4c419a710ae729756e84f5a0706e1a1; compile test blob 356084334203312490a92c5aa0331b5fbcfb487d | Apache-2.0; full LICENSE reviewed, blob 8f71f43fee3f78649d238238cbde51e6d7055c82 | Policy-as-code and explicit policy evaluation | Reference/adapter candidate; approval pending |
| LangGraph | langchain-ai/langgraph, main, 3e3dbd42c5329dd404669ccd923c005c814bee3a; checkpoint test blob bf50f73e1ee9089f340ecdbf021d83db9b6b31fa | MIT; full LICENSE reviewed, blob fc0602feecdd6748623c852ab534e1ca612673c7 | Stateful graphs, checkpointing and human-in-the-loop | Pattern reference; dependency cost requires review |
| Temporal | temporalio/temporal, main, 2babb62c2c4bf358775eee17ebdeda554f0990e8; CHASM test blob b36593da1e19d5a1890bf2191b09dc9432dca33e | MIT; full LICENSE reviewed, blob 3349f76795f4409cba6ae18ea56adf9fbd8346f3 | Durable workflows and retries | Reference only for now; service/dependency cost is high |

The four repositories are active and have CI/test evidence. Their manifests and full license texts were inspected. Dependabot/security-advisory endpoints were not exposed by the connected GitHub fetch action, so advisory status remains UNKNOWN; no claim of zero advisories is made. Their repository tests were not executed in this cycle. No external dependency was installed or imported.

### GAIA/NEXUS cross-repository correlation
- NexusCryptic/Gaia-The-Nexus-Generation, main, commit 8c228de2ee458df2c7f7ac83ea1cd361944613ff: MIT license text reviewed (blob d692c1188c8925a2a50bddccead4c13f5205ccb8); Atlas envelope source macro-studio/atlas/contracts.py blob 7595d116a85ec23be971f1e7b4661197d18986ff; fail-closed dependency planner macro-studio/atlas/dependencies.py blob b4a755fda561a67d8dfe0b9e729073efcf2ede92; tests test_atlas.py blob 42acda9ef1853698598986d02a079b23dcb4ad6e and test_dependencies.py blob 65afa6abed09351d8680809a8c82e09abea04cf3. Useful pattern: validate envelopes and plan dependencies without executing providers. No source copied.
- NexusCryptic/Welcome-Sentience, main, commit c8a838...: Unlicense full text reviewed (blob fdddb29aa445bf3d6a5d843d6dd77e10a9f99657); public mesh manifest blob ad2c10167d5bae90dcfaf1f467dcad62b3aabe1b. Useful data-manifest pattern; no tests found and no code imported.
- Azazeleous/CRYPTIC, main, commit c4708f92d8aa1489e78c2e75aebb26623de1df6c: no LICENSE file/API SPDX evidence. Bounded ingestion contract blob 0fe146779f8cd044348bad55066080da78f6a681, Merkle ledger design blob f06eb651f39c77f86e418f55e0a1e57e844f0cfd, seed-ledger implementation blob 91e9810b7c27182c0c0a0b3c05d6241c26416cb7, gate tests blob a9ad2e87443eb201890179532f8bcf701326e525. Valuable patterns include absolute monotonic deadlines, bounded in-flight work, ordered journal writes, deterministic replay and explicit local-unanchored roots. Source adoption is BLOCKED by unknown license.
- machackabook/HyperPolyGlot-SOS-, main, commit b1fb100...: no LICENSE file. Autocomplete service blob 1e509e8112d6b23a50101755bcabc753592830cb, test blob 20eb8a3b52b79db4960ca5995282922edd8abf14, OmniNexus service blob bd6bfb17a686ebc0bb927ba1a19307167bb53479, package manifest blob 566ea8d866757e68f1e0c81ffa14d7d7479d324a. Useful autocomplete/registry pattern, but source adoption is BLOCKED; the pseudo-hash and auto-heal claims in the service are not treated as proof.
- machackabook/NEXUS, main, commit 28f4099b63bb3f4e49f15ef1bf1e2e681cb53a91: no LICENSE file. Existing Golden Atlas core blob 0be505e9cad912de438e8e59f8967d7bdbf017d3, tests blob 0180598ebccd02cdd6f3c2d631c09ad76f49c17a, hourly workflow blob ff2935f8aaa8a0375197e133d510c469748c5169. It has a queue/depth cap, but no proposal approval object in that snapshot; no code copied.
- Azazeleous/-z-m, main, commit 16517e4bf7ef7a574cbbd10ff5aa5ac15800b1e3: no LICENSE file. Bridge test blob 54627fb3a8de60adb0dea1d20ac4ae46cefde07d, package manifest blob 45d9f49af19ad23b00b46e21b5379c0fd65189c; source adoption BLOCKED.
- Azazeleous/OMNI-KERNEL-The-Oracle-Singularity, main, commit 7d70b6107665056851f41208610158522ef72f8d: no LICENSE file. Singularity loop blob 413b036b4ea3205464c225b98d34376e9e4277c7, security workflow blob d77fa81aaf240f462d7fe29615d2bef301071436; source adoption BLOCKED.
- machackabook/Nexus_Core, main, commit a6c793...: no LICENSE file; federation test blob ca92a2...; no source adopted.
- NexusCryptic/NEXUS_CORE, main, commit 7ed522...: no LICENSE file, stale commit and no first-party test paths observed; source adoption BLOCKED.
- NexusCryptic/NEXUS, main, commit e0bbd86ace4b13f6e3fcd11fc292927ed46af4ae: MIT license text reviewed, but only 15 tree entries and no tests/workflows; documentation/history correlation only.
- NexusCryptic/NEXUS_Protocol, main, commit 975f867da23a645714914ba4a7fb26f600ccef79: MIT license text reviewed, but only README/LICENSE and no tests/workflows; low-priority reference.
- NexusCryptic/The-Ledger, main, commit 03f66d5168ad8d9e91371161a2e489b15858f9a5: no LICENSE file; 18,245 tree entries, including vendored module-cache content; dependency/provenance hygiene requires investigation before any use.
- machackabook/continuity-ledger-cycle, main, commit 52eaaf...: no LICENSE file and no test paths observed; workflow/ledger pattern only, source adoption BLOCKED.
- machackabook/Gaia-The-Nexus-Generation, main, commit 53f2e5164cacdd487ffec99485e358ba4cd78b9d: MIT license file present, workflow files present, no tests observed; reference only.

Full commit/path/blob/dependency/test/CI evidence and provisional Oracle dimensions: reports/cross-repository-correlation.json.

## Current engineering changes
- Added EvidenceState, SourceProvenance, HumanApproval, PatchProposal and explicit proposal/approval separation.
- Added deterministic decision fingerprints and queue, cycle, duplicate and depth limits.
- Expanded Omni-Parser with bounded Python AST metadata, JavaScript/TypeScript import extraction, shell dependency hints, JSON, Markdown, HTML listener/strong-tag counts and YAML key hints.
- Added tests for queue cap, cycle detection, depth cap, deterministic scoring, proposal approval separation, provenance adoption gates and parser non-execution.
- Existing hourly workflow already runs compileall and unit tests before scouting. Its PR validation run succeeded; the scheduled hourly scout has not yet produced an execution receipt in this cycle.

## Evidence and action status
- No third-party source code imported.
- No external packages installed.
- No device operations, credential changes, merge or deployment.
- All source imports remain pending human approval.
- Root source corpus unchanged.

## SS footer
The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274
