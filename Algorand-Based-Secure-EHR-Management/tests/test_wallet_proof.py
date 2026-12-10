"""Offline wallet ownership proof tests using generated test keys only."""
import base64
import pytest
from algosdk import account, util

from blockchain.wallet_proof import (
    create_wallet_challenge,
    verify_wallet_challenge,
)


def test_wallet_challenge_verifies_and_is_single_use():
    private_key, address = account.generate_account()
    challenge = create_wallet_challenge("PATIENT", "PAT-TEST-001", address)
    signature = util.sign_bytes(challenge["message"].encode("utf-8"), private_key)
    assert verify_wallet_challenge(
        actor_type="PATIENT", actor_id="PAT-TEST-001",
        nonce=challenge["nonce"], signature_base64=signature,
    ) == address
    with pytest.raises(ValueError):
        verify_wallet_challenge(
            actor_type="PATIENT", actor_id="PAT-TEST-001",
            nonce=challenge["nonce"], signature_base64=signature,
        )


def test_wallet_challenge_cannot_be_used_for_another_account():
    _, address = account.generate_account()
    challenge = create_wallet_challenge("PATIENT", "PAT-TEST-002", address)
    with pytest.raises(ValueError):
        verify_wallet_challenge(
            actor_type="PATIENT", actor_id="PAT-OTHER",
            nonce=challenge["nonce"], signature_base64=base64.b64encode(b"x").decode(),
        )


def test_wallet_challenge_rejects_wrong_signature():
    _, address = account.generate_account()
    challenge = create_wallet_challenge("HOSPITAL", "HOSP-TEST-001", address)
    with pytest.raises(ValueError):
        verify_wallet_challenge(
            actor_type="HOSPITAL", actor_id="HOSP-TEST-001",
            nonce=challenge["nonce"], signature_base64=base64.b64encode(b"x" * 64).decode(),
        )
