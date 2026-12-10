from encryption.crypto_utils import encrypt_bytes, decrypt_bytes, sha256_hex

def test_encrypt_decrypt_round_trip():
    original = b"synthetic EHR test record - no personal data"
    encrypted, key = encrypt_bytes(original)
    assert encrypted != original
    assert decrypt_bytes(encrypted, key) == original

def test_sha256_is_stable():
    assert sha256_hex(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
