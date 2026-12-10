"""
Hospital authentication module for the Algorand-based EHR research prototype.

Integration in your Flask application:
    from hospital_management.hospital_registration import hospital_bp
    from hospital_management.hospital_authentication import hospital_auth_bp

    app.register_blueprint(hospital_bp)
    app.register_blueprint(hospital_auth_bp)

Endpoints:
    POST /hospitals/login
    GET  /hospitals/session
    POST /hospitals/logout

Login JSON:
    {
        "email": "admin@hospital.example",
        "password": "your-long-password"
    }

This prototype shares the in-memory hospital registry from
hospital_registration.py. Both modules must run in the same Python process.
Accounts and sessions disappear when the application restarts.

Security limitations:
- Registration is self-declared; this module does not verify legal identity,
  accreditation, or authority to access patient records.
- The in-memory token store is for demonstration only.
- Before real deployment, use persistent storage, HTTPS, rate limiting,
  secure server-side sessions or a vetted identity provider, audit logging,
  role-based authorization, and an independently verified hospital workflow.
- Never commit real credentials, tokens, or patient data to a public repository.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from typing import Any, Dict, Optional

from flask import Blueprint, jsonify, request

try:
    from .hospital_registration import _EMAIL_INDEX, _HOSPITALS
except ImportError:
    from hospital_registration import _EMAIL_INDEX, _HOSPITALS


hospital_auth_bp = Blueprint(
    "hospital_authentication",
    __name__,
    url_prefix="/hospitals",
)

# Demonstration-only: opaque bearer token -> hospital ID and expiry.
_ACTIVE_HOSPITAL_SESSIONS: Dict[str, Dict[str, Any]] = {}
SESSION_LIFETIME_SECONDS = 30 * 60


def _verify_password(password: str, salt_hex: str, expected_hash: str) -> bool:
    """Verify PBKDF2-HMAC-SHA256 credentials created by hospital_registration.py."""
    if not isinstance(password, str):
        return False

    try:
        salt = bytes.fromhex(salt_hex)
    except (TypeError, ValueError):
        return False

    candidate = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        310_000,
    ).hex()

    return hmac.compare_digest(candidate, expected_hash)


def authenticate_hospital(email: str, password: str) -> Optional[Dict[str, str]]:
    """
    Verify hospital administrator credentials and issue a temporary token.

    Hospitals with verification_status other than "verified" are not granted
    access. The current registration prototype sets this status to "pending";
    a separate, trusted verification process must approve a hospital.
    """
    normalized_email = (email or "").strip().lower()
    hospital_id = _EMAIL_INDEX.get(normalized_email)

    if not hospital_id:
        return None

    hospital = _HOSPITALS.get(hospital_id)
    if not hospital:
        return None

    if not _verify_password(
        password,
        hospital.get("password_salt", ""),
        hospital.get("password_hash", ""),
    ):
        return None

    if hospital.get("verification_status") != "verified":
        return None

    now = time.time()
    token = secrets.token_urlsafe(32)
    _ACTIVE_HOSPITAL_SESSIONS[token] = {
        "hospital_id": hospital_id,
        "created_at": now,
        "expires_at": now + SESSION_LIFETIME_SECONDS,
    }

    return {
        "access_token": token,
        "token_type": "Bearer",
        "expires_in": str(SESSION_LIFETIME_SECONDS),
        "hospital_id": hospital_id,
    }


def get_hospital_from_token(token: str) -> Optional[str]:
    """Return hospital ID for a valid, unexpired session token."""
    if not token:
        return None

    session = _ACTIVE_HOSPITAL_SESSIONS.get(token)
    if not session:
        return None

    if time.time() >= session["expires_at"]:
        _ACTIVE_HOSPITAL_SESSIONS.pop(token, None)
        return None

    return session["hospital_id"]


def revoke_hospital_session(token: str) -> bool:
    """Revoke an active hospital session."""
    return _ACTIVE_HOSPITAL_SESSIONS.pop(token, None) is not None


def _get_bearer_token() -> str:
    """Read the Authorization: Bearer <token> request header."""
    authorization = request.headers.get("Authorization", "")
    scheme, separator, token = authorization.partition(" ")
    if separator and scheme.lower() == "bearer":
        return token.strip()
    return ""


@hospital_auth_bp.post("/login")
def hospital_login():
    """POST /hospitals/login: authenticate a verified hospital."""
    payload = request.get_json(silent=True) or {}
    email = payload.get("email", "")
    password = payload.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    result = authenticate_hospital(email, password)
    if result is None:
        # Generic response avoids exposing account or verification details.
        return jsonify({
            "error": "Invalid credentials or hospital verification is pending."
        }), 401

    return jsonify({
        "message": "Hospital authenticated successfully.",
        "authentication": result,
    }), 200


@hospital_auth_bp.get("/session")
def hospital_session():
    """GET /hospitals/session: validate the supplied bearer token."""
    token = _get_bearer_token()
    hospital_id = get_hospital_from_token(token)

    if not hospital_id:
        return jsonify({"error": "Invalid or expired hospital session."}), 401

    return jsonify({
        "authenticated": True,
        "hospital_id": hospital_id,
    }), 200


@hospital_auth_bp.post("/logout")
def hospital_logout():
    """POST /hospitals/logout: revoke the supplied bearer token."""
    token = _get_bearer_token()
    if not token:
        return jsonify({"error": "Bearer token is required."}), 401

    if not revoke_hospital_session(token):
        return jsonify({"error": "Session is invalid or already expired."}), 401

    return jsonify({"message": "Hospital logged out successfully."}), 200
