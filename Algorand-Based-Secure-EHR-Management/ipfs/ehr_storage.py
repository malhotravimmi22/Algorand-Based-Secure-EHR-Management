"""
Encrypted EHR storage and retrieval through an IPFS HTTP API.

File: ipfs/ehr_storage.py

Workflow:
    1. Read an EHR file.
    2. Encrypt its bytes with AES-256-GCM.
    3. Calculate SHA-256 over the original plaintext.
    4. Upload only the encrypted payload to an IPFS node.
    5. Return the CID and integrity metadata for anchoring on Algorand.
    6. Retrieve the encrypted payload by CID, decrypt it, and verify SHA-256.

Configuration:
    IPFS_API_URL=http://127.0.0.1:5001
    EHR_AES_KEY=<base64-encoded 32-byte key>

Generate a key for a controlled test environment with:
    python -c "import secrets,base64; print(base64.b64encode(secrets.token_bytes(32)).decode())"

Dependencies:
    pip install requests cryptography

Privacy and security:
- Never commit EHR files, AES keys, private keys, API credentials, or real
  patient information to a public GitHub repository.
- Keep the AES key outside IPFS and outside the blockchain. Use a proper
  key-management system and patient/hospital authorization in a real system.
- IPFS content is addressable and may be cached or pinned by other nodes.
  Encryption does not make public metadata private.
- The returned CID and SHA-256 digest are metadata candidates for anchoring
  in Algorand; this module does not itself submit an Algorand transaction.
- This is a research prototype, not a clinically validated or production EHR.
"""

from __future__ import annotations

import base64
import hashlib
import os
import secrets
from pathlib import Path
from typing import Any, Dict, Optional

import requests
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


DEFAULT_IPFS_API_URL = "http://127.0.0.1:5001"
AES_KEY_BYTES = 32
NONCE_BYTES = 12
AAD = b"ALGOrand-EHR-v1"


class EHRStorageError(RuntimeError):
    """Raised when encryption, IPFS transfer, or integrity verification fails."""


def load_aes_key(encoded_key: Optional[str] = None) -> bytes:
    """Load a base64-encoded 32-byte AES key from argument or environment."""
    value = encoded_key or os.getenv("EHR_AES_KEY")
    if not value:
        raise EHRStorageError(
            "EHR_AES_KEY is not configured. Supply a base64-encoded 32-byte key."
        )
    try:
        key = base64.b64decode(value, validate=True)
    except Exception as exc:
        raise EHRStorageError("EHR_AES_KEY must be valid base64.") from exc

    if len(key) != AES_KEY_BYTES:
        raise EHRStorageError("EHR_AES_KEY must decode to exactly 32 bytes.")
    return key


def generate_demo_key() -> str:
    """
    Generate a base64 AES-256 key for a disposable local demonstration.

    The caller must store the returned value securely; do not commit it.
    """
    return base64.b64encode(secrets.token_bytes(AES_KEY_BYTES)).decode("ascii")


def encrypt_ehr(plaintext: bytes, key: bytes) -> Dict[str, str]:
    """Encrypt file bytes with AES-256-GCM and return nonce and ciphertext."""
    if len(key) != AES_KEY_BYTES:
        raise ValueError("AES-256-GCM requires a 32-byte key.")

    nonce = secrets.token_bytes(NONCE_BYTES)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, AAD)

    return {
        "nonce_b64": base64.b64encode(nonce).decode("ascii"),
        "ciphertext_b64": base64.b64encode(ciphertext).decode("ascii"),
        "plaintext_sha256": hashlib.sha256(plaintext).hexdigest(),
        "encryption": "AES-256-GCM",
    }


def decrypt_ehr(
    ciphertext: bytes,
    nonce_b64: str,
    key: bytes,
) -> bytes:
    """Decrypt AES-GCM bytes; authentication failure raises an exception."""
    if len(key) != AES_KEY_BYTES:
        raise ValueError("AES-256-GCM requires a 32-byte key.")

    try:
        nonce = base64.b64decode(nonce_b64, validate=True)
        if len(nonce) != NONCE_BYTES:
            raise ValueError("Invalid AES-GCM nonce length.")
        return AESGCM(key).decrypt(nonce, ciphertext, AAD)
    except Exception as exc:
        raise EHRStorageError(
            "EHR decryption failed: wrong key, invalid nonce, or altered ciphertext."
        ) from exc


def _ipfs_api_url() -> str:
    return os.getenv("IPFS_API_URL", DEFAULT_IPFS_API_URL).rstrip("/")


def upload_encrypted_ehr(
    file_path: str | Path,
    *,
    key: Optional[bytes] = None,
    ipfs_api_url: Optional[str] = None,
    timeout: int = 60,
) -> Dict[str, Any]:
    """
    Encrypt a local EHR file and upload the encrypted bytes to IPFS.

    The IPFS node's /api/v0/add endpoint returns a CID. The key is never
    uploaded. Return metadata that can be stored in an Algorand smart contract.
    """
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"EHR file not found: {path}")

    aes_key = key or load_aes_key()
    plaintext = path.read_bytes()
    encrypted = encrypt_ehr(plaintext, aes_key)
    ciphertext = base64.b64decode(encrypted["ciphertext_b64"])

    api_url = (ipfs_api_url or _ipfs_api_url()).rstrip("/")
    try:
        response = requests.post(
            f"{api_url}/api/v0/add",
            params={"pin": "true", "cid-version": "1"},
            files={"file": (path.name + ".aesgcm", ciphertext)},
            timeout=timeout,
        )
        response.raise_for_status()
        # Kubo's add endpoint may return newline-delimited JSON.
        result = response.json()
        cid = result.get("Hash")
        if not cid:
            raise EHRStorageError("IPFS response did not contain a CID.")
    except requests.RequestException as exc:
        raise EHRStorageError(f"IPFS upload failed: {exc}") from exc
    except ValueError as exc:
        raise EHRStorageError("IPFS returned an invalid JSON response.") from exc

    return {
        "cid": cid,
        "file_name": path.name,
        "encrypted": True,
        "encryption": encrypted["encryption"],
        "nonce_b64": encrypted["nonce_b64"],
        "plaintext_sha256": encrypted["plaintext_sha256"],
        "ciphertext_sha256": hashlib.sha256(ciphertext).hexdigest(),
        "content_type": "application/octet-stream",
        "storage": "IPFS",
        "algorand_anchor_required": True,
        "note": (
            "Keep the AES key private. Anchor the CID and integrity metadata "
            "on Algorand through your application workflow."
        ),
    }


def retrieve_and_decrypt_ehr(
    cid: str,
    *,
    nonce_b64: str,
    expected_plaintext_sha256: str,
    key: Optional[bytes] = None,
    ipfs_api_url: Optional[str] = None,
    output_path: Optional[str | Path] = None,
    timeout: int = 60,
) -> Dict[str, Any]:
    """
    Fetch encrypted content from IPFS, decrypt it, and verify plaintext SHA-256.

    If output_path is supplied, the verified plaintext is written there.
    Otherwise, plaintext bytes are returned to the caller in the result.
    """
    if not cid or any(ch.isspace() for ch in cid):
        raise ValueError("A valid IPFS CID is required.")

    aes_key = key or load_aes_key()
    api_url = (ipfs_api_url or _ipfs_api_url()).rstrip("/")

    try:
        response = requests.post(
            f"{api_url}/api/v0/cat",
            params={"arg": cid},
            timeout=timeout,
        )
        response.raise_for_status()
        ciphertext = response.content
    except requests.RequestException as exc:
        raise EHRStorageError(f"IPFS retrieval failed: {exc}") from exc

    plaintext = decrypt_ehr(ciphertext, nonce_b64, aes_key)
    actual_hash = hashlib.sha256(plaintext).hexdigest()

    if not secrets.compare_digest(actual_hash, expected_plaintext_sha256):
        raise EHRStorageError("SHA-256 integrity check failed after decryption.")

    saved_to = None
    if output_path is not None:
        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(plaintext)
        saved_to = str(destination)

    return {
        "cid": cid,
        "verified": True,
        "plaintext_sha256": actual_hash,
        "saved_to": saved_to,
        "content": plaintext if output_path is None else None,
    }


if __name__ == "__main__":
    print("Encrypted EHR/IPFS research module.")
    print("Configure IPFS_API_URL and EHR_AES_KEY before running upload/retrieval.")
    print("No patient data is read or uploaded when this file is executed directly.")
