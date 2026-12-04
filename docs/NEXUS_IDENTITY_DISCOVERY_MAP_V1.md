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
