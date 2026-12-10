"""Tests for the HMAC-based research simulation; not Algorand protocol tests."""
import pytest

from blockchain.vrf_validator import DEFAULT_VALIDATORS, run_experiment, run_vrf_like_round


def test_vrf_like_experiment_is_reproducible():
    first = run_experiment(rounds=12, committee_size=5, seed="unit-test-seed")
    second = run_experiment(rounds=12, committee_size=5, seed="unit-test-seed")
    assert first == second
    assert first["experiment"]["method"].startswith("HMAC-SHA256")
    assert "not Algorand's production VRF" in first["experiment"]["warning"]


def test_vrf_like_round_returns_all_validators():
    results = run_vrf_like_round(
        DEFAULT_VALIDATORS,
        seed="round-seed",
        secret_key=b"synthetic-only-test-key",
        committee_size=10,
    )
    assert len(results) == len(DEFAULT_VALIDATORS)
    assert {row["validator_id"] for row in results} == {
        validator.validator_id for validator in DEFAULT_VALIDATORS
    }


def test_experiment_rejects_zero_rounds():
    with pytest.raises(ValueError, match="rounds must be positive"):
        run_experiment(rounds=0)
