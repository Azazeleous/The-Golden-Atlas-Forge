# NEXUS NCBRE ↔ Golden Atlas Forge Contract v1

**Status:** additive contract; runtime adapter not yet enabled.

## Roles

Golden Atlas Forge provides governed discovery, parsing, evaluation, commitment, and approval-gated repair workspace functions. NCBRE supplies Bitcoin-specific work observations, header verification results, nonce-range evidence, and model/job provenance receipts.

## Handoff

An NCBRE result may be normalized as an Atlas artifact with:
- source repository and pinned commit;
- network and template identity;
- header digest, target, nonce interval, hashes checked;
- independent verification result;
- receipt-chain tip and schema version;
- explicit state: observed, candidate, verified, submitted, or chain-observed.

Do not collapse these states into one success flag.

## Safety boundary

Atlas discovery does not authorize execution. A candidate artifact must not be executed as code. Any repair or promotion remains subject to the Forge's review and verification gates. Mining events must never trigger shell remediation, package installation, or device mutation.

## Integration acceptance

Pin exact Forge source, inspect its license and tests, implement a read-only artifact adapter, validate canonical commitments, and retain duplicate/divergent observations. No destructive deduplication or history rewrite.
