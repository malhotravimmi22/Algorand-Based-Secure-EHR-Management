# Performance experiments

This directory separates **experiment settings**, **raw observations**, and **metric analysis**. Settings are not benchmark results.

## Central configuration

`config.py` reads the following environment variables and performs validation without making network calls:

- `ALGORAND_NETWORK`: `testnet` or `localnet` (default: `testnet`).
- `ALGORAND_ALGOD_ADDRESS`, `ALGORAND_ALGOD_TOKEN`: Algod endpoint credentials.
- `ALGORAND_CONSENT_APP_ID`, `ALGORAND_EHR_REGISTRY_APP_ID`: optional positive application IDs.
- `IPFS_API_URL`: local/private Kubo API endpoint.
- `EHR_BENCHMARK_PARTICIPANT_COUNTS`: ascending comma-separated workload sizes; default 1,000 through 12,000 in 1,000-record increments.
- `EHR_BENCHMARK_WARMUP_RUNS`: warm-up repetitions (default 5).
- `EHR_BENCHMARK_RUNS`: measured repetitions (default 10).

Copy `.env.example` to an untracked `.env` and edit it locally. Never commit populated credentials, mnemonics, encryption keys, or patient data. Configuration values do not deploy contracts or submit transactions.

## Input columns for metric analysis

| Column | Meaning |
|---|---|
| `participant_count` | Workload size / participants associated with the run |
| `submission_time_s` | Submission timestamp in seconds on a common monotonic clock |
| `confirmation_time_s` | Confirmation timestamp in seconds; blank if unconfirmed |
| `success` | Whether the transaction/application operation succeeded |
| `storage_bytes` | Incremental storage bytes attributable to this transaction/record; not a cumulative snapshot |

Start from `benchmark_measurements_template.csv`. Replace the template with actual collected measurements; do not commit sensitive data.

## Metric definitions

- Throughput (TPS) = submitted transactions / elapsed benchmark window, where the window runs from first submission to last observed confirmation within each participant group.
- Latency = confirmation timestamp minus submission timestamp for successful transactions. The output reports mean, median, and p95.
- Smart-contract execution efficiency = successful application executions / total application executions × 100. Only use this label if every CSV row represents an actual smart-contract application execution. Otherwise describe the output as transaction success rate.
- Storage growth = sum of incremental storage bytes / submitted records × 10,000, converted to MiB.

## Analyze measured data

```bash
python experiments/performance_evaluation.py \
  --input experiments/benchmark_measurements.csv \
  --output-dir results/performance
```

Outputs include a JSON summary and four separate PNG plots. The analyzer does not create observations.

## Research protocol

Record software versions, hardware, node topology, transaction type, warm-up policy, repetitions, raw logs, and whether each observation came from a simulation, local node, or TestNet. TestNet measurements are provider- and network-dependent and must not be presented as deterministic platform capacity or MainNet performance.
