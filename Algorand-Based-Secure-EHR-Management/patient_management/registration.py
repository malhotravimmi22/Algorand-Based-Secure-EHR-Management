"""
Patient registration and research-dataset import module.

Dataset inspected: heg_sample_data.csv
Observed structure: 13,652 rows and 73 columns (72 float columns and
one integer column); the inspected file contains no missing values.
Columns include age, document.sexo, UTI, repeated vital-sign measurements,
time-delta features, and outcome.

IMPORTANT DATA INTERPRETATION:
- The CSV does not contain patient names, emails, phone numbers, or other
  account credentials. It cannot be used to create login accounts.
- The feature values appear numerically transformed/standardized (for example,
  age contains negative and fractional values). Do not display or interpret
  these as real-world ages or clinical measurements without the dataset's
  preprocessing documentation.
- Each CSV row is imported as a pseudonymous research record, not a verified
  patient identity.
- Do not commit patient-level rows to a public GitHub repository.

This file provides:
1. A Flask Blueprint endpoint for manual patient-account registration.
2. A CSV loader that maps the exact observed dataset columns into
   pseudonymous research records, retaining source feature names and values.

Account persistence can use PostgreSQL when EHR_STORAGE_BACKEND=postgres; the default memory backend is for tests. Session tokens remain process-local. Use a secure database,
identity verification, authentication/session controls, authorization,
audit logging, and a reviewed privacy/security design before deployment.
"""

from __future__ import annotations

import csv
import hashlib
import os
import secrets
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from flask import Blueprint, jsonify, request

patient_bp = Blueprint("patient_management", __name__, url_prefix="/patients")

# In-memory fallback for tests; PostgreSQL is selected with EHR_STORAGE_BACKEND=postgres.
_PATIENT_ACCOUNTS: Dict[str, Dict[str, Any]] = {}
_EMAIL_INDEX: Dict[str, str] = {}

def get_patient_account_by_email(email: str) -> Optional[Dict[str, Any]]:
    """Fetch private account fields from the selected backend for authentication."""
    normalized_email = (email or "").strip().lower()
    if os.getenv("EHR_STORAGE_BACKEND", "memory").lower() == "postgres":
        from database.repositories import get_patient_by_email
        return get_patient_by_email(normalized_email)
    patient_id = _EMAIL_INDEX.get(normalized_email)
    return _PATIENT_ACCOUNTS.get(patient_id) if patient_id else None


# Exact fields observed in the uploaded heg_sample_data.csv.
# The full row is preserved in "features"; no medical meaning is inferred here.
DATASET_FIELDS = [
    "Unnamed: 0",
    "days_from_entrance",
    "age",
    "document.sexo",
    "UTI",
    "delta_collect_timestamp_t-t1",
    "delta_collect_timestamp_t1-t2",
    "delta_collect_timestamp_t2-t3",
    "delta_collect_timestamp_t3-t4",
    "document.freq_cardiaca(t)",
    "document.freq_cardiaca(t-1)",
    "document.freq_cardiaca(t-2)",
    "document.freq_cardiaca(t-3)",
    "document.freq_cardiaca(t-4)",
    "document.freq_respiratoria(t)",
    "document.freq_respiratoria(t-1)",
    "document.freq_respiratoria(t-2)",
    "document.freq_respiratoria(t-3)",
    "document.freq_respiratoria(t-4)",
    "document.glicemia_capilar(t)",
    "document.glicemia_capilar(t-1)",
    "document.glicemia_capilar(t-2)",
    "document.glicemia_capilar(t-3)",
    "document.glicemia_capilar(t-4)",
    "document.pa_diastolica(t)",
    "document.pa_diastolica(t-1)",
    "document.pa_diastolica(t-2)",
    "document.pa_diastolica(t-3)",
    "document.pa_diastolica(t-4)",
    "document.pa_sistolica(t)",
    "document.pa_sistolica(t-1)",
    "document.pa_sistolica(t-2)",
    "document.pa_sistolica(t-3)",
    "document.pa_sistolica(t-4)",
    "document.sat_o2(t)",
    "document.sat_o2(t-1)",
    "document.sat_o2(t-2)",
    "document.sat_o2(t-3)",
    "document.sat_o2(t-4)",
    "document.temperatura(t)",
    "document.temperatura(t-1)",
    "document.temperatura(t-2)",
    "document.temperatura(t-3)",
    "document.temperatura(t-4)",
    "delta_document.freq_cardiaca_t-t1",
    "delta_document.freq_cardiaca_t1-t2",
    "delta_document.freq_cardiaca_t2-t3",
    "delta_document.freq_cardiaca_t3-t4",
    "delta_document.freq_respiratoria_t-t1",
    "delta_document.freq_respiratoria_t1-t2",
    "delta_document.freq_respiratoria_t2-t3",
    "delta_document.freq_respiratoria_t3-t4",
    "delta_document.glicemia_capilar_t-t1",
    "delta_document.glicemia_capilar_t1-t2",
    "delta_document.glicemia_capilar_t2-t3",
    "delta_document.glicemia_capilar_t3-t4",
    "delta_document.pa_diastolica_t-t1",
    "delta_document.pa_diastolica_t1-t2",
    "delta_document.pa_diastolica_t2-t3",
    "delta_document.pa_diastolica_t3-t4",
    "delta_document.pa_sistolica_t-t1",
    "delta_document.pa_sistolica_t1-t2",
    "delta_document.pa_sistolica_t2-t3",
    "delta_document.pa_sistolica_t3-t4",
    "delta_document.sat_o2_t-t1",
    "delta_document.sat_o2_t1-t2",
    "delta_document.sat_o2_t2-t3",
    "delta_document.sat_o2_t3-t4",
    "delta_document.temperatura_t-t1",
    "delta_document.temperatura_t1-t2",
    "delta_document.temperatura_t2-t3",
    "delta_document.temperatura_t3-t4",
    "outcome",
]


def _password_fields(password: str) -> Dict[str, str]:
    """Create a salted PBKDF2-HMAC-SHA256 password hash."""
    if not isinstance(password, str) or len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 310_000
    )
    return {"password_salt": salt.hex(), "password_hash": digest.hex()}


def register_patient_account(
    *,
    email: str,
    password: str,
    display_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Register a login account manually.

    Account identity is separate from the Kaggle research rows because the
    CSV contains no patient contact details or authentication credentials.
    """
    normalized_email = (email or "").strip().lower()
    if not normalized_email or "@" not in normalized_email:
        raise ValueError("A valid email address is required.")
    use_postgres = os.getenv("EHR_STORAGE_BACKEND", "memory").lower() == "postgres"
    if not use_postgres and normalized_email in _EMAIL_INDEX:
        raise ValueError("An account with this email already exists.")

    patient_id = "PAT-" + uuid.uuid4().hex[:12].upper()
    credentials = _password_fields(password)
    account = {
        "patient_id": patient_id,
        "email": normalized_email,
        "display_name": (display_name or "").strip() or None,
        **credentials,
        "consent_status": "not_granted",
        "account_source": "manual_registration",
    }

    if use_postgres:
        from database.repositories import create_patient_record
        return create_patient_record(
            patient_id=patient_id,
            email=normalized_email,
            display_name=account["display_name"],
            password_salt=credentials["password_salt"],
            password_hash=credentials["password_hash"],
            consent_status="not_granted",
        )

    _PATIENT_ACCOUNTS[patient_id] = account
    _EMAIL_INDEX[normalized_email] = patient_id

    # Never return password hash or salt.
    return {
        "patient_id": patient_id,
        "email": normalized_email,
        "display_name": account["display_name"],
        "consent_status": account["consent_status"],
    }


@patient_bp.post("/register")
def register_patient():
    """POST /patients/register: create a manual patient login account."""
    payload = request.get_json(silent=True) or {}
    try:
        patient = register_patient_account(
            email=payload.get("email", ""),
            password=payload.get("password", ""),
            display_name=payload.get("display_name"),
        )
        return jsonify({
            "message": "Patient account registered successfully.",
            "patient": patient,
        }), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


def import_research_records(csv_path: str | Path) -> Dict[str, Any]:
    """
    Read heg_sample_data.csv and return pseudonymous research observations.

    This does not create authenticated patient accounts and does not persist
    or publish the source rows. The caller is responsible for secure storage.
    """
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    records: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        actual_headers = reader.fieldnames or []
        missing = [field for field in DATASET_FIELDS if field not in actual_headers]
        if missing:
            raise ValueError(
                "CSV schema does not match the inspected dataset. Missing: "
                + ", ".join(missing)
            )

        for row_number, row in enumerate(reader, start=1):
            # Deterministic pseudonymous reference for reproducible analysis.
            research_id = f"HEG-{row_number:06d}"
            features = {
                field: row.get(field)
                for field in DATASET_FIELDS
                if field != "Unnamed: 0"
            }
            records.append({
                "research_record_id": research_id,
                "source_dataset": "heg_sample_data.csv",
                "source_row_number": row_number,
                "features": features,
                "record_type": "research_observation_not_verified_patient_account",
            })

    return {
        "source_file": path.name,
        "record_count": len(records),
        "column_count": len(DATASET_FIELDS),
        "records": records,
        "warning": (
            "CSV rows are research observations, not verified patient identities. "
            "The source contains no login credentials. Numeric values may be "
            "transformed; consult dataset documentation before clinical interpretation."
        ),
    }


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(
        description="Inspect/import the HEG research CSV without printing patient rows."
    )
    parser.add_argument(
        "--csv",
        default="data/heg_sample_data.csv",
        help="Path to the downloaded heg_sample_data.csv",
    )
    args = parser.parse_args()

    summary = import_research_records(args.csv)
    print(json.dumps({
        "source_file": summary["source_file"],
        "record_count": summary["record_count"],
        "column_count": summary["column_count"],
        "warning": summary["warning"],
    }, indent=2))
