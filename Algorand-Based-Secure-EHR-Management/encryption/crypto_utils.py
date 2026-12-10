"""AES-256-GCM encryption and SHA-256 integrity helpers."""
import hashlib
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

NONCE_SIZE = 12
KEY_SIZE = 32

def encrypt_bytes(plaintext: bytes) -> tuple[bytes, bytes]:
    """Return (ciphertext_with_tag, key). Store the key separately and securely."""
    key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(NONCE_SIZE)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, None)
    return nonce + ciphertext, key

def decrypt_bytes(payload: bytes, key: bytes) -> bytes:
    if len(payload) <= NONCE_SIZE:
        raise ValueError("Encrypted payload is too short")
    nonce, ciphertext = payload[:NONCE_SIZE], payload[NONCE_SIZE:]
    return AESGCM(key).decrypt(nonce, ciphertext, None)

def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
