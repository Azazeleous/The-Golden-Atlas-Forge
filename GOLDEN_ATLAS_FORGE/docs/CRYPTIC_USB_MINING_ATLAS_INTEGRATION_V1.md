# CRYPTIC USB SHA256d Mining — Golden Atlas Integration v1

Status: source-level adapter proposal; no physical hardware attestation or Bitcoin chain acceptance is implied.

## Role of Golden Atlas Forge

Golden Atlas is the governed source-discovery, normalization, decision and provenance layer. The new USB mining adapter reuses the existing crypto_commitments primitives and ProvenanceLedger rather than creating a second hash implementation or second event-history authority.

## Component ownership

- Azazeleous/CRYPTIC: USB vendor-driver boundary, mTLS LAN gateway, exact header reconstruction, local SQLite receipt chain, Cloudflare mesh agent.
- machackabook/NEXUS: fleet enrollment, job scheduling, node health and route allocation.
- machackabook/NEXUS-SENTINEL-LEDGER: portable NCBRE receipt schema and durable claim index.
- machackabook/Project-NexusCryptic: ADAM independent evidence gates and promotion policy.
- Azazeleous/The-Golden-Atlas-Forge: Atlas source registry, cryptographic receipt recomputation, canonical artifact digest and append-only evidence event.
- machackabook/android-xr-unity-package: operator visualization only.
- Cloudflare cryptic-sos-mesh: authenticated job dispatch; R2 receipt object archive; D1 searchable receipt index.

## Adapter behavior

The adapter:
1. Requires the exact cryptic.usb-sha256d-receipt.v1 schema.
2. Reconstructs the 80-byte header and confirms the uint32 little-endian nonce matches the assigned nonce range.
3. Recomputes SHA256(SHA256(header)) using Golden Atlas's existing double_sha256 primitive.
4. Independently checks display-order hash, little-endian PoW integer, share target, network target, status, and verification booleans.
5. Checks local ledger reference shape, but does not claim to replay or authenticate the full remote ledger chain from one receipt.
6. Appends a new Golden Atlas ProvenanceLedger event with evidence_state VERIFIED and evidence_level L1_SOURCE.
7. Explicitly retains hardware attestation as UNATTESTED or REFERENCE_PRESENT_NOT_VERIFIED.

Pool submission, pool acceptance, block consensus, network acceptance, active-chain inclusion and confirmations must arrive as separate NCBRE/node evidence events. The USB receipt adapter rejects attempts to smuggle POOL_ACCEPTED, NETWORK_ACCEPTED or CHAIN_CONFIRMED into the hardware receipt.

## Cloudflare storage and durability

The receipt object is stored under a content-addressed R2 key. D1 stores the receipt digest, job/network/adapter identity, target result, nonce window, local ledger lineage and R2 key. The current R2 bucket has no object-lock rules, so this is content-addressed storage, not WORM retention. Read-back digest verification and separately administered backups remain required.

## Evidence interpretation

A valid SHA256d recomputation proves the receipt's supplied header and nonce meet the stated target. It does not independently prove that a physical USB ASIC performed the work. Device serial, firmware, USB VID/PID, driver digest and measured telemetry remain provenance inputs; a signed hardware attestation requires a separately provisioned trust root. A network-target candidate is not a valid block or an accepted chain event.
