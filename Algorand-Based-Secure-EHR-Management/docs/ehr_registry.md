# Algorand EHR integrity registry (research extension)

## Purpose

The separate PyTeal registry in `smart_contracts/ehr_registry.py` supports multiple EHR records using application boxes. It complements, but does not replace, the patient-consent application. The consent app controls patient-to-hospital authorization; the registry anchors a record digest and IPFS CID.

## Application arguments

All calls use `NoOp` completion. Record key is an opaque 32-byte value derived by the client from a random record UUID using SHA-256. Never derive it from an ABHA identifier, email, name, or other identifying attribute.

| Operation | Arguments | Authorization |
|---|---|---|
| `set` | `b"set"`, record key (32 bytes), SHA-256 digest (32 raw bytes), CID (UTF-8, 1–96 bytes) | Application creator/admin only |
| `verify` | `b"verify"`, record key (32 bytes), expected digest (32 raw bytes), expected CID (UTF-8, 1–96 bytes) | Public read-style application call |

Box name is `b"ehr:" + record_key` (36 bytes). Box value is the 32-byte digest followed by the CID bytes. A subsequent admin `set` updates the digest and CID for that record key. The contract compares the complete stored value (`digest || CID`) against the supplied digest and CID, so both fields must match the on-chain anchor.

## Privacy and governance

Only opaque record references, digests, and CIDs belong in this registry. Do not write patient names, ABHA IDs, diagnoses, clinical content, or personal identifiers on-chain. A CID may still reveal access patterns or metadata and must be handled as sensitive operational metadata. The registry is admin-controlled; protect the creator key, document update authorization, and define record correction/versioning and retention policies.

## Deployment and SDK usage

The registry SDK wrapper is `blockchain/ehr_registry_client.py`. Deploy the separate app on TestNet with:

```bash
python scripts/deploy_ehr_registry.py
```

Set the resulting `ALGORAND_EHR_REGISTRY_APP_ID` in the private runtime environment. The SDK exposes `register_or_update(app_id, record_id, digest_hex, cid)` and `verify(app_id, record_id, expected_digest_hex, expected_cid)`. Registration requires the registry creator/admin signer; verification is a public read-style application call. The application account must be funded for box storage. The API additionally retrieves the ciphertext from IPFS and checks its SHA-256 digest before decrypting.

## Integration status and limits

The Flask upload route now encrypts and pins the file, registers the ciphertext digest and CID in the EHR registry, and only then publishes the record metadata in PostgreSQL. Retrieval checks the hospital's patient consent in the consent app, verifies the exact digest+CID pair against the registry, then retrieves IPFS ciphertext and verifies its SHA-256 digest before key unwrapping and decryption. Configure `ALGORAND_EHR_REGISTRY_APP_ID` and a dedicated registry admin signer in the protected runtime environment. Because IPFS, Algorand, and PostgreSQL do not share a transaction, a failed database write after successful IPFS/Algorand operations may leave an orphaned pinned object and registry box; it does not create an active database record. Reconciliation and deletion/retention policy remain operational work. TestNet end-to-end validation with synthetic records is still required.

Compilation tests are not a substitute for local-network/TestNet execution, independent smart-contract review, or production security assessment.
