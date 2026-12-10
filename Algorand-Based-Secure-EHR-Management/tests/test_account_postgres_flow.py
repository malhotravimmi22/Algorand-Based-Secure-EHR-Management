"""End-to-end PostgreSQL account-flow tests using synthetic identities only.

Executed by GitHub Actions with PostgreSQL 14.9. No local installation is
required for reviewers; without DATABASE_URL these tests are skipped.
"""
import os
import uuid

import pytest

from hospital_management.hospital_authentication import (
    authenticate_hospital,
    get_hospital_from_token,
    revoke_hospital_session,
)
from hospital_management.hospital_registration import register_hospital_record
from database.repositories import set_hospital_verification_status
from patient_management.authentication import (
    authenticate_patient,
    get_patient_from_token,
    revoke_patient_session,
)
from patient_management.registration import register_patient_account


pytestmark = pytest.mark.skipif(
    not os.getenv("DATABASE_URL")
    or os.getenv("EHR_STORAGE_BACKEND", "").lower() != "postgres",
    reason="Requires the PostgreSQL 14.9 CI service.",
)


def _unique_email(prefix):
    return f"{prefix}-{uuid.uuid4().hex}@example.invalid"


def test_patient_postgres_registration_authentication_and_logout():
    email = _unique_email("patient")
    password = "Synthetic-Patient-Research-Password-2026"

    registered = register_patient_account(
        email=email,
        password=password,
        display_name="Synthetic PostgreSQL Patient",
    )

    assert registered["email"] == email
    assert registered["consent_status"] == "not_granted"
    assert "password_hash" not in registered
    assert "password_salt" not in registered

    authenticated = authenticate_patient(email, password)
    assert authenticated is not None
    assert authenticated["patient_id"] == registered["patient_id"]

    token = authenticated["access_token"]
    assert get_patient_from_token(token) == registered["patient_id"]
    assert revoke_patient_session(token) is True
    assert get_patient_from_token(token) is None


def test_hospital_postgres_registration_requires_verification_before_login():
    email = _unique_email("hospital")
    password = "Synthetic-Hospital-Research-Password-2026"

    registered = register_hospital_record(
        hospital_name="Synthetic PostgreSQL Hospital",
        registration_number=f"CI-{uuid.uuid4().hex.upper()}",
        email=email,
        password=password,
        address="Synthetic test address",
    )

    hospital_id = registered["hospital_id"]
    assert registered["verification_status"] == "pending"
    assert authenticate_hospital(email, password) is None

    # Simulate a trusted administrator's out-of-band verification decision.
    assert set_hospital_verification_status(hospital_id, "verified") is True

    authenticated = authenticate_hospital(email, password)
    assert authenticated is not None
    assert authenticated["hospital_id"] == hospital_id

    token = authenticated["access_token"]
    assert get_hospital_from_token(token) == hospital_id
    assert revoke_hospital_session(token) is True
    assert get_hospital_from_token(token) is None


def test_duplicate_patient_email_is_rejected_by_postgres_unique_constraint():
    email = _unique_email("duplicate-patient")
    register_patient_account(
        email=email,
        password="Synthetic-Patient-Research-Password-2026",
    )

    with pytest.raises(ValueError, match="already exists"):
        register_patient_account(
            email=email,
            password="Another-Synthetic-Research-Password-2026",
        )


def test_duplicate_hospital_email_is_rejected_by_postgres_unique_constraint():
    email = _unique_email("duplicate-hospital")
    registration_number = f"CI-{uuid.uuid4().hex.upper()}"

    register_hospital_record(
        hospital_name="Synthetic Duplicate Test Hospital",
        registration_number=registration_number,
        email=email,
        password="Synthetic-Hospital-Research-Password-2026",
    )

    with pytest.raises(ValueError, match="already registered"):
        register_hospital_record(
            hospital_name="Synthetic Duplicate Test Hospital",
            registration_number=f"CI-{uuid.uuid4().hex.upper()}",
            email=email,
            password="Another-Synthetic-Hospital-Password-2026",
        )
