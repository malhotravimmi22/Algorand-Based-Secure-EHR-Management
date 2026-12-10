"""Algorand SDK wrapper for deploying and calling the patient-consent app.

No network action occurs on import. Deployment requires an explicitly supplied
Algod endpoint and dedicated TestNet signer mnemonic at runtime.
"""
from __future__ import annotations

import os
from typing import Any

import pyteal as pt
from algosdk import account, encoding, mnemonic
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
    """Return the fixed 72-byte box key for a patient/hospital wallet pair."""
    return (
        CONSENT_PREFIX
        + encoding.decode_address(patient_address)
        + encoding.decode_address(hospital_address)
    )


class AlgorandConsentClient:
    """TestNet-oriented client. It never deploys or submits without an explicit call."""

    def __init__(
        self,
        algod_address: str | None = None,
        algod_token: str | None = None,
        sender_mnemonic: str | None = None,
    ):
        address = algod_address or os.environ.get("ALGORAND_ALGOD_ADDRESS")
        token = algod_token if algod_token is not None else os.environ.get("ALGORAND_ALGOD_TOKEN", "")
        phrase = sender_mnemonic or os.environ.get("ALGORAND_SENDER_MNEMONIC")
        if not address:
            raise ValueError("Set ALGORAND_ALGOD_ADDRESS to an Algod endpoint.")
        if not phrase:
            raise ValueError("Set ALGORAND_SENDER_MNEMONIC for a dedicated TestNet signer.")
        self.private_key = mnemonic.to_private_key(phrase)
        self.sender = account.address_from_private_key(self.private_key)
        self.client = algod.AlgodClient(token, address)

    def _compile(self, teal_source: str) -> bytes:
        import base64

        result = self.client.compile(teal_source)
        return base64.b64decode(result["result"])

    def deploy(self) -> dict[str, Any]:
        """Deploy the app. Fund its application account for box MBR before grant calls."""
        approval_teal = pt.compileTeal(
            approval_program(), pt.Mode.Application, version=AVM_VERSION
        )
        clear_teal = pt.compileTeal(
            clear_state_program(), pt.Mode.Application, version=AVM_VERSION
        )
        params = self.client.suggested_params()
        txn = ApplicationCreateTxn(
            sender=self.sender,
            sp=params,
            on_complete=OnComplete.NoOpOC,
            approval_program=self._compile(approval_teal),
            clear_program=self._compile(clear_teal),
            global_schema=StateSchema(num_uints=0, num_byte_slices=0),
            local_schema=StateSchema(num_uints=0, num_byte_slices=0),
        )
        txid = self.client.send_transaction(txn.sign(self.private_key))
        confirmed = wait_for_confirmation(self.client, txid, 10)
        app_id = confirmed.get("application-index")
        if not app_id:
            raise RuntimeError("Application creation confirmed without an application ID.")
        return {
            "application_id": app_id,
            "txid": txid,
            "confirmed_round": confirmed.get("confirmed-round"),
        }

    def _call(self, app_id: int, args: list[bytes], box_name: bytes) -> dict[str, Any]:
        if not isinstance(app_id, int) or app_id <= 0:
            raise ValueError("A positive deployed application ID is required.")
        txn = ApplicationCallTxn(
            sender=self.sender,
            sp=self.client.suggested_params(),
            index=app_id,
            on_complete=OnComplete.NoOpOC,
            app_args=args,
            boxes=[(0, box_name)],
        )
        txid = self.client.send_transaction(txn.sign(self.private_key))
        confirmed = wait_for_confirmation(self.client, txid, 10)
        return {"txid": txid, "confirmed_round": confirmed.get("confirmed-round")}

    def grant(
        self, app_id: int, hospital_address: str, expiry_unix_seconds: int
    ) -> dict[str, Any]:
        if not isinstance(expiry_unix_seconds, int) or expiry_unix_seconds <= 0:
            raise ValueError("Consent expiry must be a positive Unix timestamp.")
        box_name = consent_box_name(self.sender, hospital_address)
        args = [
            b"grant",
            encoding.decode_address(hospital_address),
            expiry_unix_seconds.to_bytes(8, "big"),
        ]
        return self._call(app_id, args, box_name)

    def revoke(self, app_id: int, hospital_address: str) -> dict[str, Any]:
        box_name = consent_box_name(self.sender, hospital_address)
        args = [b"revoke", encoding.decode_address(hospital_address)]
        return self._call(app_id, args, box_name)

    def check(
        self, app_id: int, patient_address: str, hospital_address: str
    ) -> dict[str, Any]:
        box_name = consent_box_name(patient_address, hospital_address)
        args = [
            b"check",
            encoding.decode_address(patient_address),
            encoding.decode_address(hospital_address),
        ]
        return self._call(app_id, args, box_name)
