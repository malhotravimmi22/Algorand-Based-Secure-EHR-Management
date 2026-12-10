"""Algorand SDK client for deploying and calling the patient-consent app.

This module never deploys automatically. It requires an explicitly configured
Algod endpoint and signer mnemonic at runtime. Use a dedicated TestNet account
with test funds; never commit credentials or use real patient information.
"""
from __future__ import annotations

import os
from typing import Any

from algosdk import account, mnemonic
from algosdk.transaction import (
    ApplicationCallTxn,
    ApplicationCreateTxn,
    OnComplete,
    StateSchema,
    wait_for_confirmation,
)
from algosdk.v2client import algod

from smart_contracts.patient_consent import (
    AVM_VERSION,
    approval_program,
    clear_state_program,
)


CONSENT_PREFIX = b"consent:"


def consent_box_name(patient_address: str, hospital_address: str) -> bytes:
    """Return the 72-byte box key for a patient/hospital wallet pair."""
    from algosdk.encoding import decode_address

    patient = decode_address(patient_address)
    hospital = decode_address(hospital_address)
    return CONSENT_PREFIX + patient + hospital


class AlgorandConsentClient:
    """Small TestNet-oriented wrapper for the PyTeal patient consent app."""

    def __init__(self, algod_address: str | None = None, algod_token: str | None = None,
                 sender_mnemonic: str | None = None):
        address = algod_address or os.environ.get("ALGORAND_ALGOD_ADDRESS")
        token = algod_token if algod_token is not None else os.environ.get("ALGORAND_ALGOD_TOKEN", "")
        phrase = sender_mnemonic or os.environ.get("ALGORAND_SENDER_MNEMONIC")
        if not address:
            raise ValueError("Set ALGORAND_ALGOD_ADDRESS to an Algod endpoint.")
        if not phrase:
            raise ValueError("Set ALGORAND_SENDER_MNEMONIC for the dedicated TestNet signer.")
        self.private_key = mnemonic.to_private_key(phrase)
        self.sender = account.address_from_private_key(self.private_key)
        self.client = algod.AlgodClient(token, address)

    def _compile(self, teal_source: str) -> bytes:
        compiled = self.client.compile(teal_source)
        import base64
        return base64.b64decode(compiled["result"])

    def deploy(self) -> dict[str, Any]:
        """Create the consent application; caller must fund its box MBR separately."""
        approval_teal = __import__(
            "pyteal"
        ).compileTeal(approval_program(), __import__("pyteal").Mode.Application, version=AVM_VERSION)
        clear_teal = __import__(
            "pyteal"
        ).compileTeal(clear_state_program(), __import__("pyteal").Mode.Application, version=AVM_VERSION)
        approval = self._compile(approval_teal)
        clear = self._compile(clear_teal)
        params = self.client.suggested_params()
        txn = ApplicationCreateTxn(
            sender=self.sender,
            sp=params,
            on_complete=OnComplete.NoOpOC,
            approval_program=approval,
            clear_program=clear,
            global_schema=StateSchema(num_uints=0, num_byte_slices=0),
            local_schema=StateSchema(num_uints=0, num_byte_slices=0),
        )
        txid = self.client.send_transaction(txn.sign(self.private_key))
        confirmed = wait_for_confirmation(self.client, txid, 10)
        app_id = confirmed.get("application-index")
        if not app_id:
            raise RuntimeError("Application creation confirmed without an application ID.")
        return {"application_id": app_id, "txid": txid,
                "confirmed_round": confirmed.get("confirmed-round")}

    def _call(self, app_id: int, args: list[bytes], box_name: bytes) -> dict[str, Any]:
        if not isinstance(app_id, int) or app_id <= 0:
            raise ValueError("A positive deployed application ID is required.")
        params = self.client.suggested_params()
        txn = ApplicationCallTxn(
            sender=self.sender,
            sp=params,
            index=app_id,
            on_complete=OnComplete.NoOpOC,
            app_args=args,
            boxes=[(0, box_name)],
        )
        txid = self.client.send_transaction(txn.sign(self.private_key))
        confirmed = wait_for_confirmation(self.client, txid, 10)
        return {"txid": txid, "confirmed_round": confirmed.get("confirmed-round")}

    def grant(self, app_id: int, hospital_address: str, expiry_unix_seconds: int) -> dict[str, Any]:
        if expiry_unix_seconds <= 0:
            raise ValueError("Consent expiry must be a positive Unix timestamp.")
        box_name = consent_box_name(self.sender, hospital_address)
        return self._call(app_id, [b"grant", bytes.fromhex(hospital_address.replace(" ", "")) if False else __import__("algosdk").encoding.decode_address(hospital_address),
                                   expiry_unix_seconds.to_bytes(8, "big")], box_name)

    def revoke(self, app_id: int, hospital_address: str) -> dict[str, Any]:
        from algosdk.encoding import decode_address
        box_name = consent_box_name(self.sender, hospital_address)
        return self._call(app_id, [b"revoke", decode_address(hospital_address)], box_name)

    def check(self, app_id: int, patient_address: str, hospital_address: str) -> dict[str, Any]:
        from algosdk.encoding import decode_address
        box_name = consent_box_name(patient_address, hospital_address)
        args = [b"check", decode_address(patient_address), decode_address(hospital_address)]
        return self._call(app_id, args, box_name)
