# Proposed Algorand-Based Secure EHR Architecture

## Logical workflow

```mermaid
flowchart TD
  P[Patient portal] --> API[Flask application API]
  H[Hospital information system] --> API
  API --> AUTH[Identity and role checks]
  AUTH --> CONSENT[Patient consent verification]
  CONSENT --> ENC[AES-256-GCM encryption]
  ENC --> IPFS[IPFS Kubo v0.18.1: encrypted file bytes]
  ENC --> HASH[SHA-256 integrity metadata]
  HASH --> ALG[Algorand: metadata / consent event anchoring]
  API --> PG[PostgreSQL 14.9: account and record metadata]
  VRF[HMAC-based validator-selection simulation] -. research experiment only .-> EVAL[Performance and consensus evaluation]
```

## Trust boundaries and implementation status

| Component | Intended responsibility | Current repository status |
|---|---|---|
| Patient and hospital management | Demonstration account registration and authentication | Flask blueprints exist; in-memory stores only |
| Consent | Grant, revoke, and check patient-to-hospital access | PyTeal box-storage example exists; not wired into API calls |
| Encryption | Encrypt EHR bytes before external storage | AES-256-GCM helper exists |
| IPFS | Store and retrieve encrypted EHR bytes | HTTP API helper and storage workflow exist; external node required |
| Algorand | Anchor digests and consent events | Zero-value self-payment note helper exists; it is not an application call |
| PostgreSQL | Persist account and EHR metadata | Schema and connection helper exist; account modules are not yet database-backed |
| Validator selection | Compare a stake-weighted simulation | HMAC-based simulation only; not native Algorand VRF or P-PoS |
| Performance evaluation | Calculate metrics from measured transaction logs | See experiments/performance_evaluation.py; input measurements must be collected separately |

## Data placement

- EHR plaintext: remains with the authorized submitting client and is encrypted before upload.
- EHR ciphertext: stored off-chain in IPFS.
- Integrity metadata: SHA-256 digest and CID; may be anchored on Algorand.
- Application metadata: intended for PostgreSQL.
- Secrets: encryption keys and signing mnemonics remain outside the repository, blockchain, and IPFS.

## Consent-call requirements

The consent example uses Algorand application boxes. A transaction builder must include the correct application box reference(s), fund the application account for box minimum balance, encode the 32-byte Algorand addresses correctly, and use the contract's exact application arguments. The current API does not yet build or submit these calls.

## Important distinction

This diagram describes the intended research architecture. It is not evidence that every arrow is implemented or deployed. Consult the status table above and the root README before interpreting the prototype as an integrated system.
