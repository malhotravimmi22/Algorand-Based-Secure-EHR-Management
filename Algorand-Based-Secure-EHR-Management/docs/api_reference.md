# Secure EHR Demonstration API Reference

The Flask application is in `backend/app.py`. These endpoints are for synthetic-data research demonstrations. Secure EHR routes require `EHR_STORAGE_BACKEND=postgres`, the Stage 6 migration, configured IPFS and Algorand endpoints, and the runtime KEK.

## Main endpoints

| Method | Endpoint | Purpose / access |
|---|---|---|
| GET | `/health` | API liveness only; does not test external dependencies |
| POST | `/patients/register`, `/patients/login` | Patient account registration and login |
| GET / POST | `/patients/session`, `/patients/logout` | Patient session validation / logout |
| POST | `/hospitals/register`, `/hospitals/login` | Hospital registration and verified-hospital login |
| GET / POST | `/hospitals/session`, `/hospitals/logout` | Hospital session validation / logout |
| POST | `/wallet/challenge` | Authenticated patient or hospital requests a wallet challenge |
| POST | `/wallet/verify` | Verify signed challenge and bind wallet address |
| POST | `/consent/transactions` | Patient submits a locally signed grant/revoke app call |
| POST | `/ehr/records` | Authenticated patient encrypts and uploads an EHR file |
| GET | `/ehr/records/<record_id>` | Verified hospital retrieves a record only after on-chain consent and integrity checks |
| POST | `/ehr/upload` | Disabled legacy endpoint; returns HTTP 410 |
| POST | `/ehr/verify` | Disabled legacy endpoint; returns HTTP 410 |

## Secure workflow outline

1. Register and authenticate the patient and hospital accounts.
2. Verify hospital accreditation through the institution's trusted process; the prototype's status field alone is not an accreditation service.
3. Bind each account to an Algorand address using `/wallet/challenge` and `/wallet/verify`. The wallet signs the challenge locally; never send a mnemonic or private key to the API.
4. Patient uploads a file to `POST /ehr/records` as multipart field `file`. The API encrypts it using AES-256-GCM, wraps the per-record DEK with `EHR_KEY_ENCRYPTION_KEY`, uploads ciphertext to IPFS, and stores metadata in PostgreSQL.
5. Patient creates a grant/revoke application call locally and signs it with their wallet. Submit the base64-encoded signed transaction to `POST /consent/transactions` with `operation` and `hospital_id`.
6. A verified hospital requests `GET /ehr/records/<record_id>`. The API checks the hospital session, wallet bindings, on-chain consent, ciphertext digest, and decryption before returning the file.

## Configuration prerequisites

- `EHR_STORAGE_BACKEND=postgres`
- Apply `database/migrations/002_secure_ehr_access.sql` after the base schema.
- `IPFS_API_URL` points to the intended IPFS Kubo API.
- `EHR_KEY_ENCRYPTION_KEY` is a protected base64-encoded 32-byte key.
- `ALGORAND_NETWORK=testnet`, `ALGORAND_ALGOD_ADDRESS`, `ALGORAND_ALGOD_TOKEN`, and `ALGORAND_CONSENT_APP_ID` are configured for the research TestNet environment.

## Security and research limitations

- Bearer sessions are process-local and lost on restart; use durable, revocable session management for multi-instance or production deployment.
- Wallet proof establishes control of an address only. It does not establish patient identity or hospital accreditation.
- Hospital accreditation and account verification require a trusted external institutional process.
- Consent grant/revoke transactions must be signed by the patient's own wallet. The backend validates and submits the signed transaction; it must not impersonate the patient.
- The current contract manages consent state; EHR CIDs and SHA-256 digests are not yet anchored on-chain.
- The `/health` endpoint is a liveness check, not a readiness check for PostgreSQL, IPFS, or Algorand.
- CI uses synthetic data and offline/fake external-service adapters. It does not constitute live TestNet or production validation.
- Do not use real patient information until independent security, privacy, legal, institutional, and clinical reviews are complete.
