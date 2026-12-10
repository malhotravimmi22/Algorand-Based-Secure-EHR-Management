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



@app.post("/wallet/challenge")
def wallet_challenge():
    """Issue a short-lived, account-bound message for Algorand signBytes."""
    patient_id = get_patient_from_token(_bearer_token())
    hospital_id = get_hospital_from_token(_bearer_token())
    payload = request.get_json(silent=True) or {}
    address = payload.get("address", "")
    if bool(patient_id) == bool(hospital_id):
        return jsonify({"error": "Authenticate as exactly one patient or hospital."}), 401
    actor_type, actor_id = ("PATIENT", patient_id) if patient_id else ("HOSPITAL", hospital_id)
    try:
        from blockchain.wallet_proof import create_wallet_challenge
        challenge = create_wallet_challenge(actor_type, actor_id, address)
        return jsonify(challenge), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.post("/wallet/verify")
def wallet_verify():
    """Verify a wallet signBytes signature and bind its public address once."""
    patient_id = get_patient_from_token(_bearer_token())
    hospital_id = get_hospital_from_token(_bearer_token())
    payload = request.get_json(silent=True) or {}
    nonce = payload.get("nonce", "")
    signature = payload.get("signature_base64", "")
    if bool(patient_id) == bool(hospital_id):
        return jsonify({"error": "Authenticate as exactly one patient or hospital."}), 401
    actor_type, actor_id = ("PATIENT", patient_id) if patient_id else ("HOSPITAL", hospital_id)
    try:
        from blockchain.wallet_proof import verify_wallet_challenge
        address = verify_wallet_challenge(
            actor_type=actor_type, actor_id=actor_id,
            nonce=nonce, signature_base64=signature,
        )
        from database.repositories import (
            bind_patient_wallet, bind_hospital_wallet,
        )
        if os.getenv("EHR_STORAGE_BACKEND", "memory").lower() != "postgres":
            return jsonify({"error": "Wallet binding requires PostgreSQL mode."}), 503
        try:
            bound = (
                bind_patient_wallet(actor_id, address)
                if actor_type == "PATIENT"
                else bind_hospital_wallet(actor_id, address)
            )
        except Exception:
            app.logger.exception("Wallet binding failed or address is already assigned")
            return jsonify({"error": "Wallet could not be bound; it may already belong to another account."}), 409
        if not bound:
            return jsonify({"error": "Account not found or wallet already bound to another address."}), 409
        return jsonify({
            "message": "Algorand wallet control verified and address bound.",
            "actor_type": actor_type, "address": address,
            "identity_note": "This proves key control only, not real-world identity or accreditation.",
        }), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400



@app.post("/consent/transactions")
def submit_consent_transaction():
    """Submit a grant/revoke transaction signed by the patient's own wallet."""
    unavailable = _postgres_required()
    if unavailable:
        return unavailable
    patient_id = get_patient_from_token(_bearer_token())
    if not patient_id:
        return jsonify({"error": "A valid patient Bearer session is required."}), 401
    payload = request.get_json(silent=True) or {}
    operation = payload.get("operation")
    hospital_id = payload.get("hospital_id")
    signed_blob = payload.get("signed_transaction_base64")
    if operation not in {"grant", "revoke"} or not hospital_id or not signed_blob:
        return jsonify({
            "error": "operation, hospital_id, and signed_transaction_base64 are required."
        }), 400
    try:
        from database.repositories import (
            get_patient_wallet, get_hospital_wallet, add_audit_event,
        )
        patient_wallet = get_patient_wallet(patient_id)
        hospital_wallet = get_hospital_wallet(hospital_id)
        if not patient_wallet or not hospital_wallet:
            return jsonify({"error": "Both patient and hospital wallet bindings are required."}), 403
        app_id = int(os.environ["ALGORAND_CONSENT_APP_ID"])
        algod_address = os.environ["ALGORAND_ALGOD_ADDRESS"]
        algod_token = os.getenv("ALGORAND_ALGOD_TOKEN", "")
        from algosdk.v2client import algod
        from blockchain.algorand_app_client import submit_patient_signed_consent_transaction
        result = submit_patient_signed_consent_transaction(
            algod_client=algod.AlgodClient(algod_token, algod_address),
            signed_transaction_base64=signed_blob,
            expected_app_id=app_id,
            expected_patient_address=patient_wallet,
            expected_hospital_address=hospital_wallet,
            expected_operation=operation,
        )
        add_audit_event(
            actor_type="PATIENT", actor_id=patient_id,
            event_type=f"CONSENT_{operation.upper()}",
            resource_reference=hospital_id, outcome="SUCCESS",
            algorand_txid=result["txid"],
        )
        return jsonify({
            "message": f"Patient-signed consent {operation} transaction confirmed.",
            **result,
        }), 200
    except KeyError:
        return jsonify({"error": "Algorand application/node configuration is incomplete."}), 503
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("Patient-signed consent transaction failed")
        try:
            from database.repositories import add_audit_event
            add_audit_event(
                actor_type="PATIENT", actor_id=patient_id,
                event_type=f"CONSENT_{str(operation).upper()}",
                resource_reference=str(hospital_id), outcome="FAILED",
            )
        except Exception:
            app.logger.exception("Could not persist consent failure audit event")
        return jsonify({"error": "Consent transaction was not confirmed."}), 503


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
        registry_app_id = int(os.environ["ALGORAND_EHR_REGISTRY_APP_ID"])
        from blockchain.ehr_registry_client import AlgorandEHRRegistryClient
        registry = AlgorandEHRRegistryClient()
        from ehr_management.pipeline import load_key_encryption_key, store_encrypted_ehr
        from database.repositories import create_ehr_record, add_audit_event
        metadata = store_encrypted_ehr(
            patient_id=patient_id, plaintext=plaintext, ipfs=ipfs_client(),
            key_encryption_key=load_key_encryption_key(),
        )
        record_id = str(uuid.uuid4())
        # Publish the integrity anchor before making the PostgreSQL record active.
        # A failed DB write can leave an orphaned chain/IPFS object, never a readable row.
        registry_result = registry.register_or_update(
            registry_app_id, record_id, metadata["ciphertext_sha256"], metadata["cid"],
        )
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
            algorand_txid=registry_result.get("txid"),
        )
    except (KeyError, ValueError) as exc:
        app.logger.warning("Secure EHR upload configuration/validation issue: %s", exc)
        return jsonify({"error": "EHR storage or Algorand registry configuration is incomplete."}), 503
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

        registry_app_id = int(os.environ["ALGORAND_EHR_REGISTRY_APP_ID"])
        from blockchain.ehr_registry_client import AlgorandEHRRegistryClient
        registry = AlgorandEHRRegistryClient()
        registry_result = registry.verify(
            registry_app_id, record_id, record["ciphertext_sha256"], record["cid"],
        )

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
            algorand_txid=check_result.get("txid") or registry_result.get("txid"),
        )
    except KeyError:
        return jsonify({"error": "Algorand consent/registry application configuration is incomplete."}), 503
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
