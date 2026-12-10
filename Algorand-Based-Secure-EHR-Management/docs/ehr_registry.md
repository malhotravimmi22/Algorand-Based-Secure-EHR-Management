# Algorand EHR integrity registry (research extension)

## Purpose

The separate PyTeal registry in `smart_contracts/ehr_registry.py` supports multiple EHR records using application boxes. It complements, but does not replace, the patient-consent application. The consent app controls patient-to-hospital authorization; the registry anchors a record digest and IPFS CID.

## Application arguments

All calls use `NoOp` completion. Record key is an opaque 32-byte value derived by the client from a random record UUID using SHA-256. Never derive it from an ABHA identifier, email, name, or other identifying attribute.

| Operation | Arguments | Authorization |
|---|---|---|
| `set` | `b"set"`, record key (32 bytes), SHA-256 digest (32 raw bytes), CID (UTF-8, 1–96 bytes) | Application creator/admin only |
| `verify` | `b"verify"`, record key (32 bytes), expected digest (32 raw bytes) | Public read-style application call |

Box name is `b"ehr:" + record_key` (36 bytes). Box value is the 32-byte digest followed by the CID bytes. A subsequent admin `set` updates the digest and CID for that record key. The contract checks the digest; the application layer should separately compare the returned CID against its trusted PostgreSQL metadata.

## Privacy and governance

Only opaque record references, digests, and CIDs belong in this registry. Do not write patient names, ABHA IDs, diagnoses, clinical content, or personal identifiers on-chain. A CID may still reveal access patterns or metadata and must be handled as sensitive operational metadata. The registry is admin-controlled; protect the creator key, document update authorization, and define record correction/versioning and retention policies.

## Integration status and limits

This is a separately deployable research extension. It is not yet called by the Flask upload/retrieval routes and is not the same app as the consent contract. The current secure API therefore continues to use PostgreSQL as the trusted CID/digest metadata store while consent is checked on-chain. Do not claim per-record on-chain anchoring until the registry is deployed, called from the application workflow, and tested on TestNet with synthetic records.

Compilation tests are not a substitute for local-network/TestNet execution, independent smart-contract review, or production security assessment.
