# Experimental Environment and Reproducibility

## Fixed environment

| Component | Research configuration |
|---|---|
| Operating system | Ubuntu 22.04.2 LTS |
| Algorand node/platform | v3.16.2 |
| Python SDK | py-algorand-sdk 2.3.0 |
| TEAL target | v8 |
| PyTeal | 0.23.0 |
| IPFS Kubo | v0.18.1 |
| PostgreSQL | 14.9 |
| Docker Engine | 24.0.6 |
| Hardware | Intel Xeon 8-Core CPU |

Python dependencies are pinned in requirements.txt. Docker Compose pins the PostgreSQL and Kubo service image tags. The Dockerfile pins the Python runtime independently; Docker Engine is installed on the host and is not selected by a Dockerfile.

## Data handling

The Kaggle HEG CSV is external research input. Do not commit it or derived patient-level rows. The source's rows are not authenticated patient accounts. Use synthetic data for public tests and demonstrations.

## Measurement protocol

Every performance report should identify:

- exact software and service versions;
- hardware, node topology, network, and storage configuration;
- dataset size and workload profile;
- warm-up duration, repetitions, and aggregation (mean, median, percentiles);
- whether a result is simulated, locally measured, or observed on TestNet;
- raw output files and the script version used to produce figures.

Do not report illustrative constants or simulation output as measured Algorand network throughput, latency, or smart-contract performance.

## Scope boundaries

The current repository contains demonstration modules that are not yet an integrated production workflow. The Flask upload endpoints do not yet enforce authentication and on-chain consent. The current Algorand helper sends a zero-value self-payment with a note and does not invoke the PyTeal application. The VRF-like HMAC experiment is a simulation, not Algorand's native VRF or a modification of P-PoS.

## Reviewer access

Reviewers can read the source, documentation, SQL schema, tests, and configuration on GitHub without installing the project. Execution requires provisioning the external services and the documented research environment. Never provide reviewers with real credentials or patient-level records.
