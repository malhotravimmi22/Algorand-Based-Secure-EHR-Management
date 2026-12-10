# Patient consent smart contract (PyTeal / TEAL v8)

## Purpose

The consent example in `smart_contracts/patient_consent.py` models patient-controlled permission for a hospital wallet to access an off-chain EHR reference. It stores a consent expiry timestamp in an Algorand application box; it does not store patient records, identity attributes, or clinical data on-chain.

## Application-call interface

All addresses are raw 32-byte Algorand public keys.

| Operation | Application arguments | Sender / authorization |
|---|---|---|
| Grant | `grant`, hospital address (32 bytes), expiry Unix timestamp (8-byte big-endian unsigned integer) | Patient wallet is the transaction sender |
| Revoke | `revoke`, hospital address (32 bytes) | Patient wallet is the transaction sender |
| Check | `check`, patient address (32 bytes), hospital address (32 bytes) | Public read-style application call; approval indicates an unexpired box exists |

The box key is `consent:` + patient address + hospital address (72 bytes). The value is an 8-byte expiry timestamp. A grant may update an existing box or create a new one. A revoke deletes the caller's patient/hospital box. A check approves only if the box exists and its expiry is later than the block timestamp.

## Minimum-balance and fee considerations

The documented box minimum-balance contribution is approximately:

`2,500 + 400 × (72 + 8) = 34,500 microAlgos`

This is the box's minimum-balance contribution only. It excludes the application's other minimum-balance requirements and transaction fees. The current contract does not bundle an application-account funding payment with a grant call. The caller and deployment workflow must ensure the application account can create the box and pay the required fees.

## Compilation and automated checks

The source targets AVM v8 and PyTeal 0.23.0. GitHub Actions compiles the approval and clear-state programs and checks that the generated TEAL contains the box operations used by this design.

These are compilation and structural checks. They do not prove runtime correctness, deploy the application, submit transactions, or measure Algorand network performance.

## Security and research limitations

- The contract binds consent to Algorand wallet addresses, not verified patient identities or accredited hospitals.
- The contract does not itself retrieve IPFS content or enforce authorization in the Flask EHR upload/retrieval endpoints.
- A public check call reveals whether a wallet-pair consent box exists and whether it is unexpired.
- No personal identifiers, ABHA identifiers, diagnoses, EHR files, mnemonics, or private keys should be written to application arguments or public chain state.
- The application creator and deployment process must be reviewed; the example is not a complete production consent lifecycle.
- Expiry is evaluated using the latest block timestamp, not a trusted off-chain wall clock.
- The example must be deployed and exercised on an Algorand local network or TestNet before any claim of on-chain execution is made.

## Reproducibility

The repository's automated tests compile this contract with PyTeal 0.23.0 for TEAL v8. For manual compilation by the research team:

```bash
python smart_contracts/patient_consent.py
```

The command writes approval and clear-state TEAL source files next to the Python source. Do not commit populated secrets or patient data.
