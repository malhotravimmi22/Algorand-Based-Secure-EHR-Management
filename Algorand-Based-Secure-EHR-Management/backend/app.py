"""Flask API for the Algorand EHR research demonstration.

Secure record routes require PostgreSQL, authenticated sessions, IPFS, a
runtime KEK, and a configured Algorand consent application. Legacy routes are
disabled because they previously exposed raw keys or allowed unauthenticated
CID retrieval.
"""
from __future__ import annotations

import os
import uuid

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_file
from io import BytesIO

from ipfs.ipfs_client import IPFSClient
from patient_management.registration import patient_bp
from patient_management.authentication import auth_bp, get_patient_from_token
from hospital_management.hospital_registration import hospital_bp
from hospital_management.hospital_authentication import hospital_auth_bp, get_hospital_from_token

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
app.register_blueprint(patient_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(hospital_bp)
app.register_blueprint(hospital_auth_bp)


def ipfs_client() -> IPFSClient:
    return IPFSClient(os.getenv("IPFS_API_URL", "http://127.0.0.1:5001"))


def _bearer_token() -> str:
    scheme, sep, token = request.headers.get("Authorization", "").partition(" ")
    return token.strip() if sep and scheme.lower() == "bearer" else ""


def _postgres_required():
    if os.getenv("EHR_STORAGE_BACKEND", "memory").lower() != "postgres":
        return jsonify({"error": "Secure EHR record storage requires EHR_STORAGE_BACKEND=postgres."}), 503
    return None


@app.get("/health")
def health():
    return jsonify({
        "status": "ok", "service": "ehr-api", "mode": "research-demonstration",
        "external_services_checked": False,
    })


@app.post("/ehr/upload")
def legacy_upload_disabled():
    """Do not retain the former unauthenticated raw-key-returning upload API."""
    return jsonify({
        "error": "This legacy endpoint is disabled.",
        "use": "POST /ehr/records with a patient Bearer token and multipart file.",
    }), 410


@app.post("/ehr/verify")
def legacy_verify_disabled():
    """Do not allow unauthenticated retrieval by caller-supplied CID."""
    return jsonify({
        "error": "This legacy endpoint is disabled.",
        "use": "GET /ehr/records/<record_id> with a verified hospital session and on-chain consent.",
    }), 410


@app.post("/ehr/records")
def upload_ehr_record():
    unavailable = _postgres_required()
    if unavailable:
        return unavailable
    patient_id = get_patient_from_token(_bearer_token())
    if not patient_id:
        return jsonify({"error": "A valid patient Bearer session is required."}), 401
    uploaded = request.files.get("file")
    if uploaded is None or not uploaded.filename:
        return jsonify({"error": "Multipart field 'file' is required."}), 400
    plaintext = uploaded.read()
    if not plaintext:
        return jsonify({"error": "Uploaded file is empty."}), 400

    try:
        from ehr_management.pipeline import load_key_encryption_key, store_encrypted_ehr
        from database.repositories import create_ehr_record, add_audit_event
        metadata = store_encrypted_ehr(
            patient_id=patient_id, plaintext=plaintext, ipfs=ipfs_client(),
            key_encryption_key=load_key_encryption_key(),
        )
        record_id = str(uuid.uuid4())
        create_ehr_record(
            record_id=record_id, patient_id=patient_id, cid=metadata["cid"],
            ciphertext_sha256=metadata["ciphertext_sha256"],
            plaintext_sha256=metadata["plaintext_sha256"],
            wrapped_data_key_base64=metadata["wrapped_data_key_base64"],
            original_filename=uploaded.filename[:255],
        )
        add_audit_event(
            actor_type="PATIENT", actor_id=patient_id, event_type="EHR_UPLOAD",
            resource_reference=record_id, outcome="SUCCESS",
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 503
    except Exception:
        app.logger.exception("Secure EHR upload failed")
        return jsonify({"error": "EHR upload could not be completed."}), 503

    return jsonify({
        "message": "Encrypted EHR stored.",
        "record_id": record_id,
        "cid": metadata["cid"],
        "ciphertext_sha256": metadata["ciphertext_sha256"],
        "encryption": metadata["encryption_algorithm"],
        "key_management": "AES-256-GCM data key wrapped by runtime KEK",
    }), 201


@app.get("/ehr/records/<record_id>")
def retrieve_ehr_record(record_id: str):
    unavailable = _postgres_required()
    if unavailable:
        return unavailable
    hospital_id = get_hospital_from_token(_bearer_token())
    if not hospital_id:
        return jsonify({"error": "A valid hospital Bearer session is required."}), 401

    try:
        from database.repositories import (
            get_ehr_record, get_patient_wallet, get_hospital_wallet, add_audit_event,
        )
        from hospital_management.hospital_registration import get_hospital_record
        record = get_ehr_record(record_id)
        if not record:
            return jsonify({"error": "EHR record not found."}), 404
        hospital = get_hospital_record(hospital_id)
        if not hospital or hospital.get("verification_status") != "verified":
            return jsonify({"error": "Hospital verification is required."}), 403
        patient_wallet = get_patient_wallet(record["patient_id"])
        hospital_wallet = get_hospital_wallet(hospital_id)
        if not patient_wallet or not hospital_wallet:
            add_audit_event(
                actor_type="HOSPITAL", actor_id=hospital_id, event_type="EHR_READ",
                resource_reference=record_id, outcome="DENIED_WALLET_UNBOUND",
            )
            return jsonify({"error": "Patient and hospital wallet bindings are required."}), 403

        app_id = int(os.environ["ALGORAND_CONSENT_APP_ID"])
        from blockchain.algorand_app_client import AlgorandConsentClient
        chain = AlgorandConsentClient()
        check_result = chain.check(app_id, patient_wallet, hospital_wallet)

        from ehr_management.pipeline import load_key_encryption_key, retrieve_decrypted_ehr
        plaintext = retrieve_decrypted_ehr(
            patient_id=record["patient_id"], cid=record["cid"],
            expected_ciphertext_sha256=record["ciphertext_sha256"],
            wrapped_data_key_base64=record["wrapped_data_key_base64"],
            ipfs=ipfs_client(), key_encryption_key=load_key_encryption_key(),
        )
        add_audit_event(
            actor_type="HOSPITAL", actor_id=hospital_id, event_type="EHR_READ",
            resource_reference=record_id, outcome="SUCCESS",
            algorand_txid=check_result.get("txid"),
        )
    except KeyError:
        return jsonify({"error": "ALGORAND_CONSENT_APP_ID is not configured."}), 503
    except Exception:
        # Algorand contract rejection, unavailable node, integrity error, or
        # decryption failure all deny access. Never fall back to DB consent.
        app.logger.exception("EHR retrieval denied")
        try:
            from database.repositories import add_audit_event
            add_audit_event(
                actor_type="HOSPITAL", actor_id=hospital_id, event_type="EHR_READ",
                resource_reference=record_id, outcome="DENIED_CHAIN_OR_INTEGRITY",
            )
        except Exception:
            app.logger.exception("Could not persist denied-access audit event")
        return jsonify({"error": "Consent verification or record integrity check failed; access denied."}), 403

    return send_file(
        BytesIO(plaintext), mimetype="application/octet-stream", as_attachment=True,
        download_name=record.get("original_filename") or "ehr-record.bin",
    )


if __name__ == "__main__":
    app.run(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("FLASK_PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
    )
