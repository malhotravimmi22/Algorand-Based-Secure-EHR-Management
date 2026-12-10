"""Offline validation tests for patient-wallet-signed consent calls."""
import base64

import pytest
from algosdk import account, encoding
from algosdk.transaction import ApplicationCallTxn, OnComplete, SignedTransaction, SuggestedParams

from blockchain.algorand_app_client import submit_patient_signed_consent_transaction


class FakeAlgod:
    def __init__(self):
        self.submitted = None

    def send_raw_transaction(self, signed):
        self.submitted = signed
        return "TEST-TX-ID"


def signed_call(private_key, sender, app_id, args, include_box=True):
    params = SuggestedParams(
        fee=1000, first=1, last=100,
        gh=base64.b64encode(b"g" * 32).decode("ascii"),
        gen="testnet-v1.0", flat_fee=True,
    )
    txn = ApplicationCallTxn(
        sender=sender, sp=params, index=app_id,
        on_complete=OnComplete.NoOpOC, app_args=args,
        boxes=[(0, b"consent:" + encoding.decode_address(sender) + args[1])] if include_box else None,
    )
    signed = txn.sign(private_key)
    return encoding.msgpack_encode(signed)


def test_patient_signed_grant_is_validated_and_submitted(monkeypatch):
    patient_key, patient_address = account.generate_account()
    _, hospital_address = account.generate_account()
    expiry = 2_000_000_000
    blob = signed_call(
        patient_key, patient_address, 77,
        [b"grant", encoding.decode_address(hospital_address), expiry.to_bytes(8, "big")],
    )
    fake = FakeAlgod()
    monkeypatch.setattr(
        "blockchain.algorand_app_client.wait_for_confirmation",
        lambda client, txid, timeout: {"confirmed-round": 123},
    )
    result = submit_patient_signed_consent_transaction(
        algod_client=fake, signed_transaction_base64=blob,
        expected_app_id=77, expected_patient_address=patient_address,
        expected_hospital_address=hospital_address, expected_operation="grant",
    )
    assert fake.submitted is not None
    assert result["txid"] == "TEST-TX-ID"
    assert result["confirmed_round"] == 123


def test_consent_transaction_rejects_wrong_sender():
    patient_key, patient_address = account.generate_account()
    other_key, other_address = account.generate_account()
    _, hospital_address = account.generate_account()
    blob = signed_call(
        other_key, other_address, 77,
        [b"revoke", encoding.decode_address(hospital_address)],
    )
    with pytest.raises(ValueError, match="sender"):
        submit_patient_signed_consent_transaction(
            algod_client=FakeAlgod(), signed_transaction_base64=blob,
            expected_app_id=77, expected_patient_address=patient_address,
            expected_hospital_address=hospital_address, expected_operation="revoke",
        )


def test_consent_transaction_rejects_wrong_hospital_or_operation():
    patient_key, patient_address = account.generate_account()
    _, hospital_address = account.generate_account()
    _, other_hospital_address = account.generate_account()
    blob = signed_call(
        patient_key, patient_address, 77,
        [b"revoke", encoding.decode_address(hospital_address)],
    )
    with pytest.raises(ValueError, match="does not revoke"):
        submit_patient_signed_consent_transaction(
            algod_client=FakeAlgod(), signed_transaction_base64=blob,
            expected_app_id=77, expected_patient_address=patient_address,
            expected_hospital_address=other_hospital_address, expected_operation="revoke",
        )
    with pytest.raises(ValueError, match="does not grant"):
        submit_patient_signed_consent_transaction(
            algod_client=FakeAlgod(), signed_transaction_base64=blob,
            expected_app_id=77, expected_patient_address=patient_address,
            expected_hospital_address=hospital_address, expected_operation="grant",
        )


def test_consent_transaction_rejects_wrong_app_id():
    patient_key, patient_address = account.generate_account()
    _, hospital_address = account.generate_account()
    blob = signed_call(
        patient_key, patient_address, 77,
        [b"revoke", encoding.decode_address(hospital_address)],
    )
    with pytest.raises(ValueError, match="different consent application"):
        submit_patient_signed_consent_transaction(
            algod_client=FakeAlgod(), signed_transaction_base64=blob,
            expected_app_id=78, expected_patient_address=patient_address,
            expected_hospital_address=hospital_address, expected_operation="revoke",
        )



def test_consent_transaction_rejects_missing_box_reference():
    patient_key, patient_address = account.generate_account()
    _, hospital_address = account.generate_account()
    blob = signed_call(
        patient_key, patient_address, 77,
        [b"revoke", encoding.decode_address(hospital_address)],
        include_box=False,
    )
    with pytest.raises(ValueError, match="must reference the consent box"):
        submit_patient_signed_consent_transaction(
            algod_client=FakeAlgod(), signed_transaction_base64=blob,
            expected_app_id=77, expected_patient_address=patient_address,
            expected_hospital_address=hospital_address, expected_operation="revoke",
        )
