# Algorand-Based Secure EHR Management

A research prototype for consent-aware Electronic Health Record (EHR) management using:
- Algorand TestNet for integrity anchoring and transaction audit trails
- PyTeal smart-contract starter
- AES-256-GCM encryption for EHR files
- SHA-256 content integrity verification
- IPFS for encrypted off-chain file storage
- Flask REST API
- A separate VRF-style validator-selection **simulation** for research experiments

> **Research prototype only.** Do not use real patient data or deploy for clinical use. This repository is not a certified EHR, medical device, or production security system. Obtain ethics, privacy, and security review before any real-world use.

## Architecture

1. The client submits an EHR file to the Flask API.
2. The backend encrypts the file using AES-256-GCM.
3. The encrypted bytes are uploaded to IPFS; the returned CID identifies the object.
4. SHA-256 is calculated over the encrypted bytes.
5. The CID and digest can be anchored on Algorand TestNet.
6. The original encryption key is returned once to the client in this demonstration. A real system must use a managed key service / patient-controlled key exchange and must never store keys alongside records.

Only encrypted content is stored off-chain. Do not put patient names, ABHA identifiers, diagnoses, or other personal data in public blockchain transactions.

## Repository structure

```text
blockchain/       Algorand TestNet connection and anchoring helper
smart_contracts/  PyTeal application starter
encryption/       AES-GCM and SHA-256 utilities
ipfs/             IPFS HTTP API helper
backend/          Flask REST API
experiments/      VRF-style selection simulation
tests/            Basic utility tests
.env.example      Environment configuration template
requirements.txt  Python dependencies
```

## Requirements

- Python 3.10+
- An Algorand node endpoint and token (TestNet recommended)
- IPFS Kubo node with its HTTP API enabled (local/private network recommended)

## Setup

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

Copy `.env.example` to `.env` and configure the endpoints. Never commit `.env`, mnemonics, API tokens, encryption keys, or patient files.

Run the API:

```bash
python -m backend.app
```

The API listens on `http://127.0.0.1:5000`.

## API endpoints

- `GET /health` — service status
- `POST /ehr/upload` — multipart upload with field name `file`; encrypts and stores the ciphertext in IPFS
- `POST /ehr/verify` — JSON body `{"cid":"...","sha256":"..."}`; retrieves ciphertext and verifies its digest

Example upload:

```bash
curl -X POST http://127.0.0.1:5000/ehr/upload \
  -F "file=@sample_record.txt"
```

The demo response contains the IPFS CID, SHA-256 digest, and a one-time base64 encryption key. Treat that key as a secret. The example does not implement a complete patient identity, consent, key-recovery, or role-management workflow.

## Algorand anchoring

`blockchain/algorand_client.py` contains an optional TestNet helper. Set `ALGORAND_ALGOD_ADDRESS`, `ALGORAND_ALGOD_TOKEN`, and `ALGORAND_SENDER_MNEMONIC` in `.env`. The sender account must be funded on TestNet.

The helper sends a zero-value self-payment with a compact note containing the CID and digest. This demonstrates immutable audit anchoring; it is **not** a deployed smart-contract call. Do not anchor personal information.

## Smart contract

`smart_contracts/ehr_registry.py` is a PyTeal starter illustrating application state for a record digest and CID. Compile and audit it before deployment. It is not wired into the Flask flow yet.

## Modified P-PoS / VRF research component

`experiments/vrf_selection_simulation.py` is a reproducible HMAC-based lottery simulation for comparing stake-weighted selection variants. It is **not Algorand's native VRF implementation and does not modify Algorand consensus**. Modifying the live Algorand P-PoS protocol would require protocol-level implementation, testing, and a separate network/client build.

## Security and research limitations

- AES-GCM keys are generated per upload; this demo returns the key to the uploader. Production key lifecycle and authorized sharing are not implemented.
- IPFS content may be publicly retrievable if the node/network is public. Encryption is essential; consider a private IPFS deployment.
- The demo API has no authentication, authorization, rate limiting, audit-grade identity, or consent enforcement.
- The sample contract is a teaching scaffold and needs formal review, testing, and deployment configuration.
- Performance results must be measured on a documented environment. Do not report simulated values as measured Algorand network performance.

## Suggested next research milestones

1. Add patient/provider identity and role-based authentication.
2. Implement consent grant/revoke with Algorand application calls.
3. Add secure key exchange / proxy re-encryption with a reviewed scheme.
4. Integrate FHIR resources and ABHA-compatible interfaces only after standards and policy review.
5. Benchmark throughput, confirmation latency, contract execution success, and storage growth with reproducible scripts.

## License

MIT. See `LICENSE`.
