"""Unit tests for centralized experiment settings (no network access)."""
import pytest

from experiments.config import (
    DEFAULT_ALGOD_ADDRESS,
    DEFAULT_PARTICIPANT_COUNTS,
    load_settings,
)


def test_defaults_are_reproducible(monkeypatch):
    for name in (
        "ALGORAND_NETWORK", "ALGORAND_ALGOD_ADDRESS",
        "ALGORAND_ALGOD_TOKEN", "ALGORAND_CONSENT_APP_ID",
        "ALGORAND_EHR_REGISTRY_APP_ID", "IPFS_API_URL",
        "EHR_BENCHMARK_PARTICIPANT_COUNTS",
        "EHR_BENCHMARK_WARMUP_RUNS", "EHR_BENCHMARK_RUNS",
    ):
        monkeypatch.delenv(name, raising=False)
    settings = load_settings()
    assert settings.network == "testnet"
    assert settings.algod_address == DEFAULT_ALGOD_ADDRESS
    assert settings.participant_counts == DEFAULT_PARTICIPANT_COUNTS
    assert settings.warmup_runs == 5
    assert settings.experiment_runs == 10
    assert settings.consent_app_id is None
    assert settings.ehr_registry_app_id is None


def test_custom_workload_and_app_ids(monkeypatch):
    monkeypatch.setenv("EHR_BENCHMARK_PARTICIPANT_COUNTS", "500,1000,2000")
    monkeypatch.setenv("ALGORAND_CONSENT_APP_ID", "123")
    monkeypatch.setenv("ALGORAND_EHR_REGISTRY_APP_ID", "456")
    settings = load_settings()
    assert settings.participant_counts == (500, 1000, 2000)
    assert settings.consent_app_id == 123
    assert settings.ehr_registry_app_id == 456


def test_testnet_rejects_http_endpoint(monkeypatch):
    monkeypatch.setenv("ALGORAND_NETWORK", "testnet")
    monkeypatch.setenv("ALGORAND_ALGOD_ADDRESS", "http://localhost:4001")
    with pytest.raises(ValueError, match="HTTPS"):
        load_settings()


def test_invalid_participant_order_rejected(monkeypatch):
    monkeypatch.setenv("EHR_BENCHMARK_PARTICIPANT_COUNTS", "1000,500")
    with pytest.raises(ValueError, match="ascending"):
        load_settings()


def test_invalid_app_id_rejected(monkeypatch):
    monkeypatch.setenv("ALGORAND_CONSENT_APP_ID", "0")
    with pytest.raises(ValueError, match="positive integer"):
        load_settings()
