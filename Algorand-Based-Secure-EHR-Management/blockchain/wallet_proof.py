"""Challenge-response proof that a user controls an Algorand address.

This proves control of the private key for a public address at verification time.
It does not prove civil identity, patient status, or hospital accreditation.
Challenges are process-local and suitable only for this single-process prototype.
"""
from __future__ import annotations

import base64
import secrets
import time
from typing import Dict

from algosdk import encoding
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

_CHALLENGES: Dict[str, dict] = {}
CHALLENGE_TTL_SECONDS = 300


def create_wallet_challenge(actor_type: str, actor_id: str, address: str) -> dict:
    if actor_type not in {"PATIENT", "HOSPITAL"} or not actor_id:
        raise ValueError("A valid authenticated account is required.")
    try:
        public_key = encoding.decode_address(address)
    except Exception as exc:
        raise ValueError("Invalid Algorand address.") from exc
    nonce = secrets.token_urlsafe(32)
    expires_at = int(time.time()) + CHALLENGE_TTL_SECONDS
    message = (
        "ALGOrand-EHR-WALLET-BINDING-V1\n"
        f"actor_type={actor_type}\nactor_id={actor_id}\n"
        f"address={address}\nnonce={nonce}\nexpires_at={expires_at}"
    ).encode("utf-8")
    _CHALLENGES[nonce] = {
        "actor_type": actor_type,
        "actor_id": actor_id,
        "address": address,
        "message": message,
        "expires_at": expires_at,
    }
    return {
        "address": address,
        "nonce": nonce,
        "message": message.decode("utf-8"),
        "expires_at": expires_at,
    }


def verify_wallet_challenge(
    *, actor_type: str, actor_id: str, nonce: str, signature_base64: str
) -> str:
    challenge = _CHALLENGES.pop(nonce, None)
    if not challenge:
        raise ValueError("Wallet challenge is missing, expired, or already used.")
    if challenge["expires_at"] < int(time.time()):
        raise ValueError("Wallet challenge has expired.")
    if challenge["actor_type"] != actor_type or challenge["actor_id"] != actor_id:
        raise ValueError("Wallet challenge belongs to a different account.")
    try:
        signature = base64.b64decode(signature_base64, validate=True)
        public_key = encoding.decode_address(challenge["address"])
        Ed25519PublicKey.from_public_bytes(public_key).verify(
            signature, b"MX" + challenge["message"]
        )
    except (ValueError, InvalidSignature, Exception) as exc:
        raise ValueError("Wallet signature verification failed.") from exc
    return challenge["address"]
