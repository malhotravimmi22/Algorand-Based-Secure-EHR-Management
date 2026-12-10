"""Central, non-secret configuration for reproducible EHR experiments.

All credentials remain in the local environment. This module does not connect
to Algorand, IPFS, or PostgreSQL and performs no network operations.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_PARTICIPANT_COUNTS = (
    1000, 2000, 3000, 4000, 5000, 6000,
    7000, 8000, 9000, 10000, 11000, 12000,
)
DEFAULT_ALGOD_ADDRESS = "https://testnet-api.4160.nodely.dev"


def _positive_int(name: str, default: int) -> int:
    raw = os.getenv(name, str(default)).strip()
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a positive integer.") from exc
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer.")
    return value


def _participant_counts() -> tuple[int, ...]:
    raw = os.getenv("EHR_BENCHMARK_PARTICIPANT_COUNTS", "").strip()
    if not raw:
        return DEFAULT_PARTICIPANT_COUNTS
    try:
        values = tuple(int(item.strip()) for item in raw.split(",") if item.strip())
    except ValueError as exc:
        raise ValueError(
            "EHR_BENCHMARK_PARTICIPANT_COUNTS must be comma-separated positive integers."
        ) from exc
    if not values or any(value <= 0 for value in values):
        raise ValueError(
            "EHR_BENCHMARK_PARTICIPANT_COUNTS must contain positive integers."
        )
    if tuple(sorted(set(values))) != values:
        raise ValueError(
            "EHR_BENCHMARK_PARTICIPANT_COUNTS must be unique and ascending."
        )
    return values


@dataclass(frozen=True)
class ExperimentSettings:
    network: str
    algod_address: str
    algod_token: str
    consent_app_id: int | None
    ehr_registry_app_id: int | None
    ipfs_api_url: str
    participant_counts: tuple[int, ...]
    warmup_runs: int
    experiment_runs: int
    encryption_algorithm: str = "AES-256-GCM"
    hash_algorithm: str = "SHA-256"


def load_settings() -> ExperimentSettings:
    """Read experiment settings from environment variables; never read secrets from files."""
    network = os.getenv("ALGORAND_NETWORK", "testnet").strip().lower()
    if network not in {"testnet", "localnet"}:
        raise ValueError("ALGORAND_NETWORK must be 'testnet' or 'localnet' for research runs.")

    algod_address = os.getenv("ALGORAND_ALGOD_ADDRESS", DEFAULT_ALGOD_ADDRESS).strip()
    if not algod_address.startswith(("https://", "http://")):
        raise ValueError("ALGORAND_ALGOD_ADDRESS must be an HTTP(S) URL.")
    if network == "testnet" and not algod_address.startswith("https://"):
        raise ValueError("Use an HTTPS Algod endpoint for TestNet.")

    def optional_app_id(name: str) -> int | None:
        raw = os.getenv(name, "").strip()
        if not raw:
            return None
        try:
            value = int(raw)
        except ValueError as exc:
            raise ValueError(f"{name} must be a positive integer when set.") from exc
        if value <= 0:
            raise ValueError(f"{name} must be a positive integer when set.")
        return value

    return ExperimentSettings(
        network=network,
        algod_address=algod_address,
        algod_token=os.getenv("ALGORAND_ALGOD_TOKEN", ""),
        consent_app_id=optional_app_id("ALGORAND_CONSENT_APP_ID"),
        ehr_registry_app_id=optional_app_id("ALGORAND_EHR_REGISTRY_APP_ID"),
        ipfs_api_url=os.getenv("IPFS_API_URL", "http://127.0.0.1:5001").strip(),
        participant_counts=_participant_counts(),
        warmup_runs=_positive_int("EHR_BENCHMARK_WARMUP_RUNS", 5),
        experiment_runs=_positive_int("EHR_BENCHMARK_RUNS", 10),
    )
