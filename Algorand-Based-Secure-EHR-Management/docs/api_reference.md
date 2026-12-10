# Demonstration API Reference

The Flask application is in `backend/app.py`. The endpoints below are for synthetic-data demonstrations only.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | API liveness; does not check external service readiness |
| POST | `/patients/register` | Create an in-memory patient demo account |
| POST | `/patients/login` | Authenticate a patient demo account |
| GET | `/patients/session` | Validate a patient bearer session |
| POST | `/patients/logout` | Revoke a patient bearer session |
| POST | `/hospitals/register` | Create an in-memory hospital account with pending verification |
| POST | `/hospitals/login` | Authenticate a hospital only after trusted verification |
| GET | `/hospitals/session` | Validate a hospital bearer session |
| POST | `/hospitals/logout` | Revoke a hospital bearer session |
| POST | `/ehr/upload` | Encrypt uploaded bytes and send ciphertext to IPFS |
| POST | `/ehr/verify` | Fetch ciphertext by CID and compare SHA-256 |

## Example patient registration

```json
{
  "email": "synthetic-patient@example.invalid",
  "password": "Synthetic-Research-Passphrase-2026",
  "display_name": "Synthetic Test Patient"
}
```

## Example EHR verification

```json
{
  "cid": "<IPFS-CID>",
  "sha256": "<64-character-hex-digest>"
}
```

## Security limitations

- Patient and hospital accounts use PostgreSQL when `EHR_STORAGE_BACKEND=postgres`; otherwise the default in-memory demonstration store is used. Bearer sessions remain in process memory and are lost on restart.
- Hospital registration is self-declared. No government registry, license, or accreditation check is performed. The hospital login rejects accounts still marked pending.
- EHR upload and verification endpoints do not enforce patient login, hospital login, or on-chain consent. Do not use these endpoints with real patient information.
- The upload demonstration returns the AES key in its response. This is not an acceptable production key exchange or key-management design.
- Patient/hospital registration records are persisted through PostgreSQL when the PostgreSQL backend is selected. EHR record metadata, consent events, and audit events are not yet written by the Flask endpoints.
- The API's `/health` endpoint is a liveness check only, not a readiness check for PostgreSQL, IPFS, or Algorand.
