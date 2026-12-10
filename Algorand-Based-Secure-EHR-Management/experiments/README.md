# Performance experiments

`performance_evaluation.py` computes four metrics from measured transaction-level CSV data and generates separate PNG plots. It does not generate or fabricate benchmark observations.

## Input columns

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

## Run

```bash
python experiments/performance_evaluation.py \
  --input experiments/benchmark_measurements.csv \
  --output-dir results/performance
```

Outputs:

- `performance_summary.json`
- `throughput_vs_participants.png`
- `latency_vs_participants.png`
- `efficiency_vs_participants.png`
- `storage_growth_vs_participants.png`

Record the node version, SDK, AVM/PyTeal version, IPFS and PostgreSQL versions, hardware, network topology, transaction type, warm-up, number of repetitions, and statistical aggregation with every reported result. Clearly label simulation, local-node, and TestNet measurements.
