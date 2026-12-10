# Algorand-Based Secure EHR Management

A research and demonstration repository for consent-aware Electronic Health Record (EHR) management using Algorand and encrypted off-chain storage.

**Repository purpose:** source code and documentation for academic review. Reviewers can inspect the architecture, source files, smart-contract examples, experiment scripts, tests, and configuration directly on GitHub. Running the system requires the documented research environment and external services; no local installation is required merely to review the repository.

> **Research prototype only.** This is not a certified EHR, clinical system, medical device, or production security product. Do not use real patient data. All examples and tests must use synthetic data. Obtain institutional ethics, privacy, security, and legal review before any real-world use.

> **Data protection and responsible use:** Do not use real patient data. This repository is not a certified EHR or production clinical system. See this README for implementation limitations and security boundaries.

## 1. Fixed experimental environment

The repository targets the following environment. Dependency versions must not be silently upgraded because doing so can change behavior and undermine reproducibility.

| Component | Required version / specification |
|---|---|
| Operating system | Ubuntu 22.04.2 LTS |
| Blockchain platform and node | Algorand v3.16.2 |
| Python SDK | py-algorand-sdk 2.3.0 |
| Smart-contract language / AVM target | TEAL v8 |
| Smart-contract development framework | PyTeal 0.23.0 |
| Off-chain storage | IPFS Kubo v0.18.1 |
| Database | PostgreSQL 14.9 |
| Containerization | Docker Engine 24.0.6 |
| Hardware reference | Intel Xeon 8-Core CPU |

Python package pins are in requirements.txt. Docker Engine and external node versions are infrastructure components and are documented separately from Python packages.

## 2. Research architecture

1. Patient and hospital identities are represented by application-level accounts. A research prototype account is not proof of a real person's identity or a hospital's accreditation.
2. EHR file bytes are encrypted with AES-256-GCM before off-chain storage.
3. Only encrypted file content is uploaded to IPFS. The CID and cryptographic digests are metadata references.
4. Algorand consent is enforced through a patient-consent application. A separate box-based EHR integrity registry has been added as a research extension; it is not yet wired into the Flask record workflow.
5. PyTeal examples target TEAL v8. Contract source must be compiled, tested, reviewed, and deployed separately before it is described as operational.
6. PostgreSQL is the target persistence layer for account references, EHR metadata, and application audit metadata. Never store plaintext EHR files, passwords, mnemonics, or encryption keys in the database.

## 3. Repository map

```text
Algorand-Based-Secure-EHR-Management/
├── backend/             Flask API demonstration
├── blockchain/          Algorand SDK consent-app client and validator simulation
├── database/            PostgreSQL schema and database helpers
├── encryption/          AES-GCM and SHA-256 utilities
├── experiments/         Reproducible research simulations and benchmarks
├── hospital_management/ Hospital account demonstration
├── ipfs/                IPFS client and encrypted EHR storage
├── patient_management/  Patient account and research CSV import
├── smart_contracts/     PyTeal / TEAL v8 examples
├── tests/               Automated tests using synthetic data
├── docs/                Architecture and experimental documentation
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── requirements.txt
```

Some folders and components are being progressively integrated. A file's presence does not by itself mean its workflow is deployed or production-ready. See the status and limitations in the documentation.

## 4. Dataset handling and patient privacy

The referenced Brazilian cancer-center Kaggle dataset (heg_sample_data.csv) is treated as a research dataset, not as a verified patient registry. The CSV does not provide account credentials. Its rows must not be converted into authenticated patient accounts or published as patient-level GitHub data.

Download the dataset separately from Kaggle under its applicable terms. Keep the CSV outside the public repository. Use pseudonymous row references only in controlled experiments, and consult the dataset's data dictionary and preprocessing documentation before interpreting feature values clinically.

## 5. Security boundaries

- Use AES-256-GCM for authenticated encryption of file bytes.
- Use SHA-256 for integrity digests; a digest is not encryption or access control.
- Keep encryption keys and Algorand mnemonics outside Git and outside IPFS.
- Do not place names, ABHA identifiers, diagnoses, or other personal data in public Algorand transactions.
- IPFS CIDs can be public and content may be cached or pinned by other nodes. Encryption does not conceal metadata.
- Patient/hospital registration can use PostgreSQL; bearer sessions remain in memory in this prototype and are not production session management.
- Consent smart-contract examples do not establish legal consent, identity, or hospital accreditation.
- Never commit .env, keys, tokens, patient records, generated datasets, or private credentials.

## 6. Reviewer-friendly inspection

No installation is needed to review the source code. Browse the folders and read the Markdown documentation on GitHub. The project does not claim that reviewers can execute the live Algorand/IPFS/PostgreSQL workflow without provisioning the corresponding services.

For reproducible execution by the research team, use Ubuntu 22.04.2 LTS, Python 3.10, the pinned Python requirements, Algorand v3.16.2, IPFS Kubo v0.18.1, PostgreSQL 14.9, and Docker Engine 24.0.6. Configure local endpoints and credentials using .env.example; never publish populated secrets.

## 7. Experiments and reporting

Performance metrics should be measured and reported with their workload, hardware, node configuration, software versions, warm-up policy, repetitions, and aggregation method. Distinguish clearly between local simulations, measurements from a local test environment, Algorand TestNet observations, and theoretical or illustrative values.

Do not label simulated TPS, latency, storage, or contract-efficiency values as measured network performance. Preserve raw experiment outputs and scripts so reported graphs can be reproduced.

## 8. Current implementation limitations

The current codebase includes patient-authenticated EHR upload, wrapped data-key metadata persistence, IPFS ciphertext storage, and a hospital retrieval route that requires a verified hospital session and a successful Algorand consent-check call. The legacy unauthenticated `/ehr/upload` and `/ehr/verify` routes now return HTTP 410. Stage 6 requires PostgreSQL migrations 002 and 003, verified wallet bindings for both parties, a deployed consent application, and runtime secrets. Hospital accreditation still requires an external trusted review. The API intentionally denies retrieval when these prerequisites are absent. See [Stage 6 secure EHR access](docs/stage6_secure_access.md).

The Algorand consent SDK helper can explicitly deploy and call the PyTeal application when a researcher supplies a dedicated TestNet signer and Algod endpoint. No live deployment is performed by CI or by importing the module. The validator-selection file is a reproducible HMAC-based simulation. It is not Algorand's native cryptographic VRF, does not modify Algorand P-PoS, and must be described as a simulation in publications.

## 9. License

See LICENSE.
## 10. Research-team deployment

To run the local demonstration, follow [docs/deployment.md](docs/deployment.md). In brief: copy `.env.example` to `.env`, replace the placeholder PostgreSQL password, configure an Algorand v3.16.2 endpoint if required, and run `docker compose up --build` from this project directory. The Compose stack starts the API, PostgreSQL 14.9, and IPFS Kubo v0.18.1. An Algorand node is provisioned separately.

## 11. Performance evaluation

`experiments/performance_evaluation.py` reads measured transaction-level CSV data, computes throughput, confirmation latency, success/contract execution efficiency, and storage growth per 10,000 records, and generates four plots. Start with `experiments/benchmark_measurements_template.csv` and see [experiments/README.md](experiments/README.md) for the exact input schema and formulas. The script does not invent results.

## 12. Documentation

- [Architecture and implementation status](docs/architecture.md)
- [API reference and security limitations](docs/api_reference.md)
- [Experimental environment and reproducibility](docs/experimental_environment.md)
- [Deployment and reviewer guide](docs/deployment.md)
- [PostgreSQL schema status](database/README.md)
- [Patient consent smart contract interface and SDK helper](docs/consent_contract.md)
- [Multi-record EHR integrity registry and SDK extension](docs/ehr_registry.md)
- [Hospital institutional verification workflow](docs/hospital_verification.md)
- [Multi-record EHR integrity registry extension](docs/ehr_registry.md)
- [Hospital institutional verification workflow](docs/hospital_verification.md)
- [Researcher-operated Algorand TestNet deployment guide](docs/testnet_deployment.md)
- [Encrypted EHR/IPFS storage pipeline and security boundaries](docs/ehr_storage_pipeline.md)
- [Stage 6 secure EHR access, wallet prerequisites, and API flow](docs/stage6_secure_access.md)

## 13. Data privacy and safe research use

Follow the [data privacy and safe research-use policy](docs/data_privacy.md). Keep the original clinical dataset, final Excel workbook, and private Python graph-generation code outside this public repository. Use independently generated synthetic records for public TestNet demonstrations. Publish only approved aggregate, non-sensitive results, and never commit credentials or patient-level data.
