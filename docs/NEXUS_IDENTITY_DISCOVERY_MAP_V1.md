# Identity Fabric — Discovery & Integration Map

This repository is the discovery/evaluation layer, not the credential authority.

## Research lanes
- WebAuthn/FIDO2 standards, browser support, authenticator attestation and lifecycle limits.
- Identity providers: OIDC, SCIM, provider-specific session revocation, account recovery and password APIs.
- Hardware storage: Windows TPM/CNG, Android Keystore/StrongBox, Linux/ChromeOS authenticator capabilities.
- NFC FIDO2 transport interoperability.
- BLE presence telemetry only until an independently reviewed authenticated protocol exists.
- Supply chain: SBOM, signed releases, provenance, license and maintenance review.

## Evaluation pipeline
DISCOVER -> SOURCE/PROVENANCE -> LICENSE -> SECURITY REVIEW -> API/CAPABILITY MATRIX -> SANDBOX TEST -> PROPOSAL -> HUMAN APPROVAL -> INTEGRATION RECEIPT.

Discovery does not imply approval, safety, compatibility or integration. Never execute discovered code during research. Pin reviewed versions and record source URLs, commit IDs, license, retrieval time, tests and limitations.

## Candidate integration assignments
- CRYPTIC: canonical identity policy, threat model and provider-neutral contracts.
- OMNI-KERNEL: system-level wiring and operator entry points.
- NEXUS-SENTINEL-LEDGER: append-only redacted evidence and verification receipts.
- nexus-repo-sync: allowlisted dispatch after review; never copy secrets or auto-merge.
- playwright-mcp: isolated browser tests; never use real credentials in fixtures.

## Required outputs
1. Capability matrix by provider and platform.
2. Threat model and data-flow diagram.
3. License and dependency report.
4. Reproducible sandbox test evidence.
5. Human-approved integration proposal with rollback plan.

## Five proposed builds
Identity Control Plane; Hardware Key Enrollment Station; Device Attestation & Trust Registry; Credential Exposure Sentinel; Identity Recovery & Continuity Vault.

Canonical security contract: Azazeleous/CRYPTIC, docs/NEXUS_IDENTITY_FABRIC_V1.md.

 
## PHASE X — GOD / APEX / ADAM discovery governance

This section governs all Phase X discovery and research in this repository. Discovery is strictly read-only and non-destructive. No credential, session, passkey, authenticator, recovery factor, account or device state may be rotated, revoked, deleted, disabled, enrolled or otherwise mutated.

Governance chain:
GOD active policy -> APEX VALIDATOR -> ADAM Observe -> Propose -> Validate -> Promote -> GCF finality -> HCCGN proof -> justice -> EVE independent verification/dissent -> append-only evidence.

- GOD is the governing authority. Its live policy is private; store only policy ID/version, signature reference, activation boundary and digest when independently verified. Never commit private policy contents or keys.
- APEX independently validates authority, active policy, proposer legitimacy, provenance, hashes, signatures, capabilities, security, justice, reproducibility and evidence. APEX can reject; it cannot create missing validity.
- ADAM records the proposal and gate states. Promotion requires every mandatory predicate; missing/unknown/failing checks stop promotion.
- Planning permission is not execution permission. No discovered package, repository, action, script or workflow is executed as a side effect of research.
- EVE records independent verification and dissent. Dissent is preserved and cannot be silently overridden.
- GOD policy amendments require authenticated authority, future activation, monotonic sequence and predecessor linkage; finalized commitments are immutable.

Allowed Phase X outputs: source/provenance reports, license and dependency assessments, SBOMs, threat models, compatibility matrices, isolated synthetic conformance tests, CI security proposals and signed redacted evidence. Reject live-account mutation scope. UNKNOWN is not PASS.

This is a design contract, not evidence that GOD policy was fetched or that any ADAM/APEX/GCF/HCCGN gate has passed.
