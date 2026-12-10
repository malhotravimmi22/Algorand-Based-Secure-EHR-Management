"""Flask API demo for encrypted EHR upload and integrity verification."""
import base64
import os
from flask import Flask, jsonify, request
from dotenv import load_dotenv

from encryption.crypto_utils import encrypt_bytes, sha256_hex
from ipfs.ipfs_client import IPFSClient

load_dotenv()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MiB demo limit

def ipfs_client():
    return IPFSClient(os.getenv("IPFS_API_URL", "http://127.0.0.1:5001"))

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "ehr-api"})

@app.post("/ehr/upload")
def upload_ehr():
    uploaded = request.files.get("file")
    if uploaded is None or not uploaded.filename:
        return jsonify({"error": "Multipart field 'file' is required"}), 400

    plaintext = uploaded.read()
    if not plaintext:
        return jsonify({"error": "Uploaded file is empty"}), 400

    encrypted, key = encrypt_bytes(plaintext)
    digest = sha256_hex(encrypted)
    cid = ipfs_client().add_bytes(encrypted)

    # Demo only: returning a key is not a production key-management design.
    return jsonify({
        "message": "Encrypted EHR stored in IPFS",
        "cid": cid,
        "sha256": digest,
        "encryption": "AES-256-GCM",
        "key_base64": base64.b64encode(key).decode("ascii"),
        "warning": "Store the key securely; it is shown only for this demo response."
    }), 201

@app.post("/ehr/verify")
def verify_ehr():
    body = request.get_json(silent=True) or {}
    cid, expected = body.get("cid"), body.get("sha256")
    if not cid or not expected:
        return jsonify({"error": "Both 'cid' and 'sha256' are required"}), 400
    encrypted = ipfs_client().get_bytes(cid)
    actual = sha256_hex(encrypted)
    return jsonify({"cid": cid, "valid": actual == expected, "sha256": actual})

if __name__ == "__main__":
    app.run(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("FLASK_PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
    )
