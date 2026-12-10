# Proposed Algorand-Based Secure EHR Architecture

## Implemented research workflow

```mermaid
flowchart TD
  P[Patient portal] --> API[Flask API]
  H[Hospital portal / HIS] --> API
  API --> AUTH[Patient / hospital session checks]
  AUTH --> DB[(PostgreSQL: accounts, EHR metadata, audit)]
  P -->|AES-256-GCM encrypted upload| API
  API --> IPFS[IPFS: ciphertext only]
  API --> REG[Algorand EHR integrity registry: digest + CID]
  REG --> API
  API --> DB
  H -->|Authenticated record request| API
  API --> HV[Verified hospital + bound wallets]
  HV --> ALG[Algorand consent application]
  ALG -->|Confirmed consent check| API
  API -->|Verify digest + CID| REG
  API --> IPFS
  IPFS -->|Ciphertext| API
  API -->|SHA-256 verify, unwrap key, decrypt| H
  VRF[HMAC validator-selection simulation] -. research only .-> EVAL[Performance evaluation]
```

## Trust boundaries and implementation status

| Component | Responsibility | Current repository status |
|---|---|---|
| Patient and hospital management | Registration, login, role sessions | Flask routes; PostgreSQL-backed account persistence when configured; bearer sessions remain process-local |
| Hospital verification | Prevent unverified hospitals from retrieving records | Retrieval checks the hospital verification status; actual accreditation must be supplied by a trusted external process |
| Wallet binding | Bind patient/hospital accounts to Algorand addresses | Authenticated challenge-response verifies key control; this does not establish legal identity or accreditation |
| Consent | Grant, revoke, and check patient-to-hospital access | PyTeal box contract, patient-signed grant/revoke submission API, and confirmed on-chain check in retrieval path |
| Encryption | Protect EHR file bytes and data keys | AES-256-GCM per-record DEK; DEK wrapped by runtime KEK |
| IPFS | Store and retrieve encrypted EHR bytes | Kubo HTTP client; API uploads ciphertext and retrieves it for integrity verification/decryption; node must be provisioned separately |
| Algorand consent | Enforce patient-to-hospital access | Consent application integrated with grant/revoke/check workflow |
| Algorand EHR registry | Anchor and verify per-record digest + CID | Flask upload registers the anchor before database publication; retrieval verifies both fields before IPFS decryption; TestNet validation pending |
| PostgreSQL | Persist account references, EHR metadata, wrapped DEKs, and audit events | Secure API routes require PostgreSQL mode and migrations 002/003 |
| PostgreSQL | Persist account references, EHR metadata, wrapped DEKs, and audit events | Secure API routes require PostgreSQL mode and migration `002_secure_ehr_access.sql` |
| Validator selection | Evaluate stake-weighted selection concepts | HMAC-based simulation only; not Algorand native VRF and does not modify P-PoS |
| Performance evaluation | Calculate metrics from measured transaction logs | Scripts consume supplied measurements; results must be collected and reported with environment details |

## Data placement

- EHR plaintext: encrypted by the application before IPFS upload; returned only after hospital authorization, consent verification, integrity checking, and decryption.
- EHR ciphertext: stored off-chain in IPFS.
- CID, ciphertext/plaintext digests, wrapped DEK, and record metadata: stored in PostgreSQL.
- Consent state: stored in Algorand application boxes for the patient/hospital wallet pair.
- Audit events and transaction references: stored in PostgreSQL.
- Secrets: KEK and deployer credentials remain outside GitHub, PostgreSQL, Algorand application state, and IPFS.

## Important implementation boundaries

The EHR integrity registry supports admin-controlled digest/CID registration and public exact-pair verification using per-record boxes. Flask upload anchors ciphertext metadata before making a PostgreSQL record available; retrieval checks the registry pair, patient-hospital consent, and IPFS ciphertext hash before decryption. Store only opaque record keys, digests, and carefully governed CIDs on-chain. Live TestNet execution remains pending.

The wallet challenge proves control of a private key, not the real-world identity of a patient or the legal accreditation of a hospital. Hospital verification evidence fields are introduced by migration 003, but the authoritative institutional review and protected administrative approval workflow must still be implemented before clinical use.

## Deployment and validation limits

The automated CI suite uses synthetic data, PostgreSQL, and offline/fake external-service adapters. It does not prove live Algorand TestNet deployment, live IPFS operation, clinical suitability, or production security. Follow `testnet_deployment.md` for researcher-operated TestNet validation. Use synthetic records only.
