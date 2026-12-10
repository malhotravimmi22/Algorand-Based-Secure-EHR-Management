# Encrypted EHR storage pipeline

## Implemented storage workflow

The `ehr_management/pipeline.py` module and secure Flask routes implement the following research workflow:

1. Generate a fresh AES-256 data-encryption key (DEK) for each EHR object.
2. Encrypt the EHR bytes with AES-256-GCM using a fresh 96-bit nonce.
3. Wrap the DEK with a separate 256-bit key-encryption key (KEK), using AES-256-GCM and the patient identifier as authenticated additional data.
4. Upload only the encrypted payload to IPFS.
5. Store the CID, ciphertext SHA-256, plaintext SHA-256, algorithm identifier, and wrapped DEK in PostgreSQL.
6. During authorized retrieval, obtain ciphertext from IPFS, verify its SHA-256 digest, unwrap the DEK, and decrypt the payload.

Neither plaintext nor an unwrapped DEK is sent to IPFS or stored in PostgreSQL. The KEK must be supplied from a protected runtime secret store or environment variable and must never be committed to GitHub.

## Runtime key configuration

Set `EHR_KEY_ENCRYPTION_KEY` to a base64 encoding of exactly 32 cryptographically random bytes in the runtime secret store. Generate it with a trusted cryptographic facility; do not use a human password or source-code constant. Back up and rotate this key under a documented key-management procedure. Loss of the KEK makes stored wrapped data keys unrecoverable.

## IPFS responsibilities

IPFS stores encrypted file bytes and returns a content identifier (CID). The CID is a content locator, not an authorization token. The API must keep the IPFS API private to trusted services, restrict network access, monitor pinning/storage capacity, and define retention/unpinning procedures. Public IPFS availability can expose CIDs and traffic metadata; encryption protects file contents but does not conceal all metadata.

## Algorand consent boundary

The current Algorand application stores patient-to-hospital consent state. The retrieval route requires a verified hospital account, bound patient and hospital wallet addresses, and a successful confirmed consent-check application call before decrypting the EHR file.

**Current limitation:** the EHR CID and SHA-256 digest are stored in PostgreSQL; they are not currently written to Algorand by the consent contract. If on-chain record integrity anchoring is a required research contribution, add a separate record-registration/update operation that anchors a non-identifying record reference and digest, and test update/revocation semantics. Do not put names, ABHA IDs, diagnoses, or clinical content on-chain.

## Authorization boundary

The storage pipeline is not itself an authorization mechanism. The Flask retrieval route enforces the hospital session, verified-hospital status, wallet bindings, on-chain consent check, and ciphertext hash verification before decryption. Missing configuration, a failed/rejected chain call, missing wallet binding, or hash mismatch must deny retrieval; there is no database-consent fallback.

The legacy `POST /ehr/upload` and `POST /ehr/verify` routes are disabled and return HTTP 410. Use `POST /ehr/records` and `GET /ehr/records/<record_id>` for the secure synthetic-data workflow.

## Validation and limitations

Offline tests use a fake IPFS adapter and synthetic bytes. They verify encryption/decryption round-trip, ciphertext tamper detection, patient-bound key wrapping, and KEK validation. The CI integration suite exercises PostgreSQL and synthetic data but does not prove live IPFS availability, live Algorand TestNet deployment, clinical suitability, or production security.

Production requirements include managed key custody, key rotation and recovery, TLS, durable session management, access controls, backup/restore, IPFS retention governance, operational monitoring, privacy review, and independent security testing. Never upload real patient records to a public IPFS network or commit them to a public repository.
