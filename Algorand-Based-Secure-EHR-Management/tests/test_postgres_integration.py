"""Live PostgreSQL 14.9 repository integration tests for CI.

These tests use only generated synthetic records. They are skipped when
DATABASE_URL is not configured, so reviewers do not need a local database.
"""
import os
import uuid

import pytest

from database.repositories import (
    create_hospital_record,
    create_patient_record,
    get_hospital_by_id,
    get_hospital_by_email,
    get_patient_by_email,
)


pytestmark = pytest.mark.skipif(
    not os.getenv("DATABASE_URL"),
    reason="DATABASE_URL is not configured; PostgreSQL integration tests run in CI.",
)


def _unique_suffix():
    return uuid.uuid4().hex


def test_patient_repository_persists_and_retrieves_record():
    suffix = _unique_suffix()
    email = f"patient-{suffix}@example.invalid"
    patient_id = f"PAT-{suffix[:16].upper()}"

    created = create_patient_record(
        patient_id=patient_id,
        email=email,
        display_name="Synthetic CI Patient",
        password_salt="a" * 32,
        password_hash="b" * 64,
    )
    fetched = get_patient_by_email(email)

    assert created["patient_id"] == patient_id
    assert created["email"] == email
    assert fetched is not None
    assert fetched["patient_id"] == patient_id
    assert fetched["display_name"] == "Synthetic CI Patient"
    assert fetched["consent_status"] == "not_granted"
    assert fetched["password_salt"] == "a" * 32
    assert fetched["password_hash"] == "b" * 64


def test_hospital_repository_persists_and_retrieves_record():
    suffix = _unique_suffix()
    email = f"hospital-{suffix}@example.invalid"
    hospital_id = f"HOSP-{suffix[:16].upper()}"
    registration_number = f"CI-{suffix[:20].upper()}"

    created = create_hospital_record(
        hospital_id=hospital_id,
        hospital_name="Synthetic CI Hospital",
        registration_number=registration_number,
        email=email,
        address="Synthetic test address",
        password_salt="c" * 32,
        password_hash="d" * 64,
    )
    fetched_by_email = get_hospital_by_email(email)
    fetched_by_id = get_hospital_by_id(hospital_id)

    assert created["hospital_id"] == hospital_id
    assert created["verification_status"] == "pending"
    assert fetched_by_email is not None
    assert fetched_by_email["registration_number"] == registration_number
    assert fetched_by_email["password_salt"] == "c" * 32
    assert fetched_by_email["password_hash"] == "d" * 64
    assert fetched_by_id is not None
    assert fetched_by_id["hospital_name"] == "Synthetic CI Hospital"
