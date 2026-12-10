"""Offline unit tests for Algorand consent transaction preparation helpers."""
import pytest
from algosdk import account

from blockchain.algorand_app_client import AlgorandConsentClient, consent_box_name


def test_consent_box_name_is_fixed_length_and_pair_specific():
    patient_private, patient = account.generate_account()
    hospital_private, hospital = account.generate_account()
    other_private, other_hospital = account.generate_account()

    name = consent_box_name(patient, hospital)
    assert name.startswith(b"consent:")
    assert len(name) == 72
    assert name != consent_box_name(patient, other_hospital)


def test_consent_box_name_rejects_invalid_algorand_address():
    _, hospital = account.generate_account()
    with pytest.raises(Exception):
        consent_box_name("not-an-address", hospital)


def test_client_requires_algod_endpoint_and_signer(monkeypatch):
    monkeypatch.delenv("ALGORAND_ALGOD_ADDRESS", raising=False)
    monkeypatch.delenv("ALGORAND_SENDER_MNEMONIC", raising=False)

    with pytest.raises(ValueError, match="ALGORAND_ALGOD_ADDRESS"):
        AlgorandConsentClient()


def test_client_requires_signer_when_endpoint_is_present(monkeypatch):
    monkeypatch.setenv("ALGORAND_ALGOD_ADDRESS", "http://localhost:4001")
    monkeypatch.delenv("ALGORAND_SENDER_MNEMONIC", raising=False)

    with pytest.raises(ValueError, match="ALGORAND_SENDER_MNEMONIC"):
        AlgorandConsentClient()
