"""
Hospital registration module for the Algorand-based secure EHR research prototype.

Flask endpoint:
    POST /hospitals/register

Example JSON:
{
    "hospital_name": "Research Hospital",
    "registration_number": "HOSP-2026-001",
    "email": "admin@hospital.example",
    "password": "Use-A-Long-Unique-Password"
}

Research/demo limitations:
- The account registry is in memory and is lost when the process restarts.
- Registration details are self-declared; this endpoint does not verify a
  hospital's legal identity or accreditation.
- A production deployment needs an authoritative verification workflow,
  persistent database, HTTPS, rate limiting, audit logging, key management,
  and role-based access control.
- Do not upload real credentials or confidential hospital information to GitHub.
"""

from __future__ import annotations

import hashlib
import os
import secrets
import uuid
from typing import Any, Dict

from flask import Blueprint, jsonify, request

hospital_bp = Blueprint("hospital_management", __name__, url_prefix="/hospitals")

# Demonstration-only fallback store; Docker Compose selects PostgreSQL.
_HOSPITALS: Dict[str, Dict[str, Any]] = {}
_EMAIL_INDEX: Dict[str, str] = {}
_REGISTRATION_INDEX: Dict[str, str] = {}


def _hash_password(password: str) -> Dict[str, str]:
    """Return a salted PBKDF2-HMAC-SHA256 password hash."""
    if not isinstance(password, str) or len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")

    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        310_000,
    )
    return {
        "password_salt": salt.hex(),
        "password_hash": digest.hex(),
    }


def register_hospital_record(
    *,
    hospital_name: str,
    registration_number: str,
    email: str,
    password: str,
    address: str = "",
) -> Dict[str, Any]:
    """Create a hospital administrator account for demonstration purposes."""
    name = (hospital_name or "").strip()
    reg_no = (registration_number or "").strip().upper()
    normalized_email = (email or "").strip().lower()

    if not name or not reg_no or not normalized_email or not password:
        raise ValueError(
            "Hospital name, registration number, email, and password are required."
        )
    if "@" not in normalized_email:
        raise ValueError("A valid email address is required.")
    use_postgres = os.getenv("EHR_STORAGE_BACKEND", "memory").lower() == "postgres"
    if not use_postgres:
        if normalized_email in _EMAIL_INDEX:
            raise ValueError("A hospital account with this email already exists.")
        if reg_no in _REGISTRATION_INDEX:
            raise ValueError("This hospital registration number is already registered.")

    hospital_id = "HOSP-" + uuid.uuid4().hex[:12].upper()
    credentials = _hash_password(password)
    address_value = (address or "").strip()

    if use_postgres:
        from database.repositories import create_hospital_record
        return create_hospital_record(
            hospital_id=hospital_id,
            hospital_name=name,
            registration_number=reg_no,
            email=normalized_email,
            address=address_value,
            password_salt=credentials["password_salt"],
            password_hash=credentials["password_hash"],
            verification_status="pending",
        )

    record = {
        "hospital_id": hospital_id,
        "hospital_name": name,
        "registration_number": reg_no,
        "email": normalized_email,
        "address": address_value,
        **credentials,
        "verification_status": "pending",
        "account_status": "active_demo",
    }

    _HOSPITALS[hospital_id] = record
    _EMAIL_INDEX[normalized_email] = hospital_id
    _REGISTRATION_INDEX[reg_no] = hospital_id

    # Never return password material.
    return {
        "hospital_id": hospital_id,
        "hospital_name": name,
        "registration_number": reg_no,
        "email": normalized_email,
        "verification_status": "pending",
        "account_status": "active_demo",
    }


@hospital_bp.post("/register")
def register_hospital():
    """POST /hospitals/register: register a hospital account."""
    payload = request.get_json(silent=True) or {}

    try:
        result = register_hospital_record(
            hospital_name=payload.get("hospital_name", ""),
            registration_number=payload.get("registration_number", ""),
            email=payload.get("email", ""),
            password=payload.get("password", ""),
            address=payload.get("address", ""),
        )
        return jsonify({
            "message": "Hospital registration submitted.",
            "hospital": result,
            "note": (
                "Verification is pending. This prototype does not verify "
                "legal registration or accreditation."
            ),
        }), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


def get_hospital_account_by_email(email: str) -> Dict[str, Any] | None:
    """Fetch private hospital account fields for authentication."""
    normalized_email = (email or "").strip().lower()
    if os.getenv("EHR_STORAGE_BACKEND", "memory").lower() == "postgres":
        from database.repositories import get_hospital_by_email
        return get_hospital_by_email(normalized_email)
    hospital_id = _EMAIL_INDEX.get(normalized_email)
    return _HOSPITALS.get(hospital_id) if hospital_id else None


def get_hospital_record(hospital_id: str) -> Dict[str, Any] | None:
    """Return public hospital account details without password material."""
    if os.getenv("EHR_STORAGE_BACKEND", "memory").lower() == "postgres":
        from database.repositories import get_hospital_by_id
        record = get_hospital_by_id(hospital_id)
    else:
        record = _HOSPITALS.get(hospital_id)
    if record is None:
        return None

    return {
        key: value
        for key, value in record.items()
        if key not in {"password_hash", "password_salt"}
    }
