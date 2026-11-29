[SS][TDOC-META-WRAPPER-V8-§-GOLDEN-ATLAS-ORACLE-REVIEW]
Document: GAF-ORACLE-REVIEW-2026-11-28
Version: 1.2.0
Status: Evidence snapshot; draft PR review pending

# Golden Atlas Oracle review — 2026-11-28

## Canonical write target
- Identity: **Azazeleous**
- Repository: [Azazeleous/The-Golden-Atlas-Forge](https://github.com/Azazeleous/The-Golden-Atlas-Forge)
- Default branch: `main`
- Existing draft PR: [#1 — Build Golden Atlas Forge governed discovery baseline](https://github.com/Azazeleous/The-Golden-Atlas-Forge/pull/1)
- Review branch: `golden-atlas-forge/initial-integration`
- Target access: admin / maintain / push verified.
- Machackabook and Crypticmetaverse were used read-only. No new branch or PR was created.

## Oracle shortlist

| Candidate | Score | Route | Finding |
|---|---:|---|---|
| Tree-sitter | 95 | SANDBOX | MIT, parser source/test, Cargo manifest and CI path verified. Best optional parser adapter; isolate untrusted grammars. |
| GAIA Atlas planner | 86 | SANDBOX | MIT, canonical envelope and fail-closed provider dependency planner plus tests verified. |
| OPA | 83 | HUMAN_REVIEW | Apache-2.0 and compiler/test evidence verified; high unsigned-bundle advisory requires patched version and keyid verification. |
| LangGraph | 82 | HUMAN_REVIEW | MIT, state graph, checkpoint test and lock verified; multiple deserialization/auth advisories require hardening review. |
| Temporal | 79 | SANDBOX | MIT, durable execution source/test and Go manifest verified; large operational footprint and server-version advisory check remain. |
| CRYPTIC | 71 | HUMAN_REVIEW | Strong bounded-ingestion and BLAKE2b/Merkle patterns; no LICENSE file, so adoption is blocked. |
| NEXUS bridge (-z-m) | 65 | HUMAN_REVIEW | Recent Node 20 bridge, health/registry/event tests, no external runtime packages; no LICENSE file. |
| HyperPolyGlot-SOS- | 58 | HUMAN_REVIEW | Environment-aware autocomplete and tests; substantial React/Three/Vite/GenAI dependencies and no LICENSE. |
| GAIASiris | 61 | WATCH | Apache-2.0, multi-agent ARS tests/CI; latest commit 2025-06-04 and TensorFlow/Launchpad dependency cost is high. |
| Living System Runtime | 40 | HUMAN_REVIEW | Evidence-first bearer-gated API; Express 5.1 / Node 20, but no tests, workflow or LICENSE in the inspected tree. |
| OMNI-KERNEL SingularityLoop | 49 | HUMAN_REVIEW | Self-build loop and security workflow present; no LICENSE and no first-party test file verified. |

The Oracle score prioritizes research; it never grants permission. SANDBOX means isolated evaluation only, not source adoption. Every candidate remains unapproved. No third-party code was imported or executed.

## Security review
- **Tree-sitter:** no published repository advisories surfaced and no SECURITY.md was found. Issue #5888 discusses sandboxing generated parsers and is closed as wontfix; parser/grammar isolation remains important.
- **OPA:** GHSA-g2pf-6v5v-qcc8 is High; affected versions through 1.21.2, patched in 1.21.3. Require a patched release and correct bundle signature keyid.
- **LangGraph:** checkpoint deserialization advisories include CVE-2026-28277 and CVE-2026-27794. The inspected pyproject declares checkpoint >=4.3.0 and SDK >=0.4.6, above cited patch floors, but deployment serializer and auth configuration still need review.
- **Temporal:** the repository advisory page showed none, but the GitHub Advisory Database lists CVE-2026-5199 for older server versions; verify deployed version >=1.29.5 or >=1.30.3 and namespace authorization.

## Uploaded project files
- Latest paginated Files search: **104 unique refs across 2 pages**.
- Merged manifest: **148 unique records** from current and prior targeted searches.
- Access status: **8 full**, **5 partial**, **3 failed**, **132 metadata-only**.
- The user-referenced 89-file set is not confirmed as a closed subset. No claim is made that all 89 were opened.
- No content hashes were available. Fourteen possible-duplicate groups (30 records) are low-confidence filename/size flags only; no records were collapsed.
- Newly fully assessed: `living_system_preprint.tex` and `gaia_adaptive_koopman_v1.py`. `Polymorphic OS Analysis(20261028-133417).txt` remains partial (1,000 of 2,376 lines).
- Correlations use identifiers, filenames, APIs, schemas and algorithm families. Content-fingerprint matching has not been performed.

## Engineering changes
1. Strengthened `SourceProvenance.can_adopt_source()`: pinned identity, verified SPDX/full-license evidence, dependency/security/compatibility/test evidence, four explicit review flags and a complete HumanApproval record are now required.
2. Corrected the Tree-sitter fixture to use the actual parser source blob SHA, separate from the LICENSE blob SHA.
3. Split hourly Actions into a read-only validation job and a scheduled/manual discovery job with write permission only after validation succeeds.
4. Refreshed the connected-account permissions report and paginated uploaded-file manifest.
5. Added the machine-readable [cross-repository correlation report](cross-repository-correlation.json).

## Verification boundary
- Compile and unit tests are configured to run before discovery.
- PR validation run [46159249723](https://github.com/Azazeleous/The-Golden-Atlas-Forge/actions/runs/46159249723) completed **SUCCESS** on commit `8446a930a62ce7cab6ea29885f8bcd087c2a886d`. The `Compile and test` step succeeded; the scheduled discovery job was skipped as expected for a pull-request event.
- This is a PR validation receipt, not an hourly scheduled-scout execution receipt.
- No external code import, package installation, device operation, credential change, merge or deployment occurred.
- Root source corpus remains intact.

## Next highest-value candidate
Build an original Tree-sitter adapter interface behind the existing non-executing ArtifactEnvelope, with grammar provenance, parser isolation, and tests for malformed input, resource limits, and source-byte preservation. Keep it proposed until a human approves any dependency import.

## SS footer
The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274


## Public-report privacy note

Private repository identifiers and links have been redacted from this historical public report. Access counts and source-adoption restrictions remain; private repositories are not source-license evidence.
