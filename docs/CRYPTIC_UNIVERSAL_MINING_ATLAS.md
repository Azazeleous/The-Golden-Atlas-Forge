# CRYPTIC Universal Discovery Atlas

The Atlas is the knowledge and evidence indexing layer for the CRYPTIC portfolio. It records source-backed discoveries and their relationships without replacing source repositories or collapsing distinct observations.

## Six discovery lanes

1. **Knowledge** — papers, documents, equations, algorithms, technical decisions.
2. **Repository** — repositories, branches, commits, source paths, dependencies, tests.
3. **Data** — structured datasets, anomalies, time series, and provenance.
4. **Digital assets** — public chain identifiers, addresses, transaction references, tokens, balances, and canonical asset identities.
5. **Computational** — solver runs, multiway branches, optimization experiments, and reproducible results.
6. **Infrastructure** — authorized node inventory, compute, storage, network and health observations.

## Atlas record

Every entry carries a source reference, retrieval/observation time, schema, content digest, evidence state, and links to parent or related observations. Duplicate content may share an artifact identity while separate observations retain separate IDs and timestamps.

## Evidence states

- `observed`: source material captured.
- `correlated`: exact identifiers matched under a declared rule.
- `verified`: independent evidence and validation receipt exist.
- `rejected`: policy or integrity validation failed; the record remains preserved.

A correlation is not proof of ownership, control, causation, or value. Inactive wallets are not assumed abandoned.

## Preservation and safety

- No source file, branch, observation, or prior receipt is deleted or overwritten.
- New synthesis creates a new Atlas artifact linked to its parents.
- Digital-asset discovery is read-only by default.
- Private keys, seed phrases, passwords, API credentials, and signing material are never ingested.
- Wallet unlocking, signing, and transfers require separate authorization and are not part of mining discovery.

## Current integration references

- Canonical engine: [Azazeleous/CRYPTIC PR #54](https://github.com/Azazeleous/CRYPTIC/pull/54).
- Riemannian field model: [Azazeleous/CRYPTIC PR #55](https://github.com/Azazeleous/CRYPTIC/pull/55).
- Dashboard: [machackabook/Cryptic PR #33](https://github.com/machackabook/Cryptic/pull/33).
- ADAM gates: [machackabook/Project-NexusCryptic PR #11](https://github.com/machackabook/Project-NexusCryptic/pull/11).
- Receipt schema: [machackabook/NEXUS-SENTINEL-LEDGER PR #3](https://github.com/machackabook/NEXUS-SENTINEL-LEDGER/pull/3).

These are review branches, not merged production state.
