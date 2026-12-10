"""Offline tests for the Algorand EHR integrity registry SDK client."""
import pytest
from algosdk import account

from blockchain.ehr_registry_client import (
    AlgorandEHRRegistryClient, opaque_record_key,
)


def test_opaque_record_key_is_uuid_derived_and_32_bytes():
    import uuid
    record_id = str(uuid.uuid4())
    key = opaque_record_key(record_id)
    assert len(key) == 32
    assert key == opaque_record_key(record_id)


def test_opaque_record_key_rejects_non_uuid():
    with pytest.raises(ValueError, match="UUID"):
        opaque_record_key("patient-123")


def test_registry_client_requires_endpoint_and_signer(monkeypatch):
    monkeypatch.delenv("ALGORAND_ALGOD_ADDRESS", raising=False)
    monkeypatch.delenv("ALGORAND_EHR_REGISTRY_ADMIN_MNEMONIC", raising=False)
    with pytest.raises(ValueError, match="ALGORAND_ALGOD_ADDRESS"):
        AlgorandEHRRegistryClient()


def test_registry_client_requires_signer(monkeypatch):
    monkeypatch.setenv("ALGORAND_ALGOD_ADDRESS", "http://localhost:4001")
    monkeypatch.delenv("ALGORAND_EHR_REGISTRY_ADMIN_MNEMONIC", raising=False)
    with pytest.raises(ValueError, match="ALGORAND_EHR_REGISTRY_ADMIN_MNEMONIC"):
        AlgorandEHRRegistryClient()


def test_registry_digest_and_cid_validation(monkeypatch):
    from algosdk import mnemonic
    private, address = account.generate_account()
    phrase = mnemonic.from_private_key(private)
    monkeypatch.setenv("ALGORAND_ALGOD_ADDRESS", "http://localhost:4001")
    client = AlgorandEHRRegistryClient(sender_mnemonic=phrase)
    with pytest.raises(ValueError, match="64 hexadecimal"):
        client.register_or_update(1, "00000000-0000-0000-0000-000000000001", "bad", "bafy-test")
    with pytest.raises(ValueError, match="CID"):
        client.register_or_update(1, "00000000-0000-0000-0000-000000000001", "00" * 32, "")
    with pytest.raises(ValueError, match="CID"):
        client.verify(1, "00000000-0000-0000-0000-000000000001", "00" * 32, "")
