# CRYPTIC Pathing & Feature Integration — Golden Atlas

**Atlas contract:** `atlas/cryptic-universal-mining-v1.json`  
**Source:** https://github.com/Azazeleous/The-Golden-Atlas-Forge/blob/enhancement/cryptic-universal-mining-atlas-v1-20261203/atlas/cryptic-universal-mining-v1.json

| Feature | Record field / operation | Path | Integration |
|---|---|---|---|
| Source provenance | `source_ref` | Atlas schema | Links source repository, branch/ref and path |
| Content identity | `payload_sha256`, `artifact_id` | same | Identifies content without collapsing events |
| Event identity | `observation_id`, `observed_at` | same | Preserves each observation independently |
| Evidence lifecycle | `evidence_state` | same | observed/correlated/verified/rejected |
| Graph links | `parent_ids`, `related_ids` | same | Retains lineage and correlation edges |
| Domain routing | `domains` | same | Six universal mining lanes |
| Safety | `digital_asset_policy` | same | Public read-only; no keys, unlock, signing or transfers |

## Source links

- Discovery producer: https://github.com/Azazeleous/CRYPTIC/blob/enhancement/universal-mining-v1-20261203/src/mining/universal.py
- ADAM gate: https://github.com/machackabook/Project-NexusCryptic/blob/enhancement/universal-mining-adam-v1-20261203/ADAM_CORE/UNIVERSAL_MINING_INTEGRATION.md
- Sentinel receipt contract: https://github.com/machackabook/NEXUS-SENTINEL-LEDGER/blob/enhancement/universal-mining-receipts-v1-20261203/schemas/cryptic.universal-mining-receipt.v1.schema.json

## Integration status

The Atlas defines a record contract and evidence graph. It does not fabricate discoveries or claim to have ingested all six domains.