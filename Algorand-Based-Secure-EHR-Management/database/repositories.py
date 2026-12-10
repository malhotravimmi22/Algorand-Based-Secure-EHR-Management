"""Parameterized PostgreSQL repositories for patient and hospital metadata."""
from __future__ import annotations

from typing import Any, Optional

import psycopg2

from database.connection import get_connection


def create_patient_record(
    *, patient_id: str, email: str, display_name: Optional[str],
    password_salt: str, password_hash: str, consent_status: str = "not_granted"
) -> dict[str, Any]:
    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """INSERT INTO patients
                       (patient_id, email, display_name, password_salt_hex,
                        password_hash_hex, consent_status)
                       VALUES (%s, %s, %s, %s, %s, %s)
                       RETURNING patient_id, email, display_name, consent_status""",
                    (patient_id, email, display_name, password_salt, password_hash, consent_status),
                )
                row = cursor.fetchone()
        return {"patient_id": row[0], "email": row[1], "display_name": row[2], "consent_status": row[3]}
    except psycopg2.IntegrityError as exc:
        raise ValueError("A patient account with this email already exists.") from exc


def get_patient_by_email(email: str) -> Optional[dict[str, Any]]:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """SELECT patient_id, email, display_name, password_salt_hex,
                          password_hash_hex, consent_status
                   FROM patients WHERE email = %s""",
                (email,),
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "patient_id": row[0], "email": row[1], "display_name": row[2],
        "password_salt": row[3], "password_hash": row[4], "consent_status": row[5],
    }


def create_hospital_record(
    *, hospital_id: str, hospital_name: str, registration_number: str,
    email: str, address: str, password_salt: str, password_hash: str,
    verification_status: str = "pending"
) -> dict[str, Any]:
    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """INSERT INTO hospitals
                       (hospital_id, hospital_name, registration_number, email, address,
                        password_salt_hex, password_hash_hex, verification_status)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                       RETURNING hospital_id, hospital_name, registration_number, email,
                                 address, verification_status""",
                    (hospital_id, hospital_name, registration_number, email, address,
                     password_salt, password_hash, verification_status),
                )
                row = cursor.fetchone()
        return {
            "hospital_id": row[0], "hospital_name": row[1],
            "registration_number": row[2], "email": row[3],
            "address": row[4], "verification_status": row[5],
        }
    except psycopg2.IntegrityError as exc:
        raise ValueError("Hospital email or registration number is already registered.") from exc


def get_hospital_by_email(email: str) -> Optional[dict[str, Any]]:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """SELECT hospital_id, hospital_name, registration_number, email, address,
                          password_salt_hex, password_hash_hex, verification_status
                   FROM hospitals WHERE email = %s""",
                (email,),
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "hospital_id": row[0], "hospital_name": row[1],
        "registration_number": row[2], "email": row[3], "address": row[4],
        "password_salt": row[5], "password_hash": row[6],
        "verification_status": row[7],
    }


def get_hospital_by_id(hospital_id: str) -> Optional[dict[str, Any]]:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """SELECT hospital_id, hospital_name, registration_number, email, address,
                          password_salt_hex, password_hash_hex, verification_status
                   FROM hospitals WHERE hospital_id = %s""",
                (hospital_id,),
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "hospital_id": row[0], "hospital_name": row[1],
        "registration_number": row[2], "email": row[3], "address": row[4],
        "password_salt": row[5], "password_hash": row[6],
        "verification_status": row[7],
    }


def set_hospital_verification_status(hospital_id: str, status: str) -> bool:
    """Administrative helper; callers must enforce trusted authorization."""
    if status not in {"pending", "verified", "rejected", "suspended"}:
        raise ValueError("Unsupported hospital verification status.")
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE hospitals SET verification_status = %s WHERE hospital_id = %s",
                (status, hospital_id),
            )
            return cursor.rowcount == 1


def bind_patient_wallet(patient_id: str, address: str) -> bool:
    """Bind a verified patient's public Algorand address; caller verifies ownership."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE patients SET algorand_address = %s WHERE patient_id = %s AND (algorand_address IS NULL OR algorand_address = %s)",
                (address, patient_id, address),
            )
            return cursor.rowcount == 1


def bind_hospital_wallet(hospital_id: str, address: str) -> bool:
    """Bind a verified hospital's public Algorand address; caller verifies ownership."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE hospitals SET algorand_address = %s WHERE hospital_id = %s AND (algorand_address IS NULL OR algorand_address = %s)",
                (address, hospital_id, address),
            )
            return cursor.rowcount == 1


def get_patient_wallet(patient_id: str) -> Optional[str]:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT algorand_address FROM patients WHERE patient_id = %s", (patient_id,))
            row = cursor.fetchone()
    return row[0] if row else None


def get_hospital_wallet(hospital_id: str) -> Optional[str]:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT algorand_address FROM hospitals WHERE hospital_id = %s", (hospital_id,))
            row = cursor.fetchone()
    return row[0] if row else None


def create_ehr_record(*, record_id: str, patient_id: str, cid: str,
                      ciphertext_sha256: str, plaintext_sha256: str,
                      wrapped_data_key_base64: str, original_filename: str) -> None:
    """Persist encrypted-object metadata and wrapped key; never plaintext/key material."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """INSERT INTO ehr_records
                   (record_id, patient_id, ipfs_cid, ciphertext_sha256,
                    plaintext_sha256, encryption_algorithm, wrapped_data_key_base64,
                    original_filename)
                   VALUES (%s, %s, %s, %s, %s, 'AES-256-GCM', %s, %s)""",
                (record_id, patient_id, cid, ciphertext_sha256, plaintext_sha256,
                 wrapped_data_key_base64, original_filename),
            )


def get_ehr_record(record_id: str) -> Optional[dict[str, Any]]:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """SELECT record_id::text, patient_id, ipfs_cid, ciphertext_sha256,
                          plaintext_sha256, wrapped_data_key_base64, original_filename
                   FROM ehr_records WHERE record_id = %s AND storage_status = 'active'""",
                (record_id,),
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "record_id": row[0], "patient_id": row[1], "cid": row[2],
        "ciphertext_sha256": row[3].strip(), "plaintext_sha256": row[4].strip() if row[4] else None,
        "wrapped_data_key_base64": row[5], "original_filename": row[6],
    }


def add_audit_event(*, actor_type: str, actor_id: str, event_type: str,
                    resource_reference: str, outcome: str,
                    algorand_txid: Optional[str] = None) -> None:
    """Append a minimal audit event without storing clinical payloads or tokens."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """INSERT INTO audit_events
                   (actor_type, actor_id, event_type, resource_reference, outcome, algorand_txid)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (actor_type, actor_id, event_type, resource_reference, outcome, algorand_txid),
            )
