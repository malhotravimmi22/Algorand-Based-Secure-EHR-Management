"""Analyze measured EHR benchmark rows and generate four metric plots.

Input CSV columns:
  participant_count,submission_time_s,confirmation_time_s,success,storage_bytes

Each row represents one submitted EHR-related transaction. Times are seconds
on the same monotonic clock for one benchmark run. confirmation_time_s may be
blank for an unconfirmed/failed transaction. storage_bytes is the incremental
storage growth attributable to that row, not a cumulative storage snapshot.

This script does not generate benchmark measurements or claim Algorand TPS.
Feed it actual measurements and report whether they came from a simulation,
local node, or Algorand TestNet. All plots and JSON are derived from the CSV.

Run:
  python experiments/performance_evaluation.py --input experiments/benchmark_measurements.csv
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median
from typing import Any

REQUIRED_COLUMNS = {
    "participant_count",
    "submission_time_s",
    "confirmation_time_s",
    "success",
    "storage_bytes",
}


def _as_bool(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "success", "succeeded"}:
        return True
    if normalized in {"0", "false", "no", "failure", "failed"}:
        return False
    raise ValueError(f"Unrecognized success value: {value!r}")


def load_measurements(csv_path: str | Path) -> list[dict[str, Any]]:
    """Load and validate transaction-level measurements from a CSV file."""
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"Measurement CSV not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = set(reader.fieldnames or [])
        missing = sorted(REQUIRED_COLUMNS - headers)
        if missing:
            raise ValueError("Missing required CSV columns: " + ", ".join(missing))
        rows = []
        for line_number, raw in enumerate(reader, start=2):
            try:
                participants = int(raw["participant_count"])
                submitted = float(raw["submission_time_s"])
                confirmed_raw = (raw.get("confirmation_time_s") or "").strip()
                confirmed = float(confirmed_raw) if confirmed_raw else None
                storage_bytes = int(raw["storage_bytes"])
                succeeded = _as_bool(raw["success"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid measurement at CSV line {line_number}: {exc}") from exc
            if participants <= 0 or storage_bytes < 0:
                raise ValueError(f"Non-positive participant count or negative storage at line {line_number}")
            if confirmed is not None and confirmed < submitted:
                raise ValueError(f"Confirmation precedes submission at CSV line {line_number}")
            if succeeded and confirmed is None:
                raise ValueError(f"Successful transaction has no confirmation time at line {line_number}")
            rows.append({
                "participant_count": participants,
                "submission_time_s": submitted,
                "confirmation_time_s": confirmed,
                "success": succeeded,
                "storage_bytes": storage_bytes,
            })
    if not rows:
        raise ValueError("Measurement CSV contains no transaction rows.")
    return rows


def calculate_metrics(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Calculate throughput, latency, success efficiency, and storage growth.

    Throughput uses submitted transaction count divided by the elapsed
    benchmark window (first submission to last observed confirmation).
    Latency uses successful transactions only. Storage is summed incremental
    bytes normalized to MiB per 10,000 submitted records.
    """
    grouped: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[int(row["participant_count"])].append(row)

    output = []
    for participants in sorted(grouped):
        batch = grouped[participants]
        submissions = [float(row["submission_time_s"]) for row in batch]
        confirmations = [
            float(row["confirmation_time_s"])
            for row in batch if row["confirmation_time_s"] is not None
        ]
        if not confirmations:
            raise ValueError(f"No confirmed transactions for participant_count={participants}")
        elapsed = max(confirmations) - min(submissions)
        if elapsed <= 0:
            raise ValueError(f"Non-positive measurement window for participant_count={participants}")
        successful = [row for row in batch if row["success"]]
        latencies = [
            float(row["confirmation_time_s"]) - float(row["submission_time_s"])
            for row in successful
        ]
        if not latencies:
            raise ValueError(f"No successful transactions for participant_count={participants}")
        total_storage_bytes = sum(int(row["storage_bytes"]) for row in batch)
        output.append({
            "participant_count": participants,
            "transaction_count": len(batch),
            "successful_transactions": len(successful),
            "throughput_tps": round(len(batch) / elapsed, 6),
            "latency_mean_s": round(sum(latencies) / len(latencies), 6),
            "latency_median_s": round(median(latencies), 6),
            "latency_p95_s": round(sorted(latencies)[max(0, int(0.95 * len(latencies) + 0.999999) - 1)], 6),
            "smart_contract_efficiency_percent": round(100 * len(successful) / len(batch), 4),
            "storage_growth_mib_per_10000_records": round(
                total_storage_bytes / len(batch) * 10000 / (1024 * 1024), 6
            ),
            "measurement_window_s": round(elapsed, 6),
            "storage_bytes_total": total_storage_bytes,
        })
    return output


def write_plots(metrics: list[dict[str, Any]], output_dir: str | Path) -> list[str]:
    """Write four separate PNG plots; matplotlib is imported only when needed."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    x = [row["participant_count"] for row in metrics]
    charts = [
        ("throughput_tps", "Throughput vs Participants", "Throughput (transactions/second)", "throughput_vs_participants.png"),
        ("latency_median_s", "Median Latency vs Participants", "Median confirmation latency (seconds)", "latency_vs_participants.png"),
        ("smart_contract_efficiency_percent", "Successful Execution Efficiency vs Participants", "Successful transactions (%)", "efficiency_vs_participants.png"),
        ("storage_growth_mib_per_10000_records", "Storage Growth vs Participants", "Storage growth (MiB per 10,000 records)", "storage_growth_vs_participants.png"),
    ]
    created = []
    for key, title, ylabel, filename in charts:
        figure, axis = plt.subplots()
        axis.plot(x, [row[key] for row in metrics], marker="o")
        axis.set_title(title)
        axis.set_xlabel("Participant count")
        axis.set_ylabel(ylabel)
        axis.grid(True, alpha=0.3)
        figure.tight_layout()
        path = destination / filename
        figure.savefig(path, dpi=160)
        plt.close(figure)
        created.append(str(path))
    return created


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze measured EHR benchmark CSV data.")
    parser.add_argument("--input", required=True, help="Transaction-level benchmark CSV")
    parser.add_argument("--output-dir", default="results/performance", help="Output directory for JSON and plots")
    args = parser.parse_args()
    rows = load_measurements(args.input)
    metrics = calculate_metrics(rows)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_path = output_dir / "performance_summary.json"
    summary_path.write_text(json.dumps({
        "source_csv": str(args.input),
        "measurement_rows": len(rows),
        "interpretation": "Computed from supplied measurements; not generated or inferred by this script.",
        "metrics_by_participant_count": metrics,
    }, indent=2), encoding="utf-8")
    plots = write_plots(metrics, output_dir)
    print(json.dumps({"summary": str(summary_path), "plots": plots}, indent=2))


if __name__ == "__main__":
    main()
