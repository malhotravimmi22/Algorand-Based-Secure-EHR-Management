# Stage 6 — Secure EHR access integration

## Scope and deployment order

This stage connects the patient/hospital session layer, encrypted IPFS pipeline,
PostgreSQL metadata, Algorand consent checks, and audit events. Apply
`database/migrations/002_secure_ehr_access.sql` after the base
`database/schema.sql` before enabling the integrated API.

## Account-to-wallet binding

Patient and hospital accounts require an Algorand public address. Existing
accounts are intentionally left unbound by the migration. A wallet address is
not proof of a person's identity or a hospital's accreditation: bind addresses
only after an independently verified enrollment process. Never collect or
store wallet mnemonics/private keys in account rows.

## EHR storage design

- Patient authentication is required before upload.
- Each file is encrypted with a fresh AES-256-GCM data-encryption key.
- The data key is wrapped with the runtime-only `EHR_KEY_ENCRYPTION_KEY`.
- Only ciphertext is sent to IPFS.
- PostgreSQL stores the CID, ciphertext/plaintext hashes, algorithm, patient
  reference, and wrapped data key.
- The plaintext and unwrapped data key are not stored in PostgreSQL or IPFS.

## Retrieval authorization

Hospital retrieval must require all of the following:
1. A valid, unexpired hospital bearer session.
2. A hospital account with `verification_status = 'verified'`.
3. A bound Algorand public address for both patient and hospital.
4. A successful, confirmed Algorand consent-check application call for that
   exact patient/hospital address pair.
5. Ciphertext SHA-256 verification before key unwrapping and decryption.

Any missing configuration, failed chain call, expired/revoked consent, missing
wallet binding, or hash mismatch must deny retrieval. A database consent flag
is not authoritative; the on-chain consent contract is the authorization
source. A check transaction's confirmed round and transaction ID should be
included in the access audit event.

## Existing demonstration routes

The previous `POST /ehr/upload` route returned the raw AES data key and did not
authenticate a patient. The previous `POST /ehr/verify` route retrieved data
by CID without authentication. They must not be used for patient information.
The secure workflow must replace those behaviors rather than preserve an
unauthenticated fallback.

## Remaining production requirements

This is a research prototype, not a deployable clinical system. Before real
patient data is considered, add independent wallet ownership proof (signed
challenge), trusted hospital accreditation, durable/revocable sessions,
CSRF/rate-limit controls as appropriate, TLS, key rotation and recovery,
backup/restore, privacy review, and operational monitoring. TestNet results
must not be described as mainnet deployment or clinical validation.
