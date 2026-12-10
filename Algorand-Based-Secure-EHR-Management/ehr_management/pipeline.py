"""Encrypted EHR/IPFS pipeline with separately wrapped data-encryption keys.

This module is deliberately service-level: callers must authenticate the actor,
verify on-chain consent before retrieval, and persist returned metadata securely.
No key or plaintext is uploaded to IPFS or written to the blockchain.
"""
from __future__ import annotations

import base64
import hashlib
import os
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from encryption.crypto_utils import decrypt_bytes, encrypt_bytes
from ipfs.ipfs_client import IPFSClient

KEY_SIZE = 32
WRAP_NONCE_SIZE = 12


def load_key_encryption_key(value: str | None = None) -> bytes:
    """Load a 32-byte base64 key from runtime configuration."""
    encoded = value if value is not None else os.getenv("EHR_KEY_ENCRYPTION_KEY", "")
    if not encoded:
        raise ValueError("EHR_KEY_ENCRYPTION_KEY is required; never use a hard-coded key.")
    try:
        key = base64.b64decode(encoded, validate=True)
    except Exception as exc:
        raise ValueError("EHR_KEY_ENCRYPTION_KEY must be valid base64.") from exc
    if len(key) != KEY_SIZE:
        raise ValueError("EHR_KEY_ENCRYPTION_KEY must decode to exactly 32 bytes.")
    return key


def _wrap_data_key(data_key: bytes, master_key: bytes, patient_id: str) -> bytes:
    nonce = os.urandom(WRAP_NONCE_SIZE)
    wrapped = AESGCM(master_key).encrypt(nonce, data_key, patient_id.encode("utf-8"))
    return nonce + wrapped


def _unwrap_data_key(wrapped_key: bytes, master_key: bytes, patient_id: str) -> bytes:
    if len(wrapped_key) <= WRAP_NONCE_SIZE:
        raise ValueError("Wrapped data key is malformed.")
    nonce, ciphertext = wrapped_key[:WRAP_NONCE_SIZE], wrapped_key[WRAP_NONCE_SIZE:]
    key = AESGCM(master_key).decrypt(nonce, ciphertext, patient_id.encode("utf-8"))
    if len(key) != KEY_SIZE:
        raise ValueError("Unwrapped data key has an invalid length.")
    return key


def store_encrypted_ehr(
    *,
    patient_id: str,
    plaintext: bytes,
    ipfs: IPFSClient,
    key_encryption_key: bytes,
) -> dict[str, Any]:
    """Encrypt bytes, wrap the AES data key, and pin ciphertext to IPFS.

    Persist the returned wrapped_data_key and metadata in a protected database.
    The returned object intentionally contains no plaintext data key.
    """
    if not patient_id or not isinstance(patient_id, str):
        raise ValueError("A patient identifier is required.")
    if not isinstance(plaintext, bytes) or not plaintext:
        raise ValueError("EHR plaintext must be a non-empty bytes value.")
    if len(key_encryption_key) != KEY_SIZE:
        raise ValueError("Key-encryption key must be exactly 32 bytes.")

    encrypted_payload, data_key = encrypt_bytes(plaintext)
    cid = ipfs.add_bytes(encrypted_payload)
    return {
        "patient_id": patient_id,
        "cid": cid,
        "ciphertext_sha256": hashlib.sha256(encrypted_payload).hexdigest(),
        "plaintext_sha256": hashlib.sha256(plaintext).hexdigest(),
        "encryption_algorithm": "AES-256-GCM",
        "wrapped_data_key_base64": base64.b64encode(
            _wrap_data_key(data_key, key_encryption_key, patient_id)
        ).decode("ascii"),
    }


def retrieve_decrypted_ehr(
    *,
    patient_id: str,
    cid: str,
    expected_ciphertext_sha256: str,
    wrapped_data_key_base64: str,
    ipfs: IPFSClient,
    key_encryption_key: bytes,
) -> bytes:
    """Verify IPFS ciphertext integrity, then unwrap its key and decrypt.

    IMPORTANT: caller must enforce hospital authentication and confirmed,
    unexpired Algorand patient consent BEFORE invoking this function.
    """
    if not patient_id or not cid or not expected_ciphertext_sha256:
        raise ValueError("Patient ID, CID, and expected ciphertext hash are required.")
    encrypted_payload = ipfs.get_bytes(cid)
    actual_hash = hashlib.sha256(encrypted_payload).hexdigest()
    if not __import__("hmac").compare_digest(actual_hash, expected_ciphertext_sha256):
        raise ValueError("Ciphertext integrity verification failed.")
    wrapped_key = base64.b64decode(wrapped_data_key_base64, validate=True)
    data_key = _unwrap_data_key(wrapped_key, key_encryption_key, patient_id)
    return decrypt_bytes(encrypted_payload, data_key)
