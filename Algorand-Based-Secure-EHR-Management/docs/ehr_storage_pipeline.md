# Encrypted EHR storage pipeline

## Scope

The `ehr_management/pipeline.py` service module demonstrates a hybrid architecture:

1. Generate a fresh AES-256 data-encryption key for each EHR object.
2. Encrypt the EHR bytes with AES-256-GCM using a fresh 96-bit nonce.
3. Wrap the data-encryption key with a separate 256-bit key-encryption key (KEK), using AES-256-GCM and the patient identifier as authenticated additional data.
4. Upload only the encrypted payload to IPFS.
5. Return a CID, ciphertext SHA-256, plaintext SHA-256, algorithm identifier, and base64-encoded wrapped key.
6. On retrieval, verify the ciphertext hash before unwrapping the data key and decrypting the payload.

Neither plaintext nor an unwrapped data key is sent to IPFS or Algorand. The KEK must be supplied from a protected runtime secret manager or environment variable and must never be committed to GitHub.

## Runtime key configuration

Set `EHR_KEY_ENCRYPTION_KEY` to a base64 encoding of exactly 32 cryptographically random bytes in the runtime secret store. Generate a new key with a trusted local cryptographic facility; do not use a human password, source-code constant, or public repository secret. Back up and rotate this key under a documented key-management procedure. Loss of the KEK makes stored wrapped data keys unrecoverable.

## Service API

`store_encrypted_ehr(patient_id, plaintext, ipfs, key_encryption_key)` returns metadata and a wrapped data key. Persist that metadata in the protected PostgreSQL `ehr_records` table (the current schema must be extended with a protected wrapped-key column before a complete API integration).

`retrieve_decrypted_ehr(...)` downloads ciphertext, verifies SHA-256, unwraps the data key and decrypts. It is a low-level service function, not an authorization boundary.

## Consent and authorization boundary

The service deliberately does not decide whether a caller may retrieve an EHR. The caller must authenticate the hospital, map the authenticated hospital to its Algorand wallet address, verify the patient's current unexpired on-chain consent, and only then call `retrieve_decrypted_ehr`. The current repository's Flask `/ehr/upload` and `/ehr/verify` endpoints are legacy demonstration routes and do not yet enforce this complete authorization sequence. They must not be used with real patient data.

The existing Algorand SDK helper submits a `check` application call and waits for confirmation, but the current Flask API does not yet invoke it as a retrieval gate. A production-grade gate must also handle application ID configuration, wallet identity binding, box references, transaction confirmation/rejection, expiry, revocation, and audit persistence.

## Validation

The offline tests use a fake IPFS adapter and synthetic byte strings. They verify encryption/decryption round-trip, ciphertext tamper detection, patient-bound key wrapping, and KEK length validation. These tests do not require a local IPFS node and do not demonstrate TestNet deployment, on-chain consent enforcement, database persistence, or clinical suitability.

## Research limitations

- The KEK is a single research-prototype key; production requires managed key custody, rotation, backup, access controls, and recovery testing.
- SHA-256 verifies ciphertext integrity against a trusted stored digest; it is not a digital signature.
- Patient IDs used as AEAD associated data are identifiers, not proof of identity.
- IPFS content addressing does not itself provide confidentiality; confidentiality comes from encryption before upload.
- No patient-level Kaggle data should be uploaded to a public IPFS network or committed to a public GitHub repository.
