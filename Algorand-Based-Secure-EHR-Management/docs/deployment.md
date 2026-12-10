# Deployment and reviewer guide

## Review without installation

Reviewers do not need to install anything to inspect the project. Browse the source, SQL schema, tests, Mermaid architecture, and research documentation directly on GitHub. The repository is source-code/documentation-first; this does not mean a live blockchain/IPFS system is hosted for public access.

## Research-team execution environment

Reference environment:

- Ubuntu 22.04.2 LTS host
- Python 3.10
- Algorand node v3.16.2 (configure a local/TestNet algod endpoint)
- py-algorand-sdk 2.3.0
- TEAL v8 and PyTeal 0.23.0
- IPFS Kubo v0.18.1
- PostgreSQL 14.9
- Docker Engine 24.0.6
- Intel Xeon 8-Core CPU reference hardware

## Start supporting containers

1. Install Docker Engine 24.0.6 on the Ubuntu research host.
2. Copy `.env.example` to `.env`.
3. Replace the example PostgreSQL password with a strong local-only value. Do not commit `.env`.
4. Configure the Algorand endpoint and token for the chosen local/TestNet node. Never place a real mnemonic in Git.
5. From this directory, run:

```bash
docker compose up --build
```

The Compose file starts the Flask demonstration API, PostgreSQL 14.9, and IPFS Kubo 0.18.1. The API is bound to localhost. The PostgreSQL schema is initialized on first creation of its volume.

**Current integration limitation:** Docker Compose selects PostgreSQL for patient/hospital account persistence. Session tokens remain in memory. EHR metadata, consent events, and audit events are not yet written through the database schema. The API does not yet submit PyTeal application calls or enforce on-chain consent. Starting containers does not remove these limitations.

## Algorand node

The Compose file does not install or run an Algorand node. Configure `ALGORAND_ALGOD_ADDRESS` and `ALGORAND_ALGOD_TOKEN` for an Algorand v3.16.2 node that you provision separately. Use TestNet for controlled research demonstrations. The current helper performs a zero-value self-payment with a note; it is not an application call.

## Stop services

```bash
docker compose down
```

To remove local database and IPFS volumes as well, use `docker compose down -v`. This permanently deletes the local container volumes.

## Security

Do not expose the IPFS API or PostgreSQL port to an untrusted network. Do not upload real patient data. Use synthetic records only. The sample upload API returns an encryption key and is not a production key-management workflow.
