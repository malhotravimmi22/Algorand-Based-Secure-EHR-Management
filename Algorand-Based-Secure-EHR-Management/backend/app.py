"""Flask API for the Algorand EHR research demonstration."""
from __future__ import annotations

import base64
import os

from dotenv import load_dotenv
from flask import Flask, jsonify, request

from encryption.crypto_utils import encrypt_bytes, sha256_hex
from ipfs.ipfs_client import IPFSClient
from patient_management.registration import patient_bp
from patient_management.authentication import auth_bp
from hospital_management.hospital_registration import hospital_bp
from hospital_management.hospital_authentication import hospital_auth_bp

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MiB demonstration limit
app.register_blueprint(patient_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(hospital_bp)
app.register_blueprint(hospital_auth_bp)


def ipfs_client() -> IPFSClient:
    """Create an IPFS Kubo HTTP client from the configured API endpoint."""
    return IPFSClient(os.getenv("IPFS_API_URL", "http://127.0.0.1:5001"))


@app.get("/health")
def health():
    """Liveness endpoint; does not imply database, IPFS, or Algorand readiness."""
    return jsonify({
        "status": "ok",
        "service": "ehr-api",
        "mode": "research-demonstration",
        "external_services_checked": False,
    })


@app.post("/ehr/upload")
def upload_ehr():
    """Encrypt and upload a file; demonstration endpoint, not access-controlled."""
    uploaded = request.files.get("file")
    if uploaded is None or not uploaded.filename:
        return jsonify({"error": "Multipart field 'file' is required"}), 400

    plaintext = uploaded.read()
    if not plaintext:
        return jsonify({"error": "Uploaded file is empty"}), 400

    encrypted, key = encrypt_bytes(plaintext)
    digest = sha256_hex(encrypted)
    cid = ipfs_client().add_bytes(encrypted)

    # Demonstration only: returning a raw key is not a production key-management design.
    return jsonify({
        "message": "Encrypted EHR stored in IPFS",
        "cid": cid,
        "sha256": digest,
        "encryption": "AES-256-GCM",
        "key_base64": base64.b64encode(key).decode("ascii"),
        "warning": (
            "Demonstration endpoint only: no patient/hospital authentication, "
            "consent enforcement, or managed key exchange is performed."
        ),
    }), 201


@app.post("/ehr/verify")
def verify_ehr():
    """Retrieve ciphertext by CID and compare its SHA-256 digest."""
    body = request.get_json(silent=True) or {}
    cid, expected = body.get("cid"), body.get("sha256")
    if not isinstance(cid, str) or not cid or not isinstance(expected, str) or not expected:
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
