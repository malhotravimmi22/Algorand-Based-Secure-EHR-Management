"""Algorand SDK client for the separate multi-record EHR integrity registry."""
from __future__ import annotations

import base64
import hashlib
import os
import uuid
from typing import Any

import pyteal as pt
from algosdk import account, encoding, mnemonic
from algosdk.transaction import (
    ApplicationCallTxn, ApplicationCreateTxn, OnComplete, StateSchema,
    wait_for_confirmation,
)
from algosdk.v2client import algod

from smart_contracts.ehr_registry import (
    AVM_VERSION, approval_program, clear_state_program, record_box_name,
)


def opaque_record_key(record_id: str) -> bytes:
    """Derive a non-identifying 32-byte registry key from a random record UUID."""
    try:
        parsed = uuid.UUID(str(record_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Record ID must be a UUID.") from exc
    return hashlib.sha256(parsed.bytes).digest()


class AlgorandEHRRegistryClient:
    """Explicitly invoked client; no network operations occur at import time."""

    def __init__(self, algod_address: str | None = None,
                 algod_token: str | None = None,
                 sender_mnemonic: str | None = None):
        address = algod_address or os.environ.get("ALGORAND_ALGOD_ADDRESS")
        token = algod_token if algod_token is not None else os.environ.get("ALGORAND_ALGOD_TOKEN", "")
        phrase = sender_mnemonic or os.environ.get("ALGORAND_EHR_REGISTRY_ADMIN_MNEMONIC")
        if not address:
            raise ValueError("Set ALGORAND_ALGOD_ADDRESS to an Algod endpoint.")
        if not phrase:
            raise ValueError("Set ALGORAND_EHR_REGISTRY_ADMIN_MNEMONIC for the dedicated registry admin signer.")
        self.private_key = mnemonic.to_private_key(phrase)
        self.sender = account.address_from_private_key(self.private_key)
        self.client = algod.AlgodClient(token, address)

    def _compile(self, source: str) -> bytes:
        result = self.client.compile(source)
        return base64.b64decode(result["result"])

    def deploy(self) -> dict[str, Any]:
        approval = pt.compileTeal(approval_program(), pt.Mode.Application, version=AVM_VERSION)
        clear = pt.compileTeal(clear_state_program(), pt.Mode.Application, version=AVM_VERSION)
        txn = ApplicationCreateTxn(
            sender=self.sender,
            sp=self.client.suggested_params(),
            on_complete=OnComplete.NoOpOC,
            approval_program=self._compile(approval),
            clear_program=self._compile(clear),
            global_schema=StateSchema(num_uints=0, num_byte_slices=1),
            local_schema=StateSchema(num_uints=0, num_byte_slices=0),
        )
        txid = self.client.send_transaction(txn.sign(self.private_key))
        confirmed = wait_for_confirmation(self.client, txid, 10)
        app_id = confirmed.get("application-index")
        if not app_id:
            raise RuntimeError("Registry deployment confirmed without an application ID.")
        return {"application_id": app_id, "txid": txid,
                "confirmed_round": confirmed.get("confirmed-round")}

    def _call(self, app_id: int, args: list[bytes], record_key: bytes) -> dict[str, Any]:
        if not isinstance(app_id, int) or app_id <= 0:
            raise ValueError("A positive registry application ID is required.")
        txn = ApplicationCallTxn(
            sender=self.sender,
            sp=self.client.suggested_params(),
            index=app_id,
            on_complete=OnComplete.NoOpOC,
            app_args=args,
            boxes=[(0, record_box_name(record_key))],
        )
        txid = self.client.send_transaction(txn.sign(self.private_key))
        confirmed = wait_for_confirmation(self.client, txid, 10)
        return {"txid": txid, "confirmed_round": confirmed.get("confirmed-round")}

    def register_or_update(self, app_id: int, record_id: str,
                           digest_hex: str, cid: str) -> dict[str, Any]:
        if not isinstance(digest_hex, str) or len(digest_hex) != 64:
            raise ValueError("SHA-256 digest must be exactly 64 hexadecimal characters.")
        try:
            digest = bytes.fromhex(digest_hex)
        except ValueError as exc:
            raise ValueError("SHA-256 digest must be hexadecimal.") from exc
        cid_bytes = cid.encode("utf-8") if isinstance(cid, str) else b""
        if not 1 <= len(cid_bytes) <= 96:
            raise ValueError("IPFS CID must encode to 1–96 UTF-8 bytes.")
        key = opaque_record_key(record_id)
        result = self._call(app_id, [b"set", key, digest, cid_bytes], key)
        return {**result, "record_key_sha256": key.hex(), "operation": "set"}

    def verify(self, app_id: int, record_id: str,
               expected_digest_hex: str, expected_cid: str) -> dict[str, Any]:
        if not isinstance(expected_digest_hex, str) or len(expected_digest_hex) != 64:
            raise ValueError("SHA-256 digest must be exactly 64 hexadecimal characters.")
        try:
            digest = bytes.fromhex(expected_digest_hex)
        except ValueError as exc:
            raise ValueError("SHA-256 digest must be hexadecimal.") from exc
        cid_bytes = expected_cid.encode("utf-8") if isinstance(expected_cid, str) else b""
        if not 1 <= len(cid_bytes) <= 96:
            raise ValueError("IPFS CID must encode to 1–96 UTF-8 bytes.")
        key = opaque_record_key(record_id)
        result = self._call(app_id, [b"verify", key, digest, cid_bytes], key)
        return {**result, "record_key_sha256": key.hex(), "operation": "verify"}
