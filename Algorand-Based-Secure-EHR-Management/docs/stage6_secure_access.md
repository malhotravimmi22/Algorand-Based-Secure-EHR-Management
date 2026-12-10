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


## Wallet ownership challenge-response

The API now exposes two authenticated endpoints for linking an Algorand public
address without collecting a mnemonic or private key:

1. Authenticate with `POST /patients/login` or `POST /hospitals/login`.
2. Send `POST /wallet/challenge` with the Bearer token and JSON
   `{"address":"<Algorand public address>"}`.
3. Sign the exact returned `message` using the wallet's standard Algorand
   `signBytes` operation. Do not alter whitespace or line endings.
4. Send `POST /wallet/verify` with the same Bearer token and JSON
   `{"nonce":"<returned nonce>","signature_base64":"<wallet signature>"}`.
5. The server verifies the Ed25519 signature using the Algorand address and
   binds the address only if the account has no previous binding.

Challenges expire after five minutes and are single-use. A wallet already
bound to a different address cannot be silently replaced. The challenge store
is process-local; multi-instance deployments need a shared, atomic,
time-limited challenge store. This proves possession of the address key only.
It does not replace patient identity proof or hospital accreditation.

## Consent transaction signing boundary

The server-side `ALGORAND_SENDER_MNEMONIC` is a dedicated service signer for
application deployment and permissionless check calls. It must not be used to
pretend to be the patient's wallet for grant/revoke operations. In a real
wallet-integrated client, the patient must review and sign the grant/revoke
application transaction with their own wallet; the backend should submit and
validate that signed transaction and verify sender, app ID, operation, and
patient/hospital pair before recording the transaction ID. Until that
wallet-signed transaction submission path is implemented and tested, consent
grant/revoke must be performed through a controlled TestNet script using the
patient's own test account. Never place a patient mnemonic in Flask
environment variables or the public repository.


## Patient-signed consent transaction API

The patient signs the application call locally with their wallet. The API
accepts only the signed transaction; it never receives a mnemonic or private
key.

1. Obtain the patient's bound address and the hospital's bound address through
   the authenticated application workflow.
2. Construct an Algorand application-call transaction targeting
   `ALGORAND_CONSENT_APP_ID`, with `NoOp` completion and the exact contract
   arguments:
   - Grant: `[b"grant", hospital_address_bytes, expiry_uint64_big_endian]`
   - Revoke: `[b"revoke", hospital_address_bytes]`
   - Include the consent box reference:
     `b"consent:" + patient_address_bytes + hospital_address_bytes`.
3. Show the operation, hospital, and expiry to the patient and have the wallet
   sign the transaction.
4. POST to `/consent/transactions` with the patient Bearer token and JSON:
   `{"operation":"grant","hospital_id":"...","signed_transaction_base64":"..."}`
   (use `revoke` for revocation).
5. The API checks the app ID, transaction type, NoOp completion, patient sender,
   operation, hospital wallet, and grant argument shape before submitting it
   to Algod. It returns success only after confirmation and records the
   transaction ID in the audit log.

The signed transaction must be prepared with current network parameters and
the correct box reference. The Algod node remains the final signature,
validity-window, fee, and execution authority. This endpoint does not create
the patient's signature and cannot make a server-held key act as the patient.
