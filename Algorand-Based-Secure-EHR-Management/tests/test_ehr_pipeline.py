"""Offline tests for encrypted EHR/IPFS pipeline; synthetic bytes only."""
import base64
import hashlib

import pytest

from ehr_management.pipeline import (
    load_key_encryption_key,
    retrieve_decrypted_ehr,
    store_encrypted_ehr,
)


class FakeIPFS:
    def __init__(self):
        self.objects = {}

    def add_bytes(self, data, filename="encrypted-ehr.bin"):
        cid = "bafytest" + hashlib.sha256(data).hexdigest()[:24]
        self.objects[cid] = data
        return cid

    def get_bytes(self, cid):
        return self.objects[cid]


def test_store_and_retrieve_round_trip_without_exposing_data_key():
    ipfs = FakeIPFS()
    kek = b"K" * 32
    plaintext = b"SYNTHETIC EHR TEST RECORD - NOT REAL PATIENT DATA"

    metadata = store_encrypted_ehr(
        patient_id="PAT-SYNTHETIC-001",
        plaintext=plaintext,
        ipfs=ipfs,
        key_encryption_key=kek,
    )

    assert metadata["cid"] in ipfs.objects
    assert metadata["ciphertext_sha256"] == hashlib.sha256(
        ipfs.objects[metadata["cid"]]
    ).hexdigest()
    assert metadata["plaintext_sha256"] == hashlib.sha256(plaintext).hexdigest()
    assert "data_key" not in metadata
    assert "key_base64" not in metadata

    recovered = retrieve_decrypted_ehr(
        patient_id=metadata["patient_id"],
        cid=metadata["cid"],
        expected_ciphertext_sha256=metadata["ciphertext_sha256"],
        wrapped_data_key_base64=metadata["wrapped_data_key_base64"],
        ipfs=ipfs,
        key_encryption_key=kek,
    )
    assert recovered == plaintext


def test_tampered_ciphertext_is_rejected_before_decryption():
    ipfs = FakeIPFS()
    kek = b"M" * 32
    metadata = store_encrypted_ehr(
        patient_id="PAT-SYNTHETIC-002",
        plaintext=b"SYNTHETIC RECORD",
        ipfs=ipfs,
        key_encryption_key=kek,
    )
    ipfs.objects[metadata["cid"]] = b"tampered ciphertext"

    with pytest.raises(ValueError, match="integrity"):
        retrieve_decrypted_ehr(
            patient_id=metadata["patient_id"],
            cid=metadata["cid"],
            expected_ciphertext_sha256=metadata["ciphertext_sha256"],
            wrapped_data_key_base64=metadata["wrapped_data_key_base64"],
            ipfs=ipfs,
            key_encryption_key=kek,
        )


def test_wrapped_key_cannot_be_reused_for_another_patient():
    ipfs = FakeIPFS()
    kek = b"N" * 32
    metadata = store_encrypted_ehr(
        patient_id="PAT-SYNTHETIC-003",
        plaintext=b"SYNTHETIC RECORD",
        ipfs=ipfs,
        key_encryption_key=kek,
    )

    with pytest.raises(Exception):
        retrieve_decrypted_ehr(
            patient_id="PAT-SYNTHETIC-OTHER",
            cid=metadata["cid"],
            expected_ciphertext_sha256=metadata["ciphertext_sha256"],
            wrapped_data_key_base64=metadata["wrapped_data_key_base64"],
            ipfs=ipfs,
            key_encryption_key=kek,
        )


def test_key_encryption_key_requires_valid_32_byte_base64():
    assert load_key_encryption_key(base64.b64encode(b"Z" * 32).decode()) == b"Z" * 32
    with pytest.raises(ValueError):
        load_key_encryption_key("not-base64")
    with pytest.raises(ValueError):
        load_key_encryption_key(base64.b64encode(b"short").decode())
