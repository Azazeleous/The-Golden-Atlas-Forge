[SS][TDOC-META-WRAPPER-V8-§-OMNIPKG-ADAPTER-REVIEW]
Document: GAF-OMNIPKG-001
Version: 0.1.0
Status: PROPOSED; external package adoption BLOCKED pending license/security review

# omnipkg integration assessment

## Candidate
- Repository: https://github.com/1minds3t/omnipkg
- Default branch: main
- Pinned commit: 2ec359fa5ac7e3fc0ea121e0d1abd94117417362
- Retrieved: 2026-11-29T19:14:00Z
- Repository visibility/access: public; Azazeleous connection has pull=true, push=false. This is discovery-only provenance.
- Version in pyproject.toml: 3.4.1
- README describes a Python Runtime Hypervisor for concurrent package/interpreter versions and environment transitions.

## Pinned file evidence
| Path | Blob SHA | Purpose |
|---|---|---|
| README.md | 15e3f867e8b205f0a2dfefb0be609b2c3184b23a | Product and runtime behavior claims |
| LICENSE | 555a8614b150b79de13837b0c4d6bef5ef75dd7d | Full license text inspected |
| pyproject.toml | 8bad17bd23e12b76f5b962de8a8201e2f3a396bd | Version, license metadata, dependencies and entry points |
| setup.py | af86eb04ebe9fdaa9a7c61d6c0a598b2a0766924 | Build-time C dispatcher and installation behavior |
| tests/test_dispatcher_contracts.py | 2209433d6fa60af77426d7e6eaa1529dbc0b93ca | Dispatcher contract tests |
| .github/workflows/adoption_test.yml | 75250cc7b983d4b923173e9ffce55294b817c72b | Workflow that installs and adopts interpreters |

## License and provenance finding
The LICENSE file contains GNU AGPL version 3-or-later text and identifies a proprietary licensing contact. The package metadata instead declares `AGPL-3.0-only OR LicenseRef-Proprietary`, while its classifier says AGPLv3+. These declarations are not equivalent and require rights-holder/legal clarification and SPDX normalization. The current license evidence is therefore KNOWN BUT AMBIGUOUS; source-code adoption and dependency installation are BLOCKED.

## Technical fit
Potential use is dependency/environment intelligence: package metadata inventory, interpreter compatibility evidence, dependency conflict reporting, and reproducible environment analysis. It is not a polyglot parser and should not replace Tree-sitter.

## Risks and integration boundary
- The inspected setup.py can compile a C dispatcher and overwrite generated command wrappers.
- The inspected adoption workflow explicitly installs dependencies and adopts/downloads alternate Python interpreters.
- The pyproject dependency set is broad and includes platform- and Python-version-specific branches, including legacy interpreter security exceptions.
- Runtime behavior can alter interpreter context and environment state. Golden Atlas must not invoke those mutation paths autonomously.
- Repository tests and workflows were inspected, not executed by this Oracle cycle.
- No security advisory conclusion is claimed; a current advisory and dependency audit remains open.

## Original adapter proposal
`src/omnipkg_adapter.py` defines a standard-library-only, read-only metadata boundary. It does not import omnipkg, invoke subprocesses, install packages, switch interpreters, or execute third-party code. It validates a bounded JSON snapshot, rejects mutation/execution claims, computes a deterministic SHA-256 snapshot fingerprint, and labels results PROPOSED. It also supports read-only installed-distribution metadata inventory via `importlib.metadata`.

This adapter is an original integration contract, not a claim that omnipkg currently emits this schema. A separately reviewed exporter would be required before connecting real omnipkg output.

## Additional release, provenance and security evidence (2026-11-29)
- PyPI latest inspected release is 3.4.1, published 2026-06-09. Its source distribution SHA-256 is `9b51d447078e3d547ebe340a3458dc4ed8b79b84d78fbf5a64b9320e94549245`; PyPI reports Trusted Publishing and a GitHub Actions attestation tied to publishing commit `6f80cd9febfc47aaccd59bd29ebbefad2332858a`. PyPI flags a change of provenance relative to the prior release. Current GitHub main is pinned separately at `2ec359fa5ac7e3fc0ea121e0d1abd94117417362` (2026-06-11). Do not treat the release attestation as proof that the current branch head is byte-identical to the published artifact.
- Additional pinned files: `COMMERCIAL_LICENSE.md` blob `00ea49911a334a6e4980b1abaf81bbff29710b67`; `SECURITY.md` blob `4c329875016919d5387cf4f80a84216426795552`; `requirements.txt` blob `d2b34b4e082b0773db20f4ebcfd4a39f2789b002`; `CHANGELOG.md` blob `6e291953119c89d7829484e0d2fb16ce63eb7c34`.
- `COMMERCIAL_LICENSE.md` confirms a separate commercial license path; no commercial terms or permission have been granted to this project. The source LICENSE, package SPDX expression and PyPI license metadata still need rights-holder clarification.
- `SECURITY.md` itself discloses legacy dependency exposure: aiohttp 3.8.6 on Python 3.7 has 20 unpatched CVEs, aiohttp 3.10.11 on Python 3.8 has 9 unpatched CVEs, and Authlib CVE status for Python 3.7/3.8 is unknown. Current `requirements.txt` resolves newer dependencies for the current interpreter path, but the project advertises Python 3.7–3.15 support; legacy branches remain an integration risk. A separate complete advisory scan was not completed.
- `CHANGELOG.md` describes the 3.4.1 IPC telemetry, shared-memory transport and multi-package swap changes. README documents a persistent daemon, interpreter/package switching and atomic directory swaps. These are powerful capabilities but conflict with the Forge's default no-mutation/no-execution boundary unless a separately supervised, explicitly authorized execution environment is designed.
- Updated Oracle prioritization: 64/100, HUMAN_REVIEW. The score is not an adoption decision.

## Decision
- External source-code adoption: BLOCKED.
- External package installation: BLOCKED.
- Original read-only adapter: PROPOSED for CI review.
- Human approval: NOT RECORDED.
- Next gate: rights-holder license clarification, SPDX/license compatibility review, complete dependency/advisory audit, and independent adapter tests.

## Rollback
The adapter, tests and review document are additive files under GOLDEN_ATLAS_FORGE/. If rejected, revert the single adapter commit on the review branch; do not delete or rewrite provenance records. The root source corpus is untouched.

## TDOC footer
The Architect / Nexus / Cryptic News LLC / Project: The Nexus Generation: GaiaSSoul
SERIES: The Nexus of Gaia / ID: 137451921129154222|040592|433855274
